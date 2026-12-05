"""Render a square image card for a post. Needs Pillow: pip install pillow

  python scripts/make_card.py out.png --title "..." --subtitle "..." [--theme blue] [--tag "SAMPLE"]
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE, PAD = 1200, 96
THEMES = {"blue": ("#0b1f3a", "#4da3ff"), "green": ("#0e2a1f", "#3ddc97"), "orange": ("#2b1708", "#ffa53d")}
FONTS = {True: ("segoeuib.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"),
         False: ("segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf")}


def font(size, bold=False):
    for name in FONTS[bold]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def wrap(draw, text, face, width):
    lines = [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if draw.textlength(candidate, font=face) <= width or not lines[-1]:
            lines[-1] = candidate
        else:
            lines.append(word)
    return lines


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path)
    p.add_argument("--title", required=True)
    p.add_argument("--subtitle", default="")
    p.add_argument("--theme", choices=THEMES, default="blue")
    p.add_argument("--tag", default="")
    a = p.parse_args()
    background, accent = THEMES[a.theme]
    image = Image.new("RGB", (SIZE, SIZE), background)
    draw = ImageDraw.Draw(image)
    draw.rectangle((PAD, PAD, PAD + 140, PAD + 14), fill=accent)
    if a.tag:
        draw.text((SIZE - PAD, PAD - 8), a.tag, font=font(34, True), fill=accent, anchor="ra")
    y = 300
    for line in wrap(draw, a.title, font(104, True), SIZE - 2 * PAD):
        draw.text((PAD, y), line, font=font(104, True), fill="white")
        y += 130
    y += 40
    for line in wrap(draw, a.subtitle, font(48), SIZE - 2 * PAD):
        draw.text((PAD, y), line, font=font(48), fill=accent)
        y += 68
    if y > SIZE - PAD:
        p.error("text does not fit on the card; shorten it")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(a.out, optimize=True)
    print(a.out)


if __name__ == "__main__":
    main()
