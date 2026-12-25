"""Local exercise library. Only reviewed, self-contained book problems enter the pool."""

import json
import random
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing
from datetime import timedelta
from pathlib import Path

DEFAULT_DB = Path(__file__).with_name("math_catalog.sqlite3")
STATISTICS = "elements-statistical-learning"
PROBABILITY = "sevastyanov"
PROBABILITY_SOURCE = {
    "title": "Севастьянов, Чистяков, Зубков. Сборник задач по теории вероятностей",
    "sourceUrl": "https://www.mathprofi.com/uploads/files/2062_f_41_kniga-zadach-zubkova.pdf",
    "filename": "sevastyanov-1980.pdf",
}
ANALYSIS = ("zorich", "demidovich", "kaczor")
LEVELS = ("warm-up", "core", "stretch")


def family(text):
    # Preserve mathematical case and operators, ignore typesetting and spacing.
    return re.sub(
        r"\s+|\$|\\(?:left|right|,|;)", "", unicodedata.normalize("NFC", text)
    )


class Catalog:
    def __init__(self, path=DEFAULT_DB, *, seed=True):
        self.path = path
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS exercise(
                  id TEXT PRIMARY KEY, subject TEXT NOT NULL, book TEXT NOT NULL,
                  chapter TEXT NOT NULL, ref TEXT NOT NULL, statement TEXT NOT NULL,
                  topic TEXT NOT NULL, kind TEXT NOT NULL, level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 5),
                  family TEXT UNIQUE NOT NULL, quarantine INTEGER NOT NULL DEFAULT 0,
                  postpone TEXT, done INTEGER NOT NULL DEFAULT 0, last_day TEXT
                );
                CREATE INDEX IF NOT EXISTS by_subject ON exercise(subject, book);
                CREATE TABLE IF NOT EXISTS completions(
                  card TEXT PRIMARY KEY, exercise TEXT NOT NULL, day TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review(
                  token TEXT PRIMARY KEY, model TEXT NOT NULL, job TEXT, complete INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS recovery(
                  id TEXT PRIMARY KEY, book TEXT NOT NULL, page TEXT NOT NULL,
                  reason TEXT NOT NULL, illustration TEXT
                );
                CREATE TABLE IF NOT EXISTS page(
                  name TEXT PRIMARY KEY, token TEXT NOT NULL, metadata TEXT NOT NULL,
                  accepted INTEGER
                );
            """)

            if seed:
                self.starters(db)

    def starters(self, db):
        starters = json.loads(
            (Path(__file__).with_name("resources") / "math_starters.json").read_text()
        )
        for num, page, topic, level, statement in starters["kaczor"]:
            chapter = "§ " + num.rsplit(".", 1)[0]
            self.insert(
                db,
                {
                    "id": "kaczor::" + num,
                    "subject": "mathematical-analysis",
                    "book": "kaczor",
                    "chapter": chapter,
                    "ref": f"AMS 2000 · p. {page} · {num}",
                    "topic": topic,
                    "level": level,
                    "kind": "proof",
                    "statement": statement,
                },
            )
        for case, section, topic, level, statement in starters["cases"]:
            self.insert(
                db,
                {
                    "id": f"case:{case}:{section}",
                    "subject": "ml-system-design",
                    "book": "cases",
                    "chapter": case,
                    "ref": f"{case} · companion § {section} · adapted case",
                    "topic": topic,
                    "level": level,
                    "kind": "modeling",
                    "statement": statement,
                },
            )

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def insert(db, row):
        return db.execute(
            """INSERT OR IGNORE INTO exercise
            (id,subject,book,chapter,ref,statement,topic,kind,level,family)
            VALUES (:id,:subject,:book,:chapter,:ref,:statement,:topic,:kind,:level,:family)""",
            {**row, "family": family(row["statement"])},
        ).rowcount

    def complete(self, card, exercise, day):
        with closing(self.connect()) as db, db:
            if db.execute(
                "INSERT OR IGNORE INTO completions VALUES (?,?,?)",
                (card, exercise, day),
            ).rowcount:
                db.execute(
                    "UPDATE exercise SET done=done+1,last_day=? WHERE id=?",
                    (day, exercise),
                )

    def defer(self, exercise, day, broken):
        with closing(self.connect()) as db, db:
            db.execute(
                "UPDATE exercise SET postpone=?,quarantine=max(quarantine,?) WHERE id=?",
                ((day + timedelta(days=14)).isoformat(), int(broken), exercise),
            )

    def coverage(self):
        with closing(self.connect()) as db:
            return {
                r[0]: {"completed": r[1], "total": r[2]}
                for r in db.execute(
                    "SELECT book,sum(done>0),count(*) FROM exercise WHERE quarantine=0 GROUP BY book"
                )
            }

    def draw(self, subjects, day, saved, limit):
        """Fill open pages without repeating any completed catalog exercise."""
        rng = random.Random(day.isoformat())
        held = {p.exerciseId for _, p in saved}
        loads = Counter(sid for sid, _ in saved)
        books = Counter(p.book for _, p in saved)
        topics = Counter()
        chapters = Counter()
        pool = defaultdict(list)
        recent = set()
        practiced = Counter()
        with closing(self.connect()) as db:
            for r in db.execute("""SELECT e.*,r.illustration FROM exercise e
                LEFT JOIN recovery r ON r.id=e.id WHERE quarantine=0 ORDER BY e.id"""):
                sid = r["subject"]
                if sid not in subjects:
                    continue
                topic = r["topic"].casefold()
                chapter = (r["book"], r["chapter"])
                if r["id"] in held:
                    topics[topic] += 1
                    chapters[chapter] += 1
                elif r["done"]:
                    practiced[topic] += 1
                    if (
                        r["last_day"]
                        and r["last_day"] >= (day - timedelta(days=7)).isoformat()
                    ):
                        recent.add(chapter)
                elif not r["postpone"] or r["postpone"] <= day.isoformat():
                    pool[sid].append(dict(r))
        new = []
        while pool and len(saved) + len(new) < limit:
            # Give each subject a turn, then distribute extra slots by remaining
            # inventory. A large collection can also fill the entire last day.
            least = min(loads[s] for s in pool)
            options = [s for s in pool if loads[s] == least or least >= 2]
            sid = rng.choices(
                options, weights=[len(pool[s]) / (1 + loads[s]) for s in options]
            )[0]
            candidates = pool[sid]
            target = (2, 3, 4)[loads[sid] % 3]

            def weight(r, goal=target):
                chapter = (r["book"], r["chapter"])
                topic = r["topic"].casefold()
                distance = abs(max(2, min(r["level"], 4)) - goal)
                return (
                    1
                    / (
                        1
                        + 4 * distance
                        + books[r["book"]]
                        + 3 * topics[topic]
                        + 2 * chapters[chapter]
                        + (chapter in recent)
                        + min(practiced[topic], 4)
                    )
                    ** 3
                )

            row = rng.choices(candidates, weights=[weight(r) for r in candidates])[0]
            candidates.remove(row)
            if not candidates:
                del pool[sid]
            new.append(row)
            loads[sid] += 1
            books[row["book"]] += 1
            topics[row["topic"].casefold()] += 1
            chapters[row["book"], row["chapter"]] += 1
        return new
