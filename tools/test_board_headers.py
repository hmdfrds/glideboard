"""Challenge the Market header checks with small changes to saved native captures."""

from pathlib import Path
import unittest

from board_fixture import rgba_rows
from check_board_headers import check


PICTURES = Path(__file__).resolve().parents[1] / "docs/design/pictures"
VIEWS = ("dark", "light", "dark-focus", "light-focus")


class MarketHeadings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = {}
        for name in (*VIEWS, "before-dark"):
            image = PICTURES / f"market-{name}.png"
            cls.originals[name] = tuple(bytes(row) for row in rgba_rows(image, (480, 128)))

    def copy_view(self, name):
        # PNG filters can reuse the previous scanline. Give each row its own buffer.
        return [bytearray(row) for row in self.originals[name]]

    def title(self, rows, offset=0):
        """Find the ink against the flat interior of Sales or Stock, 244 pixels apart."""
        sample = 4 * (150 + offset)
        ground = rows[33][sample:sample + 3]
        ink = [(y, 4*x) for y in range(23, 46) for x in range(47 + offset, 103 + offset)
               if rows[y][4*x:4*x + 3] != ground]
        self.assertGreater(len(ink), 1)
        return ground, ink

    def reject(self, name, rows):
        # No previous frame here. A change outside Sales could otherwise be
        # rejected by the comparison alone, hiding a weak visibility test.
        with self.assertRaises((AssertionError, ValueError)):
            check(name + ".png", rows, None)

    def test_original_views_and_previous_dark(self):
        for name in VIEWS:
            with self.subTest(view=name):
                check(name + ".png", self.copy_view(name), None)
        check("dark.png", self.copy_view("dark"), self.copy_view("before-dark"))

    def test_faint_sales(self):
        rows = self.copy_view("dark")
        _, ink = self.title(rows)
        # #6a6a6a on #232323 still clears a 70-level peak difference.
        for y, i in ink:
            rows[y][i:i + 3] = b"\x6a\x6a\x6a"
        self.reject("dark", rows)

    def test_one_bright_pixel_cannot_stand_in_for_sales(self):
        rows = self.copy_view("dark")
        ground, ink = self.title(rows)
        for y, i in ink:
            rows[y][i:i + 3] = ground
        y, i = ink[len(ink) // 2]
        rows[y][i:i + 3] = b"\xff\xff\xff"
        self.reject("dark", rows)

    def test_plain_capture_reused_for_stock_focus(self):
        for theme in ("dark", "light"):
            with self.subTest(theme=theme):
                self.reject(theme + "-focus", self.copy_view(theme))

    def test_stock_title_removed(self):
        for name in VIEWS:
            with self.subTest(view=name):
                rows = self.copy_view(name)
                ground, ink = self.title(rows, offset=244)
                for y, i in ink:
                    rows[y][i:i + 3] = ground
                self.reject(name, rows)

    def test_invisible_sales_despite_unchanged_rgb(self):
        rows = self.copy_view("dark")
        _, ink = self.title(rows)
        for y, i in ink:
            rows[y][i + 3] = 0
        self.reject("dark", rows)

    def test_missing_alpha_channel(self):
        rows = self.copy_view("dark")
        for row in rows:
            del row[3::4]
        self.reject("dark", rows)


if __name__ == "__main__":
    unittest.main()
