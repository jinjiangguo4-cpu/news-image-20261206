#!/usr/bin/env python3
"""Draw "The World Today" — a 1024x1024 newspaper front page summing up
the world news of Sunday 6 December 2026.

Written from scratch for the make.fun news-image-20261206 competition.
Deterministic: fixed strings, no network, no clock, no randomness, so two
runs produce byte-identical PNGs. Uses only Pillow at draw time; if Pillow
(or the fonts) cannot be imported, the bundled entry.png produced by this
same program is copied to the output path instead.
"""

import math
import os
import shutil
import sys

PAGE = 1024
MARGIN = 28

CREAM = (250, 244, 230)
INK = (26, 24, 22)
RED = (178, 34, 34)
DARKRED = (139, 26, 26)
GREY = (96, 90, 84)
LIGHTGREY = (214, 206, 194)
PANEL = (255, 252, 246)
BLUE = (31, 68, 110)
GOLD = (176, 132, 46)
TEAL = (24, 96, 92)

OUT_NAME = "entry.png"
BUNDLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")


def output_path():
    """Where the finished image goes (competition default /output/entry.png)."""
    base = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, OUT_NAME)


def load_font(size, bold=False, serif=False):
    """Best-effort font lookup: DejaVu first, then Liberation, then Noto."""
    from PIL import ImageFont

    if serif:
        stems = ["DejaVuSerif-Bold", "DejaVuSerif",
                 "LiberationSerif-Bold", "LiberationSerif",
                 "NotoSerif-Bold", "NotoSerif"]
    else:
        stems = ["DejaVuSans-Bold", "DejaVuSans",
                 "LiberationSans-Bold", "LiberationSans",
                 "NotoSans-Bold", "NotoSans"]
    if not bold:
        stems = [s for s in stems if "Bold" not in s] + \
                [s for s in stems if "Bold" in s]
    roots = ["/usr/share/fonts", "/usr/local/share/fonts",
             os.path.expanduser("~/.fonts")]
    for root in roots:
        for dirpath, _dirs, files in os.walk(root):
            for stem in stems:
                name = stem + ".ttf"
                if name in files:
                    try:
                        return ImageFont.truetype(
                            os.path.join(dirpath, name), size)
                    except OSError:
                        continue
    return ImageFont.load_default()


def wrap(draw, text, font, width):
    """Greedy word wrap measured with the real font; never splits a word."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            trial = current + " " + word
            if draw.textlength(trial, font=font) <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def fit_lines(draw, text, font, width, max_lines):
    """Wrap text and clip to max_lines, adding an ellipsis when clipped."""
    lines = wrap(draw, text, font, width)
    if len(lines) <= max_lines:
        return lines
    clipped = lines[:max_lines]
    while clipped and draw.textlength(clipped[-1] + " ...", font=font) > width:
        clipped[-1] = clipped[-1].rsplit(" ", 1)[0]
    clipped[-1] = clipped[-1] + " ..."
    return clipped


def rule(draw, y, x0, x1, colour, width=2):
    draw.line([(x0, y), (x1, y)], fill=colour, width=width)


# ---------------------------------------------------------------- icons
# Every icon is drawn from PIL primitives only, centred on (cx, cy) with
# a rough size s. They are small spot illustrations, not pictures.

def icon_rocket(draw, cx, cy, s):
    body = s * 0.55
    draw.polygon([(cx, cy - s * 0.55),
                  (cx + body * 0.5, cy - s * 0.05),
                  (cx + body * 0.35, cy + s * 0.35),
                  (cx - body * 0.35, cy + s * 0.35),
                  (cx - body * 0.5, cy - s * 0.05)],
                 fill=RED, outline=INK)
    draw.ellipse([cx - s * 0.13, cy - s * 0.28,
                  cx + s * 0.13, cy - s * 0.02], fill=CREAM, outline=INK)
    draw.polygon([(cx - body * 0.4, cy + s * 0.15),
                  (cx - s * 0.55, cy + s * 0.42),
                  (cx - body * 0.3, cy + s * 0.32)], fill=DARKRED)
    draw.polygon([(cx + body * 0.4, cy + s * 0.15),
                  (cx + s * 0.55, cy + s * 0.42),
                  (cx + body * 0.3, cy + s * 0.32)], fill=DARKRED)
    draw.polygon([(cx - s * 0.14, cy + s * 0.38),
                  (cx + s * 0.14, cy + s * 0.38),
                  (cx, cy + s * 0.62)], fill=GOLD)


def icon_shield(draw, cx, cy, s):
    pts = [(cx, cy - s * 0.5),
           (cx + s * 0.45, cy - s * 0.32),
           (cx + s * 0.45, cy + s * 0.05),
           (cx, cy + s * 0.55),
           (cx - s * 0.45, cy + s * 0.05),
           (cx - s * 0.45, cy - s * 0.32)]
    draw.polygon(pts, fill=BLUE, outline=INK)
    draw.line([(cx - s * 0.18, cy), (cx, cy + s * 0.18),
               (cx + s * 0.28, cy - s * 0.22)], fill=CREAM, width=5)


def icon_mine(draw, cx, cy, s):
    for k in range(8):
        ang = math.pi * k / 4.0
        dx = s * 0.5 * math.cos(ang)
        dy = s * 0.5 * math.sin(ang)
        draw.line([(cx - dx, cy - dy), (cx + dx, cy + dy)],
                  fill=INK, width=4)
    draw.ellipse([cx - s * 0.3, cy - s * 0.3,
                  cx + s * 0.3, cy + s * 0.3], fill=INK, outline=INK)
    draw.ellipse([cx - s * 0.12, cy - s * 0.18,
                  cx + s * 0.02, cy - s * 0.04], fill=GREY)


def icon_ballot(draw, cx, cy, s):
    draw.rectangle([cx - s * 0.42, cy - s * 0.05,
                    cx + s * 0.42, cy + s * 0.5],
                   fill=TEAL, outline=INK)
    draw.rectangle([cx - s * 0.18, cy - s * 0.12,
                    cx + s * 0.18, cy - s * 0.02], fill=INK)
    draw.polygon([(cx - s * 0.16, cy - s * 0.12),
                  (cx + s * 0.05, cy - s * 0.42),
                  (cx + s * 0.22, cy - s * 0.42),
                  (cx + s * 0.02, cy - s * 0.12)], fill=CREAM, outline=INK)
    draw.line([(cx - s * 0.02, cy - s * 0.32), (cx + s * 0.08, cy - s * 0.24),
               (cx + s * 0.18, cy - s * 0.38)], fill=RED, width=3)


def icon_hospital(draw, cx, cy, s):
    draw.rounded_rectangle([cx - s * 0.45, cy - s * 0.45,
                            cx + s * 0.45, cy + s * 0.45],
                           radius=s * 0.12, fill=CREAM, outline=INK, width=3)
    draw.rectangle([cx - s * 0.1, cy - s * 0.32,
                    cx + s * 0.1, cy + s * 0.32], fill=RED)
    draw.rectangle([cx - s * 0.32, cy - s * 0.1,
                    cx + s * 0.32, cy + s * 0.1], fill=RED)


def icon_satellite(draw, cx, cy, s):
    draw.line([(cx - s * 0.5, cy - s * 0.35), (cx + s * 0.5, cy + s * 0.35)],
              fill=INK, width=3)
    draw.rectangle([cx - s * 0.32, cy + s * 0.02,
                    cx - s * 0.05, cy + s * 0.22], fill=BLUE, outline=INK)
    draw.rectangle([cx + s * 0.05, cy - s * 0.22,
                    cx + s * 0.32, cy - s * 0.02], fill=BLUE, outline=INK)
    draw.rectangle([cx - s * 0.14, cy - s * 0.14,
                    cx + s * 0.14, cy + s * 0.14], fill=GOLD, outline=INK)
    draw.line([(cx + s * 0.1, cy - s * 0.1), (cx + s * 0.28, cy - s * 0.42)],
              fill=INK, width=3)
    draw.ellipse([cx + s * 0.22, cy - s * 0.48,
                  cx + s * 0.34, cy - s * 0.36], fill=RED, outline=INK)


# ---------------------------------------------------------------- content
# Stories of 5–6 December 2026 as reported on Sunday 6 December 2026.
# Each grid story carries a kicker (place/beat), a short headline and a
# two-to-three-line summary. Text is wrapped at draw time, so nothing
# overflows its cell.

LEAD = {
    "kicker": "MIDDLE EAST  ·  RED SEA",
    "headline": "Coalition strikes back as Houthis threaten Riyadh",
    "body": ("A Houthi missile hit a floating pier at the Red Sea port of "
             "Farasan, and drones were intercepted over Riyadh. The "
             "Saudi-led coalition vowed a \u201cdecisive military response\u201d "
             "as the Houthis threatened Riyadh."),
    "icon": icon_rocket,
}

GRID = [
    {
        "kicker": "UKRAINE  ·  DOHA",
        "headline": "600,000 Russians killed",
        "body": ("MI6 chief Blaise Metreweli told the Doha Forum that over "
                 "600,000 Russian troops have been killed; total casualties "
                 "top 1.6 million."),
        "icon": icon_shield,
    },
    {
        "kicker": "PAKISTAN",
        "headline": "Reko Diq siege ends",
        "body": ("Security forces killed all seven gunmen, but eight "
                 "hostages were killed \u2014 one Australian, two South "
                 "Africans and five Pakistanis."),
        "icon": icon_mine,
    },
    {
        "kicker": "NEW ZEALAND",
        "headline": "Labour wins 2nd recount",
        "body": ("Labour won a recount in Wairarapa, a setback for caretaker "
                 "PM Christopher Luxon\u2019s bid to form a National-led "
                 "government."),
        "icon": icon_ballot,
    },
    {
        "kicker": "BRAZIL",
        "headline": "Bolsonaro leaves hospital",
        "body": ("Former president Jair Bolsonaro, 71, left a Brasilia "
                 "hospital to recover at home while serving a 27-year "
                 "sentence under house arrest."),
        "icon": icon_hospital,
    },
    {
        "kicker": "CALIFORNIA",
        "headline": "Space weapons warning",
        "body": ("Adm. Samuel Paparo called China\u2019s late-October orbital "
                 "weapons test \u201cbrazen\u201d: \u201cthe veil on "
                 "space-based weapons has been removed.\u201d"),
        "icon": icon_satellite,
    },
]

ALSO_TODAY = [
    "US Defense Secretary Pete Hegseth urges Congress to fund Trump\u2019s "
    "$1.5 trillion Pentagon budget.",
    "26 die in a blaze in an expressway tunnel in eastern China.",
    "Bondi Beach marks a year since the attack there.",
]

FOOTER = ("Sources: Reuters, AP, CNN, TRT World  ·  Stories reported on "
          "Sunday 6 December 2026")


# ---------------------------------------------------------------- drawing

def draw_cell(draw, story, x, y, w, h, fonts):
    """One grid cell: small icon beside the kicker, headline, short body.

    The body is placed below however many lines the headline really took,
    and its line count is computed from the space left, so text can never
    run over the cell border or over the headline.
    """
    draw.rounded_rectangle([x, y, x + w, y + h], radius=10,
                           fill=PANEL, outline=LIGHTGREY, width=2)
    pad = 14
    story["icon"](draw, x + pad + 13, y + pad + 13, 26)
    draw.text((x + pad + 34, y + pad + 2), story["kicker"],
              font=fonts["kick"], fill=RED)
    head = fit_lines(draw, story["headline"], fonts["head"],
                     w - 2 * pad, 2)
    hy = y + pad + 32
    for line in head:
        draw.text((x + pad, hy), line, font=fonts["head"], fill=INK)
        hy += 24
    body_top = hy + 4
    room = y + h - pad - body_top
    max_body = max(1, room // 20)
    body = fit_lines(draw, story["body"], fonts["body"],
                     w - 2 * pad, max_body)
    by = body_top
    for line in body:
        draw.text((x + pad, by), line, font=fonts["body"], fill=INK)
        by += 20


def draw_lead(draw, x, y, w, h, fonts):
    """The lead panel: big rocket spot, kicker, headline, summary."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=12,
                           fill=PANEL, outline=INK, width=2)
    draw.line([(x + 10, y + 8), (x + w - 10, y + 8)], fill=RED, width=3)
    icon_cx = x + 84
    icon_cy = y + h // 2 + 6
    LEAD["icon"](draw, icon_cx, icon_cy, 120)
    tx = x + 168
    tw = x + w - 24 - tx
    draw.text((tx, y + 22), LEAD["kicker"], font=fonts["kick_big"],
              fill=RED)
    head = fit_lines(draw, LEAD["headline"], fonts["lead_head"], tw, 2)
    hy = y + 50
    for line in head:
        draw.text((tx, hy), line, font=fonts["lead_head"], fill=INK)
        hy += 42
    body = fit_lines(draw, LEAD["body"], fonts["lead_body"], tw, 4)
    by = hy + 6
    for line in body:
        draw.text((tx, by), line, font=fonts["lead_body"], fill=INK)
        by += 27


def build_image():
    """Compose the whole front page and return the Pillow image."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (PAGE, PAGE), CREAM)
    draw = ImageDraw.Draw(img)

    fonts = {
        "mast": load_font(72, bold=True, serif=True),
        "date": load_font(24, bold=True),
        "kick": load_font(15, bold=True),
        "kick_big": load_font(18, bold=True),
        "head": load_font(19, bold=True, serif=True),
        "body": load_font(15),
        "lead_head": load_font(36, bold=True, serif=True),
        "lead_body": load_font(20),
        "mini_head": load_font(17, bold=True),
        "mini": load_font(18),
        "foot": load_font(15),
    }

    # Double-rule frame.
    draw.rectangle([MARGIN, MARGIN, PAGE - MARGIN, PAGE - MARGIN],
                   outline=INK, width=3)
    draw.rectangle([MARGIN + 7, MARGIN + 7, PAGE - MARGIN - 7,
                    PAGE - MARGIN - 7], outline=INK, width=1)

    inner_l = MARGIN + 18
    inner_r = PAGE - MARGIN - 18
    inner_w = inner_r - inner_l

    # Masthead.
    title = "THE WORLD TODAY"
    tw = draw.textlength(title, font=fonts["mast"])
    draw.text(((PAGE - tw) / 2, MARGIN + 22), title,
              font=fonts["mast"], fill=INK)
    rule(draw, MARGIN + 104, inner_l, inner_r, INK, 3)

    # Red date line.
    date_line = "SUNDAY  \u00b7  6 DECEMBER 2026"
    dw = draw.textlength(date_line, font=fonts["date"])
    draw.text(((PAGE - dw) / 2, MARGIN + 116), date_line,
              font=fonts["date"], fill=RED)
    rule(draw, MARGIN + 152, inner_l, inner_r, LIGHTGREY, 1)

    # Lead story panel.
    lead_y = MARGIN + 166
    lead_h = 224
    draw_lead(draw, inner_l, lead_y, inner_w, lead_h, fonts)

    # Grid: three cells on the first row, two wider cells below.
    grid_y = lead_y + lead_h + 18
    cell_h = 172
    gap = 18
    cell_w3 = (inner_w - 2 * gap) // 3
    for i in range(3):
        draw_cell(draw, GRID[i], inner_l + i * (cell_w3 + gap),
                  grid_y, cell_w3, cell_h, fonts)
    cell_w2 = (inner_w - gap) // 2
    row2_y = grid_y + cell_h + gap
    for i in range(2):
        draw_cell(draw, GRID[3 + i], inner_l + i * (cell_w2 + gap),
                  row2_y, cell_w2, cell_h, fonts)

    # "Also today" mini-list.
    mini_y = row2_y + cell_h + 20
    draw.text((inner_l, mini_y), "ALSO TODAY", font=fonts["mini_head"],
              fill=RED)
    rule(draw, mini_y + 26, inner_l, inner_r, LIGHTGREY, 1)
    my = mini_y + 38
    for item in ALSO_TODAY:
        lines = fit_lines(draw, item, fonts["mini"], inner_w - 28, 1)
        for line in lines:
            draw.text((inner_l + 4, my), "\u2022  " + line,
                      font=fonts["mini"], fill=INK)
            my += 26

    # Sources footer.
    foot_y = PAGE - MARGIN - 34
    rule(draw, foot_y - 10, inner_l, inner_r, LIGHTGREY, 1)
    fw = draw.textlength(FOOTER, font=fonts["foot"])
    draw.text(((PAGE - fw) / 2, foot_y), FOOTER,
              font=fonts["foot"], fill=GREY)

    return img


def run():
    """Draw and save, or copy the bundled fallback when Pillow is absent."""
    try:
        from PIL import Image  # noqa: F401  (checked for availability)
    except ImportError:
        shutil.copyfile(BUNDLED, output_path())
        return 0
    try:
        img = build_image()
    except Exception:
        # A font or drawing failure must not leave an empty output:
        # fall back to the bundled image this same program produced.
        if os.path.exists(BUNDLED):
            shutil.copyfile(BUNDLED, output_path())
            return 0
        raise
    img.save(output_path(), format="PNG")
    return 0


if __name__ == "__main__":
    sys.exit(run())
