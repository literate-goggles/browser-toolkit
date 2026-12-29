from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from contextlib import closing
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, call, patch

from api.daily_math import BatchPending, DailyMathService, WorkedProblem, subparts, verify_coverage
from api.math_catalog import ANALYSIS


def generated_practice(prefix: str = "Alpha") -> dict:
    difficulties = ["warm-up", "core", "stretch"]
    problems = []
    for index, difficulty in enumerate(difficulties):
        problems.append(
            {
                "title": f"{prefix} {difficulty}",
                "invalid": False,
                "concepts": [f"concept {index}"],
                "hint": "Start by substituting the given value into the expression.",
                "solutionSteps": [
                    {
                        "label": "Substitute",
                        "explanation": (
                            f"Insert $x={index + 2}$ into the given expression."
                        ),
                    },
                    {
                        "label": "Simplify",
                        "explanation": "Carry out the arithmetic and check the result.",
                    },
                ],
                "finalAnswer": f"$x={index + 2}$",
            }
        )
    return {"problems": problems}


def source(subject_id: str, filename: str) -> dict:
    return {
        "id": subject_id,
        "title": subject_id.replace("-", " ").title(),
        "language": "en",
        "sourceTitle": f"Source for {subject_id}",
        "authors": "Test Author",
        "sourceUrl": "https://example.com/book",
        "availability": "Full open book",
        "license": "Test license",
        "files": [
            {
                "url": "https://example.com/book.pdf",
                "filename": filename,
                "kind": "pdf",
            }
        ],
        "topics": ["substitution", "verification"],
    }


class ExplanationTests(unittest.TestCase):
    def problem(self, count=2):
        data = generated_practice()["problems"][0]
        data.pop("invalid")
        return WorkedProblem(**dict(data, exerciseId="test", solutionSteps=[
            {"label": f"({chr(97+i)}) Derivation", "explanation": "Show each calculation and justify the conclusion."}
            for i in range(count)
        ]))

    def test_complete_derivations_required_not_only_final_answer(self):
        statement = "\n".join(f"{letter}) Derive the result." for letter in "abcdefg")
        problem = self.problem(3)
        problem.finalAnswer = statement
        with self.assertRaisesRegex(ValueError, "part d"):
            verify_coverage(statement, problem.solutionSteps)
        verify_coverage(statement, self.problem(7).solutionSteps)
        self.assertEqual(len(self.problem(30).solutionSteps), 30)
        with self.assertRaises(ValueError):
            self.problem(31)
        self.assertEqual(subparts("а) A; б) B"), ["а", "б"])
        self.assertEqual(subparts("Solve (i) $A$ and (ii) $B$"), ["i", "ii"])
        self.assertEqual(subparts("Given $f(a)$ and $f(b)$"), [])

    def test_legacy_and_new_labels_do_not_leak_answers(self):
        data = self.problem().model_dump()
        data.update(title="Therefore the answer is 42", concepts=[
            "Forecast horizon", "Use historical information", "x = 42", "Long " * 22])
        problem = WorkedProblem.model_validate(data)
        self.assertEqual(problem.title, "Practice exercise")
        self.assertEqual(problem.concepts, ["Forecast horizon"])


class FakeBatch:
    def __init__(self, generator):
        self.generator = generator
        self.submit = AsyncMock(side_effect=self._submit)
        self.poll = AsyncMock(side_effect=self._poll)

    async def _submit(self, requests, token):
        self.requests = requests
        return "batch-id"

    async def _poll(self, job):
        return {
            key: answer(body, await self.generator(**body))
            for key, body in self.requests.items()
        }


def answer(body, result):
    tasks = json.loads(body["input"][1]["content"].split("Exercises:\n")[-1])
    return {
        "problems": [
            {**item, "exerciseId": task["exerciseId"]}
            for item, task in zip(result["problems"][: len(tasks)], tasks, strict=True)
        ]
    }


class DailyMathServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        root = Path(self.temporary_directory.name)
        self.data_file = root / "math_daily.json"
        self.manifest_file = root / "math_sources.json"
        self.resources_dir = root / "sources"
        self.resources_dir.mkdir()
        self.manifest = [
            source("subject-a", "subject-a.pdf"),
            source("subject-b", "subject-b.pdf"),
        ]
        self.manifest_file.write_text(
            json.dumps(self.manifest),
            encoding="utf-8",
        )
        for entry in self.manifest:
            filename = entry["files"][0]["filename"]
            (self.resources_dir / f"{filename}.txt").write_text(
                (
                    "Chapter 1\nExercises\nA complete source excerpt for practice. "
                    "This additional educational context makes the local index long "
                    "enough to qualify as a usable cached source."
                ),
                encoding="utf-8",
            )
        self.generator = AsyncMock(return_value=generated_practice())
        self.service = DailyMathService(
            data_file=self.data_file,
            manifest_file=self.manifest_file,
            resources_dir=self.resources_dir,
            timezone_name="UTC",
            batch=FakeBatch(self.generator),
        )
        self.service._local_today = lambda: date(2026, 7, 24)

        for s in self.manifest:
            self.populate(s["id"])

    def populate(self, subject, size=3):
        catalog = self.service.catalog
        with closing(catalog.connect()) as db, db:
            for n in range(size):
                book = (
                    ANALYSIS[n % 3] if subject == "mathematical-analysis" else subject
                )
                catalog.insert(
                    db,
                    {
                        "id": f"{subject}-{n}",
                        "book": book,
                        "subject": subject,
                        "chapter": str(n),
                        "statement": f"Compute the value of {n} squared, for the {subject} exercise.",
                        "ref": "p. 10",
                        "kind": "proof",
                        "level": n % 3 * 2 + 1,
                        "topic": str(n),
                    },
                )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    async def test_generates_all_remaining_problems_then_uses_cache(self) -> None:
        first = await self.service.get()
        second = await self.service.get()

        self.assertEqual(first.digest.date, "2026-07-24")
        self.assertEqual(len(first.digest.subjects), 2)
        self.assertTrue(
            all(len(subject.problems) == 3 for subject in first.digest.subjects)
        )
        self.assertEqual(self.generator.await_count, 2)
        self.assertEqual(
            second.digest.subjects[0].problems[0].title,
            "Alpha warm-up",
        )
        persisted = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(len(persisted["history"]["subject-a"]), 3)
        self.assertEqual(
            persisted["current"]["sourceRevision"],
            self.service.source_revision,
        )
        self.assertTrue(persisted["current"]["subjects"][0]["source"]["locallyCached"])
        self.assertTrue(
            all(
                not problem.solutionOpened
                for subject in first.digest.subjects
                for problem in subject.problems
            )
        )

    async def test_twenty_pages_preserve_unopened_and_finish_without_repeats(self):
        self.populate("subject-a", 21)
        first = await self.service.get()
        pages = {p.page: p for s in first.digest.subjects for p in s.problems}
        self.assertEqual(set(pages), set(range(1, 21)))
        self.assertEqual(len({p.exerciseId for p in pages.values()}), 20)
        self.assertEqual(len([s for s in first.digest.subjects if s.problems]), 2)
        for n in range(1, 4):
            await self.service.mark_solution_opened(pages[n].id)
        self.service._local_today = lambda: date(2026, 7, 25)
        second = await self.service.get(wait_for_refresh=True)
        changed = {p.page: p for s in second.digest.subjects for p in s.problems}
        self.assertEqual(len(changed), 20)
        for n, p in changed.items():
            if n > 3:
                self.assertEqual(p.id, pages[n].id)
            await self.service.mark_solution_opened(p.id)
        self.service._local_today = lambda: date(2026, 7, 26)
        third = await self.service.get(wait_for_refresh=True)
        self.assertEqual(sum(len(s.problems) for s in third.digest.subjects), 1)

    async def test_marks_solution_opened_durably_and_idempotently(self) -> None:
        response = await self.service.get()
        problem = response.digest.subjects[0].problems[0]

        first = await self.service.mark_solution_opened(problem.id)
        second = await self.service.mark_solution_opened(problem.id)

        self.assertTrue(first.solutionOpened)
        self.assertEqual(second.solutionOpenedAt, first.solutionOpenedAt)
        reloaded = await self.service.get()
        saved_problem = reloaded.digest.subjects[0].problems[0]
        self.assertTrue(saved_problem.solutionOpened)
        self.assertEqual(saved_problem.solutionOpenedAt, first.solutionOpenedAt)
        persisted = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertTrue(
            persisted["current"]["subjects"][0]["problems"][0]["solutionOpened"]
        )

    async def test_reuses_only_unopened_problems_on_the_next_day(self) -> None:
        first = await self.service.get()
        subject_a = first.digest.subjects[0]
        subject_b = first.digest.subjects[1]
        await self.service.mark_solution_opened(subject_a.problems[0].id)
        self.populate("subject-a", 4)
        self.generator.reset_mock()
        self.generator.return_value = {
            "problems": generated_practice("Beta")["problems"][:1]
        }
        self.service._local_today = lambda: date(2026, 7, 25)

        second = await self.service.get(wait_for_refresh=True)

        refreshed_a = second.digest.subjects[0]
        carried_b = second.digest.subjects[1]
        self.assertEqual(second.digest.date, "2026-07-25")
        self.assertEqual(self.generator.await_count, 1)
        self.assertEqual(refreshed_a.problems[0].title, "Beta warm-up")
        self.assertNotEqual(
            refreshed_a.problems[0].id,
            subject_a.problems[0].id,
        )
        self.assertEqual(
            [problem.id for problem in refreshed_a.problems[1:]],
            [problem.id for problem in subject_a.problems[1:]],
        )
        self.assertEqual(
            [problem.id for problem in carried_b.problems],
            [problem.id for problem in subject_b.problems],
        )

    async def test_skip_and_report_do_not_count_as_completed(self):
        first = await self.service.get()
        a, b, c = first.digest.subjects[0].problems
        self.populate("subject-a", 5)
        await self.service.disposition(a.id, "skip")
        await self.service.disposition(b.id, "broken")
        with self.assertRaises(ValueError):
            await self.service.mark_solution_opened(a.id)
        self.service._local_today = lambda: date(2026, 7, 25)
        self.generator.return_value = {"problems": generated_practice()["problems"][:2]}
        response = await self.service.get(wait_for_refresh=True)
        changed = response.digest.subjects[0].problems
        self.assertEqual(changed[2].id, c.id)
        self.assertFalse(
            {a.exerciseId, b.exerciseId}.intersection(p.exerciseId for p in changed)
        )
        self.assertEqual(response.coverage["subject-a"], {"completed": 0, "total": 4})

    async def test_absent_pool_does_not_invent_problems(self):
        with closing(self.service.catalog.connect()) as db, db:
            db.execute("DELETE FROM exercise WHERE subject='subject-a'")
        result = await self.service.get()
        self.assertEqual(result.digest.subjects[0].problems, [])
        self.assertEqual(len(result.digest.subjects[1].problems), 3)
        self.assertEqual(list(self.service.batch.requests), ["subject-b"])

    async def test_invalid_extraction_quarantined_without_regeneration(self):
        returned = generated_practice()
        returned["problems"][0]["invalid"] = True
        self.generator.return_value = returned
        response = await self.service.get()
        a = response.digest.subjects[0]
        self.assertEqual(len(a.problems), 2)
        self.assertNotIn(
            "statement",
            self.service.batch.requests["subject-a"]["text"]["format"]["schema"][
                "$defs"
            ]["GeneratedMathProblem"]["properties"],
        )
        self.assertEqual(response.coverage["subject-a"]["total"], 2)

    async def test_skips_generation_when_every_problem_is_unopened(self) -> None:
        first = await self.service.get()
        original_ids = [
            problem.id
            for subject in first.digest.subjects
            for problem in subject.problems
        ]
        self.generator.reset_mock()
        self.service._local_today = lambda: date(2026, 7, 25)

        second = await self.service.get(wait_for_refresh=True)

        carried_ids = [
            problem.id
            for subject in second.digest.subjects
            for problem in subject.problems
        ]
        self.assertEqual(second.digest.date, "2026-07-25")
        self.assertEqual(carried_ids, original_ids)
        self.generator.assert_not_awaited()

    async def test_rejects_unknown_solution_problem_id(self) -> None:
        await self.service.get()

        with self.assertRaises(KeyError):
            await self.service.mark_solution_opened("unknown-problem")

    async def test_rejects_mismatched_solution_id_and_retries_same_draw(self):
        batch = self.service.batch
        original = batch.poll.side_effect
        first = {}

        async def incorrect(job):
            results = await original(job)
            if not first:
                first.update(batch.requests)
                results["subject-a"]["problems"][0]["exerciseId"] = "other"
            return results

        batch.poll.side_effect = incorrect
        result = await self.service.get()
        self.assertEqual(list(batch.requests), ["subject-a"])
        self.assertEqual(first["subject-a"], batch.requests["subject-a"])
        self.assertEqual(len(result.digest.subjects[0].problems), 3)

    async def test_serves_saved_set_if_forced_refresh_fails(self) -> None:
        first = await self.service.get()
        self.assertFalse(first.stale)
        for subject in first.digest.subjects:
            for problem in subject.problems:
                await self.service.mark_solution_opened(problem.id)
        self.service._local_today = lambda: date(2026, 7, 25)
        self.populate("subject-a", 6)
        self.generator.side_effect = RuntimeError("provider unavailable")

        response = await self.service.get(wait_for_refresh=True)

        self.assertTrue(response.stale)
        self.assertEqual(response.digest.date, "2026-07-24")
        self.assertIn("latest saved set", response.warning)

    async def test_prompt_uses_selected_exercises_and_xhigh_reasoning(
        self,
    ) -> None:
        await self.service.get()

        first_call = self.generator.await_args_list[0]
        prompt = self.service.batch.requests["subject-a"]["input"][1]["content"]
        self.assertIn("squared, for the subject-a exercise", prompt)
        self.assertNotIn("A complete source excerpt for practice.", prompt)
        self.assertEqual(first_call.kwargs["reasoning"]["effort"], "xhigh")
        self.assertEqual(first_call.kwargs["text"]["verbosity"], "high")

        self.assertNotIn("followUp", json.dumps(first_call.kwargs))

    async def test_scheduler_polls_same_batch_after_30_seconds(self):
        for cached in (False, True):
            with self.subTest(cached=cached):
                if cached:
                    self.service._save_state(self.service._empty_state())
                    await self.service.get()
                    self.populate("subject-a", 4)
                    self.service._local_today = lambda: date(2026, 7, 25)
                    first = self.service._current_digest(self.service._load_state())
                    await self.service.mark_solution_opened(
                        first.subjects[0].problems[0].id
                    )
                batch = self.service.batch
                batch.submit.reset_mock()
                batch.poll.reset_mock()
                original = batch.poll.side_effect

                async def delayed(job, poll=original, transport=batch):
                    if transport.poll.await_count == 1:
                        return None
                    return await poll(job)

                batch.poll.side_effect = delayed
                with (
                    patch(
                        "api.daily_math.asyncio.sleep",
                        side_effect=[None, None, asyncio.CancelledError],
                    ) as sleep,
                    self.assertRaises(asyncio.CancelledError),
                ):
                    await self.service.scheduler()
                self.assertEqual(sleep.await_args_list[:2], [call(7), call(30)])
                self.assertEqual(
                    batch.poll.await_args_list, [call("batch-id"), call("batch-id")]
                )
                batch.submit.assert_awaited_once()
                self.assertIsNone(self.service._load_state()["pending"])
                batch.poll.side_effect = original

    async def test_replace_legacy_on_same_day_and_resume_only_missing_pages(self):
        first = await self.service.get()
        one, two, three = first.digest.subjects[0].problems
        await self.service.mark_solution_opened(two.id)
        state = self.service._load_state()
        raw = state["current"]["subjects"][0]["problems"]
        raw[0].pop("exerciseId")
        raw[2].update(exerciseId="", book="")
        self.service._save_state(state)
        batch = self.service.batch
        batch.submit.reset_mock()
        poll = batch.poll.side_effect
        batch.poll.side_effect = [None]
        waiting = await self.service.get(wait_for_refresh=True)
        self.assertTrue(waiting.preparing)
        self.assertEqual([p.id for p in waiting.digest.subjects[0].problems], [two.id])
        saved = self.service._load_state()
        self.assertEqual(
            set(saved["pending"]["selected"]["subject-a"]),
            {str(one.page), str(three.page)},
        )
        with self.assertRaises(KeyError):
            await self.service.mark_solution_opened(one.id)
        batch.poll.side_effect = poll
        response = await self.service.get(wait_for_refresh=True)
        pages = response.digest.subjects[0].problems
        self.assertEqual(len(pages), 3)
        self.assertTrue(all(p.exerciseId and p.book for p in pages))
        self.assertEqual(pages[1].id, two.id)
        self.assertTrue(pages[1].solutionOpened)
        self.assertNotIn("refill", self.service._load_state())
        await self.service.get()
        batch.submit.assert_awaited_once()

    async def test_pending_batch_resumes_after_restart_and_midnight(self):
        batch = self.service.batch
        original = batch.poll.side_effect
        batch.poll.side_effect = [None]
        with self.assertRaises(BatchPending):
            await self.service.get()
        self.assertEqual(set(batch.requests), {"subject-a", "subject-b"})
        batch.poll.side_effect = original
        restarted = DailyMathService(
            data_file=self.data_file,
            manifest_file=self.manifest_file,
            resources_dir=self.resources_dir,
            timezone_name="UTC",
            batch=batch,
        )
        restarted._local_today = lambda: date(2026, 7, 25)
        result = await restarted.get(wait_for_refresh=True)
        self.assertEqual(result.digest.date, "2026-07-24")
        batch.submit.assert_awaited_once()
        self.assertEqual(batch.poll.await_count, 2)

    async def test_retry_only_missing_subject_once(self):
        batch = self.service.batch
        original = batch.poll.side_effect

        async def missing(job):
            result = await original(job)
            result.pop("subject-a", None)
            return result

        batch.poll.side_effect = missing
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, "retry limit"):
                await self.service.get()
        self.assertEqual(batch.submit.await_count, 2)
        self.assertEqual(list(batch.requests), ["subject-a"])

    async def test_legacy_cache_and_opening_during_pending_batch(self):
        first = await self.service.get()
        state = self.service._load_state()
        state["current"]["subjects"][0]["problems"][0]["followUp"] = {"old": True}
        self.service._save_state(state)
        self.assertNotIn("followUp", (await self.service.get()).model_dump_json())
        problems = first.digest.subjects[0].problems
        self.populate("subject-a", 4)
        await self.service.mark_solution_opened(problems[1].id)
        self.service._local_today = lambda: date(2026, 7, 25)
        batch = self.service.batch
        original = batch.poll.side_effect
        batch.poll.side_effect = [None]
        stale = await self.service.get(wait_for_refresh=True)
        self.assertTrue(stale.stale)
        schema = batch.requests["subject-a"]["text"]["format"]["schema"]
        self.assertEqual(schema["properties"]["problems"]["maxItems"], 1)
        await self.service.mark_solution_opened(problems[2].id)
        batch.poll.side_effect = original
        self.generator.return_value = {
            "problems": generated_practice("New")["problems"][1:2]
        }
        result = await self.service.get(wait_for_refresh=True)
        refreshed = result.digest.subjects[0].problems
        self.assertTrue(refreshed[2].solutionOpened)
        self.assertEqual(refreshed[1].title, "New core")

    async def test_manifest_revision_invalidates_same_day_cache(self) -> None:
        self.manifest_file.write_text(
            json.dumps([self.manifest[0]]),
            encoding="utf-8",
        )
        first_generator = AsyncMock(return_value=generated_practice("Alpha"))
        first_service = DailyMathService(
            data_file=self.data_file,
            manifest_file=self.manifest_file,
            resources_dir=self.resources_dir,
            timezone_name="UTC",
            batch=FakeBatch(first_generator),
        )
        first_service._local_today = lambda: date(2026, 7, 24)
        first = await first_service.get()

        changed_manifest = [dict(self.manifest[0])]
        changed_manifest[0]["topics"] = ["new source edition"]
        self.manifest_file.write_text(
            json.dumps(changed_manifest),
            encoding="utf-8",
        )
        second_generator = AsyncMock(return_value=generated_practice("Beta"))
        second_service = DailyMathService(
            data_file=self.data_file,
            manifest_file=self.manifest_file,
            resources_dir=self.resources_dir,
            timezone_name="UTC",
            batch=FakeBatch(second_generator),
        )
        second_service._local_today = lambda: date(2026, 7, 24)

        second = await second_service.get()

        self.assertEqual(
            first.digest.subjects[0].problems[0].title,
            "Alpha warm-up",
        )
        self.assertEqual(
            second.digest.subjects[0].problems[0].title,
            "Beta warm-up",
        )
        self.assertNotEqual(first.digest.sourceRevision, second.digest.sourceRevision)
        self.assertEqual(second_generator.await_count, 1)

    async def test_multi_book_subject_cites_actual_origins(self) -> None:
        self.populate("mathematical-analysis")
        multi_source = source("mathematical-analysis", "book-one.pdf")
        multi_source["sourceTitle"] = "Three analysis books"
        multi_source["problemSourcePolicy"] = "one_problem_per_source"
        multi_source["problemSources"] = [
            {
                "title": "Zorich",
                "authors": "V. A. Zorich",
                "sourceUrl": "https://example.com/zorich",
                "edition": "2021",
                "materialNote": "Full text.",
            },
            {
                "title": "Demidovich",
                "authors": "B. P. Demidovich",
                "sourceUrl": "https://example.com/demidovich",
                "edition": "2022",
                "materialNote": "Full text.",
            },
            {
                "title": "Kaczor and Nowak",
                "authors": "W. J. Kaczor and M. T. Nowak",
                "sourceUrl": "https://example.com/kaczor-nowak",
                "edition": "2000",
                "materialNote": "Official preview.",
            },
        ]
        multi_source["files"] = [
            {
                "url": f"https://example.com/book-{index}.pdf",
                "filename": f"book-{index}.pdf",
                "kind": "pdf",
                "sourceIndex": index,
            }
            for index in range(3)
        ]
        self.manifest_file.write_text(
            json.dumps([multi_source]),
            encoding="utf-8",
        )
        for index in range(3):
            (self.resources_dir / f"book-{index}.pdf.txt").write_text(
                (
                    f"Book {index + 1}\nExercises\nA complete analysis problem "
                    "excerpt with enough explanatory source text for local indexing."
                ),
                encoding="utf-8",
            )
        generator = AsyncMock(return_value=generated_practice())
        service = DailyMathService(
            data_file=self.data_file,
            manifest_file=self.manifest_file,
            resources_dir=self.resources_dir,
            timezone_name="UTC",
            batch=FakeBatch(generator),
        )
        service._local_today = lambda: date(2026, 7, 24)

        with closing(service.catalog.connect()) as db, db:
            db.execute("DELETE FROM exercise WHERE id LIKE 'kaczor::%'")
        response = await service.get()

        self.assertCountEqual(
            [problem.sourceTitle for problem in response.digest.subjects[0].problems],
            ["Zorich", "Demidovich", "Kaczor and Nowak"],
        )
        prompt = generator.await_args.kwargs["input"][1]["content"]
        self.assertIn("mathematical-analysis-", prompt)
        self.assertNotIn("book_reference", prompt)


if __name__ == "__main__":
    unittest.main()
