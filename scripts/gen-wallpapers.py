#!/usr/bin/env python3
"""Gera wallpapers padrão (1920x1080) para cada tema em ~/dotfiles/themes.

Uso: python3 gen-wallpapers.py
Os arquivos gerados vão para themes/<tema>/wallpapers/ e podem ser
substituídos/adicionados manualmente a qualquer momento.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1920, 1080
S = 0.25  # fator de escala para processar em 480x270 e depois ampliar
SW, SH = int(W * S), int(H * S)

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "themes"


def hex_rgb(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))


def mix(a: str | tuple[int, int, int], b: str | tuple[int, int, int], t: float):
    ca = hex_rgb(a) if isinstance(a, str) else a
    cb = hex_rgb(b) if isinstance(b, str) else b
    return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))


def rgba(c, alpha: int):
    r, g, b = hex_rgb(c) if isinstance(c, str) else c
    return (r, g, b, alpha)


def load_theme(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip('"')
    return data


def vertical_gradient(top, bottom):
    img = Image.new("RGB", (SW, SH))
    px = img.load()
    for y in range(SH):
        c = mix(top, bottom, y / max(SH - 1, 1))
        for x in range(SW):
            px[x, y] = c
    return img


def add_blob(img: Image.Image, color: str, cx: float, cy: float, rad: float, alpha: int, blur: float):
    layer = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = rad * S
    x, y = cx * SW, cy * SH
    d.ellipse((x - r, y - r, x + r, y + r), fill=rgba(color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur * S))
    img.alpha_composite(layer)


def vignette(img: Image.Image, strength: int = 115):
    # máscara radial: transparente no centro, escura nas bordas
    mask = Image.radial_gradient("L").resize((SW, SH), Image.LANCZOS)
    mask = mask.point(lambda p: int(max(0, (p - 110)) * strength / 145))
    black = Image.new("RGBA", (SW, SH), (0, 0, 0, 255))
    black.putalpha(mask)
    img.alpha_composite(black)
    return img


def grain(img: Image.Image, amount: float = 0.05, seed: int = 0):
    random.seed(seed)
    noise = Image.effect_noise((SW, SH), 28).convert("RGB")
    return Image.blend(img.convert("RGB"), noise, amount).convert("RGBA")


def finish(img: Image.Image, out: Path, seed: int = 0):
    img = vignette(img)
    img = grain(img, 0.045, seed)
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)


def wallpaper_glow(t: dict[str, str], out: Path, seed: int):
    random.seed(seed)
    bg_top = t["BG"]
    bg_bottom = mix(t["BG"], t["SURFACE"], 0.65)
    img = vertical_gradient(bg_top, bg_bottom).convert("RGBA")

    # aurora / bokeh suave com as cores do tema
    add_blob(img, t["ACCENT"], 0.18, 0.78, 0.72, 205, 62)
    add_blob(img, t["ACCENT2"], 0.80, 0.20, 0.68, 190, 66)
    add_blob(img, t["GREEN"], 0.62, 0.88, 0.52, 140, 56)
    add_blob(img, t["BLUE"], 0.92, 0.72, 0.52, 150, 56)
    add_blob(img, t["URGENT"], 0.42, 0.12, 0.40, 115, 48)

    # feixes diagonais bem discretos
    beams = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(beams)
    for i, (x0, w, col, a) in enumerate(
        [(0.10, 0.035, t["ACCENT"], 26), (0.16, 0.018, t["ACCENT2"], 22), (0.78, 0.025, t["ACCENT"], 18)]
    ):
        d.polygon(
            [(x0 * SW, 0), ((x0 + w) * SW, 0), ((x0 + w + 0.35) * SW, SH), ((x0 + 0.35) * SW, SH)],
            fill=rgba(col, a),
        )
    beams = beams.filter(ImageFilter.GaussianBlur(6 * S))
    img.alpha_composite(beams)

    # anéis finos
    rings = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rings)
    cx, cy = 0.76 * SW, 0.34 * SH
    for r, a in [(0.20 * SW, 36), (0.29 * SW, 22), (0.39 * SW, 14)]:
        rd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=rgba(t["ACCENT"], a), width=1)
    img.alpha_composite(rings)

    finish(img, out, seed)


def wallpaper_minimal(t: dict[str, str], out: Path, seed: int):
    random.seed(seed)
    # gradiente diagonal base
    base = Image.new("RGB", (SW, SH))
    px = base.load()
    for y in range(SH):
        for x in range(SW):
            d = (x / SW * 0.45 + y / SH * 0.55)
            px[x, y] = mix(mix(t["BG"], t["SURFACE"], 0.25), mix(t["BG"], t["ACCENT"], 0.16), d)
    img = base.convert("RGBA")

    # sol / lua com gradiente
    cx, cy = 0.70 * SW, 0.44 * SH
    r = 0.19 * SH
    glow = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((cx - r * 1.55, cy - r * 1.55, cx + r * 1.55, cy + r * 1.55), fill=rgba(t["ACCENT"], 70))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(55 * S)))

    x0, y0, x1, y1 = int(cx - r), int(cy - r), int(cx + r), int(cy + r)
    grad = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    gp = grad.load()
    for yy in range(y0, y1 + 1):
        col = mix(t["ACCENT2"], t["ACCENT"], (yy - y0) / max(y1 - y0, 1))
        for xx in range(x0, x1 + 1):
            gp[xx, yy] = rgba(col, 255)
    mask = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(mask).ellipse((x0, y0, x1, y1), fill=255)
    grad.putalpha(ImageChops.multiply(grad.getchannel("A"), mask))
    img.alpha_composite(grad)

    # linha do horizonte + reflexo
    horizon = int(0.66 * SH)
    line = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line)
    ld.rectangle((0, horizon, SW, horizon + 1), fill=rgba(t["ACCENT"], 90))
    img.alpha_composite(line)

    refl = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(refl)
    for i in range(18):
        yy = horizon + 2 + i * int(0.017 * SH)
        alpha = max(6, 36 - i * 2)
        w = r * (1.1 - i * 0.045)
        rd.rectangle((cx - w, yy, cx + w, yy + 1), fill=rgba(t["ACCENT"], alpha))
    img.alpha_composite(refl.filter(ImageFilter.GaussianBlur(2.2 * S)))

    # estrelas discretas
    stars = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stars)
    for _ in range(70):
        sx = random.uniform(0.02, 0.98) * SW
        sy = random.uniform(0.02, 0.60) * SH
        a = random.randint(30, 110)
        sz = random.choice([1, 1, 1, 2])
        sd.ellipse((sx, sy, sx + sz, sy + sz), fill=rgba(t["FG"], a))
    img.alpha_composite(stars)

    # montanhas / ondas minimalistas no rodapé
    hills = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hills)
    for layer, (amp, base_y, col, alpha) in enumerate(
        [
            (0.055, 0.74, mix(t["SURFACE"], t["BG"], 0.35), 210),
            (0.040, 0.80, mix(t["BG"], t["SURFACE"], 0.55), 235),
            (0.028, 0.87, t["BG"], 250),
        ]
    ):
        pts = [(0, SH)]
        for x in range(0, SW + 1, 4):
            u = x / SW
            y = base_y * SH + math.sin(u * math.pi * (2.1 + layer * 0.7) + layer * 1.4 + seed) * amp * SH
            pts.append((x, y))
        pts.append((SW, SH))
        hd.polygon(pts, fill=rgba(col, alpha))
    img.alpha_composite(hills)

    finish(img, out, seed)


def main():
    for theme_dir in sorted(p for p in THEMES.iterdir() if (p / "theme.env").exists()):
        t = load_theme(theme_dir / "theme.env")
        slug = theme_dir.name
        wdir = theme_dir / "wallpapers"
        wallpaper_glow(t, wdir / f"{slug}-aurora.png", seed=sum(map(ord, slug)) % 97)
        wallpaper_minimal(t, wdir / f"{slug}-minimal.png", seed=sum(map(ord, slug)) % 89)
        print(f"ok: {slug}")


if __name__ == "__main__":
    main()
