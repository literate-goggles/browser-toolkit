from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock

import httpx

from api.daily_digest import (
    CarItem,
    CarSource,
    DailyDigest,
    DailyDigestService,
    SourceStatus,
    _extract_wiki_sections,
    _plain_quotes,
)
from api.daily_sayings import DailySaying


def generated_content(*, car_name: str = "Citroen DS") -> dict:
    return {
        "onThisDay": [
            {
                "language": "en",
                "category": "event",
                "year": "1969",
                "title": "A historic mission returned",
                "detail": "The event changed how people understood exploration and engineering.",
                "sourceUrl": "https://en.wikipedia.org/wiki/July_24",
            },
            {
                "language": "ru",
                "category": "event",
                "year": "1911",
                "title": "Историческое событие",
                "detail": "Событие заметно повлияло на развитие культуры и общественной жизни.",
                "sourceUrl": "https://ru.wikipedia.org/wiki/24_июля",
            },
            {
                "language": "en",
                "category": "birthday",
                "year": "1897",
                "title": "A notable inventor was born",
                "detail": "The inventor's work influenced a generation of practical technology.",
                "sourceUrl": "https://en.wikipedia.org/wiki/July_24",
            },
            {
                "language": "ru",
                "category": "holiday",
                "year": "",
                "title": "Памятный день",
                "detail": "Этот день сохраняет важную общественную и культурную традицию.",
                "sourceUrl": "https://ru.wikipedia.org/wiki/24_июля",
            },
        ],
        "research": [
            {
                "id": "paper-001",
                "title": "A useful language model paper",
                "source": "Hugging Face Papers",
                "published": "2026-07-24",
                "field": "NLP",
                "problem": "Existing language systems need too much labelled training data.",
                "mainIdea": "The method reuses model signals to improve learning efficiency.",
                "result": "The reported evaluation improves accuracy on several benchmarks.",
                "whyItMatters": "The approach could make language model adaptation more practical.",
                "url": "https://huggingface.co/papers/2607.00001",
            },
            {
                "id": "paper-002",
                "title": "A useful image generation paper",
                "source": "alphaXiv",
                "published": "2026-07-23",
                "field": "Image generation",
                "problem": "Long generated videos often lose visual and physical consistency.",
                "mainIdea": "A shared state representation keeps generation stages coordinated.",
                "result": "The method reports stronger consistency than the compared baselines.",
                "whyItMatters": "Stable long-form generation is important for useful video models.",
                "url": "https://www.alphaxiv.org/abs/2607.00002",
            },
        ],
        "cars": [
            {
                "name": car_name,
                "years": "1955-1975",
                "country": "France",
                "category": "Executive car",
                "notes": [
                    "Hydropneumatic suspension delivered unusual ride comfort.",
                    "Its aerodynamic body made it visually and technically distinctive.",
                ],
                "whyItMatters": "It showed that a mass-produced car could introduce radical engineering.",
            }
        ],
        "poem": {
            "author": "Александр Пушкин",
            "title": "Если жизнь тебя обманет",
            "text": "Если жизнь тебя обманет,\nНе печалься, не сердись!",
            "memoryNote": "Remember the emotional turn from difficulty toward patience and hope.",
        },
    }


def cached_digest() -> dict:
    content = generated_content()
    return {
        "date": "2026-07-23",
        "displayDate": "Thursday, July 23, 2026",
        "generatedAt": "2026-07-23T00:00:10Z",
        "timezone": "UTC",
        "sources": [
            {
                "label": "English Wikipedia",
                "url": "https://en.wikipedia.org/wiki/July_23",
                "ok": True,
            }
        ],
        **content,
    }


def sampled_sayings() -> list[DailySaying]:
    sayings: list[DailySaying] = []
    for language in ("ru", "en"):
        for index in range(3):
            sayings.append(
                DailySaying(
                    id=f"{language}-wikiquote-test-{index}",
                    language=language,
                    text=(
                        f"Русская тестовая пословица номер {index}."
                        if language == "ru"
                        else f"English test proverb number {index}."
                    ),
                    translation=(
                        "An English translation."
                        if language == "ru"
                        else "Перевод на русский язык."
                    ),
                    meaning=(
                        "Краткое объяснение практического смысла пословицы."
                        if language == "ru"
                        else "A concise explanation of the proverb's practical meaning."
                    ),
                    origin=(
                        "Традиционная русская пословица для повседневной речи."
                        if language == "ru"
                        else "A traditional English proverb used in everyday speech."
                    ),
                    sourceLabel=(
                        "Викицитатник: Русские пословицы"
                        if language == "ru"
                        else "Wikiquote: English proverbs"
                    ),
                    sourceUrl=(
                        "https://ru.wikiquote.org/wiki/example"
                        if language == "ru"
                        else "https://en.wikiquote.org/wiki/example"
                    ),
                )
            )
    return sayings


def sampled_car_sources(*, car_name: str = "Citroen DS") -> list[CarSource]:
    return [
        CarSource(
            name=car_name,
            introductionYear=1955,
            extract=(
                f"The {car_name} was a notable production car whose engineering and "
                "design influenced later vehicles and automotive history."
            ),
            sourceUrl=(
                "https://en.wikipedia.org/wiki/" + car_name.replace(" ", "_")
            ),
            imageUrl=(
                "https://upload.wikimedia.org/wikipedia/commons/"
                + car_name.replace(" ", "_")
                + ".jpg"
            ),
        )
    ]


class DailyDigestServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temporary_directory.name) / "daily.json"
        self.generator = AsyncMock(return_value=generated_content())
        self.service = DailyDigestService(
            data_file=self.data_file,
            timezone_name="UTC",
            json_generator=self.generator,
        )
        self.service._local_today = lambda: date(2026, 7, 24)
        self.service._fetch_sources = AsyncMock(
            return_value=(
                {
                    "English Wikipedia": "Events and births",
                    "Russian Wikipedia": "События и родившиеся",
                    "Hugging Face Papers": "Daily paper abstracts",
                },
                [
                    SourceStatus(
                        label="English Wikipedia",
                        url="https://en.wikipedia.org/wiki/July_24",
                        ok=True,
                    ),
                    SourceStatus(
                        label="Russian Wikipedia",
                        url="https://ru.wikipedia.org/wiki/24_июля",
                        ok=True,
                    ),
                    SourceStatus(
                        label="Hugging Face Papers",
                        url="https://huggingface.co/papers",
                        ok=True,
                    ),
                ],
            )
        )
        self.service._sample_car_sources = AsyncMock(
            return_value=sampled_car_sources()
        )

        async def enrich_cars(cars):
            return [
                CarItem(
                    **car.model_dump(),
                    imageUrl=(
                        "https://upload.wikimedia.org/wikipedia/commons/"
                        f"{car.name.replace(' ', '_')}.jpg"
                    ),
                    imageSourceUrl=(
                        "https://en.wikipedia.org/wiki/"
                        f"{car.name.replace(' ', '_')}"
                    ),
                    imageAlt=f"{car.name} car",
                )
                for car in cars
            ]

        self.service._enrich_cars = AsyncMock(side_effect=enrich_cars)
        self.service.sayings.prepare = AsyncMock(return_value=sampled_sayings())

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    async def test_generates_once_then_serves_persisted_daily_cache(self) -> None:
        first = await self.service.get()
        second = await self.service.get()

        self.assertEqual(first.digest.date, "2026-07-24")
        self.assertFalse(first.stale)
        self.assertEqual(second.digest.research[0].id, "paper-001")
        self.assertEqual(self.generator.await_count, 1)
        persisted = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(persisted["current"]["date"], "2026-07-24")
        self.assertIn("paper-001", persisted["history"]["research"])
        self.assertIn("citroen ds", persisted["history"]["cars"])
        self.assertEqual(len(persisted["history"]["sayings"]), 6)
        self.assertTrue(persisted["current"]["cars"][0]["imageUrl"])
        self.assertEqual(
            [item["language"] for item in persisted["current"]["sayings"]],
            ["ru", "ru", "ru", "en", "en", "en"],
        )

    async def test_backfills_sayings_in_current_legacy_cache_without_llm(self) -> None:
        legacy = cached_digest()
        legacy["date"] = "2026-07-24"
        legacy["displayDate"] = "Friday, July 24, 2026"
        legacy["cars"][0].update(
            {
                "imageUrl": (
                    "https://upload.wikimedia.org/wikipedia/commons/Citroen_DS.jpg"
                ),
                "imageSourceUrl": "https://en.wikipedia.org/wiki/Citroen_DS",
                "imageAlt": "Citroen DS car",
            }
        )
        self.data_file.write_text(
            json.dumps(
                {
                    "current": legacy,
                    "history": {
                        "research": [],
                        "cars": [],
                        "poems": [],
                    },
                }
            ),
            encoding="utf-8",
        )

        response = await self.service.get()

        self.assertEqual(len(response.digest.sayings), 6)
        self.assertEqual(
            [item.language for item in response.digest.sayings],
            ["ru", "ru", "ru", "en", "en", "en"],
        )
        self.generator.assert_not_awaited()
        persisted = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(len(persisted["history"]["sayings"]), 6)

    async def test_resamples_legacy_sayings_version_from_current_cache(self) -> None:
        legacy = cached_digest()
        legacy["date"] = "2026-07-24"
        legacy["displayDate"] = "Friday, July 24, 2026"
        legacy["cars"][0].update(
            {
                "imageUrl": (
                    "https://upload.wikimedia.org/wikipedia/commons/Citroen_DS.jpg"
                ),
                "imageSourceUrl": "https://en.wikipedia.org/wiki/Citroen_DS",
                "imageAlt": "Citroen DS car",
            }
        )
        sayings = sampled_sayings()
        legacy["sayings"] = [
            saying.model_dump(mode="json") for saying in sayings
        ]
        legacy["sayingsVersion"] = 1
        self.data_file.write_text(
            json.dumps(
                {
                    "current": legacy,
                    "history": {
                        "research": [],
                        "cars": [],
                        "poems": [],
                        "sayings": [],
                    },
                }
            ),
            encoding="utf-8",
        )

        response = await self.service.get()

        self.assertEqual(response.digest.sayingsVersion, 2)
        self.service.sayings.prepare.assert_awaited_once()
        self.generator.assert_not_awaited()

    async def test_allows_only_one_retry_for_a_failed_daily_refresh(self) -> None:
        self.data_file.write_text(
            json.dumps(
                {
                    "current": cached_digest(),
                    "history": {
                        "research": [],
                        "cars": [],
                        "poems": [],
                    },
                }
            ),
            encoding="utf-8",
        )
        self.generator.side_effect = RuntimeError("paid generation failed")

        first = await self.service.get()
        second = await self.service.get()
        third = await self.service.get()

        self.assertTrue(first.stale)
        self.assertIn("One automatic retry remains", first.warning)
        self.assertTrue(second.stale)
        self.assertIn("one automatic retry has been used", second.warning)
        self.assertTrue(third.stale)
        self.assertIn("No more automatic attempts", third.warning)
        self.assertEqual(self.generator.await_count, 2)
        persisted = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(
            persisted["refreshAttempts"],
            {"date": "2026-07-24", "count": 2},
        )

    async def test_returns_previous_digest_when_refresh_fails(self) -> None:
        state = {
            "current": cached_digest(),
            "history": {"research": [], "cars": [], "poems": []},
        }
        self.data_file.write_text(json.dumps(state), encoding="utf-8")
        self.service._refresh = AsyncMock(side_effect=RuntimeError("source failure"))

        response = await self.service.get()

        self.assertTrue(response.stale)
        self.assertEqual(response.digest.date, "2026-07-23")
        self.assertIn("latest saved digest", response.warning)

    def test_extracts_requested_wikipedia_sections(self) -> None:
        wikitext = (
            "Lead\n== Events ==\n* Event\n== Births ==\n* Person\n"
            "== Deaths ==\n* Other\n"
        )
        extracted = _extract_wiki_sections(wikitext, {"events", "births"})
        self.assertIn("## Events", extracted)
        self.assertIn("## Births", extracted)
        self.assertNotIn("Deaths", extracted)

    def test_normalizes_curly_quotes_and_apostrophes(self) -> None:
        normalized = _plain_quotes({"text": "\u201cToday\u2019s\u201d"})
        self.assertEqual(normalized["text"], '"Today\'s"')

    async def test_no_eligible_cars_still_publishes_digest(self) -> None:
        self.service._fetch_car_category_titles = AsyncMock(return_value=[])
        self.service._sample_car_sources = DailyDigestService._sample_car_sources.__get__(
            self.service
        )
        self.generator.return_value = {**generated_content(), "cars": []}
        response = await self.service.get()
        self.assertFalse(response.stale)
        self.assertEqual(response.digest.cars, [])
        self.assertEqual(self.service._load_state()["history"]["cars"], [])
        self.generator.assert_awaited_once()

    def test_accepts_wikimedia_thumbnail_host_for_sampled_cars(self) -> None:
        page = {
            "title": "Citroën DS",
            "extract": sampled_car_sources()[0].extract,
            "thumbnail": {"source": "https://thumb.wikimedia.org/example.jpg"},
        }
        source = self.service._car_source_from_page(page, 1955)
        self.assertEqual(source.imageUrl, page["thumbnail"]["source"])
        page["thumbnail"]["source"] = "https://thumb.wikimedia.org.example.com/car.jpg"
        self.assertIsNone(self.service._car_source_from_page(page, 1955))

    async def test_fetches_a_free_wikipedia_car_image(self) -> None:
        client = AsyncMock()
        client.get.return_value = httpx.Response(
            200,
            request=httpx.Request(
                "GET", "https://en.wikipedia.org/w/api.php"
            ),
            json={
                "query": {
                    "pages": [
                        {
                            "title": "Citroën DS",
                            "description": "French executive automobile",
                            "fullurl": "https://en.wikipedia.org/wiki/Citro%C3%ABn_DS",
                            "thumbnail": {
                                "source": (
                                    "https://upload.wikimedia.org/wikipedia/"
                                    "commons/thumb/example.jpg"
                                )
                            },
                        }
                    ]
                }
            },
        )

        image_url, source_url = await DailyDigestService._fetch_car_image(
            self.service, client, "Citroen DS"
        )

        self.assertEqual(
            image_url,
            "https://upload.wikimedia.org/wikipedia/commons/thumb/example.jpg",
        )
        self.assertEqual(
            source_url, "https://en.wikipedia.org/wiki/Citro%C3%ABn_DS"
        )
        request_params = client.get.await_args.kwargs["params"]
        self.assertEqual(request_params["pilicense"], "free")

    async def test_prefilters_used_research_before_the_model_call(self) -> None:
        client = AsyncMock()
        entries = []
        for index in range(5):
            paper_id = f"2610.0000{index}"
            entries.append(
                {
                    "title": f"Language model research {index}",
                    "summary": (
                        "This language model study reports a concrete evaluation "
                        "of a new generative method."
                    ),
                    "paper": {
                        "id": paper_id,
                        "authors": [{"name": "Researcher"}],
                        "publishedAt": "2026-10-18",
                    },
                }
            )
        client.get.return_value = httpx.Response(
            200,
            request=httpx.Request(
                "GET", "https://huggingface.co/api/daily_papers"
            ),
            json=entries,
        )

        payload, _ = await self.service._fetch_hf_papers(
            client,
            ["2610.00000"],
        )

        selected = json.loads(payload)
        self.assertEqual(
            [paper["id"] for paper in selected],
            ["2610.00001", "2610.00002", "2610.00003"],
        )
        self.assertNotIn("2610.00000", payload)


if __name__ == "__main__":
    unittest.main()
