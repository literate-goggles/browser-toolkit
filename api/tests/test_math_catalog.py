import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from api.math_catalog import Catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.catalog = Catalog(Path(tmp.name) / "db", seed=False)
        self.day = date(2026, 12, 25)
        self.source = {"id": "example"}
        with closing(self.catalog.connect()) as db, db:
            for n in range(12):
                self.catalog.insert(
                    db,
                    {
                        "id": str(n),
                        "book": "example",
                        "subject": "example",
                        "chapter": str(n // 3),
                        "statement": f"Show that {n}+1={n + 1} and justify your answer.",
                        "ref": "p. 10",
                        "kind": "proof",
                        "level": n % 3 * 2 + 1,
                        "topic": str(n // 3),
                    },
                )

    def draw(self, day):
        return self.catalog.draw({"example"}, day, [], 3)

    def test_draw_reaches_end_without_repeats(self):
        seen = set()
        for i in range(4):
            day = self.day + timedelta(days=i)
            rows = self.draw(day)
            self.assertEqual(self.draw(day), rows)
            for row in rows:
                self.assertNotIn(row["id"], seen)
                seen.add(row["id"])
                for _ in range(2):
                    self.catalog.complete("visit" + row["id"], row["id"], str(day))
        self.assertEqual(len(seen), 12)
        self.assertEqual(self.catalog.coverage()["example"]["completed"], 12)
        self.assertEqual(self.draw(day), [])

    def test_quarantine_skip_and_exhaustion(self):
        for i in range(12):
            self.catalog.defer(str(i), self.day, broken=i > 0)
        self.assertFalse(self.draw(self.day + timedelta(days=13)))
        self.assertEqual(
            [r["id"] for r in self.draw(self.day + timedelta(days=14))], ["0"]
        )
