"""Self-check for the counting. Run: python -m unittest"""
import io
import re
import unittest
from datetime import date, timedelta
from xml.dom.minidom import parseString

from PIL import Image

import build
import draw


def user(all_: int, easy: int, medium: int, hard: int, database: int) -> dict:
    rows = zip(("All", "Easy", "Medium", "Hard"), (all_, easy, medium, hard))
    return {"submitStatsGlobal": {"acSubmissionNum": [{"difficulty": d, "count": c} for d, c in rows]},
            "tagProblemCounts": {"advanced": [], "intermediate": [{"tagSlug": "database", "problemsSolved": database}]}}


def page(days: int, broken: bool = False) -> str:
    start, tips = date(2026, 1, 1), ("No contributions on", "1 contribution on", "1,234 contributions on")
    return "".join(
        f'<td id="d{i}" data-date="{start + timedelta(i)}"></td>'
        f'<tool-tip for="d{i}">{"changed" if broken else tips[i % 3]} x</tool-tip>' for i in range(days))


class BuildTest(unittest.TestCase):
    def test_solved(self):
        solved = build.parse_solved(user(320, 121, 149, 50, 42))
        self.assertEqual((solved["coding"], solved["database"]), (278, 42))
        for bad in (user(0, 0, 0, 0, 0), user(10, 1, 1, 1, 0), user(3, 1, 1, 1, 4)):
            with self.assertRaises(ValueError):
                build.parse_solved(bad)

    def test_contributions(self):
        counts = list(build.parse_contributions(page(366)).values())
        self.assertEqual(counts[:3], [0, 1, 1234])
        for bad in (page(0), page(30), page(366, broken=True)):
            with self.assertRaises(ValueError):
                build.parse_contributions(bad)

    def test_badges(self):
        def badge(name, day, category):
            return {"shortName": name, "creationDate": day, "category": category}
        monthly = [badge(f"{m} Badge", f"2026-{n:02}-28", "DCC") for n, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May"), 1)]
        picked = build.pick_badges([badge("50 Days Badge 2026", "2026-08-08", "ANNUAL"),
                                    badge("100 Days Badge 2026", "2026-10-02", "ANNUAL"), *monthly])
        self.assertEqual([build.badge_label(b) for b in picked],
                         ["100 DAYS 2026", "MAY 2026", "APR 2026", "MAR 2026", "FEB 2026"][:5])

    def test_badge_host(self):
        with self.assertRaises(ValueError):
            build.badge_image({"medal": {"slug": "x"}, "icon": "https://leetcode.com.evil.test/a.png"})

    def test_portrait(self):
        # A wide picture: red edges are cropped away, the middle square is half black, half white.
        wide = Image.new("RGB", (400, 200), "red")
        wide.paste("black", (100, 0, 200, 200))
        wide.paste("white", (200, 0, 300, 200))
        file = io.BytesIO()
        wide.save(file, "PNG")
        pixels = build.pixelate(file.getvalue(), 10)
        self.assertEqual(pixels, [["#000000"] * 5 + ["#ffffff"] * 5] * 10)
        parseString(draw.themed(draw.header("A B", ("C", "D"), "E", pixels), "dark"))

    def test_images_are_valid_xml(self):
        for name, content in build.static_images().items():
            for theme in draw.THEMES:
                with self.subTest(name, theme=theme):
                    image = draw.themed(content, theme)
                    parseString(image)
                    # A colour that a theme forgot would silently turn black.
                    used, given = (set(re.findall(p, image)) for p in (r"var\((--[\w-]+)\)", r"(--[\w-]+):"))
                    self.assertEqual(used - given - {"--x", "--y", "--r"}, set())  # those place portrait pixels
        parseString(draw.activity("<T>", "&", {date(2026, 1, 1) + timedelta(i): i for i in range(366)}, "#fff"))
        parseString(draw.difficulty(1, 0, 0))


if __name__ == "__main__":
    unittest.main()
