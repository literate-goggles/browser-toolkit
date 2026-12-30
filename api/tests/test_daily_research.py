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
            self.assertFalse((root/"editorial.json").exists())

    async def test_failure_empty_and_retries(self):
        state = {"history": {"research": []}}
        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", side_effect=ValueError):
            folder = Path(tmp)
            for i in range(2):
                await r.schedule(folder, state, TODAY, folder/"db", None)
            self.assertEqual(json.loads((folder/"editions"/str(TODAY)/"report.json").read_text())["status"], "failed")
            empty = folder/"empty"
            r.save(empty/"candidates.json", {"rows": {}, "sources":[]})
            self.assertEqual((await r.prepare(empty,state,TODAY,None,None))["status"], "empty")

    async def test_midnight_carry_and_daily_discovery(self):
        state = {"history": {"research": []}}
        client = AsyncMock()
        client.poll.side_effect = [None, {"0": assessment()}]
        seen = []

        async def feeds(_, name):
            seen.append(name)
            return [PAPER] if name == r.PAPERS else []

        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", feeds):
            root = Path(tmp)
            old = root / "runs" / str(TODAY - timedelta(days=1))
            batch.save(old/"articles.json", {"0": dict(PAPER, field="Agents", strategy="Direct", evidence="paper")})
            batch.save(old/"reviews.json", dict(results={}, token="t", job="paid", attempt=1))
            for _ in range(2):
                await r.schedule(root, state, TODAY, root/"db", lambda name: client)
            client.submit.assert_not_awaited()
            self.assertEqual(len(seen), 3)
            report = r.read(root/"editions"/str(TODAY)/"report.json")
            self.assertEqual([i["id"] for i in report["items"]], [PAPER["id"]])
            tomorrow = TODAY + timedelta(days=1)
            self.assertFalse((root/"runs"/str(tomorrow)).exists())
            state["history"]["research"].append(PAPER["id"])
            await r.schedule(root, state, tomorrow, root/"db", lambda name: client)
            self.assertEqual(len(seen), 6)
            self.assertFalse(r.read(root/"editions"/str(tomorrow)/"report.json")["items"])

    async def test_late_selection_is_reviewed_once_after_restart(self):
        client = AsyncMock()
        client.submit.return_value = "astra"
        client.poll.side_effect = [{"select": {"picks": [pick(PAPER), pick(BLOG)]}},
                                   None, {"0": assessment()}]
        state = {"history": {"research": [BLOG["id"]]}}
        async def enrich(_, row):
            return dict(row, evidence="paper")

        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", return_value=[PAPER]), \
                patch.object(r, "enrich", enrich):
            root = Path(tmp)
            old = root / "runs" / str(TODAY - timedelta(days=1))
            batch.save(old/"candidates.json", {"rows": {p["id"]: p for p in (PAPER, BLOG)}})
            batch.save(old/"selection.json", dict(results={}, token="t", job="terra", attempt=1))
            for _ in range(3):
                await r.schedule(root, state, TODAY, root/"db", lambda name: client)
            self.assertEqual(client.submit.await_count, 1)
            self.assertEqual(list(client.submit.await_args.args[0]), ["0"])
            report = r.read(root/"editions"/str(TODAY)/"report.json")
            self.assertEqual([i["id"] for i in report["items"]], [PAPER["id"]])

    async def test_late_revision_deferred_by_rewind(self):
        day = r.REWIND_START
        key = next(iter(r.rewind_ids(day)))
        paper = dict(PAPER, id=key, version=2)
        previous = dict(version=1, title=paper["title"], day="2026-12-01", strategy="Direct")
        state = {"history": {"research": [key]}, "researchArchive": {key: previous}}
        client = AsyncMock()
        client.submit.return_value = "astra"
        client.poll.return_value = {"0": assessment("New ablation")}
        async def enrich(_, row):
            return dict(row, evidence="paper")

        with TemporaryDirectory() as tmp, patch.object(r, "enrich", enrich):
            root = Path(tmp)
            old = root / "runs" / str(TODAY)
            batch.save(old/"candidates.json", {"rows": {key: paper}})
            batch.save(old/"selection.json", {"results": {"select": {"picks": [pick(paper)]}}})
            batch.save(old/"drained.json", True)
            for target in [day, day + timedelta(days=1)]:
                batch.save(root/"runs"/str(target)/"candidates.json", {"rows": {}, "sources":[]})
                await r.schedule(root, state, target, root/"db", lambda name: client)
                self.assertEqual(client.submit.await_count, int(target != day))
            new = r.read(root/"editions"/str(target)/"report.json")["items"]
            self.assertEqual([(i["id"], i["version"], i["update"]) for i in new],
                             [(key, 2, "New ablation")])

    async def test_remember_rejections_not_missing_outputs(self):
        client = AsyncMock()
        client.submit.return_value = "astra"
        client.poll.side_effect = [{"0": dict(assessment(), useful=False), "1": assessment()},
                                   {"0": assessment("New evidence")}]
        rows = [dict(PAPER, version=1), dict(PAPER, id="2612.22222", previous={}, version=2)]
        async def enrich(_, row):
            return dict(row, evidence="paper")

        with TemporaryDirectory() as tmp, patch.object(r, "enrich", enrich):
            root = Path(tmp)
            rejected = root / "rejected.json"
            for i in range(3):
                folder = root / str(i)
                if i == 2:
                    rows[1]["version"] = 3
                batch.save(folder/"candidates.json", {"rows": {}, "sources":[]})
                result = await r.prepare(folder, {}, TODAY, None, lambda name: client,
                                         carry={p["id"]: p | pick(p) for p in rows}, rejection_path=rejected)
                self.assertEqual(result["status"], "ready" if i == 2 else "empty")
            self.assertEqual(client.submit.await_count, 2)
            self.assertEqual(result["items"][0]["version"], 3)
            r.remember_rejections(rejected, {"0": BLOG}, {})
            self.assertNotIn(BLOG["id"], r.read(rejected))
            self.assertNotEqual(r.fingerprint(dict(BLOG, text="old")), r.fingerprint(dict(BLOG, text="new")))

    async def test_consecutive_late_selections_review_without_waiting(self):
        state = {"history": {"research": []}}
        client = AsyncMock()
        async def submit(requests, token):
            return "terra" if "select" in requests else "astra"
        client.submit.side_effect = submit
        day = TODAY
        pending_day = TODAY
        async def poll(job):
            if job == "astra":
                return {"0": assessment()}
            if pending_day < day:
                return {"select": {"picks": [pick(PAPER)]}}
            return None
        client.poll.side_effect = poll
        async def enrich(_, row):
            return dict(row, evidence="paper")

        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", return_value=[PAPER, BLOG]), \
                patch.object(r, "enrich", enrich):
            root = Path(tmp)
            factory = lambda name: client
            await r.schedule(root, state, day, root/"db", factory)
            day += timedelta(days=1)
            await r.schedule(root, state, day, root/"db", factory)
            pending_day = day
            for _ in range(2):
                await r.schedule(root, state, day, root/"db", factory)
            self.assertEqual(["select" in c.args[0] for c in client.submit.await_args_list],
                             [True, False, True])
            self.assertTrue(r.read(root/"runs"/str(day)/"selection.json")["token"])
            report = r.read(root/"editions"/str(day)/"report.json")
            self.assertEqual([p["id"] for p in report["items"]], [PAPER["id"]])

    async def test_missing_version_falls_back_to_rejected_content(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"rejected.json"
            original = dict(PAPER, version=2, text="Paper body")
            r.remember_rejections(path, {"0": original}, {"0": None})
            rejected = r.read(path)
            unknown = dict(original, version=0)
            self.assertTrue(r.was_rejected(unknown, rejected))
            self.assertTrue(r.was_rejected(PAPER, rejected))
            self.assertFalse(r.was_rejected(dict(original, version=3), rejected))
            self.assertFalse(r.was_rejected(dict(unknown, text="Changed body"), rejected))
            client = AsyncMock()
            batch.save(root/"candidates.json", {"rows": {}, "sources":[]})
            with patch.object(r, "enrich", return_value=dict(unknown, **pick(PAPER))):
                await r.prepare(root, {}, TODAY, None, lambda name: client,
                                carry={PAPER["id"]: unknown}, rejection_path=path)
            client.submit.assert_not_awaited()

    async def test_no_rewind_collision_or_future_freeze(self):
        day = r.REWIND_START
        key = next(iter(r.rewind_ids(day)))
        state = {"history":{"research":[]}}
        client = AsyncMock()
        client.poll.return_value = {"select": {"picks":[]}}
        client.submit.return_value = "fresh"
        with TemporaryDirectory() as tmp, patch.object(r, "fetch_feed", return_value=[dict(PAPER,id=key), BLOG]):
            root = Path(tmp)
            old = root / str(day + timedelta(days=1))
            batch.save(old/"reviews.json", dict(results={"0":dict(PAPER,id=key,importance=2)}))
            await r.schedule(root, state, day, root/"db", lambda name: client)
            self.assertEqual(client.submit.await_count, 1)
            self.assertEqual(set(r.read(root/"runs"/str(day)/"candidates.json")["rows"]), {BLOG["id"]})
            self.assertFalse(r.read(root/"editions"/str(day)/"report.json")["items"])
            self.assertFalse((old/"report.json").exists())

    async def test_three_figures_in_same_review(self):
        soup = r.BeautifulSoup("".join(
            f'<figure class="ltx_figure"><img src="p{i}.png"><figcaption>Figure {i}: pipeline</figcaption></figure>'
            for i in range(1, 5)), "html.parser")
        row = dict(PAPER, license="https://creativecommons.org/licenses/by/4.0/",
                   evidence="excerpts", field="Agents", strategy="Direct")
        client = AsyncMock()
        client.get.return_value = httpx.Response(200, content=b"\x89PNG"+bytes(1100))
        await r.original(client, row, soup, "https://arxiv.org/html/2612.11111v1/")
        request = r.review_request(row, {})
        self.assertEqual(len(request["input"][1]["content"]), 4)
        result = assessment()
        result.pop("includeOriginal")
        item = r.reviewed(row, dict(result, figureIndex=2))
        self.assertEqual(item.figure["caption"], "Figure 2: pipeline")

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

    def test_table_row_labels(self):
        table = dict(kind="table", labels=["Score"], values=[[1], [2]],
                     measured=False, caption="Sample", reference="")
        self.assertEqual(r.Visual(**table).rowLabels, [])
        self.assertIsNone(r.safe_visual(dict(table, rowLabels=["one"])))
        self.assertEqual(r.Visual(**table, rowLabels=["A", "B"]).values, table["values"])
        self.assertIn("rowLabels", r.Visual.model_json_schema()["required"])

    def test_scene_validation(self):
        scene = dict(kind="scene", parameters=[], axes=[], steps=[], caption="Example",
                     bounds=[0, 1, 0, 1], readouts=[], reference="", measured=False,
                     layers=[dict(mark="curve", coords=["x 2 pow"], stage=0, label="", color="neutral")])
        self.assertIsInstance(r.safe_visual(scene), r.Scene)
        for expression in ("document.cookie", "x.constructor", "+", "a", "x x", "x " * 80):
            scene["layers"][0]["coords"] = [expression]
            self.assertIsNone(r.safe_visual(scene))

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
        start = datetime(2027, 1, 1, 2, tzinfo=timezone.utc)
        self.assertIsNone(r.rewind_for(start - timedelta(seconds=1)))
        self.assertIsNone(r.rewind_for(start + timedelta(days=7)))
        ids = set()
        for i, issue in enumerate(issues):
            result = r.rewind_for(start + timedelta(days=i))
            self.assertEqual(result["day"], i+1)
            self.assertEqual(result["date"], str((start + timedelta(days=i)).date()))
            self.assertEqual(r.rewind_ids((start + timedelta(days=i)).date()),
                             {p["id"] for p in result["papers"]})
            self.assertEqual(len(result["papers"]), len(issue["papers"]))
            for expected, p in zip(issue["papers"], result["papers"]):
                self.assertEqual(expected, {k:p[k] for k in expected})
                self.assertNotIn(p["id"], ids)
                ids.add(p["id"])
                self.assertTrue(p["review"]["tldr"] and p["review"]["whyItMatters"])
                if "methodVisual" in p:
                    self.assertIsNotNone(r.safe_visual(p["methodVisual"]))
                if p["visual"]:
                    self.assertIsNotNone(r.safe_visual(p["visual"]))
        self.assertEqual(len(ids), 35)
        self.assertEqual(len(result["finale"]["study"]), 10)
