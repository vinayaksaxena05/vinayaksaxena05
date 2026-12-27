"""Fetches public GitHub and LeetCode numbers, checks them and redraws the profile images.

Run: python build.py    (needs Pillow)
Nothing is written unless every source was fetched and passed its checks.
"""
import html
import io
import json
import logging
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from PIL import Image

import draw

GITHUB_USER, LEETCODE_USER = "vinayaksaxena05", "Vivii"
ROOT = Path(__file__).parent
BADGE_CACHE = draw.ASSETS / "badges"
LEETCODE = "https://leetcode.com"
QUERY = """query($u:String!,$y1:Int,$y2:Int){matchedUser(username:$u){
submitStatsGlobal{acSubmissionNum{difficulty count}}
tagProblemCounts{advanced{tagSlug problemsSolved} intermediate{tagSlug problemsSolved} fundamental{tagSlug problemsSolved}}
badges{shortName icon creationDate category medal{slug}}
last:userCalendar(year:$y1){submissionCalendar} this:userCalendar(year:$y2){submissionCalendar}}}"""

log = logging.getLogger("build")


def fetch(url: str, payload: dict | None = None) -> bytes:
    headers = {"User-Agent": "Mozilla/5.0", "Referer": LEETCODE, "Content-Type": "application/json"}
    data = json.dumps(payload).encode() if payload else None
    with urlopen(Request(url, data, headers if payload else {"User-Agent": "Mozilla/5.0"}), timeout=30) as response:
        return response.read()


def parse_contributions(page: str) -> dict[date, int]:
    """Read the public contributions page: a cell per day, and a tooltip per cell with its count."""
    days = {}
    for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
        day, cell_id = re.search(r'data-date="([^"]+)"', cell), re.search(r'\bid="([^"]+)"', cell)
        if day and cell_id:
            days[cell_id[1]] = date.fromisoformat(day[1])
    counts = {}
    for cell_id, tip in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>(.*?)</tool-tip>', page, re.S):
        number = re.match(r"\s*(No|[\d,]+) contribution", tip)
        if cell_id in days and number:
            counts[days[cell_id]] = 0 if number[1] == "No" else int(number[1].replace(",", ""))
    if len(counts) != len(days) or len(counts) < 360:
        raise ValueError(f"GitHub contributions page changed: {len(days)} days, {len(counts)} counts")
    return counts


def parse_solved(user: dict) -> dict[str, int]:
    solved = {row["difficulty"].lower(): row["count"] for row in user["submitStatsGlobal"]["acSubmissionNum"]}
    solved["database"] = next((tag["problemsSolved"] for group in user["tagProblemCounts"].values()
                               for tag in group if tag["tagSlug"] == "database"), 0)
    solved["coding"] = solved["all"] - solved["database"]
    if solved["all"] <= 0 or solved["coding"] < 0 or solved["easy"] + solved["medium"] + solved["hard"] != solved["all"]:
        raise ValueError(f"LeetCode totals do not add up: {solved}")
    return solved


def parse_submissions(user: dict) -> dict[date, int]:
    stamps = {**json.loads(user["last"]["submissionCalendar"]), **json.loads(user["this"]["submissionCalendar"])}
    return {datetime.fromtimestamp(int(stamp), timezone.utc).date(): count for stamp, count in stamps.items()}


def pick_badges(badges: list[dict]) -> list[dict]:
    """The best yearly badge of the newest year, then the four newest monthly challenge badges."""
    def days(badge: dict) -> tuple[str, int]:
        return badge["creationDate"][:4], int((re.match(r"\d+", badge["shortName"]) or [0])[0])
    newest = sorted(badges, key=lambda badge: badge["creationDate"], reverse=True)
    yearly = sorted((b for b in newest if b["category"] == "ANNUAL"), key=days, reverse=True)
    return yearly[:1] + [b for b in newest if b["category"] == "DCC"][:4]


def badge_label(badge: dict) -> str:
    if badge["category"] == "ANNUAL":
        return badge["shortName"].replace(" Badge", "").upper()
    return f'{badge["shortName"].split()[0]} {badge["creationDate"][:4]}'.upper()


def badge_image(badge: dict) -> bytes:
    """Badge art shrunk to WebP and kept in the repo, so each badge is downloaded once."""
    slug = badge["medal"]["slug"]
    url = urljoin(LEETCODE, badge["icon"])
    host = urlsplit(url).hostname or ""
    if not re.fullmatch(r"[a-z0-9-]+", slug) or not (host == "leetcode.com" or host.endswith(".leetcode.com")):
        raise ValueError(f"Unexpected badge data: {slug!r} {url!r}")
    cached = BADGE_CACHE / f"{slug}.webp"
    if not cached.exists():
        image = Image.open(io.BytesIO(fetch(url))).convert("RGBA")
        image.thumbnail((264, 264))
        cached.parent.mkdir(parents=True, exist_ok=True)
        image.save(cached, "WEBP", quality=85)
        log.info("New badge saved: %s", slug)
    return cached.read_bytes()


def pixelate(picture: bytes, count: int = 30) -> list[list[str]]:
    """The middle square of a picture as count x count colours."""
    image = Image.open(io.BytesIO(picture)).convert("RGB")
    side = min(image.size)
    left, top = (image.width - side) // 2, (image.height - side) // 2
    small = image.crop((left, top, left + side, top + side)).resize((count, count), Image.Resampling.BOX)
    return [["#%02x%02x%02x" % small.getpixel((x, y)) for x in range(count)] for y in range(count)]


def set_alt(readme: str, image: str, alt: str) -> str:
    """Keep the numbers in the README's alt text current for screen readers."""
    image = image.replace(".svg", "-light.svg")
    updated, hits = re.subn(rf'(src="assets/{re.escape(image)}"[^>]*? alt=")[^"]*', lambda m: m[1] + html.escape(alt), readme)
    if hits != 1:
        raise ValueError(f"README.md should show assets/{image} once, found {hits}")
    return updated


def static_images() -> dict[str, str]:
    """Everything that only changes when this file is edited."""
    return {
        "linkedin.svg": draw.button("LINKEDIN", draw.CYAN, 270),
        "email.svg": draw.button("EMAIL", draw.PINK, 270),
        "leetcode.svg": draw.button("LEETCODE", draw.ORANGE, 270),
        "field.svg": draw.main_field("DATA ENGINEERING", (
            "ETL AND ELT PIPELINES", "DATA LAKES AND WAREHOUSES", "DATA QUALITY CHECKS")),
        "skills-languages.svg": draw.skills("LANGUAGES", draw.RED, (
            "PYTHON", "SQL", "C++", "TYPESCRIPT", "RUST", "JAVASCRIPT")),
        "skills-data.svg": draw.skills("DATA + CLOUD", draw.CYAN, (
            "AWS", "POSTGRESQL", "DUCKDB", "PANDAS", "POWER BI", "DOCKER")),
        "skills-apps.svg": draw.skills("APPS + ML", draw.PINK, (
            "FASTAPI", "REACT", "NEXT.JS", "SCIKIT-LEARN", "XGBOOST", "SHAP")),
        "project-f1-cloud.svg": draw.project(
            "F1 CLOUD ANALYTICS", "Serverless Formula 1 pipeline on AWS. The whole 2025 season, 24 races, "
            "from raw files to a live web app.", "S3 LAMBDA DYNAMODB DUCKDB REACT", draw.RED, draw.WIDE),
        "project-chronos.svg": draw.project(
            "CHRONOS", "A tiny clock painted straight onto the Windows desktop. No window, about 12 MB of memory.",
            "RUST EGUI WINDOWS", draw.CYAN, draw.WIDE),
        "project-careconnect.svg": draw.project(
            "CARECONNECT", "Healthcare platform with an explainable ML model for emergency triage.",
            "NEXT.JS FASTAPI SUPABASE XGBOOST", draw.PINK),
        "project-f1-telemetry.svg": draw.project(
            "F1 TELEMETRY", "Race telemetry into a PostgreSQL warehouse with quality checks and Power BI.",
            "PYTHON FASTF1 SQL POWER BI", draw.ORANGE),
        "project-agents.svg": draw.project(
            "CLAUDE AGENTS", "Starter kit that runs 12 specialist AI agents, with a live factory floor dashboard.",
            "PYTHON NODE.JS DOCKER", draw.CYAN),
        "project-fortyguard.svg": draw.project(
            "FORTYGUARD EVAL", "Test harness for a temperature API: data quality, limits and error handling.",
            "PYTHON REST MCP", draw.RED),
        "play-live.svg": draw.button("PLAY LIVE", draw.YELLOW, draw.HALF),
        "f1-code.svg": draw.button("SOURCE CODE", draw.RED, draw.HALF),
        "download.svg": draw.button("DOWNLOAD", draw.YELLOW, draw.HALF),
        "chronos-code.svg": draw.button("SOURCE CODE", draw.CYAN, draw.HALF),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    year = datetime.now(timezone.utc).year
    contributions = parse_contributions(fetch(f"https://github.com/users/{GITHUB_USER}/contributions").decode())
    reply = json.loads(fetch(f"{LEETCODE}/graphql", {
        "query": QUERY, "variables": {"u": LEETCODE_USER, "y1": year - 1, "y2": year}}))
    user = (reply.get("data") or {}).get("matchedUser")
    if not user:
        raise ValueError(f"LeetCode returned no profile: {reply.get('errors')}")
    solved, submissions = parse_solved(user), parse_submissions(user)
    # Both charts cover the same days, so they line up.
    practice = {day: submissions.get(day, 0) for day in contributions}
    badges = pick_badges(user["badges"])
    total, active = sum(contributions.values()), sum(1 for count in practice.values() if count)

    images = static_images() | {
        "header.svg": draw.header(
            "VINAYAK SAXENA", ('"Sometimes you gotta run', 'before you can walk."'),
            "-But my pipelines crawl under the ground.",
            pixelate(fetch(f"https://github.com/{GITHUB_USER}.png?size=460"))),
        "score-difficulty.svg": draw.difficulty(solved["easy"], solved["medium"], solved["hard"]),
        "score-types.svg": draw.kinds(solved["coding"], solved["database"]),
        "badges.svg": draw.badges([(badge_label(b), badge_image(b)) for b in badges]),
        "activity-github.svg": draw.activity(
            "GITHUB TIMELINE", f"{total} CONTRIBUTIONS", contributions, draw.YELLOW),
        "activity-leetcode.svg": draw.activity("LEETCODE ACTIVITY", f"{active} ACTIVE DAYS", practice, draw.ORANGE),
    }
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    for image, alt in {
        "score-difficulty.svg": "LeetCode: {all} solved. {easy} easy, {medium} medium, {hard} hard.".format(**solved),
        "score-types.svg": "LeetCode problem types: {coding} coding, {database} database.".format(**solved),
        "badges.svg": "LeetCode badges: " + ", ".join(badge_label(b).title() for b in badges),
        "activity-github.svg": f"GitHub timeline: {total} contributions in the last year.",
        "activity-leetcode.svg": f"LeetCode activity: {active} active days in the last year.",
    }.items():
        readme = set_alt(readme, image, alt)

    # In page order, so the reflection travels down the page.
    order = [f"{name}.svg" for name in re.findall(r"assets/([\w-]+)-light\.svg", readme)]
    for i, name in enumerate(sorted(images, key=order.index)):
        for theme in draw.THEMES:
            (draw.ASSETS / name.replace(".svg", f"-{theme}.svg")).write_text(
                draw.themed(images[name], theme, 3 + i * .35), encoding="utf-8", newline="\n")
    readme_path.write_text(readme, encoding="utf-8", newline="\n")
    log.info("Solved %s | contributions %d | LeetCode days %d | badges %d | images %d, in each theme",
             solved, total, active, len(badges), len(images))


if __name__ == "__main__":
    main()
