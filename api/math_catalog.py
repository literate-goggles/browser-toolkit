"""Local exercise library. Only reviewed, self-contained book problems enter the pool."""

import itertools
import json
import random
import re
import sqlite3
import unicodedata
from collections import Counter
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

    def choose(self, source, day, saved):
        """Draw from the least-completed tier, then balance level, topics and chapters."""
        sid = source["id"]
        rng = random.Random(day.isoformat() + ":" + sid)
        slots = [level for level in LEVELS if level not in saved]
        multi = source.get("problemSourcePolicy") == "one_problem_per_source"
        books = list(ANALYSIS) if multi else []
        for problem in saved.values():
            if multi:
                origin = problem.book or ANALYSIS[LEVELS.index(problem.difficulty)]
                if origin in books:
                    books.remove(origin)
        with closing(self.connect()) as db:
            rows = [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM exercise WHERE subject=? AND quarantine=0 ORDER BY id",
                    (sid,),
                )
            ]
        counts = Counter()
        recent = set()
        held = {p.exerciseId for p in saved.values()}
        for r in rows:
            counts[r["topic"].casefold()] += r["done"]
            if r["last_day"] and r["last_day"] >= (day - timedelta(days=7)).isoformat():
                recent.add(r["chapter"])
        eligible = [
            r
            for r in rows
            if r["id"] not in held
            and (not r["postpone"] or r["postpone"] <= day.isoformat())
        ]
        distances = {
            "warm-up": lambda n: max(0, n - 2),
            "core": lambda n: abs(n - 3),
            "stretch": lambda n: max(0, 4 - n),
        }

        def score(row, slot, others):
            return (
                3 * distances[slot](row["level"])
                + 4 * any(r["chapter"] == row["chapter"] for r in others)
                + 4
                * any(r["topic"].casefold() == row["topic"].casefold() for r in others)
                + any(r["kind"] == row["kind"] for r in others)
                + (row["chapter"] in recent)
                + min(counts[row["topic"].casefold()], 5)
            )

        best = None
        choices = {}
        for order in itertools.permutations(books) if multi else [[None] * len(slots)]:
            selected = {}
            others = [r for r in rows if r["id"] in held]
            pool = eligible.copy()
            penalty = 0
            for slot, book in zip(slots, order):
                candidates = [r for r in pool if not book or r["book"] == book]
                if not candidates:
                    continue
                minimum = min(r["done"] for r in candidates)
                candidates = [r for r in candidates if r["done"] == minimum]
                # Never call a hard task a warm-up while an equally fresh easy one exists.
                closest = min(distances[slot](r["level"]) for r in candidates)
                candidates = [
                    r for r in candidates if distances[slot](r["level"]) == closest
                ]
                weights = [
                    1 / (1 + score(r, slot, others) - 3 * closest) ** 3
                    for r in candidates
                ]
                pick = rng.choices(candidates, weights=weights)[0]
                penalty += score(pick, slot, others)
                selected[slot] = pick
                others.append(pick)
                pool.remove(pick)
            rank = (-len(selected), penalty)
            if best is None or rank < best:
                best = rank
                choices = selected
        return choices
