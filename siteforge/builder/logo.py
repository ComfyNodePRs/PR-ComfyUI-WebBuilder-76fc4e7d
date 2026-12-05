# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""Logo candidates: Ideogram 4 JSON captions built from the PRD, the cut-out to a transparent PNG, and the colours of a
logo the user brings."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from ..schemas.manifest import ManifestLogo
from ..schemas.plan import Colors

SERIF = {"Playfair Display", "DM Serif Display", "Fraunces", "Cormorant Garamond"}
GEOMETRIC = {"Space Grotesk", "Sora", "Syne", "Outfit"}
# Layout, symbol index (None: no symbol) and canvas size, in the order a site header wants them: wide marks first.
VARIANTS = (("horizontal", 0, (1024, 512)), ("stacked", 0, (1024, 1024)), ("wordmark", 0, (1024, 512)),
            ("badge", 1, (1024, 1024)), ("horizontal", 1, (1024, 512)), ("monogram", None, (1024, 1024)),
            ("stacked", 2, (1024, 1024)), ("line", 2, (1024, 512)))
FALLBACK_SYMBOL = "a simple abstract geometric mark built from the first letter of the name"
# How each candidate redraws the user's logo sketch; the first and last keep the sketch's shape, the others a header-friendly one.
PROTOTYPE_VARIANTS = (("keeping its symbol, lettering and arrangement", None), ("with the symbol on the left and the name to its right", (1024, 512)),
                      ("with the symbol centred above the name", (1024, 1024)), ("as minimal single-weight line art with rounded stroke ends", None))


def typeface(family: str) -> str:
    """One typeface category for the caption, from the site's heading font (Ideogram wants one, never 'x or y')."""
    if family in SERIF:
        return "bold upright high-contrast serif"
    if family == "JetBrains Mono":
        return "bold upright monospace"
    return "bold upright geometric sans-serif" if family in GEOMETRIC else "bold upright clean sans-serif"


def initials(name: str) -> str:
    words = [w for w in name.split() if w[:1].isalnum()]
    return "".join(w[0] for w in words[:2]).upper() or name[:1].upper()


def lines(name: str, wide: bool) -> str:
    """Long names split at a word break: Ideogram drops letters from long single-line display type."""
    words = name.split()
    if len(name) <= (16 if wide else 11) or len(words) < 2:
        return name
    cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(name) / 2))
    return " ".join(words[:cut]) + "\n" + " ".join(words[cut:])


def logo_caption(name: str, symbol: str, colors: Colors, heading_font: str, layout: str, size: tuple[int, int]) -> str:
    """A single-line Ideogram 4 caption for one logo on a flat field of the site's bg colour, so the cut-out's edges
    blend into the page it is shown on."""
    c, face = colors, typeface(heading_font)
    mark = f"Logo mark: {symbol}, drawn as a flat vector shape in solid {c.primary} with one small detail in {c.accent}, clean geometric edges, no gradients."
    wordmark = f"Wordmark in {face} typography, solid {c.text}, even letter spacing."
    elements = {
        "horizontal": ([250, 110, 750, 360], mark, [330, 400, 670, 900], wordmark, "the mark on the left and the name to its right"),
        "stacked": ([140, 320, 560, 680], mark, [620, 120, 820, 880], wordmark, "the mark centred above the name"),
        "wordmark": (None, None, [280, 80, 720, 920], f"Custom logotype lettering in {face} typography, solid {c.text}, "
                     f"with one letter reshaped into {symbol} in solid {c.primary}.", "a lettering-only logotype"),
        "badge": ([110, 110, 890, 890], f"Circular emblem badge: a thin solid {c.primary} ring enclosing {symbol} in solid "
                  f"{c.primary} with one small detail in {c.accent}, flat vector, no gradients.",
                  [610, 260, 740, 740], f"Name set in small {face} capitals, solid {c.text}, centred inside the lower part of the ring.",
                  "a round emblem with the name inside it"),
        "monogram": ([120, 300, 560, 700], f"Monogram: the letters '{initials(name)}' interlocked inside a thin solid {c.primary} "
                     f"circle, letters in solid {c.primary}, flat vector.", [620, 120, 820, 880], wordmark,
                     "an initials monogram above the name"),
        "line": ([270, 120, 730, 350], f"Logo mark: {symbol}, drawn as minimal single-weight line art in {c.primary} with "
                 "rounded stroke ends, no fills.", [350, 400, 650, 900],
                 f"Wordmark in light upright {face.split(' ', 2)[-1]} typography, solid {c.text}, wide letter spacing.",
                 "a fine line-art mark beside the name"),
    }
    mark_box, mark_desc, text_box, text_desc, arrangement = elements[layout]
    text = name.upper() if layout == "badge" else name
    parts = [] if mark_box is None else [{"type": "obj", "bbox": mark_box, "desc": mark_desc}]
    parts.append({"type": "text", "bbox": text_box, "text": lines(text, size[0] > size[1]), "desc": text_desc})
    w, h = size
    caption = {
        "aspect_ratio": f"{w // np.gcd(w, h)}:{h // np.gcd(w, h)}",
        "high_level_description": f"A flat vector graphic design logo for '{name}', {arrangement}, centred on a plain solid {c.bg} background.",
        "compositional_deconstruction": {
            "background": f"A plain, perfectly flat, solid {c.bg} field filling the whole canvas, free of textures, gradients, "
                          "patterns, frames, borders and vignettes.",
            "elements": parts,
        },
    }
    return json.dumps(caption, ensure_ascii=False, separators=(",", ":"))


def logo_prompts(name: str, symbols: list[str], colors: Colors, heading_font: str, count: int) -> list[tuple[str, int, int]]:
    """(caption, width, height) for the first `count` variants, cycling through the PRD's symbol ideas."""
    symbols = symbols or [FALLBACK_SYMBOL]
    return [(logo_caption(name, FALLBACK_SYMBOL if i is None else symbols[i % len(symbols)], colors, heading_font, layout, size), *size)
            for layout, i, size in VARIANTS[:count]]


def prototype_prompts(name: str, colors: Colors, heading_font: str, sketch: tuple[int, int]) -> list[tuple[str, int, int]]:
    """(instruction, width, height) for an edit model that redraws the user's logo sketch, one per variant, on a flat
    field of the site's bg colour like logo_caption."""
    c, face = colors, typeface(heading_font)
    own = (1024, 512) if sketch[0] > 1.3 * sketch[1] else (1024, 1024)
    return [(f"Redraw this logo sketch as a polished, professional flat vector logo for '{name}', {how}. The symbol in solid {c.primary} "
             f"with one small detail in {c.accent}, the name '{name}' in {face} typography in solid {c.text}. Clean geometric edges, "
             f"no gradients, shadows or textures, centred on a plain, perfectly flat, solid {c.bg} background.", *(size or own))
            for how, size in PROTOTYPE_VARIANTS]


def save_logos(images: list[Image.Image], site_dir: Path) -> list[dict]:
    """Cut out logo candidates and save them as logos/logo-1.png ..., replacing an earlier run's."""
    for old in (site_dir / "logos").glob("logo-*.png"):
        old.unlink()
    return [save_logo(cut_out(img), site_dir, f"logos/logo-{i + 1}.png", wordmark=True).model_dump() for i, img in enumerate(images)]


def cut_out(img: Image.Image, floor: float = 0.03) -> Image.Image:
    """The logo as RGBA: the flat background colour (the border median) is unmixed from every pixel, so antialiased
    edges and letter counters come out transparent instead of keeping a halo. Differences below `floor` are
    background noise; it is absolute, since a near-black background leaves almost no room to darken."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32) / 255
    bg = np.median(np.concatenate((a[0], a[-1], a[:, 0], a[:, -1])), axis=0)
    diff = a - bg
    room = np.where(diff > 0, 1 - bg, bg) - floor
    alpha = np.clip((np.abs(diff) - floor) / np.maximum(room, 1e-3), 0, 1).max(axis=-1)
    fg = np.clip(bg + diff / np.maximum(alpha, 1e-3)[..., None], 0, 1)
    return Image.fromarray((np.dstack((fg, alpha)) * 255).round().astype(np.uint8))


def save_logo(img: Image.Image, site_dir: Path, rel: str, wordmark: bool, pad: float = 0.04, height: int = 256) -> ManifestLogo:
    """An RGBA logo trimmed to its visible pixels plus a margin, at most `height` px tall (four times the footer size),
    saved as PNG at site_dir/rel."""
    box = img.getchannel("A").point(lambda a: 255 if a > 5 else 0).getbbox()
    if box:
        m = round(pad * max(img.size))
        img = img.crop((max(box[0] - m, 0), max(box[1] - m, 0), min(box[2] + m, img.width), min(box[3] + m, img.height)))
    img.thumbnail((4 * height, height), Image.LANCZOS)
    (site_dir / rel).parent.mkdir(parents=True, exist_ok=True)
    img.save(site_dir / rel, optimize=True)
    return ManifestLogo(file=rel, width=img.width, height=img.height, wordmark=wordmark)


def logo_colors(img: Image.Image, count: int = 4) -> list[str]:
    """The main colours of a logo, most used first, ignoring transparent pixels."""
    rgba = img.convert("RGBA")
    pixels = [p[:3] for p in rgba.resize((128, round(128 * rgba.height / rgba.width) or 1)).getdata() if p[3] > 128]
    if not pixels:
        return []
    strip = Image.new("RGB", (len(pixels), 1))
    strip.putdata(pixels)
    quant = strip.quantize(count)
    palette = quant.getpalette()
    return ["#{:02x}{:02x}{:02x}".format(*palette[i * 3:i * 3 + 3]) for _, i in sorted(quant.getcolors(), reverse=True)]
