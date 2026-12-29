"""Random named-opening positions from the Lichess CC0 opening dataset."""

from __future__ import annotations

import asyncio
import csv
import hashlib
import io
import json
import os
import random
import secrets
from collections import defaultdict
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo

import chess
import chess.pgn
import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

if __package__:
    from .daily_clock import edition_day
else:
    from daily_clock import edition_day

FetchText = Callable[[str], Awaitable[str]]
SOURCE_REPOSITORY = "https://github.com/lichess-org/chess-openings"
SOURCE_URLS = tuple(
    f"https://raw.githubusercontent.com/lichess-org/chess-openings/master/{volume}.tsv"
    for volume in "abcde"
)
CACHE_VERSION = 2
CACHE_MAX_AGE = timedelta(days=30)
MIN_PLY = 4
MAX_PLY = 40
UCI_PATTERN = r"^[a-h][1-8][a-h][1-8][qrbn]?$"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OpeningBookMove(StrictModel):
    uci: str = Field(pattern=UCI_PATTERN)
    san: str = Field(min_length=1, max_length=20)
    openingNames: list[str] = Field(min_length=1, max_length=20)


class OpeningNameDrill(StrictModel):
    id: str = Field(min_length=16, max_length=64)
    eco: str = Field(pattern=r"^[A-E][0-9]{2}$")
    name: str = Field(min_length=2, max_length=220)
    fen: str = Field(min_length=20, max_length=120)
    ply: int = Field(ge=MIN_PLY, le=MAX_PLY)
    moveNumber: int = Field(ge=1, le=MAX_PLY // 2 + 1)
    sideToMove: Literal["white", "black"]
    orientation: Literal["white"] = "white"
    movesBefore: str = Field(min_length=2, max_length=1_200)
    nameOptions: list[str] = Field(min_length=2, max_length=6)
    askNextMove: bool
    nextMoves: list[OpeningBookMove] = Field(max_length=20)


class OpeningNameResponse(StrictModel):
    drill: OpeningNameDrill
    poolSize: int = Field(ge=1)
    sourceLabel: str
    sourceUrl: str


class OpeningPages(StrictModel):
    date: str
    drills: list[OpeningNameDrill]
    poolSize: int
    sourceLabel: str
    sourceUrl: str


class OpeningPosition(StrictModel):
    id: str
    eco: str
    name: str
    fen: str
    ply: int
    movesBefore: str
    uciMoves: list[str]
    nextMoves: list[OpeningBookMove]


def _utc_iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _format_moves(sans: list[str]) -> str:
    tokens: list[str] = []
    for ply, san in enumerate(sans):
        if ply % 2 == 0:
            tokens.append(f"{ply // 2 + 1}. {san}")
        else:
            tokens.append(san)
    return " ".join(tokens)


def _parse_pgn_moves(pgn: str) -> tuple[list[str], list[str], str] | None:
    game = chess.pgn.read_game(io.StringIO(f'[Result "*"]\n\n{pgn} *'))
    if game is None or game.errors:
        return None
    board = game.board()
    uci_moves: list[str] = []
    sans: list[str] = []
    try:
        for move in game.mainline_moves():
            sans.append(board.san(move))
            uci_moves.append(move.uci())
            board.push(move)
    except (AssertionError, ValueError):
        return None
    if not uci_moves:
        return None
    return uci_moves, sans, board.fen()


async def _default_fetch_text(url: str) -> str:
    async with httpx.AsyncClient(timeout=httpx.Timeout(45.0)) as client:
        response = await client.get(
            url,
            headers={"User-Agent": "daily.chebakov.me opening-name trainer"},
        )
    response.raise_for_status()
    return response.text


class ChessOpeningNamesService:
    def __init__(
        self,
        *,
        cache_file: Path,
        fetch_text: FetchText = _default_fetch_text,
    ) -> None:
        self.cache_file = cache_file
        self._fetch_text = fetch_text
        self._pool: list[OpeningPosition] | None = None
        self._load_lock = asyncio.Lock()

    def _read_cache(self) -> tuple[datetime, list[OpeningPosition]] | None:
        try:
            payload = json.loads(self.cache_file.read_text(encoding="utf-8"))
            if payload.get("version") != CACHE_VERSION:
                return None
            fetched_at = datetime.fromisoformat(
                str(payload["fetchedAt"]).replace("Z", "+00:00")
            ).astimezone(timezone.utc)
            positions = [
                OpeningPosition.model_validate(item)
                for item in payload.get("positions") or []
            ]
            if not positions:
                return None
            return fetched_at, positions
        except (
            FileNotFoundError,
            KeyError,
            OSError,
            TypeError,
            ValueError,
            json.JSONDecodeError,
            ValidationError,
        ):
            return None

    def _write_cache(self, positions: list[OpeningPosition]) -> None:
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": CACHE_VERSION,
            "fetchedAt": _utc_iso(datetime.now(timezone.utc)),
            "source": SOURCE_REPOSITORY,
            "positions": [position.model_dump() for position in positions],
        }
        temporary = self.cache_file.with_suffix(self.cache_file.suffix + ".tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        os.replace(temporary, self.cache_file)

    @staticmethod
    def _build_pool(source_texts: list[str]) -> list[OpeningPosition]:
        raw_entries: list[dict[str, Any]] = []
        seen_entries: set[tuple[str, tuple[str, ...]]] = set()
        continuations: dict[tuple[str, ...], dict[str, dict[str, Any]]] = defaultdict(
            dict
        )

        for source_text in source_texts:
            for row in csv.DictReader(io.StringIO(source_text), delimiter="\t"):
                eco = str(row.get("eco") or "").strip()
                name = str(row.get("name") or "").strip()
                pgn = str(row.get("pgn") or "").strip()
                if not eco or not name or not pgn:
                    continue
                parsed = _parse_pgn_moves(pgn)
                if parsed is None:
                    continue
                uci_moves, sans, fen = parsed
                sequence = tuple(uci_moves)
                entry_key = (name, sequence)
                if entry_key in seen_entries:
                    continue
                seen_entries.add(entry_key)
                raw_entries.append(
                    {
                        "eco": eco,
                        "name": name,
                        "uciMoves": uci_moves,
                        "sans": sans,
                        "fen": fen,
                    }
                )
                for index, (uci, san) in enumerate(zip(uci_moves, sans, strict=True)):
                    prefix = tuple(uci_moves[:index])
                    continuation = continuations[prefix].setdefault(
                        uci,
                        {"san": san, "openingNames": set()},
                    )
                    continuation["openingNames"].add(name)

        positions: list[OpeningPosition] = []
        for entry in raw_entries:
            uci_moves = list(entry["uciMoves"])
            ply = len(uci_moves)
            if not MIN_PLY <= ply <= MAX_PLY:
                continue
            next_moves = [
                OpeningBookMove(
                    uci=uci,
                    san=str(move["san"]),
                    openingNames=sorted(move["openingNames"])[:20],
                )
                for uci, move in sorted(continuations.get(tuple(uci_moves), {}).items())
            ]
            identity = f"{entry['eco']}|{entry['name']}|{' '.join(uci_moves)}"
            positions.append(
                OpeningPosition(
                    id=hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
                    eco=str(entry["eco"]),
                    name=str(entry["name"]),
                    fen=str(entry["fen"]),
                    ply=ply,
                    movesBefore=_format_moves(list(entry["sans"])),
                    uciMoves=uci_moves,
                    nextMoves=next_moves,
                )
            )
        if not positions:
            raise RuntimeError("the opening-name dataset produced no positions")
        return positions

    async def _load(self) -> list[OpeningPosition]:
        if self._pool is not None:
            return self._pool
        async with self._load_lock:
            if self._pool is not None:
                return self._pool
            cached = self._read_cache()
            if cached is not None:
                fetched_at, positions = cached
                if datetime.now(timezone.utc) - fetched_at <= CACHE_MAX_AGE:
                    self._pool = positions
                    return positions
            try:
                source_texts = await asyncio.gather(
                    *(self._fetch_text(url) for url in SOURCE_URLS)
                )
                positions = await asyncio.to_thread(self._build_pool, source_texts)
                self._write_cache(positions)
                self._pool = positions
                return positions
            except Exception:
                if cached is not None:
                    self._pool = cached[1]
                    return cached[1]
                raise

    @staticmethod
    def _depth_bucket(position: OpeningPosition) -> int:
        if position.ply <= 7:
            return 0
        if position.ply <= 12:
            return 1
        if position.ply <= 22:
            return 2
        return 3

    @staticmethod
    def _name_options(
        position: OpeningPosition,
        pool: list[OpeningPosition],
        rng: random.Random | None = None,
    ) -> list[str]:
        def family(name: str) -> str:
            return name.partition(":")[0].partition(",")[0].casefold()

        # Match the amount of detail and approximate display width. Using
        # bands avoids making the answer consistently the middle length.
        def detail(name: str) -> tuple[bool, int, int]:
            return ":" in name, name.count(","), len(name) // 12

        has_variation, qualifiers, width = detail(position.name)
        used_families = {family(position.name)}
        used_groups = {position.eco[0]}
        tiers: dict[tuple[bool, int, int], dict[str, str]] = defaultdict(dict)
        for item in pool:
            if item.eco[0] in used_groups or family(item.name) in used_families:
                continue
            variation, count, band = detail(item.name)
            rank = (
                variation != has_variation,
                abs(count - qualifiers),
                abs(band - width),
            )
            tiers[rank][item.name] = item.eco[0]

        options = [position.name]
        rng = rng or secrets.SystemRandom()
        for rank in sorted(tiers):
            candidates = list(tiers[rank].items())
            rng.shuffle(candidates)
            for name, group in candidates:
                if group in used_groups or family(name) in used_families:
                    continue
                options.append(name)
                used_groups.add(group)
                used_families.add(family(name))
                if len(options) == 4:
                    rng.shuffle(options)
                    return options

        # Small or partial datasets may lack four different opening groups.
        for name in (
            "English Opening",
            "Sicilian Defense",
            "French Defense",
            "Slav Defense",
            "King's Indian Defense",
        ):
            if family(name) not in used_families:
                options.append(name)
            if len(options) == 4:
                break

        rng.shuffle(options)
        return options

    async def random_drill(self, *, excluded_ids: set[str]) -> OpeningNameResponse:
        pool = await self._load()
        return self._sample(pool, excluded_ids, secrets.SystemRandom())

    async def daily_pages(self, timezone_name: str) -> OpeningPages:
        pool = await self._load()
        day = edition_day(datetime.now(ZoneInfo(timezone_name))).isoformat()
        rng = random.Random("opening-names:" + day)
        used = set()
        drills = []
        # Reserve one page for the smaller set of positions beyond move 11.
        depths = [0, 1, 2, rng.randrange(3), 3]
        for depth in depths:
            response = self._sample(pool, used, rng, depth)
            drills.append(response.drill)
            fen = response.drill.fen.split()[:4]
            used.update(p.id for p in pool if p.fen.split()[:4] == fen)
            if len(used) == len(pool):
                break
        return OpeningPages(
            date=day,
            drills=drills,
            poolSize=len(pool),
            sourceLabel="Lichess chess-openings (CC0)",
            sourceUrl=SOURCE_REPOSITORY,
        )

    def _sample(self, pool, excluded_ids, rng, depth=None):
        candidates = [position for position in pool if position.id not in excluded_ids]
        if not candidates:
            candidates = pool
        by_depth: dict[int, list[OpeningPosition]] = defaultdict(list)
        for candidate in candidates:
            by_depth[self._depth_bucket(candidate)].append(candidate)
        depth_bucket = depth if depth in by_depth else rng.choice(list(by_depth))
        position = rng.choice(by_depth[depth_bucket])
        side_to_move: Literal["white", "black"] = (
            "white" if chess.Board(position.fen).turn else "black"
        )
        ask_next_move = bool(position.nextMoves and rng.randrange(2))
        return OpeningNameResponse(
            drill=OpeningNameDrill(
                id=position.id,
                eco=position.eco,
                name=position.name,
                fen=position.fen,
                ply=position.ply,
                moveNumber=chess.Board(position.fen).fullmove_number,
                sideToMove=side_to_move,
                movesBefore=position.movesBefore,
                nameOptions=self._name_options(position, pool, rng),
                askNextMove=ask_next_move,
                nextMoves=position.nextMoves,
            ),
            poolSize=len(pool),
            sourceLabel="Lichess chess-openings (CC0)",
            sourceUrl=SOURCE_REPOSITORY,
        )
