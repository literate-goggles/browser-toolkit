"""Source-backed riddle catalog and durable daily draws."""

import json
import random
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from zoneinfo import ZoneInfo

if __package__:
    from .daily_clock import edition_day
else:
    from daily_clock import edition_day

BOOKS = {
    "dal": ("ru", "В. Даль · Пословицы русского народа"),
    "khudyakov": ("ru", "И. Худяков · Великорусские загадки"),
    "sadovnikov": ("ru", "Д. Садовников · Загадки русского народа"),
    "perelman": ("ru", "Я. Перельман · Живая математика"),
    "rivers": ("en", "Dean Rivers · Conundrums, Riddles and Puzzles"),
    "dudeney": ("en", "Henry Dudeney · The Canterbury Puzzles"),
    "ordway": ("en", "Edith Ordway · The Handbook of Conundrums"),
    "nuts": ("en", "Nuts to Crack"),
    "conundrums": ("en", "How to Solve Conundrums"),
}
LEVELS = ("warm-up", "core", "stretch")


def normalized(text):
    text = (
        unicodedata.normalize("NFKC", text)
        .casefold()
        .translate(str.maketrans("ёѣіѳ", "ееиф"))
    )
    return " ".join(re.findall(r"\w+", re.sub(r"ъ\b", "", text)))


def default_service(zone):
    return RiddleService(Path(__file__).with_name("riddles.sqlite3"), zone)


class RiddleService:
    def __init__(self, path, zone):
        self.path = path
        self.zone = ZoneInfo(zone)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def initialize(self):
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS pool (
                    id INTEGER PRIMARY KEY, language TEXT NOT NULL, book TEXT NOT NULL,
                    ref TEXT NOT NULL, difficulty TEXT NOT NULL, question TEXT NOT NULL,
                    answer TEXT NOT NULL, hint TEXT NOT NULL, explanation TEXT NOT NULL,
                    family TEXT UNIQUE NOT NULL, answer_key TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS draws (
                    day TEXT NOT NULL, slot INTEGER NOT NULL, riddle INTEGER REFERENCES pool(id),
                    PRIMARY KEY(day,slot), UNIQUE(day,riddle)
                );
                CREATE INDEX IF NOT EXISTS draw_history ON draws(riddle,day);
                CREATE TABLE IF NOT EXISTS review (
                    token TEXT PRIMARY KEY, model TEXT NOT NULL, groups_json TEXT NOT NULL,
                    job TEXT, status TEXT NOT NULL
                );
            """)
            if not db.execute("SELECT 1 FROM pool LIMIT 1").fetchone():
                seed = Path(__file__).with_name("resources") / "riddles.json"
                for row in json.loads(seed.read_text()):
                    self.insert(db, row)

    @staticmethod
    def insert(db, row):
        lang, _ = BOOKS[row["book"]]
        db.execute(
            """INSERT OR IGNORE INTO pool
            (language,book,ref,difficulty,question,answer,hint,explanation,family,answer_key)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                lang,
                row["book"],
                row["ref"],
                row["difficulty"],
                row["question"],
                row["answer"],
                row["hint"],
                row["explanation"],
                normalized(row["question"]),
                normalized(row["answer"]),
            ),
        )

    def start_review(self, token, model, groups):
        self.initialize()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM review").fetchone():
                raise RuntimeError("Review already submitted. Reuse its saved job.")
            db.execute(
                "INSERT INTO review VALUES (?,?,?,NULL,'pending')",
                (token, model, json.dumps(groups, ensure_ascii=False)),
            )

    def save_job(self, token, job):
        with closing(self.connect()) as db, db:
            db.execute("UPDATE review SET job=? WHERE token=?", (job, token))

    def pending(self):
        with closing(self.connect()) as db:
            return db.execute(
                "SELECT token,model,job FROM review WHERE status='pending'"
            ).fetchone()

    def import_review(self, token, results):
        with closing(self.connect()) as db:
            review = db.execute(
                "SELECT groups_json FROM review WHERE token=? AND status='pending'",
                (token,),
            ).fetchone()
            if not review:
                return
            groups = json.loads(review[0])
            # Compare only plausible duplicates, not all pairs in the library.
            matches = defaultdict(set)

            def keys(lang, q, a):
                return [(lang, "answer", a)] + [
                    (lang, "pair", pair) for pair in zip(q.split(), q.split()[1:])
                ]

            references = set()
            for row in db.execute(
                "SELECT language,family,answer_key,book,ref FROM pool"
            ):
                references.add((row["book"], row["ref"]))
                for key in keys(*row[:3]):
                    matches[key].add(row["family"])
            approved = []
            for name, group in groups.items():
                result = results.get(name)
                if not isinstance(result, dict) or not isinstance(
                    result.get("items"), list
                ):
                    continue
                used = set()
                for item in result["items"]:
                    if not isinstance(item, dict):
                        continue
                    index = item.get("index")
                    if (
                        type(index) is not int
                        or not 0 <= index < len(group)
                        or index in used
                    ):
                        continue
                    source = group[index]
                    ref = (source["book"], source["ref"])
                    if source["book"] != "dal" and ref in references:
                        continue
                    lang = BOOKS[source["book"]][0]
                    row = reviewed_item(item, source, lang)
                    if not row:
                        continue
                    q, a = normalized(row["question"]), normalized(row["answer"])
                    buckets = keys(lang, q, a)
                    others = set().union(*(matches[key] for key in buckets))
                    if any(similar(q, other) for other in others):
                        continue
                    used.add(index)
                    references.add(ref)
                    for key in buckets:
                        matches[key].add(q)
                    approved.append(row)
            with db:
                db.execute("BEGIN IMMEDIATE")
                before = db.execute("SELECT COUNT(*) FROM pool").fetchone()[0]
                for row in approved:
                    self.insert(db, row)
                self.prune(db)
                db.execute(
                    "UPDATE review SET status=? WHERE token=?",
                    ("complete" if len(results) == len(groups) else "partial", token),
                )
                return db.execute("SELECT COUNT(*) FROM pool").fetchone()[0] - before

    @staticmethod
    def prune(db):
        """Remove redundant punchlines and known bad pairs, never past selections."""
        rows = db.execute("""
                SELECT *, EXISTS(SELECT 1 FROM draws WHERE riddle=pool.id) AS served
                FROM pool ORDER BY served DESC, id
            """).fetchall()
        seen = set()
        drop = []
        for row in rows:
            # Distinct traditional Russian images can legitimately share one object.
            key = punchline(row["answer_key"]) if row["language"] == "en" else ""
            if not row["served"] and (key in seen or unsuitable(row)):
                drop.append((row["id"],))
            elif key:
                seen.add(key)
        db.executemany("DELETE FROM pool WHERE id=?", drop)

    def today(self, target=None):
        target = target or edition_day(datetime.now(self.zone))
        day = target.isoformat()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM draws WHERE day=?", (day,)).fetchone():
                history = db.execute("""SELECT p.id,p.book,p.language,p.answer_key,p.difficulty,
                    MAX(d.day) AS last_seen,COUNT(d.day) AS times
                    FROM pool p LEFT JOIN draws d ON p.id=d.riddle
                    GROUP BY p.id""").fetchall()
                selected = draw(history, target)
                db.executemany(
                    "INSERT INTO draws VALUES (?,?,?)",
                    [(day, i, row["id"]) for i, row in enumerate(selected)],
                )
            rows = db.execute(
                """SELECT p.id,p.language,p.book,p.ref,p.difficulty,p.question,
                p.hint,p.answer,p.explanation FROM draws d JOIN pool p ON p.id=d.riddle
                WHERE d.day=? ORDER BY d.slot""",
                (day,),
            ).fetchall()
        return {
            "date": day,
            "items": [{**dict(row), "source": BOOKS[row["book"]][1]} for row in rows],
        }


def punchline(answer):
    return " ".join(
        word
        for word in answer.split()
        if word
        not in {
            "a",
            "an",
            "the",
            "is",
            "it",
            "its",
            "s",
            "because",
            "for",
            "easily",
            "when",
            "in",
            "can",
            "they",
            "he",
            "she",
            "you",
            "that",
            "both",
            "often",
        }
    )


def unsuitable(row):
    if (row["book"], row["ref"]) in {
        ("perelman", "№18"),  # The missing domino could be a double.
        ("conundrums", "¶ 201"),  # Assumes the second man's sacks are empty.
        ("conundrums", "¶ 120"),  # Ambiguous fraction in the source.
        ("nuts", "¶ 56"),
        ("ordway", "¶ 1349"),  # Variants of Rivers' heat/cold pun.
        ("rivers", "¶ 22"),
        ("rivers", "¶ 787"),  # Same puns in Conundrums.
    }:
        return True
    answer = row["answer_key"]
    return len(answer) > 3 and answer.isalpha() and answer in row["family"].split()


def similar(a, b):
    if a == b:
        return True
    if max(len(a), len(b)) > 1.3 * min(len(a), len(b)):
        return False
    ratio = SequenceMatcher(None, a, b)
    return ratio.quick_ratio() >= 0.87 and ratio.ratio() >= 0.87


def reviewed_item(item, source, lang):
    if item.get("difficulty") not in LEVELS:
        return None
    row = {
        "book": source["book"],
        "ref": source["ref"],
        "difficulty": item["difficulty"],
    }
    for field, limit in (
        ("question", 480),
        ("answer", 280),
        ("explanation", 520),
        ("hint", 180),
    ):
        value = item.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            return None
        row[field] = " ".join(value.split()).translate(
            str.maketrans("\u201c\u201d\u2018\u2019", '""' + "''")
        )
    q = normalized(row["question"])
    a = normalized(row["answer"])
    if not q or not a or (len(a) > 3 and f" {a} " in f" {normalized(row['hint'])} "):
        return None
    if lang == "ru" and any(
        not re.search("[а-яё]", row[k], re.IGNORECASE)
        for k in ("question", "hint", "explanation")
    ):
        return None
    if re.search(r"\b(?:figure|diagram|рисунк\w*|чертеж\w*)\s+\d", q):
        return None
    if row["book"] not in ("perelman", "dudeney"):
        # Don't accept a rewritten pair unrelated to the supplied question or printed answer.
        for value, key in ((q, "question"), (a, "answer")):
            original = normalized(source[key])
            if (
                value not in original
                and original not in value
                and SequenceMatcher(None, value, original).ratio() < 0.65
            ):
                return None
    return row


def draw(history, target):
    """Pick scarce levels first. One pick per level and language whenever possible."""
    cutoff = (target - timedelta(days=30)).isoformat()
    recent = {
        (r["language"], r["answer_key"])
        for r in history
        if r["last_seen"] and r["last_seen"] >= cutoff
    }
    usage = Counter()
    for row in history:
        usage[row["book"]] += row["times"]
    picks = []
    for lang in ("ru", "en"):
        pool = [r for r in history if r["language"] == lang]
        if len(pool) < 3:
            raise ValueError(f"Too few riddles for {lang}")
        random.shuffle(pool)
        levels = {}
        books = set()
        answers = set()
        for level in sorted(
            LEVELS,
            key=lambda lv: sum(r["difficulty"] == lv and not r["times"] for r in pool),
        ):

            def rank(r, level=level, books=books, answers=answers, lang=lang):
                return (
                    r["times"],
                    r["answer_key"] in answers,
                    (lang, r["answer_key"]) in recent,
                    r["difficulty"] != level,
                    r["book"] in books,
                    r["last_seen"] or "",
                    usage[r["book"]],
                )

            choice = min(pool, key=rank)
            pool.remove(choice)
            levels[level] = choice
            books.add(choice["book"])
            answers.add(choice["answer_key"])
        picks.extend(
            sorted(levels.values(), key=lambda row: LEVELS.index(row["difficulty"]))
        )
    return picks
