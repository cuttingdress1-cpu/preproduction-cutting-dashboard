#!/usr/bin/env python3
"""
Membuat ikon launcher & splash screen Android dari icon-512.png dan splash.png.

Pemakaian:
  python3 scripts/make_android_assets.py --android-res android/app/src/main/res
  python3 scripts/make_android_assets.py --web-out splash-screen.jpg      (splash untuk versi web)

Catatan: splash.png asli adalah mockup layar HP (ada jam 09:41, kamera, bingkai HP,
dan bar "Loading..." palsu). Script ini membersihkan bagian itu, lalu menaruh logo
di tengah kanvas baru supaya tampil bersih di HP sungguhan.
"""
import argparse
import glob
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_SRC = os.path.join(ROOT, "icon-512.png")
SPLASH_SRC = os.path.join(ROOT, "splash.png")

# Area logo + judul pada splash.png asli (piksel, 1080x1920)
LOGO_BOX = (45, 465, 1045, 1285)


# ------------------------------------------------------------------ splash
def _clean_background(src):
    """Bangun latar halus tanpa logo, status bar, bingkai HP, dan bar Loading."""
    w, h = src.size
    k = 6  # kerjakan pada resolusi kecil agar cepat
    small = np.asarray(src.resize((w // k, h // k), Image.BILINEAR), dtype=np.float64)
    valid = np.ones(small.shape[:2], dtype=bool)

    def kill(x0, y0, x1, y1):
        valid[y0 // k:y1 // k + 1, x0 // k:x1 // k + 1] = False

    kill(0, 0, w, 100)            # status bar + kamera + sudut atas
    kill(0, h - 90, w, h)         # sudut bawah
    kill(0, 0, 40, h)             # bingkai kiri
    kill(w - 40, 0, w, h)         # bingkai kanan
    kill(55, 495, 1035, 1255)     # logo + judul
    kill(150, 1350, 900, 1520)    # bar "Loading..." palsu

    est = small.copy()
    est[~valid] = small[valid].mean(axis=0)
    # isi area kosong dengan difusi dari piksel di sekitarnya
    for _ in range(3000):
        p = np.pad(est, ((1, 1), (1, 1), (0, 0)), mode="edge")
        avg = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4.0
        est = np.where(valid[..., None], small, avg)
    img = Image.fromarray(np.clip(est, 0, 255).astype("uint8"), "RGB")
    img = img.filter(ImageFilter.GaussianBlur(2))
    return img.resize((w, h), Image.BICUBIC)


def _logo_block(src):
    block = src.crop(LOGO_BOX).convert("RGB")
    bw, bh = block.size
    m = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(m).rectangle((44, 44, bw - 44, bh - 44), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(24))
    return block, m


def render_splash(width, height):
    src = Image.open(SPLASH_SRC).convert("RGB")
    bg = _clean_background(src).resize((width, height), Image.BICUBIC)
    block, mask = _logo_block(src)
    bw, bh = block.size
    if width <= height:
        scale = 0.70 * width / bw
    else:
        scale = 0.55 * height / bh
    nw, nh = int(bw * scale), int(bh * scale)
    block = block.resize((nw, nh), Image.LANCZOS)
    mask = mask.resize((nw, nh), Image.LANCZOS)
    x = (width - nw) // 2
    y = int(height * 0.47 - nh / 2)
    bg.paste(block, (x, y), mask)
    return bg


# ------------------------------------------------------------------ ikon
def _edge_color(tile):
    w, h = tile.size
    pts = [(w // 2, 14), (w // 2, h - 15), (14, h // 2), (w - 15, h // 2)]
    px = [tile.getpixel(p) for p in pts]
    return tuple(int(sum(c[i] for c in px) / len(px)) for i in range(3))


def make_icons(res):
    tile = Image.open(ICON_SRC).convert("RGB")
    bg = _edge_color(tile)
    bg_hex = "#%02X%02X%02X" % bg

    legacy = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    adaptive = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}

    for old in glob.glob(os.path.join(res, "mipmap-*", "ic_launcher*.webp")):
        os.remove(old)

    for dens, px in legacy.items():
        d = os.path.join(res, "mipmap-" + dens)
        os.makedirs(d, exist_ok=True)
        sq = tile.resize((px, px), Image.LANCZOS)
        sq.save(os.path.join(d, "ic_launcher.png"))
        big = tile.resize((px * 4, px * 4), Image.LANCZOS)
        m = Image.new("L", big.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0, big.size[0] - 1, big.size[1] - 1), fill=255)
        rnd = Image.new("RGBA", big.size, (0, 0, 0, 0))
        rnd.paste(big, (0, 0), m)
        rnd.resize((px, px), Image.LANCZOS).save(os.path.join(d, "ic_launcher_round.png"))
        # beberapa template memakai nama ini untuk foreground; samakan agar tidak bentrok
        fg = os.path.join(d, "ic_launcher_foreground.png")
        if os.path.exists(fg):
            os.remove(fg)

    for dens, px in adaptive.items():
        d = os.path.join(res, "mipmap-" + dens)
        os.makedirs(d, exist_ok=True)
        canvas = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        t = int(px * 0.68)
        canvas.paste(tile.resize((t, t), Image.LANCZOS), ((px - t) // 2, (px - t) // 2))
        canvas.save(os.path.join(d, "cd1_icon_fg.png"))

    any26 = os.path.join(res, "mipmap-anydpi-v26")
    os.makedirs(any26, exist_ok=True)
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/cd1_icon_bg"/>\n'
        '    <foreground android:drawable="@mipmap/cd1_icon_fg"/>\n'
        "</adaptive-icon>\n"
    )
    for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
        with open(os.path.join(any26, name), "w", encoding="utf-8") as f:
            f.write(xml)

    os.makedirs(os.path.join(res, "values"), exist_ok=True)
    with open(os.path.join(res, "values", "cd1_icon_colors.xml"), "w", encoding="utf-8") as f:
        f.write(
            '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
            '    <color name="cd1_icon_bg">%s</color>\n</resources>\n' % bg_hex
        )
    print("Ikon launcher dibuat (warna latar %s)" % bg_hex)


def make_splash(res):
    port = render_splash(1080, 1920)
    land = render_splash(1920, 1080)
    targets = set(glob.glob(os.path.join(res, "drawable*", "splash.png")))
    targets.add(os.path.join(res, "drawable", "splash.png"))
    for t in sorted(targets):
        os.makedirs(os.path.dirname(t), exist_ok=True)
        (land if "land" in os.path.basename(os.path.dirname(t)) else port).save(t, optimize=True)
    print("Splash screen ditulis ke %d lokasi" % len(targets))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--android-res", help="folder android/app/src/main/res")
    ap.add_argument("--web-out", help="simpan splash versi web (JPEG)")
    a = ap.parse_args()
    if a.android_res:
        make_icons(a.android_res)
        make_splash(a.android_res)
    if a.web_out:
        render_splash(1080, 1920).save(a.web_out, quality=88, optimize=True)
        print("Splash web ->", a.web_out)


if __name__ == "__main__":
    main()
