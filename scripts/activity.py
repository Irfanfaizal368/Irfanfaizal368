"""Refresh with `python3 scripts/activity.py` using GitHub CLI, then review the SVG.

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
query($start:DateTime!, $end:DateTime!) {
  user(login:"Irfanfaizal368") {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
    repositories(first:100, privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false) {
      pageInfo { hasNextPage }
      nodes { languages(first:50) {
        pageInfo { hasNextPage }
        edges { size node { name } }
      } }
    }
  }
}
"""


def load(end):
    dates = [end - timedelta(days=i) for i in reversed(range(365))]
    response = subprocess.check_output([
        "gh", "api", "graphql", "-f", f"query={QUERY}",
        "-f", f"start={dates[0]}T00:00:00Z", "-f", f"end={end}T23:59:59Z",
    ])
    result = json.loads(response)
    if result.get("errors"):
        raise ValueError("Incomplete GitHub response")
    user = result["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    if [d["date"] for d in days] != [d.isoformat() for d in dates]:
        raise ValueError("Incomplete calendar")
    repos = user["repositories"]
    languages = Counter()
    for repo in repos["nodes"]:
        items = repo["languages"]
        if repos["pageInfo"]["hasNextPage"] or items["pageInfo"]["hasNextPage"]:
            raise ValueError("Paginate results before publishing")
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


def render(end, counts, languages):
    current, best = streaks(counts)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="410" viewBox="0 0 800 410">',
        f'<title>GitHub activity for 365 days through {end}</title>',
        '<rect width="800" height="410" rx="18" fill="#0c121d"/>',
        '<g font-family="Arial, sans-serif">',
    ]

    def text(x, y, value, size=20, color="#bbcbe0", anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'text-anchor="{anchor}">{escape(str(value))}</text>')

    text(30, 39, "365 days of GitHub activity", 22, "#eef4ff")
    text(770, 39, end.strftime("Through %d %b %Y"), 20, "#83bbff", "end")
    metrics = [("Contributions", sum(counts)), ("Active days", sum(bool(n) for n in counts)),
               ("Ending streak", current), ("Best streak", best)]
    for i, (label, value) in enumerate(metrics):
        x = 30 + i * 192
        text(x, 97, str(value) + ("d" if i >= 2 else ""), 41, "#f5f8ff")
        text(x, 125, label)
    text(30, 175, "Daily contributions · last 28 days")
    recent = counts[-28:]
    peak = max(recent)
    text(770, 175, f"Peak: {peak}", 20, "#83bbff", "end")
    for i, value in enumerate(recent):
        day = end - timedelta(days=27-i)
        height = round(76 * value / max(1, peak), 2)
        x = 30 + i * 26.6
        svg.append(f'<rect x="{x:.1f}" y="269" width="21" height="2" fill="#405069"/>')
        if value:
            svg.append(f'<rect x="{x:.1f}" y="{269-height}" width="21" height="{height}" '
                       f'fill="#67a9ff"><title>{day}: {value}</title></rect>')
    text(30, 316, "Languages by code size · public, non-fork repositories")
    total = sum(languages.values())
    rows = languages.most_common(3)
    other = total - sum(size for _, size in rows)
    if other:
        rows.append(("Other", other))
    offset = 30
    for i, (label, size) in enumerate(rows):
        width = 740 * size / total
        color = ["#72b2ff", "#c9d9eb", "#919eea", "#8fcacb"][i]
        svg.append(f'<rect x="{offset:.2f}" y="335" width="{width:.2f}" height="12" fill="{color}"/>')
        text(30 + i * 192, 382, f"{label} {size/total:.1%}", 19, color)
        offset += width
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    end = datetime.now(timezone.utc).date() - timedelta(days=1)
    output = Path(__file__).resolve().parents[1] / "assets/activity.svg"
    output.write_text(render(end, *load(end)), encoding="utf-8")
