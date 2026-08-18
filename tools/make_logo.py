"""Render the PropStory mark: app icons, favicons and the IdeaBRD tile logo.

Single source of truth for the artwork — the shapes below are drawn with
Pillow (supersampled, then downsampled) and emitted as SVG from the same
coordinates, so the raster and vector versions cannot drift apart.

    pip install pillow
    python tools/make_logo.py

Outputs (repo-relative):
    idea_logo.png                     IdeaBRD tile logo (1024)
    web/icons/icon-192.png            Android home screen / manifest
    web/icons/icon-512.png            Android splash / manifest
    web/icons/icon-maskable-512.png   Android adaptive icon (safe-zone inset)
    web/icons/apple-touch-icon.png    iOS home screen (180)
    web/icons/favicon-32.png, -16.png
    web/icons/logo.svg                vector source
"""

from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter

# --- palette (matches web/index.html) --------------------------------------
BG_TOP = (27, 43, 61)
BG_BOTTOM = (11, 18, 25)
GLOW = (79, 157, 222)
RIDGE_BACK = (47, 74, 99)
SNOW_BACK = (150, 176, 198)
RIDGE_FRONT = (79, 157, 222)
SNOW_FRONT = (240, 248, 255)
TRACK = (255, 255, 255)

# --- geometry, in a 1024-unit square ---------------------------------------
S = 1024
RADIUS = 228

GLOW_CENTER = (768, 248)
GLOW_R = 104
MOON = (223, 236, 249)
MOON_R = 46

RIDGE_BACK_PTS = [
    (0, 1024), (196, 500), (420, 726), (628, 604), (830, 540), (1024, 772),
    (1024, 1024),
]
RIDGE_FRONT_PTS = [
    (56, 1024), (410, 300), (560, 502), (682, 388), (984, 1024),
]

# Jagged snow lines: everything above these is snow, clipped to the ridge.
SNOWLINE_FRONT = [(0, 470), (180, 436), (330, 474), (430, 430), (540, 476),
                  (660, 436), (790, 478), (1024, 452)]
SNOWLINE_BACK = [(0, 646), (210, 612), (430, 654), (700, 616), (900, 650),
                 (1024, 628)]

# Ski track down the face of the main summit (cubic bezier).
TRACK_BEZIER = [(404, 352), (286, 578), (592, 664), (470, 986)]
TRACK_WIDTH = 32


def _bezier(p0, p1, p2, p3, steps=160):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def _snow_polygon(snowline):
    """Close a snowline into a polygon covering everything above it."""
    return [(-40, -40), (S + 40, -40)] + list(reversed(snowline))


def _scaled(pts, k):
    return [(x * k, y * k) for x, y in pts]


def _mask(size, pts):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def render(size: int, *, safe_zone: float = 1.0, rounded: bool = True) -> Image.Image:
    """Draw the mark at `size` px.

    safe_zone < 1 shrinks the artwork toward the centre and lets the
    background bleed to the edges — what Android maskable icons need.
    """
    ss = 4
    n = size * ss
    k = n / S

    # Background gradient, drawn full-bleed.
    bg = Image.new("RGB", (n, n))
    d = ImageDraw.Draw(bg)
    for y in range(n):
        t = y / max(1, n - 1)
        d.line(
            [(0, y), (n, y)],
            fill=tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)),
        )
    bg = bg.convert("RGBA")

    # Soft glow behind the summit.
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = GLOW_CENTER[0] * k, GLOW_CENTER[1] * k
    r = GLOW_R * k
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GLOW + (210,))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=r * 0.55))
    bg.alpha_composite(glow)

    # Winter moon at the centre of the halo.
    moon = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    mr = MOON_R * k
    ImageDraw.Draw(moon).ellipse(
        [cx - mr, cy - mr, cx + mr, cy + mr], fill=MOON + (255,)
    )
    moon = moon.filter(ImageFilter.GaussianBlur(radius=max(1.0, mr * 0.05)))
    bg.alpha_composite(moon)

    # Artwork layer (ridges, snow, track) — composited so it can be inset.
    art = Image.new("RGBA", (n, n), (0, 0, 0, 0))

    for pts, ridge_color, snowline, snow_color in (
        (RIDGE_BACK_PTS, RIDGE_BACK, SNOWLINE_BACK, SNOW_BACK),
        (RIDGE_FRONT_PTS, RIDGE_FRONT, SNOWLINE_FRONT, SNOW_FRONT),
    ):
        ridge_pts = _scaled(pts, k)
        layer = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon(ridge_pts, fill=ridge_color + (255,))

        snow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        ImageDraw.Draw(snow).polygon(
            _scaled(_snow_polygon(snowline), k), fill=snow_color + (255,)
        )
        layer.alpha_composite(
            Image.composite(snow, Image.new("RGBA", (n, n), (0, 0, 0, 0)),
                            _mask(n, ridge_pts))
        )
        art.alpha_composite(layer)

    # Ski track, clipped to the front ridge.
    # Stamped as overlapping discs rather than a polyline: Pillow's line
    # joints leave visible notches on a tight curve at this width.
    track = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    td = ImageDraw.Draw(track)
    tr = TRACK_WIDTH * k / 2
    for x, y in _scaled(_bezier(*TRACK_BEZIER, steps=900), k):
        td.ellipse([x - tr, y - tr, x + tr, y + tr], fill=TRACK + (238,))
    art.alpha_composite(
        Image.composite(track, Image.new("RGBA", (n, n), (0, 0, 0, 0)),
                        _mask(n, _scaled(RIDGE_FRONT_PTS, k)))
    )

    if safe_zone < 1.0:
        inner = max(1, round(n * safe_zone))
        shrunk = art.resize((inner, inner), Image.LANCZOS)
        art = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        art.alpha_composite(shrunk, dest=((n - inner) // 2, (n - inner) // 2))

    bg.alpha_composite(art)

    if rounded:
        corner = Image.new("L", (n, n), 0)
        ImageDraw.Draw(corner).rounded_rectangle(
            [0, 0, n - 1, n - 1], radius=round(RADIUS * k), fill=255
        )
        bg.putalpha(corner)

    return bg.resize((size, size), Image.LANCZOS)


def svg() -> str:
    def poly(pts):
        return " ".join(f"{x:g},{y:g}" for x, y in pts)

    def hexc(c):
        return "#%02x%02x%02x" % c

    track = _bezier(*TRACK_BEZIER, steps=48)
    track_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in track)
    p0, p1, p2, p3 = TRACK_BEZIER
    track_d = (f"M {p0[0]},{p0[1]} C {p1[0]},{p1[1]} {p2[0]},{p2[1]} "
               f"{p3[0]},{p3[1]}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}" role="img" aria-label="PropStory">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{hexc(BG_TOP)}"/>
      <stop offset="1" stop-color="{hexc(BG_BOTTOM)}"/>
    </linearGradient>
    <filter id="soft" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="{GLOW_R * 0.62:.0f}"/>
    </filter>
    <clipPath id="card"><rect width="{S}" height="{S}" rx="{RADIUS}" ry="{RADIUS}"/></clipPath>
    <clipPath id="back"><polygon points="{poly(RIDGE_BACK_PTS)}"/></clipPath>
    <clipPath id="front"><polygon points="{poly(RIDGE_FRONT_PTS)}"/></clipPath>
  </defs>
  <g clip-path="url(#card)">
    <rect width="{S}" height="{S}" fill="url(#sky)"/>
    <circle cx="{GLOW_CENTER[0]}" cy="{GLOW_CENTER[1]}" r="{GLOW_R}" fill="{hexc(GLOW)}" fill-opacity="0.82" filter="url(#soft)"/>
    <circle cx="{GLOW_CENTER[0]}" cy="{GLOW_CENTER[1]}" r="{MOON_R}" fill="{hexc(MOON)}"/>
    <polygon points="{poly(RIDGE_BACK_PTS)}" fill="{hexc(RIDGE_BACK)}"/>
    <g clip-path="url(#back)"><polygon points="{poly(_snow_polygon(SNOWLINE_BACK))}" fill="{hexc(SNOW_BACK)}"/></g>
    <polygon points="{poly(RIDGE_FRONT_PTS)}" fill="{hexc(RIDGE_FRONT)}"/>
    <g clip-path="url(#front)"><polygon points="{poly(_snow_polygon(SNOWLINE_FRONT))}" fill="{hexc(SNOW_FRONT)}"/></g>
    <g clip-path="url(#front)">
      <path d="{track_d}" fill="none" stroke="{hexc(TRACK)}" stroke-opacity="0.93"
            stroke-width="{TRACK_WIDTH}" stroke-linecap="round"/>
    </g>
  </g>
</svg>
"""


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    icons = os.path.join(root, "web", "icons")
    os.makedirs(icons, exist_ok=True)

    outputs = [
        (os.path.join(root, "idea_logo.png"), 1024, 1.0, True),
        (os.path.join(icons, "icon-512.png"), 512, 1.0, True),
        (os.path.join(icons, "icon-192.png"), 192, 1.0, True),
        # Android adaptive icons crop to a circle inscribed in ~80% of the
        # canvas, so the artwork is inset and the background bleeds full-square.
        (os.path.join(icons, "icon-maskable-512.png"), 512, 0.76, False),
        (os.path.join(icons, "apple-touch-icon.png"), 180, 1.0, True),
        (os.path.join(icons, "favicon-32.png"), 32, 1.0, True),
        (os.path.join(icons, "favicon-16.png"), 16, 1.0, True),
    ]
    for path, size, safe, rounded in outputs:
        render(size, safe_zone=safe, rounded=rounded).save(path)
        print(f"wrote {os.path.relpath(path, root)} ({size}px)")

    svg_path = os.path.join(icons, "logo.svg")
    with open(svg_path, "w") as fh:
        fh.write(svg())
    print(f"wrote {os.path.relpath(svg_path, root)}")


if __name__ == "__main__":
    main()
