import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import main
from api.spending import Spending, cost_nanos, tokens


class SpendingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Spending(Path(directory.name) / "usage.db", "Europe/Belgrade")
        self.body = {
            "created_at": datetime(2026, 11, 30, 23, 30, tzinfo=UTC).timestamp(),
            "id": "test-call",
            "usage": {
                "input_tokens": 1000,
                "output_tokens": 500,
                "input_tokens_details": {
                    "cached_tokens": 200,
                    "cache_write_tokens": 100,
                },
                "output_tokens_details": {"reasoning_tokens": 300},
            },
        }

    def test_batch_cost_deduplication_and_month_boundary(self):
        for job in ("first", "first", "retry"):
            self.store.record(
                "gpt-6.3-astra",
                "math/analysis",
                self.body,
                event_id=job + "/analysis",
                batch=True,
            )
        self.assertFalse(self.store.report("2026-11")["rows"])
        report = Spending(self.store.path, "Europe/Belgrade").report("2026-12")
        self.assertEqual(report["firstRecorded"], "2026-12-01")
        (row,) = report["rows"]
        self.assertEqual(row["calls"], 2)
        self.assertEqual(row["reasoning"], 600)
        # 700 ordinary + 100 writes + 200 cache + 500 output, twice at half rate
        self.assertEqual(row["nanos"], 26_680_000)

    def test_terra_standard_and_batch(self):
        counts = tokens(self.body["usage"])
        self.assertEqual(cost_nanos("gpt-6.1-terra", counts, False), 3_335_000)
        self.assertEqual(cost_nanos("gpt-6.1-terra", counts, True), 1_667_500)

    def test_audio_usage_shapes(self):
        usage = tokens(
            {
                "input_tokens": 100,
                "output_tokens": 60,
                "output_token_details": {"audio_tokens": 50},
            }
        )
        self.assertEqual(cost_nanos("gpt-realtime-2.1-mini", usage, False), 1_084_000)
        usage = tokens(
            {
                "prompt_tokens": 100,
                "completion_tokens": 12,
                "prompt_tokens_details": {"audio_tokens": 90},
            }
        )
        self.assertEqual(cost_nanos("gpt-audio-1.5", usage, False), 3_025_000)
        usage = tokens(
            {
                "input_tokens": 100,
                "output_tokens": 12,
                "input_token_details": {"audio_tokens": 90},
            }
        )
        self.assertEqual(cost_nanos("gpt-4o-transcribe", usage, False), 685_000)

    def test_api_unpriced_and_no_request_content(self):
        self.store.record("not-priced", "speech", self.body)
        self.store.record(
            "gpt-5.6-terra", "digest", dict(self.body, id="another", usage=None)
        )
        with patch.object(main, "spending", self.store):
            client = TestClient(main.app)
            result = client.get("/api/daily/spending?month=2026-12")
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.headers["cache-control"], "no-store")
            self.assertEqual(sum(r["unpriced"] for r in result.json()["rows"]), 2)
            self.assertNotIn("test-call", result.text)
            self.assertEqual(
                client.get("/api/daily/spending?month=2026-13").status_code, 422
            )

    def test_record_failure_does_not_break_paid_request(self):
        with self.assertLogs("api.spending", level="WARNING"):
            Spending(self.store.path / "missing" / "usage.db").record(
                "gpt-5.6-terra", "digest", self.body
            )
