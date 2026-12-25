"""Offline extraction for the editions indexed in the riddle library README."""

import re
import subprocess
import zipfile
from pathlib import Path


def paragraphs(path):
    from bs4 import BeautifulSoup

    with zipfile.ZipFile(path) as epub:
        return [
            " ".join(tag.get_text().split())
            for name in epub.namelist()
            if name.endswith(".xhtml")
            for tag in BeautifulSoup(epub.read(name), "html.parser").find_all(
                ["p", "h2", "h3"]
            )
        ]


def english(directory):
    for book, start, end in [
        ("conundrums", 15, 1260),
        ("ordway", 112, 1730),
        ("nuts", 27, 98),
        ("rivers", 18, 1106),
    ]:
        ps = paragraphs(directory / f"en-{book}.epub")
        for i in range(start, min(len(ps), end)):
            raw = re.sub(r"^\d+\.\s*", "", ps[i])
            if raw.count("?") != 1 or not re.match(
                r"^(Wh|How|Can|Is|If |In |At |A )", raw
            ):
                continue
            q, a = raw.split("?")
            if 18 < len(q) < 225 and 2 <= len(a.strip()) < 220:
                yield book, f"¶ {i + 1}", q + "?", a.strip()
        if book == "nuts":
            answers = {p.split(".")[0]: p.partition(". ")[2] for p in ps[122:144]}
            for p in ps[100:121]:
                n, _, q = p.partition(". ")
                if q and answers.get(n):
                    yield book, f"Batch of Puzzles #{n}", q, answers[n]

    ps = paragraphs(directory / "en-dudeney.epub")
    groups = {}
    for paragraph in ps:
        heading = re.match(r"^(\d+)\.—", paragraph)
        if heading:
            block = []
            groups.setdefault(heading[1], []).append(block)
        elif groups and paragraph:
            block.append(paragraph)
    for n, sections in groups.items():
        if len(sections) != 2:
            continue
        q, a = (" ".join(part) for part in sections)
        if (
            50 < len(q) < 2300
            and a
            and not re.search(r"diagram|illustration|as shown|fig\.", q, re.IGNORECASE)
        ):
            yield "dudeney", f"#{n}", q, a[:1600]


def scan(directory, cache, name, pages):
    import pymupdf

    cache.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(directory / f"ru-{name}.pdf") as doc:
        for page in pages:
            path = cache / f"{name}-{page}.txt"
            if not path.exists():
                zoom = 3.5 if name == "khudyakov" else 3.2
                pix = doc[page - 1].get_pixmap(
                    matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csGRAY
                )
                subprocess.run(
                    [
                        "tesseract",
                        "stdin",
                        str(path.with_suffix("")),
                        "-l",
                        "rus",
                        "--psm",
                        "6",
                    ],
                    input=pix.tobytes("png"),
                    check=True,
                )
            yield page, path.read_text()


def russian(directory, cache):
    import pymupdf

    with pymupdf.open(directory / "ru-sadovnikov.pdf") as doc:
        for page in range(10, 350):
            lines = [
                line.strip()
                for line in doc[page].get_text().splitlines()
                if line.strip()
            ]
            for i, line in enumerate(lines[1:-1], 1):
                if not re.fullmatch(r"\d{1,4}", line):
                    continue
                a = lines[i - 1]
                if not re.fullmatch(r"[А-ЯЁ][а-яё ,\-]{2,36}", a):
                    continue
                parts = []
                for item in lines[i + 1 : i + 10]:
                    if len(item) < 2 or re.match(r"\d", item) or "губ." in item:
                        break
                    parts.append(item)
                    if item.endswith((".", "!", "?")):
                        break
                q = " ".join(parts)
                if len(q) > 16 and q.endswith((".", "!", "?")):
                    yield "sadovnikov", f"PDF {page + 1}, №{line}", q, a
    for page, text in scan(directory, cache, "dal", range(633, 637)):
        if page == 633:
            text = text.partition("Загадни.")[2] or text
        text = re.split("Много, мало", text)[0].replace("-\n", "")
        for m in re.finditer(
            r"([^()\n]{15,160}(?:\n[^()\n]{1,60})?)\s*\(([^()\n]{2,40})\)", text
        ):
            q, a = m.groups()
            if "же" not in a.lower():
                yield "dal", f"с. {page - 44}", q, a
    for page, text in scan(directory, cache, "khudyakov", range(15, 91)):
        parts = re.split(r"(?m)^\s*(\d{1,3})[. ]\s*", text)
        for n, part in zip(parts[1::2], parts[2::2]):
            match = re.fullmatch(
                r"(.{15,280}[.!?])\s+([^.!?]{2,50})[.]?", " ".join(part.split())
            )
            if match:
                yield "khudyakov", f"PDF {page}, №{n}", match[1], match[2]
    text = subprocess.check_output(
        ["djvutxt", directory / "ru-perelman.djvu"], text=True
    )
    text = text.partition("ОГЛАВЛЕНИЕ")[0]
    text = re.sub(r"(\w+)-\s+\1", r"\1", text)
    parts = re.split(r"(?m)^(\d{1,3})\.\s+", text)
    tasks = {}
    for n, part in zip(parts[1::2], parts[2::2]):
        tasks.setdefault(n, []).append(" ".join(part.split()))
    for n, parts in tasks.items():
        if (
            len(parts) == 2
            and len(parts[0]) < 1750
            and not re.search(r"рис\.|рисунк", parts[0], re.IGNORECASE)
        ):
            yield "perelman", f"№{n}", parts[0], parts[1][:1500]


def candidates(directory: Path, cache: Path):
    seen = set()
    for source in (russian(directory, cache), english(directory)):
        for book, ref, question, answer in source:
            key = re.sub(r"[\W_]+", "", question.casefold().replace("ё", "е"))
            if key and key not in seen:
                seen.add(key)
                yield {"book": book, "ref": ref, "question": question, "answer": answer}
