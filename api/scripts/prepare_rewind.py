"""Build the static Rewind from verified sources. Run from repo root as a module."""
import asyncio
import json
from pathlib import Path

import httpx
from api import daily_research as research
from api.main import OPENAI_API_KEY, spending
from api.openai_batch import OpenAIBatch
from api.research_batch import advance, save, settings

SOURCE = Path("api/resources/rewind")
OUT = Path("api/.batches/rewind")


async def day(number):
    issue = json.loads((SOURCE / f"{number}.json").read_text())
    path = OUT / f"{number}-input.json"
    if not path.exists():
        async with httpx.AsyncClient(timeout=25, follow_redirects=True) as client:
            async def enrich(p):
                row = research.paper(p["id"], p["title"], "arXiv", p["contribution"], p["date"])
                await research.arxiv_metadata(client, row)
                if row["published"] != p["date"]:
                    raise ValueError((p["id"], row["published"], p["date"]))
                row["metadata"] = True
                await research.enrich(client, row)
                return dict(row, notes=p["evidence"], why=p["why"], importance=p["importance"],
                            featured=p in issue["papers"][:2], context=issue["intro"],
                            theme=issue["title"], field="Rewind", strategy="")
            rows = await asyncio.gather(*(enrich(p) for p in issue["papers"]))
        save(path, {r["id"]: r for r in rows})
    rows = json.loads(path.read_text())
    batch = OpenAIBatch(OPENAI_API_KEY, settings("rewind_review")[0],
                        spending.record, feature="rewind_review")
    requests = {k: research.review_request(row, {}, True) for k, row in rows.items()}
    def validate(key, data):
        data["useful"] = True
        item = research.reviewed(rows[key], data)
        if not all((item.review.tldr, item.review.method, item.review.whyItMatters)):
            raise ValueError("Empty review")
        if rows[key]["featured"] and not (item.review.novelty and item.review.result):
            raise ValueError("Incomplete feature")
        return item.model_dump(mode="json", include={"review", "visual", "visualSection", "figure"})
    result = await advance(OUT / f"{number}.json", batch, requests, validate)
    if result is None:
        return False
    if set(result) != set(rows):
        raise RuntimeError(f"Missing day {number}: {set(rows) - set(result)}")
    return True


async def run():
    done = set()
    while len(done) < 7:
        for i in range(1, 8):
            if i not in done and (SOURCE / f"{i}.json").exists():
                if await day(i):
                    done.add(i)
                    print("Ready:", i, flush=True)
        if len(done) < 7:
            await asyncio.sleep(30)


if __name__ == "__main__":
    asyncio.run(run())
