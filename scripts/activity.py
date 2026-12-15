"""Refresh with `python3 scripts/activity.py` using GitHub CLI, then review both SVGs.

The calendar covers the last 365 complete UTC dates, not a lifetime total.
Streaks count consecutive days with contributions in that window. The ending
streak stops at the last complete day, even if today is already active.
Language shares are GitHub Linguist bytes across public, owned, non-fork
repositories at refresh time. They don't measure experience or time spent.
"""

import json
import subprocess
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

QUERY = """
query($start:DateTime!, $end:DateTime!, $endCursor:String) {
  user(login:"Irfanfaizal368") {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
    repositories(first:100, after:$endCursor, privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false) {
      pageInfo { hasNextPage endCursor }
      nodes { languages(first:100) {
        pageInfo { hasNextPage }
        edges { size node { name } }
      } }
    }
  }
}
"""


def load(end):
    dates = [end - timedelta(days=i) for i in reversed(range(365))]
    response = subprocess.check_output(
        [
            "gh",
            "api",
            "graphql",
            "--paginate",
            "--slurp",
            "-f",
            f"query={QUERY}",
            "-f",
            f"start={dates[0]}T00:00:00Z",
            "-f",
            f"end={end}T23:59:59Z",
        ]
    )
    pages = json.loads(response)
    if not pages or any(page.get("errors") for page in pages):
        raise ValueError("Incomplete GitHub response")
    user = pages[0]["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    if [d["date"] for d in days] != [d.isoformat() for d in dates]:
        raise ValueError("Incomplete calendar")
    repos = [page["data"]["user"]["repositories"] for page in pages]
    if repos[-1]["pageInfo"]["hasNextPage"]:
        raise ValueError("Incomplete repository list")
    languages = Counter()
    for repo in (node for page in repos for node in page["nodes"]):
        items = repo["languages"]
        if items["pageInfo"]["hasNextPage"]:
            raise ValueError(
                "A repository has more than 100 languages; refusing partial data"
            )
        for edge in items["edges"]:
            languages[edge["node"]["name"]] += edge["size"]
    if not languages or sum(languages.values()) == 0:
        raise ValueError("Missing language data")
    return [d["contributionCount"] for d in days], languages


def streaks(counts):
    current = best = 0
    for n in counts:
        current = current + 1 if n else 0
        best = max(current, best)
    return current, best


def render(end, counts, languages, mobile=False):
    current, best = streaks(counts)
    w, h, columns = (440, 560, 2) if mobile else (800, 410, 4)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f"<title>GitHub activity for 365 days through {end}</title>",
        f'<rect width="{w}" height="{h}" rx="18" fill="#0c121d"/>',
        '<g font-family="Arial, sans-serif">',
    ]

    def text(x, y, value, size=20, color="#bbcbe0", anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    text(
        30,
        39,
        "Last 365 days" if mobile else "365 days of GitHub activity",
        22,
        "#eef4ff",
    )
    text(w - 30, 39, end.strftime("Through %d %b %Y"), 20, "#83bbff", "end")
    metrics = [
        ("Contributions", sum(counts)),
        ("Active days", sum(bool(n) for n in counts)),
        ("Ending streak", current),
        ("Best streak", best),
    ]
    for i, (label, value) in enumerate(metrics):
        x = 30 + (i % columns) * 192
        y = (i // columns) * 96
        text(x, y + 97, str(value) + ("d" if i >= 2 else ""), 41, "#f5f8ff")
        text(x, y + 125, label)
    if mobile:
        svg.append('<g transform="translate(0 96)">')
    text(
        30,
        175,
        "Daily activity · last 28 days"
        if mobile
        else "Daily contributions · last 28 days",
    )
    recent = counts[-28:]
    peak = max(recent)
    text(w - 30, 175, f"Peak: {peak}", 20, "#83bbff", "end")
    for i, value in enumerate(recent):
        day = end - timedelta(days=27 - i)
        height = round(76 * value / max(1, peak), 2)
        bar = 10 if mobile else 21
        x = 30 + i * (w - 60 - bar) / 27
        svg.append(
            f'<rect x="{x:.1f}" y="269" width="{bar}" height="2" fill="#405069"/>'
        )
        if value:
            svg.append(
                f'<rect x="{x:.1f}" y="{269 - height}" width="{bar}" height="{height}" '
                f'fill="#67a9ff"><title>{day}: {value}</title></rect>'
            )
    text(
        30,
        316,
        "Public code by size · excluding forks"
        if mobile
        else "Languages by code size · public, non-fork repositories",
    )
    total = sum(languages.values())
    rows = languages.most_common(3)
    other = total - sum(size for _, size in rows)
    if other:
        rows.append(("Other", other))
    offset = 30
    for i, (label, size) in enumerate(rows):
        width = (w - 60) * size / total
        color = ["#72b2ff", "#c9d9eb", "#919eea", "#8fcacb"][i]
        svg.append(
            f'<rect x="{offset:.2f}" y="335" width="{width:.2f}" height="12" fill="{color}"/>'
        )
        text(
            30 + i % columns * 192,
            382 + i // columns * 40,
            f"{label} {size / total:.1%}",
            19,
            color,
        )
        offset += width
    if mobile:
        svg.append("</g>")
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    end = datetime.now(timezone.utc).date() - timedelta(days=1)
    assets = Path(__file__).resolve().parents[1] / "assets"
    data = load(end)
    for name, mobile in [("activity.svg", False), ("activity-mobile.svg", True)]:
        (assets / name).write_text(render(end, *data, mobile=mobile), encoding="utf-8")
