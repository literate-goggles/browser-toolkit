"""Prepare the first chapter with bounded concurrency, reusing cached recordings."""

import asyncio
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import READER_DB, french_reader_audio


async def prepare():
    with sqlite3.connect(READER_DB) as db:
        ids = [row[0] for row in db.execute("SELECT id FROM french_chapter ORDER BY id")]
        cached = set(db.execute("SELECT sentence, voice FROM french_audio"))
    jobs = [(number, voice) for voice in ("marin", "cedar", "coral")
            for number in ids if (number, voice) not in cached]
    print(f"{len(jobs)} missing clips", flush=True)
    limit = asyncio.Semaphore(8)
    failures = []
    completed = 0

    async def record(number, voice):
        nonlocal completed
        async with limit:
            if len(failures) >= 10:
                return
            try:
                await french_reader_audio(number, voice)
            except Exception as exc:
                print(number, voice, type(exc).__name__, flush=True)
                failures.append((number, voice))
            else:
                completed += 1
                if completed % 50 == 0:
                    print(f"{completed} saved", flush=True)

    await asyncio.gather(*(record(*job) for job in jobs))
    if 0 < len(failures) < 10:
        retry, failures = failures, []
        await asyncio.gather(*(record(*job) for job in retry))
    if completed != len(jobs):
        raise SystemExit(f"{len(jobs) - completed} not saved")
    print("Chapter 1 ready")


if __name__ == "__main__":
    asyncio.run(prepare())
