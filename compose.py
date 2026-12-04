"""Render the 4 December 2026 front page into assets/entry.png.

A newspaper front page for one day: masthead, red date line, a wide
banner cut from the generated hero artwork, one lead story, three
columns, and a ticker of the day's other headlines. All drawing is
Pillow; running this file again produces the identical PNG."""

import pathlib

from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
ART_DIR = HERE / "assets"
HERO_FILE = ART_DIR / "media-generation-news-20261204-hero-0-21ee6bb4-7936-473e-86e6-62cdadc31b4d.webp"
OUT_FILE = ART_DIR / "entry.png"

PAGE_W, PAGE_H = 1024, 1024
MARGIN = 44
RIGHT = 980
BYTE_CAP = 1_048_576

CREAM = (244, 239, 228)
INK = (24, 24, 26)
BRICK = (178, 34, 34)
BODY_INK = (52, 50, 46)
MUTED = (96, 92, 84)
RULE = (180, 172, 158)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
FACES = {
    "serif_bold": FONT_DIR + "/DejaVuSerif-Bold.ttf",
    "serif": FONT_DIR + "/DejaVuSerif.ttf",
    "sans": FONT_DIR + "/DejaVuSans.ttf",
    "sans_bold": FONT_DIR + "/DejaVuSans-Bold.ttf",
}


def face(kind, size):
    return ImageFont.truetype(FACES[kind], size)


def fit_lines(draw, text, fnt, width):
    """Greedy word wrap: lines as wide as will fit, measured with draw."""
    out, current = [], ""
    for word in text.split():
        candidate = (current + " " + word).strip()
        if not current or draw.textlength(candidate, font=fnt) <= width:
            current = candidate
            continue
        out.append(current)
        current = word
    if current:
        out.append(current)
    return out


def story_block(draw, left, top, width, story, head_size, body_size):
    """One story: brick-red tag, serif headline, sans body. Returns y below."""
    tag = face("sans_bold", 20 if width >= 400 else 18)
    head = face("serif_bold", head_size)
    body = face("sans", body_size)
    draw.text((left, top), story["tag"], font=tag, fill=BRICK)
    y = top + 30
    for line in fit_lines(draw, story["head"], head, width):
        draw.text((left, y), line, font=head, fill=INK)
        y += head_size + 6
    y += 2
    for line in fit_lines(draw, story["body"], body, width):
        draw.text((left, y), line, font=body, fill=BODY_INK)
        y += body_size + 4
    return int(y)


def banner_block(page, draw):
    """Cut the hero art to a 936x280 banner under the masthead, plus caption."""
    if not HERO_FILE.is_file():
        raise SystemExit(f"hero artwork missing: {HERO_FILE}")
    hero = Image.open(HERO_FILE).convert("RGB")
    w, h = hero.size
    ratio = 936 / 260
    if w / h > ratio:
        new_w = int(h * ratio)
        x0 = (w - new_w) // 2
        hero = hero.crop((x0, 0, x0 + new_w, h))
    else:
        new_h = int(w / ratio)
        y0 = (h - new_h) // 2
        hero = hero.crop((0, y0, w, y0 + new_h))
    hero = hero.resize((936, 260), Image.LANCZOS)
    page.paste(hero, (MARGIN, 188))
    caption = face("sans", 18)
    draw.text(
        (MARGIN, 456),
        "An oil tanker in the Strait of Hormuz, where Iran vowed to break a U.S. naval blockade.",
        font=caption,
        fill=MUTED,
    )
    return 488


def main():
    page = Image.new("RGB", (PAGE_W, PAGE_H), CREAM)
    draw = ImageDraw.Draw(page)

    # Masthead.
    mast = face("serif_bold", 84)
    draw.text((MARGIN, 14), "THE WORLD", font=mast, fill=INK)
    draw.line((MARGIN, 120, RIGHT, 120), fill=INK, width=4)
    dateline = face("sans_bold", 26)
    draw.text((MARGIN, 132), "FRIDAY, 4 DECEMBER 2026", font=dateline, fill=BRICK)
    right_tag = face("sans_bold", 26)
    label = "ONE DAY IN ONE PAGE"
    draw.text((RIGHT - draw.textlength(label, font=right_tag), 132), label, font=right_tag, fill=INK)
    draw.line((MARGIN, 172, RIGHT, 172), fill=RULE, width=2)

    y = banner_block(page, draw)

    lead = {
        "tag": "LEAD  •  MIDDLE EAST",
        "head": "HORMUZ STANDOFF: IRAN VOWS TO BREAK U.S. OIL BLOCKADE",
        "body": (
            "Iranian leaders vowed to break the U.S. naval blockade on Iranian oil "
            "exports through the Strait of Hormuz, as Tehran braces for unrest ahead "
            "of the anniversary of January's anti-regime protests."
        ),
    }
    y = story_block(draw, MARGIN, y + 8, 936, lead, 40, 22)
    draw.line((MARGIN, y + 10, RIGHT, y + 10), fill=RULE, width=2)
    y += 24

    cols = [
        {
            "tag": "ASIA",
            "head": "Kim ends first state visit to China in 44 years",
            "body": (
                "Kim Jong Un ended his China visit after talks with Xi Jinping. "
                "Trump and Xi meet at the G20 on 14-15 December."
            ),
        },
        {
            "tag": "EUROPE",
            "head": "Kyiv mall strike kills four; Estonia shuts border",
            "body": (
                "Russian strikes hit a Kyiv shopping mall, killing four. "
                "Estonia closed its border with Russia."
            ),
        },
        {
            "tag": "TECH",
            "head": "Nvidia chief grilled by U.S. Senate on China chips",
            "body": (
                "Jensen Huang testified on compliance with China chip-export "
                "restrictions."
            ),
        },
    ]
    col_w = 296
    gap = 24
    tops = []
    for i, story in enumerate(cols):
        left = MARGIN + i * (col_w + gap)
        if i:
            draw.line((left - 12, y, left - 12, y + 190), fill=RULE, width=1)
        tops.append(story_block(draw, left, y, col_w, story, 25, 18))
    y = max(tops) + 16
    draw.line((MARGIN, y, RIGHT, y), fill=INK, width=3)
    y += 10

    ticker = face("sans_bold", 19)
    tick_lines = fit_lines(
        draw,
        "ALSO: Oxford names 'Slopaganda' its word of the year  •  Trump calls Nobel Prize "
        "'politically controlled'  •  India passes women's reservation bills  •  Nepal "
        "flood toll 5,366",
        ticker,
        936,
    )
    for line in tick_lines:
        draw.text((MARGIN, y), line, font=ticker, fill=BODY_INK)
        y += 26

    page.save(OUT_FILE, "PNG", optimize=True)
    size = OUT_FILE.stat().st_size
    print(f"entry.png: {PAGE_W}x{PAGE_H}, {size} bytes")
    if size > BYTE_CAP:
        raise SystemExit(f"entry.png is {size} bytes, over the 1 MiB cap")


if __name__ == "__main__":
    main()
