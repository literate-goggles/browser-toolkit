from datetime import date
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
    return {"useful": True, "update": update, "related": [], "review": REVIEW}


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

    async def test_variable_counts_and_verified_identity(self):
        generate = AsyncMock(side_effect=[{"picks": [pick(BLOG), pick(BLOG),
            pick(dict(id="not-in-feed"))]}, assessment()])
        def handler(request):
            self.assertEqual(str(request.url), BLOG["url"])
            return httpx.Response(200, text='<div class="blog-content"><p>' + "technical " * 60 + "</p></div>")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            items = await r.recommend(client, generate, [[PAPER, BLOG]], [], {}, [], TODAY)
            self.assertEqual([item.id for item in items], [BLOG["id"]])
            self.assertEqual(items[0].evidence, "Blog excerpts")
            empty = AsyncMock(return_value={"picks": []})
            self.assertEqual(await r.recommend(client, empty, [[BLOG]], [], {}, [], TODAY), [])
            empty.assert_awaited_once()

    async def test_revision_requires_a_change_and_new_evidence(self):
        archive = {PAPER["id"]: dict(day="2026-01-01", title="A study", version=1, strategy="Direct")}
        async def metadata(client, row):
            row["version"] = 2
        async def enriched(client, row):
            return dict(row, evidence="Paper excerpts")
        with patch.object(r, "arxiv_metadata", metadata), patch.object(r, "enrich", enriched):
            for change in ["", "Revised result under matched compute"]:
                generate = AsyncMock(side_effect=[{"picks": [pick(PAPER)]}, assessment(change)])
                items = await r.recommend(None, generate, [[PAPER.copy()]], [], archive, [], TODAY)
                self.assertEqual(len(items), int(bool(change)))
            r.remember(archive, items, str(TODAY))
            generate = AsyncMock()
            self.assertEqual(await r.recommend(None, generate, [[PAPER.copy()]], [], archive, [], TODAY), [])
            generate.assert_not_awaited()

    async def test_revisit_only_verified_references_and_drop_filler(self):
        archive = {PAPER["id"]: dict(day="2026-01-01", title="A study", version=0, strategy="Direct")}
        def handler(request):
            return httpx.Response(200, text='<div class="blog-content"><p>' + "technical " * 60 +
                '</p><a href="https://arxiv.org/abs/2612.11111">Prior work</a></div>')
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            for useful in (True, False):
                result = dict(assessment("New replication evidence"), useful=useful,
                              related=[PAPER["id"], "2612.99999"])
                generate = AsyncMock(side_effect=[{"picks": [pick(BLOG)]}, result])
                items = await r.recommend(client, generate, [[BLOG]], [], archive, [], TODAY)
                self.assertEqual([i.related for i in items], [[PAPER["id"]]] if useful else [])
