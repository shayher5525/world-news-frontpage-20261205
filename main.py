"""Deterministic 1024x1024 newspaper front-page renderer for 5 December 2026 world news."""

import math
import os
import struct
import zlib

# =============================================================================
# CENTRALIZED NEWS DATA (Edit here to update headlines/subtitles for v2+)
# =============================================================================
EDITION_META = {
    "badge_left": "CONSOLE // ED.2026-12-05",
    "badge_right": "WORLD PRESS WIRE // 07 ITEMS",
    "masthead_title": "THE WORLD IN ONE DAY",
    "masthead_subtitle": "DECEMBER 5, 2026 · WORLD NEWS IN ONE IMAGE",
}

STORIES = [
    {
        "tag": "GEOPOLITICS",
        "wire_id": "WIRE 01",
        "title": "F-16 DOWN OVER HORMUZ",
        "subtitle": "Pilot rescued by drone boat after jet crashes in strait",
        "icon": "hormuz_jet",
    },
    {
        "tag": "DIPLOMACY",
        "wire_id": "WIRE 02",
        "title": "PUTIN TO SKIP FLORIDA G20",
        "subtitle": "Russia to send top official instead, Trump says",
        "icon": "empty_seat",
    },
    {
        "tag": "DISASTER",
        "wire_id": "WIRE 03",
        "title": "5 DEAD AT RUSSIAN NUCLEAR CENTRE",
        "subtitle": "Fire at Sarov research site, officials say no radiation leak",
        "icon": "flame_alert",
    },
    {
        "tag": "TECH",
        "wire_id": "WIRE 04",
        "title": "NVIDIA ADMITS CONTROL FAILURES",
        "subtitle": "Trump defends Huang as risks mount",
        "icon": "chip_alert",
    },
]

TICKER_ITEMS = [
    "LAGARDE TO CHAIR WORLD ECONOMIC FORUM",
    "GAZA FLOODS RAISE HEALTH RISKS IN TENT CAMPS",
    "2,000-YEAR-OLD ROMAN MARVEL REOPENS",
]

# =============================================================================
# COLOR PALETTE (Warm newspaper sheet + Y2K Console chassis & signal accents)
# =============================================================================
C_CHASSIS_DARK = (26, 30, 42)
C_CHASSIS_MID = (54, 62, 86)
C_CHASSIS_LIGHT = (108, 118, 148)
C_PAPER_BG = (244, 239, 226)      # Warm off-white newsprint
C_CARD_BG = (250, 247, 238)       # Crisp raised story panel paper
C_CARD_SHADOW = (190, 182, 164)   # Hard offset drop shadow
C_BEVEL_LIGHT = (255, 253, 248)
C_BEVEL_DARK = (176, 168, 150)
C_INK = (18, 20, 26)
C_INK_MUTED = (72, 78, 94)
C_RULE_HEAVY = (20, 22, 28)
C_RULE_THIN = (158, 152, 138)
C_RED_TAG = (198, 36, 32)
C_RED_TAG_DARK = (132, 20, 18)
C_SIGNAL_AMBER = (245, 166, 35)
C_TICKER_BG = (18, 22, 32)
C_TICKER_SCAN = (25, 31, 45)
C_WHITE = (248, 249, 252)
C_CYAN = (72, 198, 228)
C_CYAN_LIGHT = (165, 232, 248)
C_GOLD = (248, 196, 64)
C_SLATE = (92, 106, 136)

# =============================================================================
# EMBEDDED 5x7 BITMAP FONT (Pure stdlib, zero external font dependencies)
# =============================================================================
FONT_5X7 = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", "..##.", "..#..", ".#..."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "—": [".....", ".....", "#####", "#####", ".....", ".....", "....."],
    "–": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "·": [".....", ".....", ".....", "..##.", "..##.", ".....", "....."],
    ":": [".....", "..##.", "..##.", ".....", "..##.", "..##.", "....."],
    ";": [".....", "..##.", "..##.", ".....", "..##.", "..#..", ".#..."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "&": [".##..", "#..#.", "#.#..", ".##..", "#.#.#", "#..#.", ".##.#"],
}

CHAR_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": "'",
    "\u201d": "'",
    "\u2022": "·",
}


class Canvas:
    """Fast RGB24 pixel buffer with geometric primitives and bitmap text."""

    def __init__(self, width: int, height: int, bg: tuple[int, int, int]) -> None:
        self.w = width
        self.h = height
        self.buf = bytearray(bytes(bg) * (width * height))

    def set_px(self, x: int, y: int, col: tuple[int, int, int]) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = col[0]
            self.buf[i + 1] = col[1]
            self.buf[i + 2] = col[2]

    def fill_rect(self, x: int, y: int, w: int, h: int, col: tuple[int, int, int]) -> None:
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(col) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            start = yy * stride + x0 * 3
            self.buf[start : start + len(row)] = row

    def stroke_rect(self, x: int, y: int, w: int, h: int, t: int, col: tuple[int, int, int]) -> None:
        self.fill_rect(x, y, w, t, col)
        self.fill_rect(x, y + h - t, w, t, col)
        self.fill_rect(x, y, t, h, col)
        self.fill_rect(x + w - t, y, t, h, col)

    def fill_circle(self, cx: int, cy: int, r: int, col: tuple[int, int, int]) -> None:
        r2 = r * r
        for dy in range(-r, r + 1):
            dx = int(math.isqrt(max(0, r2 - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, col)

    def stroke_circle(self, cx: int, cy: int, r: int, t: int, col: tuple[int, int, int]) -> None:
        r_out2 = r * r
        r_in = max(0, r - t)
        r_in2 = r_in * r_in
        for dy in range(-r, r + 1):
            yy = cy + dy
            if not (0 <= yy < self.h):
                continue
            dy2 = dy * dy
            for dx in range(-r, r + 1):
                d2 = dx * dx + dy2
                if r_in2 <= d2 <= r_out2:
                    self.set_px(cx + dx, yy, col)

    def draw_line(self, x0: int, y0: int, x1: int, y1: int, t: int, col: tuple[int, int, int]) -> None:
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = max(0, (t - 1) // 2)
        for s in range(steps + 1):
            px = round(x0 + dx * s / steps)
            py = round(y0 + dy * s / steps)
            if r == 0:
                self.set_px(px, py, col)
            else:
                self.fill_rect(px - r, py - r, t, t, col)

    def fill_poly(self, pts: list[tuple[int, int]], col: tuple[int, int, int]) -> None:
        if len(pts) < 3:
            return
        min_y = max(0, min(p[1] for p in pts))
        max_y = min(self.h - 1, max(p[1] for p in pts))
        n = len(pts)
        for y in range(min_y, max_y + 1):
            xs: list[float] = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if min(y1, y2) <= y < max(y1, y2):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                x_start = int(math.ceil(xs[i] - 0.5))
                x_end = int(math.floor(xs[i + 1] + 0.5))
                if x_end >= x_start:
                    self.fill_rect(x_start, y, x_end - x_start + 1, 1, col)

    def fill_cut_rect(self, x: int, y: int, w: int, h: int, cut: int, col: tuple[int, int, int]) -> None:
        pts = [
            (x, y),
            (x + w - 1 - cut, y),
            (x + w - 1, y + cut),
            (x + w - 1, y + h - 1),
            (x, y + h - 1),
        ]
        self.fill_poly(pts, col)

    def draw_bevel_cut_panel(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        cut: int,
        bg: tuple[int, int, int],
        border: tuple[int, int, int],
        hi: tuple[int, int, int],
        lo: tuple[int, int, int],
        shadow: tuple[int, int, int],
    ) -> None:
        # Hard offset shadow
        self.fill_cut_rect(x + 4, y + 4, w, h, cut, shadow)
        # Outer dark border
        self.fill_cut_rect(x, y, w, h, cut, border)
        # Inner surface
        self.fill_cut_rect(x + 2, y + 2, w - 4, h - 4, max(0, cut - 1), bg)
        # Raised bevel highlights (top + left) & shadows (bottom + right)
        self.fill_rect(x + 2, y + 2, w - 4 - cut, 2, hi)
        self.fill_rect(x + 2, y + 2, 2, h - 4, hi)
        self.fill_rect(x + 2, y + h - 4, w - 4, 2, lo)
        self.fill_rect(x + w - 4, y + 2 + cut, 2, h - 4 - cut, lo)
        self.draw_line(x + w - 2 - cut, y + 2, x + w - 2, y + 2 + cut, 2, border)

    def write_png(self, path: str) -> None:
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            start = y * stride
            raw.extend(self.buf[start : start + stride])

        def chunk(tag: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        idat = zlib.compress(bytes(raw), 9)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        os.chmod(path, 0o644)


def normalize_text(text: str) -> str:
    out = []
    for ch in text.upper():
        ch = CHAR_MAP.get(ch, ch)
        if ch not in FONT_5X7:
            raise ValueError(f"Unsupported character {ch!r} in {text!r}")
        out.append(ch)
    return "".join(out)


def text_width(text: str, scale: int, gap: int) -> int:
    if not text:
        return 0
    return len(text) * (5 * scale + gap) - gap


def draw_text(
    canvas: Canvas,
    x: int,
    y: int,
    text: str,
    scale: int,
    gap: int,
    col: tuple[int, int, int],
    shadow: tuple[int, int, int] = None,
    shadow_offset: tuple[int, int] = (2, 2),
) -> None:
    s = normalize_text(text)
    cx = x
    for ch in s:
        glyph = FONT_5X7[ch]
        for row_idx, row in enumerate(glyph):
            for col_idx, px in enumerate(row):
                if px == "#":
                    if shadow is not None:
                        canvas.fill_rect(
                            cx + col_idx * scale + shadow_offset[0],
                            y + row_idx * scale + shadow_offset[1],
                            scale,
                            scale,
                            shadow,
                        )
                    canvas.fill_rect(cx + col_idx * scale, y + row_idx * scale, scale, scale, col)
        cx += 5 * scale + gap


def wrap_text(text: str, max_width: int, scale: int, gap: int) -> list[str]:
    words = normalize_text(text).split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = w if not cur else f"{cur} {w}"
        if text_width(cand, scale, gap) <= max_width:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# =============================================================================
# MINIMALIST GEOMETRIC ICONS (Rectangles, Circles, Polygons, Lines)
# =============================================================================
def draw_icon_hormuz_jet(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    # Dark ocean radar viewport
    c.fill_rect(x, y, w, h, (20, 32, 52))
    c.stroke_rect(x, y, w, h, 2, C_CHASSIS_DARK)
    for gx in range(x + 48, x + w, 54):
        c.fill_rect(gx, y + 2, 1, h - 4, (32, 48, 74))
    for gy in (y + 30, y + 60):
        c.fill_rect(x + 2, gy, w - 4, 1, (32, 48, 74))
    # Alert target circle around crash trajectory
    c.stroke_circle(x + 145, y + 35, 24, 2, C_RED_TAG)
    c.stroke_circle(x + 145, y + 35, 13, 1, C_SIGNAL_AMBER)
    # Stylized downward-angled fighter jet silhouette
    c.fill_poly([(x + 104, y + 18), (x + 178, y + 43), (x + 152, y + 47), (x + 120, y + 31)], C_WHITE)
    c.fill_poly([(x + 122, y + 24), (x + 144, y + 10), (x + 150, y + 31)], C_CHASSIS_LIGHT)
    c.fill_poly([(x + 114, y + 20), (x + 102, y + 9), (x + 122, y + 16)], C_SIGNAL_AMBER)
    for k in range(4):
        c.fill_rect(x + 74 - k * 14, y + 15 - k * 3, 9, 4, C_RED_TAG)
    # Drone rescue boat on wave
    c.fill_poly([(x + 292, y + 54), (x + 364, y + 54), (x + 354, y + 65), (x + 300, y + 65)], C_SIGNAL_AMBER)
    c.fill_rect(x + 318, y + 44, 20, 10, C_WHITE)
    c.fill_rect(x + 327, y + 35, 3, 9, C_CYAN)
    c.fill_circle(x + 328, y + 33, 3, C_RED_TAG)
    # Geometric sea waves across bottom
    for row_i, (wy, col) in enumerate(((y + 66, C_CYAN), (y + 78, C_CYAN_LIGHT))):
        pts = []
        step = 24
        for idx in range((w - 16) // step + 1):
            px = x + 8 + idx * step
            py = wy + (-5 if idx % 2 == row_i % 2 else 5)
            pts.append((px, py))
        for i in range(len(pts) - 1):
            c.draw_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 4, col)


def draw_icon_empty_seat(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    c.fill_rect(x, y, w, h, (24, 30, 46))
    c.stroke_rect(x, y, w, h, 2, C_CHASSIS_DARK)
    # Round summit table shifted slightly left; large vacant seat clearly separated on right
    tx, ty = x + 165, y + h // 2
    c.fill_circle(tx, ty, 24, C_SLATE)
    c.stroke_circle(tx, ty, 24, 3, C_WHITE)
    c.fill_circle(tx, ty, 11, (36, 46, 70))
    # Occupied seats around top, left, bottom of table
    for sx, sy in ((tx - 40, ty - 14), (tx - 40, ty + 14), (tx, ty - 35), (tx, ty + 35), (tx + 36, ty - 20)):
        c.fill_rect(sx - 8, sy - 6, 16, 12, C_CYAN_LIGHT)
        c.stroke_rect(sx - 8, sy - 6, 16, 12, 2, C_CHASSIS_DARK)
    # Prominent vacant seat highlighted on right with amber frame + red X
    vx, vy = x + 315, y + h // 2
    c.draw_line(tx + 28, ty, vx - 28, vy, 2, C_SLATE)
    c.fill_rect(vx - 22, vy - 18, 44, 36, (48, 24, 28))
    c.stroke_rect(vx - 22, vy - 18, 44, 36, 3, C_SIGNAL_AMBER)
    c.draw_line(vx - 11, vy - 9, vx + 11, vy + 9, 3, C_RED_TAG)
    c.draw_line(vx - 11, vy + 9, vx + 11, vy - 9, 3, C_RED_TAG)
    draw_text(c, vx - 22, vy + 24, "VACANT", 1, 2, C_SIGNAL_AMBER)


def draw_icon_flame_alert(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    c.fill_rect(x, y, w, h, (34, 24, 26))
    c.stroke_rect(x, y, w, h, 2, C_CHASSIS_DARK)
    # Diagonal hazard stripes flanking the warning triangle
    for side_x in (x + 22, x + w - 122):
        for i in range(4):
            sx = side_x + i * 24
            c.fill_poly([(sx, y + 74), (sx + 12, y + 74), (sx + 24, y + 18), (sx + 12, y + 18)], (72, 52, 24))
    cx = x + w // 2
    # Bold warning triangle
    c.fill_poly([(cx, y + 8), (cx - 48, y + 84), (cx + 48, y + 84)], C_SIGNAL_AMBER)
    c.fill_poly([(cx, y + 19), (cx - 36, y + 76), (cx + 36, y + 76)], (34, 24, 26))
    # Geometric flame inside triangle
    c.fill_poly([(cx, y + 30), (cx - 17, y + 66), (cx, y + 73), (cx + 17, y + 66)], C_RED_TAG)
    c.fill_poly([(cx, y + 43), (cx - 8, y + 67), (cx, y + 71), (cx + 8, y + 67)], C_GOLD)


def draw_icon_chip_alert(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    c.fill_rect(x, y, w, h, (18, 28, 40))
    c.stroke_rect(x, y, w, h, 2, C_CHASSIS_DARK)
    cx, cy = x + w // 2, y + h // 2
    for dy in (-20, 0, 20):
        c.fill_rect(x + 28, cy + dy - 1, 130, 3, (46, 76, 104))
        c.fill_circle(x + 28, cy + dy, 4, C_CYAN)
        c.fill_rect(cx + 58, cy + dy - 1, 130, 3, (46, 76, 104))
        c.fill_circle(x + w - 28, cy + dy, 4, C_SIGNAL_AMBER)
    for px in range(cx - 26, cx + 28, 12):
        c.fill_rect(px, cy - 38, 6, 9, C_GOLD)
        c.fill_rect(px, cy + 29, 6, 9, C_GOLD)
    for py in range(cy - 20, cy + 22, 13):
        c.fill_rect(cx - 42, py, 9, 6, C_GOLD)
        c.fill_rect(cx + 33, py, 9, 6, C_GOLD)
    c.fill_rect(cx - 32, cy - 29, 64, 58, C_CHASSIS_MID)
    c.stroke_rect(cx - 32, cy - 29, 64, 58, 3, C_WHITE)
    c.fill_rect(cx - 17, cy - 16, 34, 32, C_CHASSIS_DARK)
    c.stroke_rect(cx - 17, cy - 16, 34, 32, 2, C_CYAN)
    c.fill_circle(cx, cy, 8, C_RED_TAG)
    c.draw_line(cx - 13, cy + 13, cx + 13, cy - 13, 3, C_SIGNAL_AMBER)


ICONS = {
    "hormuz_jet": draw_icon_hormuz_jet,
    "empty_seat": draw_icon_empty_seat,
    "flame_alert": draw_icon_flame_alert,
    "chip_alert": draw_icon_chip_alert,
}


def render_frontpage(out_path: str) -> None:
    c = Canvas(1024, 1024, C_CHASSIS_DARK)

    # Outer Y2K console chassis bezel + hardware corner rivets
    c.fill_rect(6, 6, 1012, 1012, C_CHASSIS_MID)
    c.fill_rect(8, 8, 1008, 2, C_CHASSIS_LIGHT)
    c.fill_rect(8, 8, 2, 1008, C_CHASSIS_LIGHT)
    c.fill_rect(14, 14, 996, 996, C_PAPER_BG)
    c.stroke_rect(14, 14, 996, 996, 2, C_RULE_HEAVY)

    for rx, ry in ((24, 24), (998, 24), (24, 998), (998, 998)):
        c.fill_circle(rx, ry, 4, C_CHASSIS_MID)
        c.set_px(rx - 1, ry - 1, C_WHITE)

    # -------------------------------------------------------------------------
    # TOP MASTHEAD AREA (y = 26 .. 176)
    # -------------------------------------------------------------------------
    # Top thick black rule
    c.fill_rect(32, 28, 960, 8, C_RULE_HEAVY)

    # Hardware status bar under top rule
    c.fill_rect(32, 40, 960, 22, (232, 225, 208))
    c.fill_circle(44, 51, 4, C_RED_TAG)
    draw_text(c, 56, 44, EDITION_META["badge_left"], 2, 2, C_INK_MUTED)
    bw = text_width(EDITION_META["badge_right"], 2, 2)
    draw_text(c, 982 - bw, 44, EDITION_META["badge_right"], 2, 2, C_INK_MUTED)
    c.fill_circle(982 - bw - 14, 51, 4, C_SIGNAL_AMBER)

    # Masthead Title: THE WORLD IN ONE DAY (21 chars -> 21*(35+7)-7 = 875px at scale=7)
    title = EDITION_META["masthead_title"]
    tw = text_width(title, 7, 7)
    tx = (1024 - tw) // 2
    draw_text(c, tx, 72, title, 7, 7, C_INK, shadow=C_CARD_SHADOW, shadow_offset=(3, 3))

    # Masthead Subtitle: DECEMBER 5, 2026 · WORLD NEWS IN ONE IMAGE
    sub = EDITION_META["masthead_subtitle"]
    sw = text_width(sub, 3, 3)
    sx = (1024 - sw) // 2
    draw_text(c, sx, 134, sub, 3, 3, C_RED_TAG)

    # Bottom thick black rule
    c.fill_rect(32, 166, 960, 8, C_RULE_HEAVY)

    # -------------------------------------------------------------------------
    # MIDDLE 2x2 STORY PANELS (y = 186 .. 846)
    # -------------------------------------------------------------------------
    positions = [
        (32, 186),
        (522, 186),
        (32, 524),
        (522, 524),
    ]
    card_w = 470
    card_h = 322

    for story, (cx, cy) in zip(STORIES, positions):
        c.draw_bevel_cut_panel(
            cx,
            cy,
            card_w,
            card_h,
            cut=18,
            bg=C_CARD_BG,
            border=C_INK,
            hi=C_BEVEL_LIGHT,
            lo=C_BEVEL_DARK,
            shadow=C_CARD_SHADOW,
        )

        pad = 18
        inner_x = cx + pad
        inner_w = card_w - pad * 2  # 434 px

        # Red tag badge + wire id
        tag = story["tag"]
        tag_w = text_width(tag, 2, 2) + 28
        c.fill_rect(inner_x, cy + 14, tag_w, 26, C_RED_TAG)
        c.stroke_rect(inner_x, cy + 14, tag_w, 26, 2, C_RED_TAG_DARK)
        c.fill_circle(inner_x + 11, cy + 27, 3, C_SIGNAL_AMBER)
        draw_text(c, inner_x + 20, cy + 20, tag, 2, 2, C_WHITE)

        wire_w = text_width(story["wire_id"], 2, 2)
        draw_text(c, cx + card_w - pad - 14 - wire_w, cy + 20, story["wire_id"], 2, 2, C_INK_MUTED)
        c.fill_rect(inner_x, cy + 45, inner_w, 2, C_RULE_THIN)

        # Geometric Icon Viewport (434 x 92)
        icon_y = cy + 51
        icon_h = 92
        ICONS[story["icon"]](c, inner_x, icon_y, inner_w, icon_h)

        # Bold Headline (scale 4 -> 20x28 px, max 2 lines)
        h_scale = 4
        h_gap = 4
        h_lines = wrap_text(story["title"], inner_w, h_scale, h_gap)
        if len(h_lines) > 2:
            h_scale = 3
            h_gap = 3
            h_lines = wrap_text(story["title"], inner_w, h_scale, h_gap)
        hy = icon_y + icon_h + 11
        for line in h_lines[:2]:
            draw_text(c, inner_x, hy, line, h_scale, h_gap, C_INK)
            hy += 7 * h_scale + 5

        # Subtitle (scale 3 -> 15x21 px if fits in <= 3 lines, else scale 2)
        s_scale = 3
        s_gap = 2
        s_lines = wrap_text(story["subtitle"], inner_w, s_scale, s_gap)
        if len(s_lines) > 3:
            s_scale = 2
            s_gap = 2
            s_lines = wrap_text(story["subtitle"], inner_w, s_scale, s_gap)
        sy = hy + 6
        for line in s_lines[:3]:
            draw_text(c, inner_x, sy, line, s_scale, s_gap, C_INK_MUTED)
            sy += 7 * s_scale + 4

    # -------------------------------------------------------------------------
    # BOTTOM DARK TICKER BAR (y = 862 .. 996, 2 lines white text on dark bg)
    # -------------------------------------------------------------------------
    tx0, ty0, tw0, th0 = 32, 862, 960, 134
    c.fill_rect(tx0 + 4, ty0 + 4, tw0, th0, C_CARD_SHADOW)
    c.fill_rect(tx0, ty0, tw0, th0, C_TICKER_BG)
    c.stroke_rect(tx0, ty0, tw0, th0, 2, C_INK)
    # Subtle console scanlines
    for sy in range(ty0 + 36, ty0 + th0 - 4, 4):
        c.fill_rect(tx0 + 2, sy, tw0 - 4, 1, C_TICKER_SCAN)

    # Top control strip of ticker bar
    c.fill_rect(tx0 + 2, ty0 + 2, tw0 - 4, 28, (32, 39, 58))
    c.fill_rect(tx0 + 2, ty0 + 30, tw0 - 4, 2, C_SIGNAL_AMBER)
    c.fill_circle(tx0 + 18, ty0 + 16, 4, C_RED_TAG)
    draw_text(c, tx0 + 30, ty0 + 9, "LIVE WORLD BRIEFING // ADDITIONAL HEADLINES", 2, 2, C_SIGNAL_AMBER)

    ticker_text = " / ".join(TICKER_ITEMS)
    ticker_lines = wrap_text(ticker_text, tw0 - 36, 2, 2)
    ly = ty0 + 56
    for line in ticker_lines[:2]:
        # Highlight "/" separators in warm amber
        cx_line = tx0 + 18
        parts = line.split(" / ")
        for idx, part in enumerate(parts):
            draw_text(c, cx_line, ly, part, 2, 2, C_WHITE)
            cx_line += text_width(part, 2, 2)
            if idx < len(parts) - 1:
                sep = " / "
                draw_text(c, cx_line, ly, sep, 2, 2, C_SIGNAL_AMBER)
                cx_line += text_width(sep, 2, 2) + 2
        ly += 34

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    c.write_png(out_path)


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    render_frontpage(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
