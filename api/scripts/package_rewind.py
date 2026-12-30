"""Publish the reading list and, once all Batch reviews are ready, the static issues."""
import json
import re
from calendar import month_name
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from api.daily_clock import REWIND_START

API = Path(__file__).resolve().parents[1]
SOURCE = API / "resources/rewind"
BATCH = API / ".batches/rewind"
REVIEW_CUTOFF = date(2026, 12, 29)


def selection():
    issues, alternatives, seen = [], [], set()
    for day in range(1, 8):
        issue = json.loads((SOURCE / f"{day}.json").read_text())
        papers = issue["papers"]
        excluded = issue.pop("alternatives")
        if not 5 <= len(papers) <= 10:
            raise ValueError(f"Day {day}: expected 5–10 papers")
        for paper in papers + excluded:
            key = paper["id"]
            if (not re.fullmatch(r"26(?:0[1-9]|1[0-2])\.\d{5}", key) or key in seen
                    or paper["url"] != f"https://arxiv.org/abs/{key}"):
                raise ValueError(f"Day {day}: duplicate or invalid arXiv reference {key}")
            seen.add(key)
        for position, paper in enumerate(papers):
            published = date.fromisoformat(paper["date"])
            if published.year != 2026 or published > REVIEW_CUTOFF or paper["importance"] not in (1, 2, 3):
                raise ValueError(f"Invalid publication date or rating: {paper['id']}")
            paper["featured"] = position < 2
            paper.pop("evidence")
        issues.append(issue)
        alternatives.extend(excluded)
    if not 10 <= len(alternatives) <= 15:
        raise ValueError("Expected 10–15 alternative papers")
    return issues, alternatives


def reading_list(issues, alternatives):
    papers = [p for issue in issues for p in issue["papers"]]
    months = Counter(date.fromisoformat(p["date"]).month for p in papers)
    end = REWIND_START + timedelta(days=len(issues) - 1)
    lines = [
        "# 2026 Research Rewind",
        f"{len(papers)} papers for {REWIND_START.day} {REWIND_START:%B %Y} – "
        f"{end.day} {end:%B %Y} (02:00 UTC rollover). "
        "Dates refer to the first arXiv submission. Reviews consider revisions available "
        "by 29 December. Topic counts assign each paper to its primary editorial theme.",
        "★★★ Read the original · ★★ The summary is sufficient · ★ Worth knowing about",
        "## Selection by research topic",
        "\n".join(f"- {issue['title']} — {len(issue['papers'])}" for issue in issues),
        "## First publication by month",
        " · ".join(f"{month_name[m]}: {months[m]}" for m in range(1, 13)),
    ]
    for day, issue in enumerate(issues, 1):
        when = REWIND_START + timedelta(days=day - 1)
        lines += [f"## Day {day} · {when.day} {when:%B %Y} — {issue['title']}", issue["intro"]]
        for p in issue["papers"]:
            kind = "Featured" if p["featured"] else "Short review"
            artifact = f" · [Code, model or project]({p['code']})" if p["code"] else ""
            lines += [
                f"### [{p['title']}]({p['url']})",
                f"{p['authors']} · {p['date']} · {'★' * p['importance']} · {kind}{artifact}",
                p["contribution"],
                f"**Why include it?** {p['why']}",
            ]
    lines.append(f"## Considered but not selected ({len(alternatives)})")
    lines.extend(f"[{p['title']}]({p['url']}) — {p['reason']}" for p in alternatives)
    return "\n\n".join(lines) + "\n"


def package():
    issues, alternatives = selection()
    illustrations = json.loads((SOURCE / "illustrations.json").read_text())
    pending = []
    for day, issue in enumerate(issues, 1):
        source = BATCH / f"{day}-input.json"
        state = BATCH / f"{day}.json"
        inputs = json.loads(source.read_text()) if source.exists() else {}
        results = json.loads(state.read_text())["results"] if state.exists() else {}
        ids = {p["id"] for p in issue["papers"]}
        if (inputs and inputs.keys() != ids) or not results.keys() <= ids:
            raise ValueError(f"Day {day}: batch does not match selection")
        for p in issue["papers"]:
            key = p["id"]
            if inputs:
                row = inputs[key]
                if (row["id"], row["published"], row["featured"]) != (key, p["date"], p["featured"]):
                    raise ValueError(f"Stale batch input for {key}")
            if key not in results:
                pending.append(key)
                continue
            result = results[key]
            fields = ["tldr", "method", "whyItMatters"]
            if p["featured"]:
                fields += ["novelty", "result"]
            if not all(result["review"].get(name, "").strip() for name in fields):
                raise ValueError(f"Incomplete review for {key}")
            for name in ("review", "visual", "visualSection", "figure"):
                p[name] = result.get(name)
            if key in issue.get("tableRows", {}) and p["visual"] and p["visual"]["kind"] == "table":
                headings, caption = issue["tableRows"][key]
                if len(headings) != len(p["visual"]["values"]):
                    raise ValueError(f"Wrong row count: {key}")
                p["visual"] = dict(p["visual"], rowLabels=headings, caption=caption)
            elif key == "2612.35592" and p["visual"] and p["visual"]["kind"] == "table":
                p["visual"]["rowLabels"] = [str(int(row[0])) for row in p["visual"]["values"]]
            if key in illustrations:
                p["methodVisual"] = illustrations[key]

        issue.pop("tableRows", None)

    (API.parent / "RESEARCH_REWIND_2026.md").write_text(reading_list(issues, alternatives))
    finale = SOURCE / "finale.json"
    if pending or not finale.exists():
        print(f"Reading list ready. Waiting for {len(pending)} reviews"
              + (" and the finale." if not finale.exists() else "."))
        return
    issues[-1]["finale"] = json.loads(finale.read_text())
    study = issues[-1]["finale"]["study"]
    selected = {p["id"] for issue in issues for p in issue["papers"]}
    if len(study) != 10 or len(set(study) & selected) != 10:
        raise ValueError("Finale must reference ten distinct selected papers")
    path = SOURCE / "issues.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(issues, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)
    print(f"Published {len(issues)} issues with {len(selected)} papers.")


if __name__ == "__main__":
    package()
