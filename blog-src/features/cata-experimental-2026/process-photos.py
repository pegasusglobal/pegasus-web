"""Resize and grade the tasting photos into assets/blog/cata-experimental-2026 (720 and 1200 wide WebP)."""
import pathlib
from PIL import Image, ImageEnhance

SRC = pathlib.Path("/Users/mateosoler/Documents/PEGASUS GLOBAL TRADE/PEGASUS WEB/ENTRADAS VLOG/CATA RON WHISKEY/FOTOS FINALES")
OUT = pathlib.Path(__file__).resolve().parents[3] / "assets/blog/cata-experimental-2026"
PHOTOS = {  # name: (file, crop box or None)
    "muestras": ("IMG_6213.jpg", (680, 860, 2500, 1440)),
    "estacion": ("IMG_6215.jpg", None),
    "costra": ("IMG_6216.jpg", None),
    "costra-par": ("IMG_6217.jpg", None),
    "formato": ("IMG_6219.jpg", None),
    "cata-gorra": ("IMG_6224.jpg", None),
    "vertido": ("IMG_6228.jpg", None),
    "cata-taza": ("IMG_6232.jpg", None),
}


def warm(im, amount=0.035):
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * (1 + amount))))
    b = b.point(lambda v: int(v * (1 - amount)))
    return Image.merge("RGB", (r, g, b))


for name, (fname, box) in PHOTOS.items():
    im = Image.open(SRC / fname).convert("RGB")
    if box:
        im = im.crop(box)
    im = ImageEnhance.Contrast(im).enhance(1.07)
    if name != "muestras":  # the sample bags are black and white on purpose
        im = ImageEnhance.Color(im).enhance(1.12)
        im = warm(im)
    im = ImageEnhance.Brightness(im).enhance(1.03)
    for w in (720, 1200):
        h = round(im.height * w / im.width)
        im.resize((w, h), Image.LANCZOS).save(OUT / f"{name}-{w}.webp", quality=80, method=6)
    print(name, im.size)
