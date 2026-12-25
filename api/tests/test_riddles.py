import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import main
from api.riddles import BOOKS, LEVELS, RiddleService, normalized, reviewed_item


class RiddleTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.service = RiddleService(Path(directory.name) / "test.sqlite3", "UTC")
        self.service.initialize()
        self.day = date(2026, 12, 25)

    def test_seed_and_first_draw(self):
        with closing(self.service.connect()) as db:
            self.assertEqual(
                {row[0] for row in db.execute("SELECT book FROM pool")}, set(BOOKS)
            )
        with patch.object(main, "riddles", self.service):
            response = TestClient(main.app).get("/api/daily/riddles")
        self.assertEqual(response.headers["cache-control"], "no-store")
        rows = response.json()["items"]
        self.assertEqual([r["language"] for r in rows], ["ru"] * 3 + ["en"] * 3)
        self.assertEqual(tuple(r["difficulty"] for r in rows), LEVELS * 2)
        for r in rows:
            self.assertTrue(
                all(
                    r[k]
                    for k in (
                        "source",
                        "ref",
                        "question",
                        "answer",
                        "explanation",
                        "hint",
                    )
                )
            )

    def test_concurrent_draws_survive_restart(self):
        with ThreadPoolExecutor(max_workers=5) as executor:
            draws = list(executor.map(self.service.today, [self.day] * 5))
        other = RiddleService(self.service.path, "UTC")
        other.initialize()
        self.assertTrue(all(item == other.today(self.day) for item in draws))

    def test_no_repetition_before_exhaustion(self):
        seen = set()
        for i in range(4):
            items = self.service.today(self.day + timedelta(days=i))["items"]
            ids = {r["id"] for r in items}
            self.assertEqual(len(ids), 6)
            self.assertFalse(seen.intersection(ids))
            seen.update(ids)
        self.assertEqual(
            len(self.service.today(self.day + timedelta(days=4))["items"]), 6
        )

    def test_review_rejects_bad_items_and_preserves_existing_draw(self):
        before = self.service.today(self.day)
        item = {
            "question": "Which creature carries its house on its back?",
            "answer": "A snail.",
            "hint": "It moves slowly.",
            "explanation": "Its shell travels with it.",
            "difficulty": "warm-up",
            "index": 0,
        }
        source = dict(item, book="ordway", ref="test")
        self.assertIsNone(
            reviewed_item(dict(item, hint="A snail lives here."), source, "en")
        )
        self.assertIsNone(
            reviewed_item(dict(item, answer="Other answer"), source, "en")
        )
        self.assertEqual(normalized("Снѣгъ!"), normalized("Снег"))
        self.service.start_review("abc", "model", {"part": [source]})
        with self.assertRaises(RuntimeError):
            self.service.start_review("abc2", "model", {})
        self.service.save_job("abc", "batch")
        self.assertEqual(self.service.pending()["job"], "batch")
        self.service.import_review(
            "abc", {"part": {"items": [{}, item, item, dict(item, index=4)]}}
        )
        self.assertIsNone(self.service.pending())
        self.assertEqual(before, self.service.today(self.day))
        with closing(self.service.connect()) as db:
            self.assertEqual(
                db.execute("SELECT count(*) FROM pool WHERE ref='test'").fetchone()[0],
                1,
            )
