import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

from api.math_catalog import ANALYSIS, LEVELS, Catalog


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

    def test_draw_levels_and_no_repeat(self):
        seen = set()
        for i in range(4):
            day = self.day + timedelta(days=i)
            draw = self.catalog.choose(self.source, day, {})
            self.assertEqual(self.catalog.choose(self.source, day, {}), draw)
            self.assertEqual([x["level"] for x in draw.values()], [1, 3, 5])
            for row in draw.values():
                self.assertNotIn(row["id"], seen)
                seen.add(row["id"])
                for _ in range(2):
                    self.catalog.complete("visit" + row["id"], row["id"], str(day))
        self.assertEqual(len(seen), 12)
        self.assertEqual(self.catalog.coverage()["example"]["completed"], 12)
        self.assertTrue(
            all(
                x["done"] == 1
                for x in self.catalog.choose(self.source, day, {}).values()
            )
        )

    def test_quarantine_skip_and_exhaustion(self):
        for i in range(12):
            self.catalog.defer(str(i), self.day, broken=i > 0)
        self.assertFalse(
            self.catalog.choose(self.source, self.day + timedelta(days=13), {})
        )
        draw = self.catalog.choose(self.source, self.day + timedelta(days=14), {})
        self.assertEqual([r["id"] for r in draw.values()], ["0"])

    def test_analysis_reassigns_slots_and_preserves_held_book(self):
        self.source["problemSourcePolicy"] = "one_problem_per_source"
        with closing(self.catalog.connect()) as db, db:
            for n in range(12):
                db.execute(
                    "UPDATE exercise SET book=? WHERE id=?",
                    (ANALYSIS[2 - n % 3], str(n)),
                )
        chosen = self.catalog.choose(self.source, self.day, {})
        self.assertEqual([chosen[k]["book"] for k in LEVELS], list(reversed(ANALYSIS)))
        held = SimpleNamespace(book="zorich", exerciseId="2", difficulty="stretch")
        remaining = self.catalog.choose(self.source, self.day, {"stretch": held})
        self.assertEqual(
            {r["book"] for r in remaining.values()}, {"demidovich", "kaczor"}
        )
