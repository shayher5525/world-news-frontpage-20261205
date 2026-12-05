"""Deterministic 1024x1024 world-news command-console renderer (v2) for 5 December 2026."""

import math
import os
import struct
import zlib

# =============================================================================
# CENTRALIZED NEWS DATA (Edit here to update headlines/subtitles)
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
        "stamp": "BREAKING",
        "wire": "WIRE 01 · 05 DEC · HORMUZ",
        "title": "F-16 DOWN OVER HORMUZ",
        "subtitle": "Pilot rescued by drone boat after jet crashes in strait",
        "poster": "hormuz_radar",
        "theme": "dark",
    },
    {
        "tag": "DIPLOMACY",
        "stamp": "WATCH",
        "wire": "WIRE 02 · 05 DEC · FLORIDA",
        "title": "PUTIN TO SKIP FLORIDA G20",
        "subtitle": "Russia to send top official instead, Trump says",
        "poster": "g20_table",
        "theme": "light",
    },
    {
        "tag": "DISASTER",
        "stamp": "ALERT",
        "wire": "WIRE 03 · 05 DEC · SAROV",
        "title": "5 DEAD AT RUSSIAN NUCLEAR CENTRE",
        "subtitle": "Fire at Sarov research site, officials say no radiation leak",
        "poster": "nuclear_hazard",
        "theme": "light",
    },
    {
        "tag": "TECH",
        "stamp": "FLASH",
        "wire": "WIRE 04 · 05 DEC · US / TECH",
        "title": "NVIDIA ADMITS CONTROL FAILURES",
        "subtitle": "Trump defends Huang as risks mount",
        "poster": "nvidia_chip",
        "theme": "dark",
    },
]

TICKER_ITEMS = [
    "LAGARDE TO CHAIR WORLD ECONOMIC FORUM",
    "GAZA FLOODS RAISE HEALTH RISKS IN TENT CAMPS",
    "2,000-YEAR-OLD ROMAN MARVEL REOPENS",
]

# =============================================================================
# DESIGN.MD (Y2K Console Interface) & NEWSPRINT CONSTANTS
# =============================================================================
CANVAS_SIZE = 1024
CHASSIS_PAD = 14
GRID_MARGIN = 32
GRID_GUTTER = 20
BEVEL_WIDTH = 2
HARD_SHADOW_OFFSET = (4, 4)
CUT_CORNER = 18

# Typography hierarchy (headlines keep scale=4 from v1; ticker enlarged to scale=3)
MASTHEAD_TITLE_SCALE = 7
MASTHEAD_TITLE_GAP = 7
MASTHEAD_SUB_SCALE = 3
MASTHEAD_SUB_GAP = 3
POSTER_TITLE_SCALE = 4
POSTER_TITLE_GAP = 4
POSTER_SUB_SCALE = 3
POSTER_SUB_GAP = 1
TICKER_TEXT_SCALE = 3
TICKER_TEXT_GAP = 2

# Structural Palette (Cool Y2K console shell + dark control + warm newsprint sheet)
C_CHASSIS_DARK = (26, 30, 44)       # control-deep
C_CHASSIS_MID = (64, 74, 108)       # shell (cool blue-violet)
C_CHASSIS_LIGHT = (132, 144, 184)   # shell-light (pale lavender-blue)
C_CHROME_DARK = (46, 56, 92)        # chrome-dark
C_CONTROL_BG = (16, 22, 36)         # control (near-black blue)
C_CONTROL_INSET = (12, 18, 30)      # inset dark screen
C_CONTROL_LINE = (38, 54, 82)       # dark panel structural grid line
C_CONTROL_HI = (84, 98, 138)        # dark panel top/left bevel highlight
C_CONTROL_LO = (10, 14, 22)         # dark panel bottom/right bevel shadow

C_PAPER_BG = (244, 239, 226)        # Warm off-white newsprint
C_PAPER_MAP = (219, 212, 194)       # Subtle dot-matrix world map on masthead
C_CARD_BG = (250, 247, 238)         # Raised light story panel
C_CARD_INSET = (237, 231, 216)      # Inset light well
C_CARD_SHADOW = (188, 180, 162)     # Hard offset drop shadow
C_BEVEL_LIGHT = (255, 253, 248)
C_BEVEL_DARK = (176, 168, 150)

# Text & Rule Palette
C_INK = (18, 20, 26)
C_INK_MUTED = (70, 76, 92)
C_LIGHT_TEXT = (246, 248, 252)
C_LIGHT_MUTED = (188, 208, 228)
C_RULE_HEAVY = (20, 22, 28)
C_RULE_THIN = (158, 152, 138)

# Signal Palette (Limited to alerts, stamps, LEDs, active trajectories & separators)
C_RED_TAG = (204, 34, 30)
C_RED_TAG_DARK = (128, 18, 16)
C_SIGNAL_AMBER = (245, 166, 35)
C_SIGNAL_GOLD = (248, 204, 68)
C_TICKER_BG = (16, 20, 32)
C_TICKER_SCAN = (24, 31, 46)
C_WHITE = (248, 250, 252)
C_CYAN = (72, 198, 228)
C_CYAN_DIM = (40, 118, 146)
C_CYAN_LIGHT = (165, 232, 248)
C_RADAR_GREEN = (62, 196, 134)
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
    "◆": [".....", "..#..", ".###.", "#####", ".###.", "..#..", "....."],
    "°": [".##..", "#..#.", ".##..", ".....", ".....", ".....", "....."],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
}

CHAR_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": "'",
    "\u201d": "'",
    "\u2022": "·",
}

# Minimalist 64x16 dot-matrix world map for masthead watermark
WORLD_DOT_MAP = [
    "..................####......###.................................",
    ".....######......######.....###........###############..........",
    "...##########.....####......##....##########################....",
    "..############...........#####..##############################..",
    "...###########..........#####################################...",
    "....#########..........####################################.....",
    ".....######............#######..#########################.##....",
    "......####..............#####....#######################........",
    ".......###..#..........#######....#########..##########.........",
    "........######........#########....######......#######..........",
    ".........######.......##########....####........###..##.........",
    "..........#####........########......##............###..........",
    "..........####..........######....................#####.........",
    "...........###...........####.....................######........",
    "...........##.............##.......................####.........",
    "................................................................",
]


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

    def blend_px(self, x: int, y: int, col: tuple[int, int, int], alpha: int) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            inv = 255 - alpha
            self.buf[i] = (self.buf[i] * inv + col[0] * alpha) // 255
            self.buf[i + 1] = (self.buf[i + 1] * inv + col[1] * alpha) // 255
            self.buf[i + 2] = (self.buf[i + 2] * inv + col[2] * alpha) // 255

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

    def stroke_circle(
        self,
        cx: int,
        cy: int,
        r: int,
        t: int,
        col: tuple[int, int, int],
        clip_rect: tuple[int, int, int, int] = None,
    ) -> None:
        r_out2 = r * r
        r_in = max(0, r - t)
        r_in2 = r_in * r_in
        min_x, min_y, max_x, max_y = 0, 0, self.w, self.h
        if clip_rect is not None:
            min_x = max(0, clip_rect[0])
            min_y = max(0, clip_rect[1])
            max_x = min(self.w, clip_rect[0] + clip_rect[2])
            max_y = min(self.h, clip_rect[1] + clip_rect[3])
        for dy in range(-r, r + 1):
            yy = cy + dy
            if not (min_y <= yy < max_y):
                continue
            dy2 = dy * dy
            for dx in range(-r, r + 1):
                xx = cx + dx
                if not (min_x <= xx < max_x):
                    continue
                d2 = dx * dx + dy2
                if r_in2 <= d2 <= r_out2:
                    self.set_px(xx, yy, col)

    def draw_dashed_circle(
        self,
        cx: int,
        cy: int,
        r: int,
        t: int,
        col: tuple[int, int, int],
        dash_deg: int = 18,
        gap_deg: int = 12,
        clip_rect: tuple[int, int, int, int] = None,
    ) -> None:
        r_out2 = r * r
        r_in = max(0, r - t)
        r_in2 = r_in * r_in
        period = dash_deg + gap_deg
        min_x, min_y, max_x, max_y = 0, 0, self.w, self.h
        if clip_rect is not None:
            min_x = max(0, clip_rect[0])
            min_y = max(0, clip_rect[1])
            max_x = min(self.w, clip_rect[0] + clip_rect[2])
            max_y = min(self.h, clip_rect[1] + clip_rect[3])
        for dy in range(-r, r + 1):
            yy = cy + dy
            if not (min_y <= yy < max_y):
                continue
            dy2 = dy * dy
            for dx in range(-r, r + 1):
                xx = cx + dx
                if not (min_x <= xx < max_x):
                    continue
                d2 = dx * dx + dy2
                if r_in2 <= d2 <= r_out2:
                    ang = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
                    if (ang % period) < dash_deg:
                        self.set_px(xx, yy, col)

    def fill_sector(
        self,
        cx: int,
        cy: int,
        r_in: int,
        r_out: int,
        deg0: float,
        deg1: float,
        col: tuple[int, int, int],
        alpha: int = 255,
        clip_rect: tuple[int, int, int, int] = None,
    ) -> None:
        r_out2 = r_out * r_out
        r_in2 = r_in * r_in
        a0 = deg0 % 360.0
        a1 = deg1 % 360.0
        min_x, min_y, max_x, max_y = 0, 0, self.w, self.h
        if clip_rect is not None:
            min_x = max(0, clip_rect[0])
            min_y = max(0, clip_rect[1])
            max_x = min(self.w, clip_rect[0] + clip_rect[2])
            max_y = min(self.h, clip_rect[1] + clip_rect[3])
        for dy in range(-r_out, r_out + 1):
            yy = cy + dy
            if not (min_y <= yy < max_y):
                continue
            dy2 = dy * dy
            for dx in range(-r_out, r_out + 1):
                xx = cx + dx
                if not (min_x <= xx < max_x):
                    continue
                d2 = dx * dx + dy2
                if r_in2 <= d2 <= r_out2:
                    ang = math.degrees(math.atan2(dy, dx)) % 360.0
                    in_arc = (a0 <= ang <= a1) if a0 <= a1 else (ang >= a0 or ang <= a1)
                    if in_arc:
                        if alpha >= 255:
                            self.set_px(xx, yy, col)
                        else:
                            self.blend_px(xx, yy, col, alpha)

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

    def draw_dashed_line(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        t: int,
        col: tuple[int, int, int],
        dash: int = 8,
        gap: int = 5,
    ) -> None:
        dist = math.hypot(x1 - x0, y1 - y0)
        if dist < 1:
            return
        pos = 0.0
        while pos < dist:
            end = min(dist, pos + dash)
            sx = round(x0 + (x1 - x0) * (pos / dist))
            sy = round(y0 + (y1 - y0) * (pos / dist))
            ex = round(x0 + (x1 - x0) * (end / dist))
            ey = round(y0 + (y1 - y0) * (end / dist))
            self.draw_line(sx, sy, ex, ey, t, col)
            pos += dash + gap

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
        # Hard offset shadow (DESIGN.md: 1-4px offset, hard edge)
        self.fill_cut_rect(x + HARD_SHADOW_OFFSET[0], y + HARD_SHADOW_OFFSET[1], w, h, cut, shadow)
        # Outer border
        self.fill_cut_rect(x, y, w, h, cut, border)
        # Inner surface
        self.fill_cut_rect(x + BEVEL_WIDTH, y + BEVEL_WIDTH, w - 2 * BEVEL_WIDTH, h - 2 * BEVEL_WIDTH, max(0, cut - 1), bg)
        # Raised bevel highlights (top + left) & shadows (bottom + right)
        self.fill_rect(x + BEVEL_WIDTH, y + BEVEL_WIDTH, w - 2 * BEVEL_WIDTH - cut, BEVEL_WIDTH, hi)
        self.fill_rect(x + BEVEL_WIDTH, y + BEVEL_WIDTH, BEVEL_WIDTH, h - 2 * BEVEL_WIDTH, hi)
        self.fill_rect(x + BEVEL_WIDTH, y + h - 2 * BEVEL_WIDTH, w - 2 * BEVEL_WIDTH, BEVEL_WIDTH, lo)
        self.fill_rect(x + w - 2 * BEVEL_WIDTH, y + BEVEL_WIDTH + cut, BEVEL_WIDTH, h - 2 * BEVEL_WIDTH - cut, lo)
        self.draw_line(x + w - BEVEL_WIDTH - cut, y + BEVEL_WIDTH, x + w - BEVEL_WIDTH, y + BEVEL_WIDTH + cut, BEVEL_WIDTH, border)

    def draw_inset_well(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        bg: tuple[int, int, int],
        dark_edge: tuple[int, int, int],
        light_edge: tuple[int, int, int],
    ) -> None:
        # DESIGN.md 6.2 Inset surface: top/left dark, bottom/right light
        self.fill_rect(x, y, w, h, bg)
        self.fill_rect(x, y, w, BEVEL_WIDTH, dark_edge)
        self.fill_rect(x, y, BEVEL_WIDTH, h, dark_edge)
        self.fill_rect(x, y + h - BEVEL_WIDTH, w, BEVEL_WIDTH, light_edge)
        self.fill_rect(x + w - BEVEL_WIDTH, y, BEVEL_WIDTH, h, light_edge)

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


def wrap_text_balanced(text: str, max_width: int, scale: int, gap: int) -> list[str]:
    """Wrap text into balanced lines with zero single-word orphan lines when >= 2 words."""
    words = normalize_text(text).split(" ")
    n = len(words)
    if n <= 1:
        return words
    greedy = wrap_text(text, max_width, scale, gap)
    if len(greedy) == 1:
        return greedy

    inf = 10**12
    dp: list[tuple[int, int]] = [(inf, -1)] * (n + 1)
    dp[n] = (0, n)
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            line = " ".join(words[i:j])
            w = text_width(line, scale, gap)
            if w > max_width:
                if j == i + 1:
                    cost = 10**9 + dp[j][0]
                    if cost < dp[i][0]:
                        dp[i] = (cost, j)
                break
            slack = max_width - w
            orphan_penalty = 500000 if (j - i == 1) else 0
            # Slightly prefer fewer lines and tighter balance across all lines
            cost = 40000 + slack * slack + orphan_penalty + dp[j][0]
            if cost < dp[i][0]:
                dp[i] = (cost, j)

    lines: list[str] = []
    idx = 0
    while idx < n:
        nxt = dp[idx][1]
        lines.append(" ".join(words[idx:nxt]))
        idx = nxt
    return lines


def draw_stamp(c: Canvas, x_right: int, y_top: int, label: str, light_surface: bool) -> None:
    """Draw a red rubber-stamp badge in the top-right corner of a poster cell."""
    tw = text_width(label, 2, 1)
    sw = tw + 16
    sh = 22
    sx = x_right - sw
    sy = y_top
    shadow_col = C_CARD_SHADOW if light_surface else C_CONTROL_LO
    c.fill_rect(sx + 2, sy + 2, sw, sh, shadow_col)
    c.fill_rect(sx, sy, sw, sh, C_RED_TAG)
    c.stroke_rect(sx, sy, sw, sh, 2, C_RED_TAG_DARK)
    c.stroke_rect(sx + 2, sy + 2, sw - 4, sh - 4, 1, (244, 168, 164))
    draw_text(c, sx + 8, sy + 4, label, 2, 1, C_WHITE)


# =============================================================================
# FOUR DISTINCT STORY POSTERS (Each cell has its own visual composition)
# =============================================================================
def _draw_poster_header(
    c: Canvas,
    x: int,
    y: int,
    w: int,
    wire_text: str,
    stamp_text: str,
    light_surface: bool,
    y_offset: int = 0,
) -> int:
    pad = 16
    hy = y + 12 + y_offset
    wire_col = C_INK_MUTED if light_surface else C_CYAN_LIGHT
    rule_col = C_RULE_THIN if light_surface else C_CONTROL_LINE
    draw_text(c, x + pad, hy + 4, wire_text, 2, 1, wire_col)
    draw_stamp(c, x + w - pad, hy, stamp_text, light_surface)
    rule_y = hy + 26
    c.fill_rect(x + pad, rule_y, w - pad * 2, 2, rule_col)
    return rule_y + 6


def render_poster_hormuz_radar(c: Canvas, x: int, y: int, w: int, h: int, story: dict) -> None:
    """Poster 1 (Dark): Full tactical radar screen with strait lane, crash site, and rescue boat."""
    c.draw_bevel_cut_panel(
        x, y, w, h, CUT_CORNER, C_CONTROL_BG, C_INK, C_CONTROL_HI, C_CONTROL_LO, C_CARD_SHADOW
    )
    vp = (x + 6, y + 6, w - 12, h - 12)

    # Subtle radar grid
    for gx in range(x + 48, x + w - 10, 44):
        c.fill_rect(gx, y + 8, 1, h - 16, (22, 34, 54))
    for gy in range(y + 44, y + h - 10, 44):
        c.fill_rect(x + 8, gy, w - 16, 1, (22, 34, 54))

    # Radar center shifted right-center so concentric rings & sweep anchor the right side
    rcx, rcy = x + 344, y + 168
    c.fill_sector(rcx, rcy, 0, 152, 198.0, 240.0, C_RADAR_GREEN, alpha=58, clip_rect=vp)
    for rr in (38, 76, 114, 152):
        c.stroke_circle(rcx, rcy, rr, 1, (38, 92, 96), clip_rect=vp)
    # Bright radar sweep leading edge
    beam_x = rcx + round(150 * math.cos(math.radians(198)))
    beam_y = rcy + round(150 * math.sin(math.radians(198)))
    c.draw_line(rcx, rcy, beam_x, beam_y, 2, C_RADAR_GREEN)
    c.fill_circle(rcx, rcy, 4, C_RADAR_GREEN)

    # Strait of Hormuz coastline silhouettes (upper-right headland & lower shoal)
    c.fill_poly(
        [(x + 310, y + 38), (x + 462, y + 38), (x + 462, y + 116), (x + 412, y + 104), (x + 362, y + 68)],
        (26, 46, 64),
    )
    c.draw_line(x + 310, y + 38, x + 362, y + 68, 2, (58, 124, 146))
    c.draw_line(x + 362, y + 68, x + 412, y + 104, 2, (58, 124, 146))
    c.draw_line(x + 412, y + 104, x + 462, y + 116, 2, (58, 124, 146))

    c.fill_poly(
        [(x + 8, y + 276), (x + 128, y + 286), (x + 220, y + 314), (x + 8, y + 314)],
        (26, 46, 64),
    )
    c.draw_line(x + 8, y + 276, x + 128, y + 286, 2, (58, 124, 146))
    c.draw_line(x + 128, y + 286, x + 220, y + 314, 2, (58, 124, 146))

    # Shipping lane polyline through the strait
    lane_pts = [(x + 24, y + 258), (x + 172, y + 266), (x + 338, y + 234), (x + 452, y + 194)]
    for i in range(len(lane_pts) - 1):
        c.draw_dashed_line(
            lane_pts[i][0], lane_pts[i][1], lane_pts[i + 1][0], lane_pts[i + 1][1], 2, C_CYAN_DIM, dash=10, gap=6
        )
    draw_text(c, x + 22, y + 236, "HORMUZ LANE", 2, 1, C_CYAN)

    # Crash site shifted right of text column: red cross + dashed red circle + incoming jet trajectory
    kx, ky = x + 286, y + 246
    c.draw_dashed_circle(kx, ky, 21, 2, C_RED_TAG, dash_deg=20, gap_deg=14, clip_rect=vp)
    c.draw_line(kx - 9, ky - 9, kx + 9, ky + 9, 3, C_RED_TAG)
    c.draw_line(kx - 9, ky + 9, kx + 9, ky - 9, 3, C_RED_TAG)
    c.draw_dashed_line(x + 228, y + 208, kx - 14, ky - 10, 2, C_SIGNAL_AMBER, dash=6, gap=5)
    # Compact F-16 silhouette plunging toward crash site (clear of IN STRAIT text)
    c.fill_poly([(x + 206, y + 194), (x + 242, y + 210), (x + 224, y + 212), (x + 212, y + 202)], C_WHITE)
    c.fill_poly([(x + 216, y + 199), (x + 228, y + 190), (x + 230, y + 203)], C_CHASSIS_LIGHT)
    draw_text(c, kx - 58, ky + 27, "26.5N 56.3E", 2, 1, C_SIGNAL_AMBER)

    # Drone rescue boat approaching crash marker from the right
    bx, by = x + 402, y + 256
    c.draw_dashed_line(bx - 26, by - 3, kx + 25, ky + 3, 2, C_CYAN_LIGHT, dash=6, gap=5)
    c.fill_poly([(bx - 20, by - 4), (bx + 22, by - 4), (bx + 16, by + 7), (bx - 14, by + 7)], C_SIGNAL_AMBER)
    c.fill_rect(bx - 5, by - 12, 13, 8, C_WHITE)
    c.fill_rect(bx + 1, by - 19, 2, 7, C_CYAN)
    c.fill_circle(bx + 2, by - 20, 3, C_RED_TAG)
    # Boat wake lines
    c.draw_line(bx + 24, by + 1, bx + 48, by - 6, 2, C_CYAN_LIGHT)
    c.draw_line(bx + 24, by + 5, bx + 48, by + 12, 2, C_CYAN_LIGHT)

    # Top header & left-aligned typography (clear dark backing ensures high contrast)
    _draw_poster_header(c, x, y, w, story["wire"], story["stamp"], light_surface=False)
    pad = 16
    hy = y + 46
    for line in wrap_text(story["title"], w - pad * 2, POSTER_TITLE_SCALE, POSTER_TITLE_GAP)[:2]:
        draw_text(c, x + pad, hy, line, POSTER_TITLE_SCALE, POSTER_TITLE_GAP, C_WHITE, shadow=C_CONTROL_LO, shadow_offset=(2, 2))
        hy += 7 * POSTER_TITLE_SCALE + 5

    sy = hy + 4
    for line in wrap_text_balanced(story["subtitle"], 258, POSTER_SUB_SCALE, POSTER_SUB_GAP):
        draw_text(c, x + pad, sy, line, POSTER_SUB_SCALE, POSTER_SUB_GAP, C_LIGHT_MUTED, shadow=C_CONTROL_LO, shadow_offset=(1, 1))
        sy += 7 * POSTER_SUB_SCALE + 4


def render_poster_g20_table(c: Canvas, x: int, y: int, w: int, h: int, story: dict) -> None:
    """Poster 2 (Light): Top-down G20 round table graphic with one glaring red vacant chair."""
    c.draw_bevel_cut_panel(
        x, y, w, h, CUT_CORNER, C_CARD_BG, C_INK, C_BEVEL_LIGHT, C_BEVEL_DARK, C_CARD_SHADOW
    )
    top_y = _draw_poster_header(c, x, y, w, story["wire"], story["stamp"], light_surface=True)
    pad = 16
    inner_w = w - pad * 2

    # Inset blueprint graphic well at top
    well_h = 144
    c.draw_inset_well(x + pad, top_y, inner_w, well_h, C_CARD_INSET, C_BEVEL_DARK, C_BEVEL_LIGHT)
    for gx in range(x + pad + 36, x + pad + inner_w - 6, 36):
        c.fill_rect(gx, top_y + 3, 1, well_h - 6, (226, 219, 204))
    for gy in range(top_y + 28, top_y + well_h - 6, 28):
        c.fill_rect(x + pad + 3, gy, inner_w - 6, 1, (226, 219, 204))

    # Top-down G20 round conference table
    tx = x + 190
    ty = top_y + well_h // 2
    c.fill_circle(tx + 3, ty + 3, 42, C_BEVEL_DARK)
    c.fill_circle(tx, ty, 42, C_CHASSIS_MID)
    c.stroke_circle(tx, ty, 42, 2, C_INK)
    c.fill_circle(tx, ty, 22, C_CARD_BG)
    c.stroke_circle(tx, ty, 22, 2, C_INK)
    g20_w = text_width("G20", 2, 1)
    draw_text(c, tx - g20_w // 2, ty - 7, "G20", 2, 1, C_INK)

    # 11 occupied seats around the table (30 deg steps, skipping 0 deg)
    r_seat = 56
    for deg in range(30, 360, 30):
        rad = math.radians(deg)
        sx = tx + round(r_seat * math.cos(rad))
        sy = ty + round(r_seat * math.sin(rad))
        # Chair block + delegate dot
        c.fill_rect(sx - 8, sy - 7, 16, 14, C_CHASSIS_DARK)
        c.stroke_rect(sx - 8, sy - 7, 16, 14, 2, C_INK)
        c.fill_circle(sx, sy, 3, C_CYAN_LIGHT)

    # Glaring RED EMPTY CHAIR at 0 deg (right side) with dashed ring & red dashed connector
    vx, vy = tx + 68, ty
    c.draw_dashed_line(tx + 44, ty, vx - 18, vy, 2, C_RED_TAG, dash=5, gap=4)
    c.draw_dashed_circle(vx, vy, 23, 2, C_RED_TAG, dash_deg=18, gap_deg=12)
    # Literal top-down empty chair silhouette (hollow seat + thick red backrest on right)
    c.fill_rect(vx - 12, vy - 12, 24, 24, (252, 236, 234))
    c.stroke_rect(vx - 12, vy - 12, 24, 24, 3, C_RED_TAG)
    c.fill_rect(vx + 8, vy - 14, 6, 28, C_RED_TAG)
    draw_text(c, vx + 30, vy - 16, "EMPTY", 2, 1, C_RED_TAG)
    draw_text(c, vx + 30, vy + 3, "SEAT", 2, 1, C_RED_TAG)

    # Headline & balanced subtitle anchored below
    hy = top_y + well_h + 10
    for line in wrap_text(story["title"], inner_w, POSTER_TITLE_SCALE, POSTER_TITLE_GAP)[:2]:
        draw_text(c, x + pad, hy, line, POSTER_TITLE_SCALE, POSTER_TITLE_GAP, C_INK)
        hy += 7 * POSTER_TITLE_SCALE + 5

    sy = hy + 4
    for line in wrap_text_balanced(story["subtitle"], inner_w, POSTER_SUB_SCALE, POSTER_SUB_GAP)[:2]:
        draw_text(c, x + pad, sy, line, POSTER_SUB_SCALE, POSTER_SUB_GAP, C_INK_MUTED)
        sy += 7 * POSTER_SUB_SCALE + 4


def render_poster_nuclear_hazard(c: Canvas, x: int, y: int, w: int, h: int, story: dict) -> None:
    """Poster 3 (Light): Yellow-black hazard tape top edge + radiation trefoil + giant numeral 5."""
    c.draw_bevel_cut_panel(
        x, y, w, h, CUT_CORNER, C_CARD_BG, C_INK, C_BEVEL_LIGHT, C_BEVEL_DARK, C_CARD_SHADOW
    )
    # Yellow-black diagonal hazard stripe tape along top edge
    tape_y0, tape_y1 = y + 3, y + 20
    for yy in range(tape_y0, tape_y1):
        max_x = x + w - 4 - max(0, CUT_CORNER - (yy - y))
        for xx in range(x + 3, max_x):
            col = C_SIGNAL_AMBER if ((xx + yy) // 12) % 2 == 0 else C_INK
            c.set_px(xx, yy, col)
    c.fill_rect(x + 2, tape_y1, w - 4, 2, C_INK)
    c.draw_line(x + w - BEVEL_WIDTH - CUT_CORNER, y + BEVEL_WIDTH, x + w - BEVEL_WIDTH, y + BEVEL_WIDTH + CUT_CORNER, BEVEL_WIDTH, C_INK)

    top_y = _draw_poster_header(c, x, y, w, story["wire"], story["stamp"], light_surface=True, y_offset=14)
    pad = 16
    inner_w = w - pad * 2

    # Centerpiece hazard poster band (enlarged radiation trefoil + giant hero numeral "5")
    band_h = 110
    c.draw_inset_well(x + pad, top_y, inner_w, band_h, C_CARD_INSET, C_BEVEL_DARK, C_BEVEL_LIGHT)

    # Enlarged Radiation Trefoil Symbol on left-center
    rx, ry = x + 136, top_y + band_h // 2
    c.fill_circle(rx, ry, 46, C_SIGNAL_AMBER)
    c.stroke_circle(rx, ry, 46, 3, C_INK)
    for deg0, deg1 in ((30.0, 90.0), (150.0, 210.0), (270.0, 330.0)):
        c.fill_sector(rx, ry, 13, 39, deg0, deg1, C_INK)
    c.fill_circle(rx, ry, 8, C_INK)

    # Giant Numeral "5" as visual hero (scale 10 -> 50x70 px, visibly larger than scale=4 title)
    nx, ny = x + 224, top_y + 18
    draw_text(c, nx, ny, "5", 10, 0, C_RED_TAG, shadow=C_INK, shadow_offset=(4, 4))
    draw_text(c, nx + 64, ny + 10, "DEAD", 3, 2, C_INK)
    draw_text(c, nx + 64, ny + 38, "SAROV", 2, 1, C_INK_MUTED)
    draw_text(c, nx + 64, ny + 54, "SITE", 2, 1, C_INK_MUTED)

    # Headline (stays scale=4) & balanced 3-line subtitle (zero orphan)
    hy = top_y + band_h + 9
    for line in wrap_text(story["title"], inner_w, POSTER_TITLE_SCALE, POSTER_TITLE_GAP)[:2]:
        draw_text(c, x + pad, hy, line, POSTER_TITLE_SCALE, POSTER_TITLE_GAP, C_INK)
        hy += 7 * POSTER_TITLE_SCALE + 4

    sy = hy + 3
    for line in wrap_text_balanced(story["subtitle"], inner_w, POSTER_SUB_SCALE, POSTER_SUB_GAP)[:3]:
        draw_text(c, x + pad, sy, line, POSTER_SUB_SCALE, POSTER_SUB_GAP, C_INK_MUTED)
        sy += 7 * POSTER_SUB_SCALE + 3


def render_poster_nvidia_chip(c: Canvas, x: int, y: int, w: int, h: int, story: dict) -> None:
    """Poster 4 (Dark): Top headline + central IC w/ red fault nodes + steady-to-volatile risk chart."""
    c.draw_bevel_cut_panel(
        x, y, w, h, CUT_CORNER, C_CONTROL_BG, C_INK, C_CONTROL_HI, C_CONTROL_LO, C_CARD_SHADOW
    )
    top_y = _draw_poster_header(c, x, y, w, story["wire"], story["stamp"], light_surface=False)
    pad = 16
    inner_w = w - pad * 2

    # Top Headline (scale=4)
    hy = top_y + 2
    for line in wrap_text(story["title"], inner_w, POSTER_TITLE_SCALE, POSTER_TITLE_GAP)[:2]:
        draw_text(c, x + pad, hy, line, POSTER_TITLE_SCALE, POSTER_TITLE_GAP, C_WHITE, shadow=C_CONTROL_LO, shadow_offset=(2, 2))
        hy += 7 * POSTER_TITLE_SCALE + 4

    # Middle Hardware Schematic: Large Chip + PCB Traces with Red Fault End-Nodes
    chip_zone_y = hy + 2
    cx = x + w // 2
    cy = chip_zone_y + 42

    # Left & Right PCB traces with 45-deg bends; selected terminal nodes turn red
    left_traces = [
        ([(cx - 34, cy - 16), (cx - 108, cy - 16), (cx - 124, cy - 28), (x + 34, cy - 28)], False),
        ([(cx - 34, cy), (x + 56, cy)], True),
        ([(cx - 34, cy + 16), (cx - 96, cy + 16), (cx - 114, cy + 28), (x + 34, cy + 28)], True),
    ]
    right_traces = [
        ([(cx + 34, cy - 16), (cx + 108, cy - 16), (cx + 124, cy - 28), (x + w - 34, cy - 28)], True),
        ([(cx + 34, cy), (x + w - 56, cy)], False),
        ([(cx + 34, cy + 16), (cx + 96, cy + 16), (cx + 114, cy + 28), (x + w - 34, cy + 28)], True),
    ]
    for pts, is_fault in left_traces + right_traces:
        trace_col = (142, 42, 46) if is_fault else (44, 96, 128)
        for i in range(len(pts) - 1):
            c.draw_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 3, trace_col)
        ex, ey = pts[-1]
        if is_fault:
            c.stroke_circle(ex, ey, 8, 2, C_SIGNAL_AMBER)
            c.fill_circle(ex, ey, 5, C_RED_TAG)
        else:
            c.fill_circle(ex, ey, 4, C_CYAN)

    # Chip pins
    for px in range(cx - 24, cx + 26, 11):
        c.fill_rect(px, cy - 34, 5, 8, C_SIGNAL_GOLD)
        c.fill_rect(px, cy + 26, 5, 8, C_SIGNAL_GOLD)
    for py in range(cy - 18, cy + 20, 11):
        c.fill_rect(cx - 40, py, 8, 5, C_SIGNAL_GOLD)
        c.fill_rect(cx + 32, py, 8, 5, C_SIGNAL_GOLD)

    # Central chip package
    c.fill_rect(cx - 32, cy - 26, 64, 52, C_CHASSIS_MID)
    c.stroke_rect(cx - 32, cy - 26, 64, 52, 2, C_WHITE)
    c.fill_rect(cx - 18, cy - 14, 36, 28, C_CONTROL_INSET)
    c.stroke_rect(cx - 18, cy - 14, 36, 28, 2, C_CYAN)
    c.fill_circle(cx, cy, 7, C_RED_TAG)
    c.draw_line(cx - 10, cy + 10, cx + 10, cy - 10, 2, C_SIGNAL_AMBER)

    # Lower Risk Line Chart (steady left, then jagged downward drop on right)
    chart_y = chip_zone_y + 84
    chart_h = 56
    c.draw_inset_well(x + pad, chart_y, inner_w, chart_h, C_CONTROL_INSET, C_CONTROL_LO, C_CONTROL_HI)
    for gy in (chart_y + 18, chart_y + 38):
        c.draw_dashed_line(x + pad + 8, gy, x + pad + inner_w - 8, gy, 1, C_CONTROL_LINE, dash=6, gap=6)

    # Plot points: first 6 steady, then volatile downward plunge
    pts_norm = [
        (0.03, 0.30), (0.12, 0.29), (0.22, 0.31), (0.31, 0.29), (0.40, 0.30),
        (0.49, 0.36), (0.56, 0.26), (0.63, 0.54), (0.70, 0.42), (0.77, 0.72),
        (0.84, 0.62), (0.91, 0.86),
    ]
    gx0, gy0, gw0, gh0 = x + pad + 10, chart_y + 8, inner_w - 76, chart_h - 16
    chart_pts = [(gx0 + round(px * gw0), gy0 + round(py * gh0)) for px, py in pts_norm]
    for i in range(len(chart_pts) - 1):
        seg_col = C_CYAN if i < 4 else (C_SIGNAL_AMBER if i < 6 else C_RED_TAG)
        c.draw_line(chart_pts[i][0], chart_pts[i][1], chart_pts[i + 1][0], chart_pts[i + 1][1], 3, seg_col)
    end_x, end_y = chart_pts[-1]
    c.fill_circle(end_x, end_y, 5, C_RED_TAG)
    c.stroke_circle(end_x, end_y, 8, 1, C_SIGNAL_AMBER)
    draw_text(c, x + pad + inner_w - 56, chart_y + 21, "RISK", 2, 1, C_RED_TAG)

    # Bottom Subtitle (2 balanced lines, zero orphan)
    sy = chart_y + chart_h + 8
    for line in wrap_text_balanced(story["subtitle"], inner_w, POSTER_SUB_SCALE, POSTER_SUB_GAP)[:2]:
        draw_text(c, x + pad, sy, line, POSTER_SUB_SCALE, POSTER_SUB_GAP, C_LIGHT_MUTED)
        sy += 7 * POSTER_SUB_SCALE + 3


POSTERS = {
    "hormuz_radar": render_poster_hormuz_radar,
    "g20_table": render_poster_g20_table,
    "nuclear_hazard": render_poster_nuclear_hazard,
    "nvidia_chip": render_poster_nvidia_chip,
}


def _draw_masthead_world_map(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    """Draw a faint dot-matrix world map behind the masthead without hurting title contrast."""
    rows = len(WORLD_DOT_MAP)
    cols = len(WORLD_DOT_MAP[0])
    step_x = 14
    step_y = 6
    map_w = cols * step_x
    map_h = rows * step_y
    ox = x + (w - map_w) // 2
    oy = y + (h - map_h) // 2
    for r, row in enumerate(WORLD_DOT_MAP):
        for col_i, ch in enumerate(row):
            if ch == "#":
                c.fill_rect(ox + col_i * step_x, oy + r * step_y, 5, 4, C_PAPER_MAP)


def render_frontpage(out_path: str) -> None:
    c = Canvas(CANVAS_SIZE, CANVAS_SIZE, C_CHASSIS_DARK)

    # Outer Y2K console chassis bezel + hardware corner rivets
    c.fill_rect(6, 6, 1012, 1012, C_CHASSIS_MID)
    c.fill_rect(8, 8, 1008, BEVEL_WIDTH, C_CHASSIS_LIGHT)
    c.fill_rect(8, 8, BEVEL_WIDTH, 1008, C_CHASSIS_LIGHT)
    c.fill_rect(CHASSIS_PAD, CHASSIS_PAD, 996, 996, C_PAPER_BG)
    c.stroke_rect(CHASSIS_PAD, CHASSIS_PAD, 996, 996, BEVEL_WIDTH, C_RULE_HEAVY)

    for rx, ry in ((24, 24), (998, 24), (24, 998), (998, 998)):
        c.fill_circle(rx, ry, 4, C_CHASSIS_MID)
        c.set_px(rx - 1, ry - 1, C_WHITE)

    # -------------------------------------------------------------------------
    # TOP MASTHEAD AREA (y = 24 .. 162) WITH DOT-MATRIX WORLD MAP
    # -------------------------------------------------------------------------
    c.fill_rect(GRID_MARGIN, 24, 960, 6, C_RULE_HEAVY)

    # Hardware status bar under top rule
    c.fill_rect(GRID_MARGIN, 33, 960, 20, C_CARD_INSET)
    c.fill_circle(44, 43, 4, C_RED_TAG)
    draw_text(c, 56, 36, EDITION_META["badge_left"], 2, 2, C_INK_MUTED)
    bw = text_width(EDITION_META["badge_right"], 2, 2)
    draw_text(c, 982 - bw, 36, EDITION_META["badge_right"], 2, 2, C_INK_MUTED)
    c.fill_circle(982 - bw - 14, 43, 4, C_SIGNAL_AMBER)

    # Subtle dot-matrix world map behind masthead title/subtitle
    _draw_masthead_world_map(c, GRID_MARGIN, 55, 960, 98)

    # Masthead Title: THE WORLD IN ONE DAY
    title = EDITION_META["masthead_title"]
    tw = text_width(title, MASTHEAD_TITLE_SCALE, MASTHEAD_TITLE_GAP)
    tx = (CANVAS_SIZE - tw) // 2
    draw_text(c, tx, 64, title, MASTHEAD_TITLE_SCALE, MASTHEAD_TITLE_GAP, C_INK, shadow=C_CARD_SHADOW, shadow_offset=(3, 3))

    # Masthead Subtitle: DECEMBER 5, 2026 · WORLD NEWS IN ONE IMAGE
    sub = EDITION_META["masthead_subtitle"]
    sw = text_width(sub, MASTHEAD_SUB_SCALE, MASTHEAD_SUB_GAP)
    sx = (CANVAS_SIZE - sw) // 2
    draw_text(c, sx, 124, sub, MASTHEAD_SUB_SCALE, MASTHEAD_SUB_GAP, C_RED_TAG)

    # Bottom thick black rule
    c.fill_rect(GRID_MARGIN, 156, 960, 6, C_RULE_HEAVY)

    # -------------------------------------------------------------------------
    # MIDDLE 2x2 STORY POSTERS (y = 174 .. 838; Dark/Light/Light/Dark rhythm)
    # -------------------------------------------------------------------------
    positions = [
        (32, 174),
        (522, 174),
        (32, 516),
        (522, 516),
    ]
    card_w = 470
    card_h = 322

    for story, (cx, cy) in zip(STORIES, positions):
        POSTERS[story["poster"]](c, cx, cy, card_w, card_h, story)

    # -------------------------------------------------------------------------
    # BOTTOM ENLARGED DARK TICKER BAR (y = 850 .. 1002, readable at 256x256)
    # -------------------------------------------------------------------------
    tx0, ty0, tw0, th0 = 32, 850, 960, 152
    c.fill_rect(tx0 + 4, ty0 + 4, tw0, th0, C_CARD_SHADOW)
    c.fill_rect(tx0, ty0, tw0, th0, C_TICKER_BG)
    c.stroke_rect(tx0, ty0, tw0, th0, 2, C_INK)
    for sy in range(ty0 + 30, ty0 + th0 - 4, 4):
        c.fill_rect(tx0 + 2, sy, tw0 - 4, 1, C_TICKER_SCAN)

    # Top control strip of ticker bar
    c.fill_rect(tx0 + 2, ty0 + 2, tw0 - 4, 24, C_CHROME_DARK)
    c.fill_rect(tx0 + 2, ty0 + 26, tw0 - 4, 2, C_SIGNAL_AMBER)
    c.fill_circle(tx0 + 16, ty0 + 14, 4, C_RED_TAG)
    draw_text(c, tx0 + 28, ty0 + 7, "WORLD PRESS WIRE // LIVE BRIEFING", 2, 2, C_SIGNAL_AMBER)
    right_lbl = "03 BULLETINS"
    rw = text_width(right_lbl, 2, 2)
    draw_text(c, tx0 + tw0 - 16 - rw, ty0 + 7, right_lbl, 2, 2, C_LIGHT_MUTED)

    # Enlarged ticker items (scale=3 -> 15x21 px) with centered red LIVE block and red ◆ separators
    ly = ty0 + 42
    line_step = 34
    live_text_w = text_width("LIVE", 2, 2)
    live_x, live_y, live_w, live_h = tx0 + 16, ly - 3, live_text_w + 18, 27
    c.fill_rect(live_x, live_y, live_w, live_h, C_RED_TAG)
    c.stroke_rect(live_x, live_y, live_w, live_h, 2, C_RED_TAG_DARK)
    draw_text(c, live_x + (live_w - live_text_w) // 2, ly + 3, "LIVE", 2, 2, C_WHITE)

    # Line 1: LIVE + item 1 + red ◆
    item1_x = live_x + live_w + 14
    draw_text(c, item1_x, ly, TICKER_ITEMS[0], TICKER_TEXT_SCALE, TICKER_TEXT_GAP, C_WHITE)
    sep1_x = item1_x + text_width(TICKER_ITEMS[0], TICKER_TEXT_SCALE, TICKER_TEXT_GAP) + 14
    draw_text(c, sep1_x, ly, "◆", TICKER_TEXT_SCALE, TICKER_TEXT_GAP, C_RED_TAG)

    # Line 2: item 2 + red ◆
    ly2 = ly + line_step
    draw_text(c, tx0 + 16, ly2, TICKER_ITEMS[1], TICKER_TEXT_SCALE, TICKER_TEXT_GAP, C_WHITE)
    sep2_x = tx0 + 16 + text_width(TICKER_ITEMS[1], TICKER_TEXT_SCALE, TICKER_TEXT_GAP) + 14
    draw_text(c, sep2_x, ly2, "◆", TICKER_TEXT_SCALE, TICKER_TEXT_GAP, C_RED_TAG)

    # Line 3: item 3
    ly3 = ly2 + line_step
    draw_text(c, tx0 + 16, ly3, TICKER_ITEMS[2], TICKER_TEXT_SCALE, TICKER_TEXT_GAP, C_WHITE)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    c.write_png(out_path)


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    render_frontpage(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
