"""Tegner appens ikon og logo (brand-billeder til Home Assistant).

Kør:  python tools/lav_logo.py
Skriver custom_components/advanced_floor_heating/brand/ (icon, logo og mørke varianter, også @2x) og
docs/logo.png (til README).
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAND = os.path.join(ROOT, "custom_components", "advanced_floor_heating", "brand")
S = 1024                      # tegnes stort og skaleres ned (bløde kanter)
NAVY_TOP, NAVY_BOTTOM = (28, 62, 98), (10, 26, 44)
WARM_A, WARM_B = (255, 176, 59), (255, 84, 61)      # rør: fra amber til rødorange
WAVE = (255, 214, 153)
TEXT_LIGHT, TEXT_DARK = (22, 50, 79), (240, 244, 248)


def gradient(size, top, bottom, horizontal=False):
    img = Image.new("RGB", (size, size))
    px = img.load()
    for i in range(size):
        t = i / (size - 1)
        col = tuple(round(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        for j in range(size):
            px[(i, j) if horizontal else (j, i)] = col
    return img


def thick_line(draw, points, width, fill=255):
    """Streg med runde ender og runde knæk."""
    r = width / 2
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        draw.line([(x0, y0), (x1, y1)], fill=fill, width=int(width))
    for x, y in points:
        draw.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def serpentine():
    """Gulvvarmerøret: fire vandrette løb med halvcirkler i enderne."""
    left, right, radius = 270, 754, 70
    ys = [470, 610, 750, 890]
    pts = [(150, ys[0])]
    for n, y in enumerate(ys):
        a, b = (left, right) if n % 2 == 0 else (right, left)
        pts.append((a, y))
        pts.append((b, y))
        if n < len(ys) - 1:
            cx = b
            direction = 1 if n % 2 == 0 else -1
            for step in range(1, 25):
                ang = -math.pi / 2 + math.pi * step / 24
                pts.append((cx + direction * radius * math.cos(ang), y + radius + radius * math.sin(ang)))
    pts.append((874 if len(ys) % 2 == 0 else 874, ys[-1]))
    return pts


def icon():
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=230, fill=255)
    base = gradient(S, NAVY_TOP, NAVY_BOTTOM).convert("RGBA")

    pipe_mask = Image.new("L", (S, S), 0)
    thick_line(ImageDraw.Draw(pipe_mask), serpentine(), 52)
    pipe = gradient(S, WARM_A, WARM_B).convert("RGBA")
    base.paste(pipe, (0, 0), pipe_mask)

    # varmebølger over røret
    waves = Image.new("L", (S, S), 0)
    wd = ImageDraw.Draw(waves)
    for cx in (330, 512, 694):
        pts = [(cx + 26 * math.sin((y - 120) / 34.0), y) for y in range(120, 372, 4)]
        thick_line(wd, pts, 26)
    wave_layer = Image.new("RGBA", (S, S), WAVE + (0,))
    wave_layer.putalpha(waves.point(lambda v: int(v * 0.9)))
    base.alpha_composite(wave_layer)

    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(base, (0, 0), mask)
    return out


def font(size):
    for name in ("segoeuib.ttf", "seguisb.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        for folder in ("C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu"):
            path = os.path.join(folder, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def logo(ic, text_color, height=1024):
    """Ikon og navn side om side (to linjer)."""
    ic = ic.resize((height, height), Image.LANCZOS)
    f = font(int(height * 0.30))
    lines = ("Advanced", "Floor Heating")
    gap = int(height * 0.07)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    widths = [probe.textlength(t, font=f) for t in lines]
    line_h = int(height * 0.36)
    width = height + gap + int(max(widths)) + int(height * 0.04)
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    out.alpha_composite(ic, (0, 0))
    d = ImageDraw.Draw(out)
    y0 = (height - 2 * line_h) // 2
    for n, t in enumerate(lines):
        d.text((height + gap, y0 + n * line_h), t, font=f, fill=text_color + (255,))
    return out


def save(img, name, height):
    w = round(img.width * height / img.height)
    img.resize((w, height), Image.LANCZOS).save(os.path.join(BRAND, name), optimize=True)


def main():
    os.makedirs(BRAND, exist_ok=True)
    ic = icon()
    save(ic, "icon.png", 256)
    save(ic, "icon@2x.png", 512)
    for suffix, color in (("", TEXT_LIGHT), ("dark_", TEXT_DARK)):
        lg = logo(ic, color)
        save(lg, f"{suffix}logo.png", 256)
        save(lg, f"{suffix}logo@2x.png", 512)
    docs = os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)
    ic.resize((256, 256), Image.LANCZOS).save(os.path.join(docs, "logo.png"), optimize=True)
    print("Skrev", BRAND)


if __name__ == "__main__":
    main()
