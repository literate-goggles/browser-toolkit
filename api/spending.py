"""Local OpenAI usage ledger. Prices are estimates, not account billing data."""

import logging
import sqlite3
import uuid
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import NamedTuple
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)
DEFAULT_DB = Path(__file__).with_name("spending.sqlite3")


class Rates(NamedTuple):
    # USD per million tokens from developers.openai.com/api/docs/models/<model>
    text_in: float
    cached: float
    text_out: float
    audio_in: float = 0
    audio_out: float = 0
    cached_audio: float = 0


PRICES = {
    "gpt-6.3-astra": Rates(8, 0.40, 40),
    "gpt-6.1-terra": Rates(1, 0.05, 5),
    "gpt-5.6-terra": Rates(2, 0.20, 12),
    "gpt-realtime-2.1-mini": Rates(0.60, 0.06, 2.40, 10, 20, 0.30),
    "gpt-audio-1.5": Rates(2.50, 2.50, 10, 32, 64, 32),
    "gpt-4o-transcribe": Rates(2.50, 2.50, 10, 6),
}


class Tokens(NamedTuple):
    inputs: int
    outputs: int
    cached: int
    writes: int
    reasoning: int
    audio_in: int
    audio_out: int
    cached_audio: int


def tokens(usage: dict) -> Tokens | None:
    if "input_tokens" not in usage and "prompt_tokens" not in usage:
        return None
    if "output_tokens" not in usage and "completion_tokens" not in usage:
        return None
    inp = (
        usage.get("input_tokens_details")
        or usage.get("input_token_details")
        or usage.get("prompt_tokens_details")
        or {}
    )
    out = (
        usage.get("output_tokens_details")
        or usage.get("output_token_details")
        or usage.get("completion_tokens_details")
        or {}
    )
    return Tokens(
        usage.get("input_tokens", usage.get("prompt_tokens")),
        usage.get("output_tokens", usage.get("completion_tokens")),
        inp.get("cached_tokens") or 0,
        inp.get("cache_write_tokens") or 0,
        out.get("reasoning_tokens") or 0,
        inp.get("audio_tokens") or 0,
        out.get("audio_tokens") or 0,
        (inp.get("cached_tokens_details") or {}).get("audio_tokens") or 0,
    )


def cost_nanos(model: str, t: Tokens | None, batch: bool) -> int | None:
    rates = PRICES.get(model)
    if not rates or not t:
        return None
    text_in = t.inputs - t.audio_in
    cached_text = t.cached - t.cached_audio
    if (
        min(t) < 0
        or not 0 <= cached_text <= text_in
        or t.cached_audio > t.audio_in
        or t.audio_out > t.outputs
        or (t.audio_in and not rates.audio_in)
        or (t.audio_out and not rates.audio_out)
    ):
        return None
    long = model in ("gpt-6.3-astra", "gpt-6.1-terra", "gpt-5.6-terra") and t.inputs > 272_000
    # Writes are already in input. Reasoning tokens are already in output.
    input_cost = (
        (text_in - cached_text + 0.25 * t.writes) * rates.text_in
        + cached_text * rates.cached
        + (t.audio_in - t.cached_audio) * rates.audio_in
        + t.cached_audio * rates.cached_audio
    )
    output_cost = (
        t.outputs - t.audio_out
    ) * rates.text_out + t.audio_out * rates.audio_out
    total = input_cost * (2 if long else 1) + output_cost * (1.5 if long else 1)
    return round(total * (500 if batch else 1000))


class Spending:
    def __init__(
        self,
        path: Path = DEFAULT_DB,
        timezone: str = "UTC",
    ):
        self.path = path
        self.zone = ZoneInfo(timezone)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=2)
        db.execute("""CREATE TABLE IF NOT EXISTS calls (
            event_id TEXT PRIMARY KEY, day TEXT NOT NULL, model TEXT NOT NULL,
            feature TEXT NOT NULL, batch INTEGER NOT NULL,
            inputs INTEGER, outputs INTEGER, cached INTEGER, writes INTEGER,
            reasoning INTEGER, audio_in INTEGER, audio_out INTEGER, cached_audio INTEGER,
            cost_nanos INTEGER
        )""")
        db.execute("CREATE INDEX IF NOT EXISTS by_day ON calls(day)")
        return db

    def record(
        self,
        model: str,
        feature: str,
        body: dict,
        *,
        event_id: str | None = None,
        batch: bool = False,
    ) -> None:
        try:
            event_id = event_id or body.get("id") or uuid.uuid4().hex
            timestamp = body.get("created_at") or body.get("created")
            when = (
                datetime.fromtimestamp(timestamp, self.zone)
                if timestamp
                else datetime.now(self.zone)
            )
            counts = tokens(body.get("usage") or {})
            amount = cost_nanos(model, counts, batch)
            with closing(self._connect()) as db, db:
                db.execute(
                    "INSERT OR IGNORE INTO calls VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        event_id,
                        when.date().isoformat(),
                        model,
                        feature,
                        int(batch),
                        *(counts or (None,) * len(Tokens._fields)),
                        amount,
                    ),
                )
        except (
            sqlite3.Error,
            TypeError,
            ValueError,
            AttributeError,
            OSError,
            OverflowError,
        ) as exc:
            # Telemetry must not cause an otherwise successful paid request to be retried.
            logger.warning("Could not meter OpenAI call (%s)", type(exc).__name__)

    def report(self, month: str | None = None) -> dict:
        today = datetime.now(self.zone).date().isoformat()
        month = month or today[:7]
        with closing(self._connect()) as db:
            db.row_factory = sqlite3.Row
            first = db.execute("SELECT MIN(day) FROM calls").fetchone()[0]
            rows = db.execute(
                """
                SELECT day, model, feature, batch, COUNT(*) AS calls,
                       COUNT(*) - COUNT(cost_nanos) AS unpriced,
                       COALESCE(SUM(cost_nanos), 0) AS nanos,
                       COALESCE(SUM(inputs), 0) AS inputs, COALESCE(SUM(outputs), 0) AS outputs,
                       COALESCE(SUM(reasoning), 0) AS reasoning, COALESCE(SUM(cached), 0) AS cached,
                       COALESCE(SUM(audio_in + audio_out), 0) AS audio
                FROM calls WHERE day BETWEEN ? AND ?
                GROUP BY day, model, feature, batch ORDER BY day DESC, nanos DESC
            """,
                (month + "-01", month + "-31"),
            ).fetchall()
        return {
            "today": today,
            "timezone": self.zone.key,
            "month": month,
            "firstRecorded": first,
            "rows": [dict(row) for row in rows],
        }
