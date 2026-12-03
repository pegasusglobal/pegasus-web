"""Original artwork for the experimental cupping post.

Writes:
  assets/blog/cata-experimental-2026/oak-dark.webp     seamless dark oak tile for the page background
  assets/blog/cata-experimental-2026/oak-head.webp     lighter oak used on the barrel heads
  blog-src/features/cata-experimental-2026/hero.svg    barrel cellar (one-point perspective) for the push-in hero
  blog-src/features/cata-experimental-2026/dry-process.svg   cut-away barrel: green coffee rests dry inside

Run with /usr/bin/python3 (needs numpy + Pillow):
    /usr/bin/python3 blog-src/features/cata-experimental-2026/generate-art.py
"""
import math
import pathlib
import random

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ASSETS = ROOT / "assets/blog/cata-experimental-2026"
rng = np.random.default_rng(27)
random.seed(27)


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- textures
def periodic_noise(n, sx, sy, seed):
    """Seamless Gaussian field: white noise filtered in frequency space (sx, sy = feature size in px)."""
    r = np.random.default_rng(seed)
    white = r.standard_normal((n, n))
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    filt = np.exp(-((fx * sx) ** 2 + (fy * sy) ** 2) * 2 * math.pi ** 2)
    out = np.real(np.fft.ifft2(np.fft.fft2(white) * filt))
    return (out - out.mean()) / out.std()


def ramp(t, stops):
    t = np.clip(t, 0, 1)
    xs = [s[0] for s in stops]
    rgb = np.stack([np.interp(t, xs, [s[1][i] for s in stops]) for i in range(3)], -1)
    return rgb


def oak(n, seed, stops, fiber=1.0, ring=0.55):
    fibers = periodic_noise(n, 1.2, 60, seed) * 0.55 + periodic_noise(n, 0.6, 140, seed + 1) * 0.35  # long, thin
    bands = periodic_noise(n, 18, 260, seed + 2)                                                    # soft growth bands
    warp = periodic_noise(n, 40, 40, seed + 3) * 6
    yy = (np.arange(n)[:, None] + warp) / n
    rings = np.sin(2 * math.pi * (yy * 7 + bands * 0.25)) * 0.5 + 0.5                               # periodic in y
    t = 0.5 + fibers * 0.16 * fiber + (rings - 0.5) * 0.22 * ring + bands * 0.08
    return Image.fromarray(np.uint8(ramp(t, stops)))


ASSETS.mkdir(parents=True, exist_ok=True)
oak(512, 5, [(0, (17, 11, 7)), (0.5, (25, 17, 11)), (1, (35, 24, 15))], fiber=0.8, ring=0.5).save(ASSETS / "oak-dark.webp", quality=78, method=6)
head = oak(256, 9, [(0, (74, 44, 24)), (0.5, (118, 74, 40)), (1, (160, 108, 62))], fiber=1.3, ring=0.9)
head.transpose(Image.Transpose.ROTATE_90).save(ASSETS / "oak-head.webp", quality=80, method=6)  # grain runs vertically

# ---------------------------------------------------------------- hero cellar
# One-point-perspective aisle between barrel racks. feature.js dollies the camera forward one barrel
# module (DZ) every 5 s; the aisle is periodic, so the loop has no visible cut. The doorway stays put.
W, H = 1600, 1000
VX, VY, FOC = 800, 470, 800
WALL, R, FLOOR, CEIL = 700, 150, 450, -640
Z0, DZ, N = 880, 330, 11          # first slot, module depth, slots per wall
ZFAR = Z0 + (N - 1) * DZ          # the farthest slot is fully faded, so barrels appear there unseen
ZEND = ZFAR + 420
ROWS = [FLOOR - R, FLOOR - 3 * R - 8, FLOOR - 5 * R - 16]


def sx(X, z):
    return VX + X * FOC / z


def sy(Y, z):
    return VY + Y * FOC / z


def head_geom(side, Y, z):
    x0, x1 = sx(side * WALL, z - R), sx(side * WALL, z + R)
    return (x0 + x1) / 2, sy(Y, z), abs(x1 - x0) / 2, R * FOC / z


def fog(z):
    return min(1.0, max(0.0, (z - 900) / (ZFAR - 900))) ** 1.25 * 0.9


def fade(z):
    return min(1.0, max(0.0, (ZFAR - z) / DZ))


def head_g(side, row, z):
    cx, cy, rx, ry = head_geom(side, ROWS[row], z)
    flip = -1 if side < 0 else 1  # mirror so the lit edge always faces the aisle
    label = ""
    if row == 1:
        word = "RON" if side < 0 else "WHISKEY"
        mirror = ' transform="scale(-1 1)"' if flip < 0 else ""
        label = f'<text class="chalk" x="0" y="12" text-anchor="middle"{mirror}>{word}</text>'
    return (f'<g class="h" data-side="{side}" data-row="{row}" data-z="{z}" opacity="{fade(z):.2f}" '
            f'transform="translate({f(cx)} {f(cy)}) scale({f(flip * rx / 100)} {f(ry / 100)})">'
            f'<use href="#cxHead"/>{label}<circle class="fog" r="108" opacity="{fog(z):.2f}"/></g>')


def quad(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{f(x)},{f(y)}" for x, y in pts)}" fill="{fill}"{extra}/>'


def beam_pts(z, t=50):
    return [(sx(-WALL - 120, z), sy(CEIL, z)), (sx(WALL + 120, z), sy(CEIL, z)),
            (sx(WALL + 120, z), sy(CEIL + t, z)), (sx(-WALL - 120, z), sy(CEIL + t, z))]


slots = [Z0 + k * DZ for k in range(-1, N)]   # slot -1 is just leaving the frame
parts = []
bw = [(sx(-WALL - 60, ZEND), sy(CEIL, ZEND)), (sx(WALL + 60, ZEND), sy(CEIL, ZEND)),
      (sx(WALL + 60, ZEND), sy(FLOOR, ZEND)), (sx(-WALL - 60, ZEND), sy(FLOOR, ZEND))]
parts.append(quad(bw, "#24170e"))
dw, dh = 220, 560
door = (f'M{f(sx(-dw, ZEND))},{f(sy(FLOOR, ZEND))} L{f(sx(-dw, ZEND))},{f(sy(FLOOR - dh + dw, ZEND))} '
        f'A{f(dw * FOC / ZEND)},{f(dw * FOC / ZEND)} 0 0 1 {f(sx(dw, ZEND))},{f(sy(FLOOR - dh + dw, ZEND))} '
        f'L{f(sx(dw, ZEND))},{f(sy(FLOOR, ZEND))} Z')
parts.append(f'<path d="{door}" fill="url(#cxDoor)"/>')
ZN = 200
parts.append(quad([(sx(-WALL - 200, ZN), sy(FLOOR, ZN)), (sx(WALL + 200, ZN), sy(FLOOR, ZN)),
                   (sx(WALL + 60, ZEND), sy(FLOOR, ZEND)), (sx(-WALL - 60, ZEND), sy(FLOOR, ZEND))], "url(#cxFloor)"))
parts.append(quad([(sx(-WALL - 200, ZN), sy(CEIL, ZN)), (sx(WALL + 200, ZN), sy(CEIL, ZN)),
                   (sx(WALL + 60, ZEND), sy(CEIL, ZEND)), (sx(-WALL - 60, ZEND), sy(CEIL, ZEND))], "url(#cxCeil)"))
# joints along the aisle never change under a forward dolly; cross joints move with it
long_j = "".join(f'<line x1="{f(sx(X, ZN))}" y1="{f(sy(FLOOR, ZN))}" x2="{f(sx(X, ZEND))}" y2="{f(sy(FLOOR, ZEND))}"/>' for X in range(-900, 901, 150))
cross_j = "".join(f'<line data-z="{z}" x1="{f(sx(-WALL - 200, z))}" y1="{f(sy(FLOOR, z))}" x2="{f(sx(WALL + 200, z))}" y2="{f(sy(FLOOR, z))}" opacity="{fade(z):.2f}"/>'
                  for z in [Z0 + DZ * (k - 0.5) for k in range(-1, N)])
parts.append(f'<g class="joints">{long_j}<g class="xj">{cross_j}</g></g>')
parts.append(f'<ellipse cx="{VX}" cy="{f(sy(FLOOR, 2200))}" rx="190" ry="60" fill="url(#cxPool)"/>')
rays = []
for a_, b_, o in [(-70, -20, .10), (-10, 35, .14), (40, 90, .08)]:
    rays.append(quad([(sx(a_, ZEND), sy(FLOOR - 470, ZEND)), (sx(b_, ZEND), sy(FLOOR - 470, ZEND)),
                      (sx(b_ * 9, Z0), sy(FLOOR, Z0)), (sx(a_ * 9, Z0), sy(FLOOR, Z0))], "url(#cxRay)", f' opacity="{o}"'))
parts.append(f'<g class="rays">{"".join(rays)}</g>')
parts.append('<g class="beams">' + "".join(
    f'<polygon data-z="{z}" points="{" ".join(f"{f(x)},{f(y)}" for x, y in beam_pts(z))}" fill="#1c120b" opacity="{fade(z):.2f}"/>' for z in slots) + '</g>')
# rack rails run along the aisle, so they are static too
for side in (-1, 1):
    for Y in ROWS:
        yr = Y + R + 4
        parts.append(quad([(sx(side * (WALL + 40), ZN), sy(yr, ZN)), (sx(side * (WALL + 40), ZFAR), sy(yr, ZFAR)),
                           (sx(side * (WALL + 40), ZFAR), sy(yr + 14, ZFAR)), (sx(side * (WALL + 40), ZN), sy(yr + 14, ZN))], "#24170e"))
heads = [head_g(side, row, z) for z in reversed(slots) for side in (-1, 1) for row in range(3)]
parts.append(f'<g class="heads">{"".join(heads)}</g>')

motes = []
for _ in range(46):
    x, y = random.uniform(420, 1180), random.uniform(160, 820)
    rr = random.uniform(1.2, 3.4)
    motes.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rr)}" style="--d:{random.uniform(5, 11):.1f}s;--o:{random.uniform(-6, 0):.1f}s"/>')

cam = f'data-vx="{VX}" data-vy="{VY}" data-foc="{FOC}" data-wall="{WALL}" data-r="{R}" data-floor="{FLOOR}" data-ceil="{CEIL}" data-dz="{DZ}" data-zfar="{ZFAR}" data-rows="{",".join(str(r) for r in ROWS)}"'
hero = f'''<svg class="cx-hero-art" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false" {cam}>
  <defs>
    <clipPath id="cxHeadClip"><circle r="100"/></clipPath>
    <linearGradient id="cxHeadLight" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset=".55" stop-color="#000" stop-opacity=".08"/><stop offset="1" stop-color="#ffcf8a" stop-opacity=".22"/></linearGradient>
    <symbol id="cxHead" overflow="visible">
      <circle r="107" fill="#1d1510"/>
      <circle r="104" fill="none" stroke="#3a2f27" stroke-width="5"/>
      <g clip-path="url(#cxHeadClip)">
        <image href="/assets/blog/cata-experimental-2026/oak-head.webp" x="-100" y="-100" width="200" height="200" preserveAspectRatio="none"/>
        <rect x="-100" y="-100" width="200" height="200" fill="url(#cxHeadLight)"/>
        <path d="M-62 -100V100M-22 -100V100M20 -100V100M60 -100V100" stroke="#2b190d" stroke-width="2.4" opacity=".55"/>
        <circle r="88" fill="none" stroke="#2a180c" stroke-width="3" opacity=".6"/>
      </g>
      <circle r="99" fill="none" stroke="#120c08" stroke-width="5"/>
      <path d="M70 -72 A100 100 0 0 1 72 70" fill="none" stroke="#e9b97a" stroke-width="2.5" opacity=".45"/>
      <circle cx="0" cy="58" r="7" fill="#2a180c"/><circle cx="0" cy="58" r="4" fill="#4a2e18"/>
    </symbol>
    <radialGradient id="cxDoor" cx=".5" cy=".7" r=".8"><stop offset="0" stop-color="#ffe2a8"/><stop offset=".45" stop-color="#f3a64a"/><stop offset="1" stop-color="#8a4a1c"/></radialGradient>
    <linearGradient id="cxFloor" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#140d09"/><stop offset=".7" stop-color="#2b1d13"/><stop offset="1" stop-color="#4a2d17"/></linearGradient>
    <linearGradient id="cxCeil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0705"/><stop offset="1" stop-color="#2a1a10"/></linearGradient>
    <radialGradient id="cxPool"><stop offset="0" stop-color="#f3a64a" stop-opacity=".35"/><stop offset="1" stop-color="#f3a64a" stop-opacity="0"/></radialGradient>
    <linearGradient id="cxRay" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd69a" stop-opacity=".9"/><stop offset="1" stop-color="#ffd69a" stop-opacity="0"/></linearGradient>
    <radialGradient id="cxGlow" cx=".5" cy=".47" r=".5"><stop offset="0" stop-color="#ffb35c" stop-opacity=".42"/><stop offset=".5" stop-color="#ff9a3c" stop-opacity=".1"/><stop offset="1" stop-color="#ff9a3c" stop-opacity="0"/></radialGradient>
    <radialGradient id="cxVignette" cx=".5" cy=".5" r=".75"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".78"/></radialGradient>
  </defs>
  <g class="cx-scene">
    {"".join(parts)}
    <rect width="{W}" height="{H}" fill="url(#cxGlow)"/>
  </g>
  <g class="cx-motes">{"".join(motes)}</g>
  <rect width="{W}" height="{H}" fill="url(#cxVignette)"/>
</svg>'''
(HERE / "hero.svg").write_text(hero, encoding="utf-8")

# ---------------------------------------------------------------- dry process cut-away
DW, DH = 900, 520
cx0, cx1, top, bot = 150, 750, 120, 420
mid = (top + bot) / 2


def bulge(x):  # barrel profile: widest in the middle
    t = (x - cx0) / (cx1 - cx0)
    return 0.86 + 0.18 * math.sin(math.pi * t)


def prof(y_off, steps=40):
    pts = []
    for i in range(steps + 1):
        x = cx0 + (cx1 - cx0) * i / steps
        pts.append((x, mid + y_off * bulge(x)))
    return pts


upper, lower = prof(top - mid), prof(bot - mid)
body = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in upper) + " L" + " L".join(f"{f(x)},{f(y)}" for x, y in reversed(lower)) + " Z"
staves = "".join(
    f'<path d="M{" L".join(f"{f(x)},{f(y)}" for x, y in prof((top - mid) * s))}" fill="none" stroke="#3b2212" stroke-width="2" opacity=".55"/>'
    for s in (0.72, 0.44, 0.16, -0.12, -0.40, -0.68))
hoops = "".join(
    f'<path d="M{f(x)},{f(mid + (top - mid) * bulge(x) - 2)} Q{f(x + 16)},{f(mid)} {f(x)},{f(mid + (bot - mid) * bulge(x) + 2)}" fill="none" stroke="#231a14" stroke-width="15" stroke-linecap="round"/>'
    f'<path d="M{f(x - 5)},{f(mid + (top - mid) * bulge(x) + 4)} Q{f(x + 11)},{f(mid)} {f(x - 5)},{f(mid + (bot - mid) * bulge(x) - 4)}" fill="none" stroke="#8a7461" stroke-width="2" opacity=".6"/>'
    for x in (190, 275, 625, 710))
# window cut into the barrel showing the dry beans inside
wx0, wx1 = 330, 600
win_top = [(x, mid + (top - mid) * bulge(x) * 0.62) for x in np.linspace(wx0, wx1, 20)]
win_bot = [(x, mid + (bot - mid) * bulge(x) * 0.86) for x in np.linspace(wx1, wx0, 20)]
window = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in win_top) + " L" + " L".join(f"{f(x)},{f(y)}" for x, y in win_bot) + " Z"
beans = []
for i in range(210):
    x = random.uniform(wx0 + 6, wx1 - 6)
    lo = mid + (bot - mid) * bulge(x) * 0.86
    pile = lo - 70 * math.sin(math.pi * (x - wx0) / (wx1 - wx0)) ** 0.6 - 8
    y = random.uniform(pile, lo - 6)
    a = random.uniform(0, 180)
    col = random.choice(["#8FA35A", "#9AAE63", "#7E934D", "#A5B56C", "#88995A"])
    beans.append(f'<g transform="translate({f(x)} {f(y)}) rotate({a:.0f})"><ellipse rx="9" ry="6.2" fill="{col}" stroke="#56642F" stroke-width="1"/>'
                 f'<path d="M-6 0 Q0 -2.4 6 0" stroke="#56642F" stroke-width="1.3" fill="none"/></g>')
wisps = "".join(
    f'<path class="wisp" style="--d:{d}s" d="M{x},{y0} C{x - 22},{y0 + 26} {x + 26},{y0 + 52} {x},{y0 + 80}" fill="none" stroke="#F3B865" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="4 9"/>'
    for x, y0, d in [(370, 182, 0), (420, 172, -1.2), (470, 168, -2.1), (520, 172, -0.6), (565, 184, -1.7)])
markers = "".join(
    f'<g class="mk"><circle cx="{x}" cy="{y}" r="24"/><text x="{x}" y="{y + 9}" text-anchor="middle">{n}</text></g>'
    for n, x, y in [(1, 250, 160), (2, 465, 335), (3, 618, 205)])
dry = f'''<svg class="cx-dry-art" viewBox="118 78 712 420" role="img" aria-labelledby="cxDryT cxDryD">
  <title id="cxDryT">Corte de una barrica con café verde adentro</title>
  <desc id="cxDryD">El grano verde reposa seco en el fondo de una barrica que antes añejó licor. Los aromas impregnados en la madera viajan por el aire y el grano los absorbe con el tiempo; nunca toca un líquido.</desc>
  <defs>
    <pattern id="cxOakPat" patternUnits="userSpaceOnUse" width="256" height="256"><image href="/assets/blog/cata-experimental-2026/oak-head.webp" width="256" height="256" transform="rotate(90 128 128)"/></pattern>
    <linearGradient id="cxBodyShade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd9a0" stop-opacity=".28"/><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></linearGradient>
    <radialGradient id="cxInside" cx=".5" cy=".35" r=".8"><stop offset="0" stop-color="#5a2f14"/><stop offset=".7" stop-color="#2c160a"/><stop offset="1" stop-color="#1a0d06"/></radialGradient>
    <clipPath id="cxWin"><path d="{window}"/></clipPath>
  </defs>
  <ellipse cx="450" cy="{bot + 58}" rx="330" ry="22" fill="#000" opacity=".35"/>
  <path d="{body}" fill="url(#cxOakPat)"/>
  <path d="{body}" fill="url(#cxBodyShade)"/>
  {staves}
  {hoops}
  <path d="{body}" fill="none" stroke="#1d120a" stroke-width="4"/>
  <g transform="translate({cx1} {f(mid)})">
    <ellipse rx="44" ry="{f((bot - top) / 2 * bulge(cx1) + 6)}" fill="#1a110b"/>
    <ellipse rx="36" ry="{f((bot - top) / 2 * bulge(cx1) - 4)}" fill="url(#cxOakPat)"/>
    <ellipse rx="36" ry="{f((bot - top) / 2 * bulge(cx1) - 4)}" fill="#000" opacity=".25"/>
    <ellipse rx="44" ry="{f((bot - top) / 2 * bulge(cx1) + 6)}" fill="none" stroke="#2a2019" stroke-width="7"/>
    <circle cx="0" cy="50" r="6" fill="#2a180c"/>
  </g>
  <path d="{window}" fill="url(#cxInside)"/>
  <g clip-path="url(#cxWin)">
    <path d="M{wx0},{f(mid + (top - mid) * 0.62 * bulge(wx0) + 26)} Q450,{f(mid + (top - mid) * 0.7 + 10)} {wx1},{f(mid + (top - mid) * 0.62 * bulge(wx1) + 26)}" stroke="#9b4f1c" stroke-width="10" fill="none" opacity=".55"/>
    {wisps}
    {"".join(beans)}
  </g>
  <path d="{window}" fill="none" stroke="#e7b06a" stroke-width="3" stroke-dasharray="10 7"/>
  {markers}
</svg>'''
(HERE / "dry-process.svg").write_text(dry, encoding="utf-8")
print("textures + hero", len(hero) // 1024, "KB + dry", len(dry) // 1024, "KB")

# ---------------------------------------------------------------- sensory map (static frame; feature.js morphs the shape)
AXES = ["Fragancia", "Aroma", "Sabor", "Sabor residual", "Acidez", "Dulzor"]
START = [12, 12, 12.5, 10, 5.5, 4.5]  # ron, shown before the script runs
RMAX, SCALE = 170, 15


def pt(i, v):
    a = math.radians(-90 + 60 * i)
    r = RMAX * v / SCALE
    return r * math.cos(a), r * math.sin(a)


def poly(vals):
    return " ".join(f"{f(x)},{f(y)}" for x, y in (pt(i, v) for i, v in enumerate(vals)))


rings = "".join(f'<polygon class="ring" points="{poly([v] * 6)}"/>' for v in (5, 10, 15))
spokes = "".join(f'<line class="spoke" x1="0" y1="0" x2="{f(pt(i, 15)[0])}" y2="{f(pt(i, 15)[1])}"/>' for i in range(6))
ticks = "".join(f'<text class="tick" x="6" y="{f(-RMAX * v / SCALE + 4)}">{v}</text>' for v in (5, 10, 15))
labels_svg = []
for i, name in enumerate(AXES):
    x, y = pt(i, 15 * 1.2)
    anchor = "middle" if abs(x) < 1 else ("start" if x > 0 else "end")
    labels_svg.append(f'<text class="axis" x="{f(x)}" y="{f(y + (5 if abs(x) >= 1 else (-4 if y < 0 else 16)))}" text-anchor="{anchor}">{name}</text>')
dots = "".join(f'<circle class="dot" r="5" cx="{f(pt(i, v)[0])}" cy="{f(pt(i, v)[1])}"/>' for i, v in enumerate(START))
radar = f'''<svg class="cx-radar" viewBox="-322 -250 644 500" role="img" aria-labelledby="cxRadarT">
  <title id="cxRadarT">Mapa sensorial de la muestra seleccionada, escala de 0 a 15</title>
  <defs>
    <radialGradient id="cxShapeFill" cx="0" cy="0" r="{RMAX}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="var(--cx-accent)" stop-opacity=".12"/><stop offset="1" stop-color="var(--cx-accent)" stop-opacity=".42"/></radialGradient>
  </defs>
  {rings}{spokes}{ticks}
  <g class="ghosts"></g>
  <polygon class="shape" points="{poly(START)}"/>
  <g class="dots">{dots}</g>
  {"".join(labels_svg)}
</svg>'''
(HERE / "radar.svg").write_text(radar, encoding="utf-8")
print("radar", len(radar), "bytes")

# ---------------------------------------------------------------- English copies of the labelled artwork
EN = [
    ("Corte de una barrica con café verde adentro", "Cut-away of a barrel with green coffee inside"),
    ("El grano verde reposa seco en el fondo de una barrica que antes añejó licor. Los aromas impregnados en la madera viajan por el aire y el grano los absorbe con el tiempo; nunca toca un líquido.",
     "Green coffee rests dry at the bottom of a barrel that once aged spirits. The aromas left in the wood travel through the air and the beans absorb them over time; they never touch a liquid."),
    ("Mapa sensorial de la muestra seleccionada, escala de 0 a 15", "Sensory map of the selected sample, 0 to 15 scale"),
    (">Sabor residual<", ">Aftertaste<"), (">Fragancia<", ">Fragrance<"), (">Sabor<", ">Flavor<"),
    (">Acidez<", ">Acidity<"), (">Dulzor<", ">Sweetness<"),
]
(HERE / "hero.en.svg").write_text(hero.replace(">RON<", ">RUM<"), encoding="utf-8")
for name, text in (("dry-process", dry), ("radar", radar)):
    for es, en in EN:
        text = text.replace(es, en)
    (HERE / f"{name}.en.svg").write_text(text, encoding="utf-8")
print("english copies written")
