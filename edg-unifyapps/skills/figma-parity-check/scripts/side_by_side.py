#!/usr/bin/env python3
"""Put a Figma frame and a built-page screenshot side by side for a parity check.

Usage:
  python side_by_side.py figma.png built.png -o parity_home.png
  python side_by_side.py figma.png built.png -o crop_header.png --crop 0,0,1080,300
  python side_by_side.py figma.png built.png -o parity_home.png --height 1600 --grid 100

--crop x,y,w,h is given in the coordinates of the BUILT image; the same relative
region is cut from the Figma image (both are scaled to the same width first), so the
two crops line up when the screens have the same aspect ratio.
--grid N draws a faint line every N pixels (after scaling) to help compare spacing.
Requires Pillow (pip install pillow).
"""
import argparse
import sys

from PIL import Image, ImageDraw, ImageFont


def load(path):
    img = Image.open(path)
    if img.mode != "RGB":
        bg = Image.new("RGB", img.size, "white")
        bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
        img = bg
    return img


def scale_to_width(img, width):
    if img.width == width:
        return img
    h = round(img.height * width / img.width)
    return img.resize((width, h), Image.LANCZOS)


def scale_to_height(img, height):
    if img.height == height:
        return img
    w = round(img.width * height / img.height)
    return img.resize((w, height), Image.LANCZOS)


def get_font(size):
    for name in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_grid(img, step):
    if step <= 0:
        return img
    img = img.copy()
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(step, img.height, step):
        d.line([(0, y), (img.width, y)], fill=(255, 0, 80, 60), width=1)
    for x in range(step, img.width, step):
        d.line([(x, 0), (x, img.height)], fill=(255, 0, 80, 60), width=1)
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("figma")
    ap.add_argument("built")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--height", type=int, default=1400, help="height of each panel (default 1400)")
    ap.add_argument("--crop", help="x,y,w,h in built-image pixels")
    ap.add_argument("--grid", type=int, default=0, help="grid step in output pixels (0 = off)")
    ap.add_argument("--labels", default="Figma,Built", help="two labels, comma separated")
    a = ap.parse_args()

    fig, built = load(a.figma), load(a.built)

    if a.crop:
        try:
            x, y, w, h = (int(v) for v in a.crop.split(","))
        except ValueError:
            sys.exit("--crop must be x,y,w,h")
        fig = scale_to_width(fig, built.width)
        built = built.crop((x, y, x + w, y + h))
        fig = fig.crop((x, y, min(x + w, fig.width), min(y + h, fig.height)))

    height = min(a.height, built.height) if a.crop else a.height
    fig = draw_grid(scale_to_height(fig, height), a.grid)
    built = draw_grid(scale_to_height(built, height), a.grid)

    labels = [s.strip() for s in a.labels.split(",")][:2]
    pad, head = 24, 56
    out = Image.new("RGB", (fig.width + built.width + pad * 3, height + head + pad), "#f4f6fa")
    d = ImageDraw.Draw(out)
    font = get_font(28)
    out.paste(fig, (pad, head))
    out.paste(built, (pad * 2 + fig.width, head))
    d.text((pad, 14), labels[0], fill="#003594", font=font)
    d.text((pad * 2 + fig.width, 14), labels[1] if len(labels) > 1 else "Built", fill="#003594", font=font)
    out.save(a.out)
    print(f"saved {a.out} ({out.width}x{out.height})")


if __name__ == "__main__":
    main()
