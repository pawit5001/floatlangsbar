"""
Generate app_icon.ico for Floating Lang Bar.
Run once: python make_icon.py
"""

from PIL import Image, ImageDraw, ImageFont
import math, os

SIZES = [16, 32,48, 64, 128, 256]

BG      = (17, 17, 32, 255)        # #111120
CARD    = (28, 28, 47, 255)        # #1c1c2f
AC      = (124, 108, 246, 255)     # #7c6cf6  accent purple
AC_DARK = (90, 75, 200, 255)
WHITE   = (232, 232, 244, 255)
DIM     = (96, 96, 138, 180)


def draw_icon(size: int) -> Image.Image:
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad  = max(1, size // 16)
    r    = size // 7          # corner radius

    # ── Rounded card background ──────────────────────────────────────────────
    def rounded_rect(d, xy, radius, fill):
        x0, y0, x1, y1 = xy
        d.rectangle([x0 + radius, y0, x1 - radius, y1], fill=fill)
        d.rectangle([x0, y0 + radius, x1, y1 - radius], fill=fill)
        d.ellipse([x0, y0, x0 + radius*2, y0 + radius*2], fill=fill)
        d.ellipse([x1 - radius*2, y0, x1, y0 + radius*2], fill=fill)
        d.ellipse([x0, y1 - radius*2, x0 + radius*2, y1], fill=fill)
        d.ellipse([x1 - radius*2, y1 - radius*2, x1, y1], fill=fill)

    rounded_rect(draw, (pad, pad, size - pad, size - pad), r, CARD)

    # ── Globe outline (circle + meridians) ───────────────────────────────────
    cx, cy = size // 2, size // 2
    globe_r = int(size * 0.34)
    lw      = max(1, size // 32)

    # Outer circle
    draw.ellipse(
        [cx - globe_r, cy - globe_r, cx + globe_r, cy + globe_r],
        outline=AC, width=lw,
    )
    # Horizontal equator line
    draw.line(
        [cx - globe_r, cy, cx + globe_r, cy],
        fill=AC, width=lw,
    )
    # Vertical meridian
    draw.line(
        [cx, cy - globe_r, cx, cy + globe_r],
        fill=AC, width=lw,
    )
    # Two elliptical longitude arcs (approximate with arc)
    oval_w = int(globe_r * 0.55)
    draw.arc(
        [cx - oval_w, cy - globe_r, cx + oval_w, cy + globe_r],
        start=0, end=360, fill=AC, width=lw,
    )

    # ── "A" letter badge bottom-right ────────────────────────────────────────
    badge_r  = int(size * 0.22)
    bx       = size - pad - badge_r
    by       = size - pad - badge_r

    # Circle fill
    draw.ellipse(
        [bx - badge_r, by - badge_r, bx + badge_r, by + badge_r],
        fill=AC_DARK,
    )
    draw.ellipse(
        [bx - badge_r, by - badge_r, bx + badge_r, by + badge_r],
        outline=CARD, width=max(1, size // 40),
    )

    # Letter "A" inside badge
    font_size = max(8, int(badge_r * 1.1))
    try:
        font = ImageFont.truetype("segoeui.ttf", font_size)
    except Exception:
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except Exception:
            font = ImageFont.load_default()

    letter = "A"
    bbox   = draw.textbbox((0, 0), letter, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        (bx - tw // 2 - bbox[0], by - th // 2 - bbox[1]),
        letter, font=font, fill=WHITE,
    )

    return img


def main():
    frames = []
    for s in SIZES:
        frames.append(draw_icon(s))

    out = os.path.join(os.path.dirname(__file__), "app_icon.ico")
    frames[0].save(
        out,
        format="ICO",
        sizes=[(s, s) for s in SIZES],
        append_images=frames[1:],
    )
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
