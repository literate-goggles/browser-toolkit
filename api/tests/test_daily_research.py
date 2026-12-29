import json
from datetime import date, datetime, timedelta, timezone
from api import research_batch as batch
from api.scripts import package_rewind
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from pydantic import ValidationError

from api import daily_research as r


TODAY = date(2026, 12, 28)
PAPER = r.paper("2612.11111", "A study", r.PAPERS, "Abstract")
BLOG = dict(id="blog:study", title="A technical post", source=r.BLOG,
            url=r.BLOG_URL + "/study", version=0, summary="", published="2026-12-27")
REVIEW = {key: key for key in r.Review.model_fields}


def pick(item):
    return {"id": item["id"], "field": "Agents", "strategy": "Direct"}


def assessment(update=""):
    return {"useful": True, "update": update, "related": [], "review": REVIEW, "importance": 2,
            "visual": None, "visualSection": "method", "includeOriginal": False}


class ResearchTests(unittest.IsolatedAsyncioTestCase):
    def test_blog_rss_and_cross_source_dedup(self):
        rss = """<rss><channel><item><title>A technical post</title>
          <pubDate>Sun, 27 Dec 2026 10:00:00 GMT</pubDate>
          <link>https://huggingface.co/blog/study</link></item></channel></rss>"""
        self.assertEqual(list(r.parse_feed(r.BLOG, httpx.Response(200, text=rss))), [BLOG])
        duplicate = r.paper(PAPER["id"] + "v2", "Renamed", r.ALPHA)
        rows, _ = r.pool([[PAPER, BLOG], [duplicate]], [BLOG["id"]], {}, TODAY)
        self.assertEqual(rows, [PAPER])
        self.assertEqual(r.pool([[PAPER]], [PAPER["id"]], {}, TODAY), ([], []))

    def test_cap_and_preferences(self):
        self.assertEqual(r.preferences([]), r.PRIOR)
        with self.assertRaises(ValidationError):
            r.Selection(picks=[pick(BLOG)] * 11)
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / "reader.db"
            item = r.ResearchItem(**{k: v for k, v in BLOG.items() if k != "summary"}, field="Agents")
            self.assertGreater(r.preferences(r.feedback(db, (item, 1)))["Agents"], 20)
            self.assertLess(r.preferences(r.feedback(db, (item, -1)))["Agents"], 20)
            self.assertEqual(r.feedback(db, (item, 0)), [])

    async def test_batch_edition(self):
        class Fake:
            async def submit(self, requests, token):
                return self.name

            async def poll(self, job):
                if job == "research_selection":
                    return {"select": {"picks": [pick(i) for i in [PAPER, BLOG, BLOG]]}}
                if job == "research_review":
                    return {"0": assessment(), "1": dict(assessment(), importance=3)}
                return {}

        def factory(name):
            fake = Fake()
            fake.name = name
            return fake

        abstract = "long abstract " * 500
        async def feed(_, name):
            return [dict(PAPER, summary=abstract), BLOG] if name == r.PAPERS else []

        async def enrich(_, row):
            return dict(row, evidence="excerpts")

        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", feed), patch.object(r, "enrich", enrich):
            root = Path(tmp)
            result = await r.prepare(root, {"history":{"research":[]}}, TODAY, root/"db", factory)
            self.assertEqual(result["status"], "ready")
            self.assertEqual(result["intro"], "")
            self.assertEqual([x["id"] for x in result["items"]], [BLOG["id"], PAPER["id"]])
            self.assertEqual(json.loads((root/"candidates.json").read_text())["data"]["candidates"][0]["abstract"], abstract)
            self.assertTrue((root/"articles-ready.json").exists())

    async def test_failure_empty_and_retries(self):
        state = {"history": {"research": []}}
        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", side_effect=ValueError):
            folder = Path(tmp)
            for i in range(2):
                await r.schedule(folder, state, TODAY, folder/"db", None)
            self.assertEqual(json.loads((folder/str(TODAY)/"report.json").read_text())["status"], "failed")
            empty = folder/"empty"
            r.save(empty/"candidates.json", {"rows": {}, "sources":[]})
            self.assertEqual((await r.prepare(empty,state,TODAY,None,None))["status"], "empty")

    async def test_recover_and_retry_only_missing(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"batch.json"
            client = AsyncMock()
            client.recover.return_value = "first"
            client.poll.side_effect = [{"a": 1}, {"b": 2}]
            batch.save(path, {"token":"abc","attempt":1,"results":{}})
            requests = {"a":{}, "b":{}}
            client.submit.return_value = "second"
            async def run():
                return await batch.advance(path, client, requests, lambda _, x: x)
            self.assertIsNone(await run())
            self.assertEqual(await run(), {"a":1,"b":2})
            self.assertEqual(await run(), {"a":1,"b":2})
            client.submit.assert_awaited_once()
            self.assertEqual(client.submit.call_args.args[0], {"b":{}})
            client.recover.assert_awaited_once_with("abc")

    def test_revision_and_visual_fallback(self):
        row = dict(PAPER, evidence="excerpts", previous={}, **{k:v for k,v in pick(PAPER).items() if k != "id"})
        self.assertIsNone(r.reviewed(row, assessment()))
        item = r.reviewed(row, dict(assessment("New baseline"), visual={"kind":"html"}))
        self.assertIsNone(item.visual)
        self.assertEqual(item.update, "New baseline")
        self.assertEqual(batch.settings("research_review"), ("gpt-6.3-astra","xhigh"))
        self.assertEqual(batch.settings("research_selection"), ("gpt-6.1-terra","low"))

    def test_rewind_static_calendar_and_reading_list(self):
        issues, excluded = package_rewind.selection()
        self.assertEqual(package_rewind.reading_list(issues, excluded).strip(),
                         (package_rewind.API.parent/"RESEARCH_REWIND_2026.md").read_text().strip())
        start = datetime(2026,12,29,tzinfo=timezone.utc)
        self.assertIsNone(r.rewind_for(start - timedelta(seconds=1)))
        self.assertIsNone(r.rewind_for(start + timedelta(days=7)))
        ids = set()
        for i, issue in enumerate(issues):
            result = r.rewind_for(start + timedelta(days=i))
            self.assertEqual(result["day"], i+1)
            self.assertEqual(len(result["papers"]), len(issue["papers"]))
            for expected, p in zip(issue["papers"], result["papers"]):
                self.assertEqual(expected, {k:p[k] for k in expected})
                self.assertNotIn(p["id"], ids)
                ids.add(p["id"])
                self.assertTrue(p["review"]["tldr"] and p["review"]["whyItMatters"])
                if p["visual"]:
                    r.Visual.model_validate(p["visual"])
        self.assertEqual(len(ids), 35)
        self.assertEqual(len(result["finale"]["study"]), 10)
