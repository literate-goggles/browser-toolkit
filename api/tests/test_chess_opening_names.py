from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

import chess

from api.chess_opening_names import ChessOpeningNamesService

OPENING_TSV = """eco\tname\tpgn
C20\tKing's Pawn Game\t1. e4 e5
C50\tItalian Game\t1. e4 e5 2. Nf3 Nc6 3. Bc4
C53\tItalian Game: Classical Variation\t1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3
"""


class ChessOpeningNamesServiceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.cache_file = (
            Path(self.temporary_directory.name) / "chess_opening_names.json"
        )
        self.fetcher = AsyncMock(return_value=OPENING_TSV)
        self.service = ChessOpeningNamesService(
            cache_file=self.cache_file,
            fetch_text=self.fetcher,
        )

    async def asyncTearDown(self) -> None:
        self.temporary_directory.cleanup()

    async def test_builds_random_named_positions_at_real_dataset_depths(self) -> None:
        response = await self.service.random_drill(excluded_ids=set())

        self.assertEqual(response.poolSize, 2)
        self.assertIn(
            response.drill.name, {"Italian Game", "Italian Game: Classical Variation"}
        )
        self.assertIn(response.drill.ply, {5, 7})
        self.assertTrue(chess.Board(response.drill.fen).is_valid())
        self.assertIn(response.drill.name, response.drill.nameOptions)
        self.assertEqual(len(response.drill.nameOptions), 4)
        for option in response.drill.nameOptions:
            if option != response.drill.name:
                self.assertNotIn("Italian Game", option)
        self.assertEqual(
            len(response.drill.nameOptions),
            len(set(response.drill.nameOptions)),
        )
        self.assertEqual(self.fetcher.await_count, 5)
        self.assertTrue(self.cache_file.exists())

    async def test_five_distinct_positions_are_stable_for_the_day(self):
        self.fetcher.return_value = OPENING_TSV + (
            "B20\tSicilian Defense\t1. e4 c5 2. Nf3 d6\n"
            "D10\tSlav Defense\t1. d4 d5 2. c4 c6\n"
            "A10\tEnglish Opening\t1. c4 e5 2. Nc3 Nf6\n"
            "C00\tFrench Defense\t1. e4 e6 2. d4 d5\n"
        )
        pages = await self.service.daily_pages("UTC")
        self.assertEqual(pages, await self.service.daily_pages("UTC"))
        self.assertEqual(len(pages.drills), 5)
        self.assertEqual(len({d.fen for d in pages.drills}), 5)
        for d in pages.drills:
            self.assertIn(d.name, d.nameOptions)
            self.assertEqual(len(set(d.nameOptions)), 4)

    async def test_named_position_can_offer_a_real_child_continuation(self) -> None:
        pool = await self.service._load()
        italian = next(position for position in pool if position.name == "Italian Game")

        self.assertEqual([move.san for move in italian.nextMoves], ["Bc5"])
        self.assertEqual(
            italian.nextMoves[0].openingNames,
            ["Italian Game: Classical Variation"],
        )

    async def test_fifth_page_uses_deep_line_and_caps_at_twenty_moves(self):
        # Legal synthetic fixture: 20 full moves, plus an over-limit continuation.
        line = " ".join(["Nf3 Nf6 Ng1 Ng8"] * 9 + ["e4 e5 Nf3 Nc6"])
        self.fetcher.return_value = OPENING_TSV + (
            "B20\tSicilian Defense\t1. e4 c5 2. Nf3 d6\n"
            "D10\tSlav Defense\t1. d4 d5 2. c4 c6\n"
            "C50\tMedium\t1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6\n"
            "C50\tLong\t1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 5. d4 exd4 6. cxd4 Bb4+ 7. Nc3\n"
            f"C44\tDeep\t{line}\nC44\tToo deep\t{line} d4\n"
        )
        pages = await self.service.daily_pages("UTC")
        self.assertEqual(len(pages.drills), 5)
        self.assertEqual(pages.drills[-1].ply, 40)
        self.assertEqual(pages.drills[-1].moveNumber, 21)
        self.assertTrue(all(p.ply <= 22 for p in pages.drills[:-1]))
        self.assertNotIn("Too deep", [p.name for p in await self.service._load()])

    async def test_options_match_detail_across_unrelated_openings(self) -> None:
        italian, classical = await self.service._load()
        alternatives = [
            ("A10", "English Opening: Anglo-Dutch Defense"),
            ("B22", "Sicilian Defense: Alapin Variation"),
            ("D10", "Slav Defense: Exchange Variation"),
        ]
        pool = [italian, classical]
        for eco, name in alternatives:
            for label in (name, name.partition(":")[0]):
                pool.append(italian.model_copy(update={"eco": eco, "name": label}))

        for target in (italian, classical):
            options = self.service._name_options(target, pool)
            self.assertEqual(len(options), 4)
            self.assertIn(target.name, options)
            self.assertEqual(len({name.partition(":")[0] for name in options}), 4)
            self.assertTrue(
                all((":" in name) == (":" in target.name) for name in options)
            )

    async def test_fresh_cache_avoids_another_source_download(self) -> None:
        await self.service.random_drill(excluded_ids=set())
        cached_fetcher = AsyncMock(side_effect=AssertionError("network not expected"))
        cached_service = ChessOpeningNamesService(
            cache_file=self.cache_file,
            fetch_text=cached_fetcher,
        )

        response = await cached_service.random_drill(excluded_ids=set())

        self.assertEqual(response.poolSize, 2)
        cached_fetcher.assert_not_awaited()
