# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""Run folder, placeholder images, manifest and ZIP."""
import math
import random
import re
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageOps

from ..schemas.manifest import Manifest, ManifestImage, ManifestLogo, ManifestVideo
from ..schemas.plan import Colors, ImageSlot, Plan

FILLER = {"a", "an", "the", "me", "build", "make", "create", "website", "site", "page", "web", "about", "for", "of", "on", "please"}
RUN_ID = re.compile(r"[a-z0-9-]+-\d{8}-\d{6}")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40].strip("-") or "site"


def brief_slug(prompt: str) -> str:
    """Run folder slug from the brief prompt, before the plan has a site name: its first four meaningful words."""
    words = [w for w in re.findall(r"[a-z0-9]+", prompt.lower()) if w not in FILLER]
    return slugify(" ".join(words[:4]))


def new_run_dir(out_root: Path, slug: str) -> Path:
    run_dir = out_root / f"{slug}-{datetime.now():%Y%m%d-%H%M%S}"
    run_dir.mkdir(parents=True)
    return run_dir


def zip_path(run_dir: Path) -> Path:
    """<run>/<slug>.zip; run folder names are <slug>-<date>-<time>."""
    return run_dir / f"{run_dir.name.rsplit('-', 2)[0]}.zip"


def site_file(out_root: Path, run_id: str, path: str) -> Path | None:
    """The file at `path` inside run `run_id`'s site folder, or None if that is missing or outside the folder."""
    if not RUN_ID.fullmatch(run_id):
        return None
    site_dir = (out_root / run_id / "site").resolve()
    file = (site_dir / path).resolve()
    return file if file.is_relative_to(site_dir) and file.is_file() else None


def _glow(img: Image.Image, color, cx: float, cy: float, r: float, strength: float):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse((cx - r, cy - r, cx + r, cy + r), fill=int(255 * strength))
    img.paste(Image.new(img.mode, img.size, color), (0, 0), mask.filter(ImageFilter.GaussianBlur(r * 0.6)))


def _ridge(w: int, h: int, rng: random.Random, base: float, rough: float) -> list[tuple[float, float]]:
    waves = [(rng.uniform(1, 4) * k, rng.uniform(0, math.tau), rough / k) for k in (1, 2.3, 5.1, 11.7)]
    pts = [(x, h * (base + sum(a * math.sin(f * x / w * math.tau + p) for f, p, a in waves))) for x in range(0, w + 16, 16)]
    return pts + [(w, h), (0, h)]


def placeholder_image(slot: ImageSlot, colors: Colors) -> Image.Image:
    """Deterministic stand-in art in the theme palette, at the slot's exact size. No text, like real slots."""
    w, h = slot.width, slot.height
    rng = random.Random(slot.id)
    bg, surface, primary, accent, muted = (ImageColor.getrgb(c) for c in (colors.bg, colors.surface, colors.primary, colors.accent, colors.muted))

    if slot.role == "parallax_foreground":
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        ridge = _ridge(w, h, rng, 0.72, 0.05)
        draw.polygon(ridge, fill=tuple(int(c * 0.6) for c in bg) + (255,))
        draw.line(ridge[:-2], fill=primary + (150,), width=max(2, h // 300))
        return img

    grad = Image.linear_gradient("L").resize((w, h))
    img = Image.composite(Image.new("RGB", (w, h), surface), Image.new("RGB", (w, h), bg), grad)
    draw = ImageDraw.Draw(img)
    for _ in range(w * h // 9000):
        x, y, s = rng.uniform(0, w), rng.uniform(0, h * 0.7), rng.choice((1, 1, 1, 2))
        draw.ellipse((x, y, x + s, y + s), fill=tuple(min(255, c + 90) for c in muted))
    _glow(img, rng.choice((primary, accent)), rng.uniform(0.2, 0.8) * w, rng.uniform(0.15, 0.5) * h, min(w, h) * 0.45, 0.55)

    if slot.role == "portrait":
        figure = tuple((a + b) // 2 for a, b in zip(muted, bg))
        draw.ellipse((w * 0.34, h * 0.2, w * 0.66, h * 0.56), fill=figure)
        draw.ellipse((w * 0.14, h * 0.6, w * 0.86, h * 1.3), fill=figure)
    else:
        draw.polygon(_ridge(w, h, rng, rng.uniform(0.66, 0.8), 0.03), fill=tuple((a * 2 + b) // 3 for a, b in zip(surface, muted)))
        draw.polygon(_ridge(w, h, rng, 0.88, 0.02), fill=surface)
    return img


NO_TEXT = "No text, letters, logos or watermarks"


def slot_prompt(slot: ImageSlot, style: str) -> str:
    """The text-to-image prompt for a slot: its own prompt, the shared style, and a no-text rule (distilled models
    ignore negative prompts)."""
    return " ".join(f"{part.strip().rstrip('.')}." for part in (slot.prompt, style, NO_TEXT) if part.strip())


def without_slots(plan: Plan, slot_ids: set[str]) -> Plan:
    """The plan with these image slots removed from images[] and from every section that shows them."""
    data = plan.model_dump(mode="json")
    data["images"] = [i for i in data["images"] if i["id"] not in slot_ids]
    for s in data["sections"]:
        if s["type"] in ("hero_parallax", "gallery_masonry"):
            s["images"] = [i for i in s["images"] if i not in slot_ids]
    return Plan.model_validate(data)


def save_animated_webp(frames: list[Image.Image], fps: float, dest: Path, max_fps: float = 12, max_width: int = 960) -> tuple[int, int]:
    """An animated WebP of `frames`, thinned to at most max_fps and scaled to at most max_width; returns its size."""
    step = max(1, round(fps / max_fps))
    frames = frames[::step]
    w, h = frames[0].size
    if w > max_width:
        w, h = max_width, round(h * max_width / w)
        frames = [f.resize((w, h), Image.LANCZOS) for f in frames]
    dest.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=round(1000 * step / fps), loop=0, quality=75, method=4)
    return w, h


def save_slot_image(img: Image.Image, slot: ImageSlot, site_dir: Path, model: str) -> ManifestImage:
    """Crop and scale `img` to the slot's size and save it as WebP, keeping alpha when it has any."""
    alpha = img.mode == "RGBA"
    if img.size != (slot.width, slot.height):
        img = ImageOps.fit(img, (slot.width, slot.height), Image.LANCZOS)
    rel = f"images/{slot.id}.webp"
    (site_dir / "images").mkdir(parents=True, exist_ok=True)
    img.save(site_dir / rel, quality=85, method=6)
    return ManifestImage(slot_id=slot.id, file=rel, width=slot.width, height=slot.height, prompt=slot.prompt, model=model, has_alpha=alpha)


def save_reference_image(slot: ImageSlot, site_dir: Path) -> ManifestImage:
    """The slot's reference picture (a file of the run folder, which holds site_dir), fitted like a generated image."""
    with Image.open(site_dir.parent / slot.source) as im:
        img = ImageOps.exif_transpose(im)
    return save_slot_image(img.convert("RGBA" if "A" in img.getbands() else "RGB"), slot, site_dir, "reference")


def copy_videos(plan: Plan, run_dir: Path):
    """Copy the user's videos and posters the plan shows from the run's references/ into site/videos/, and delete the
    ones it no longer shows."""
    wanted = {f for s in plan.sections if s.type == "video_gallery" for c in s.items for f in (c.video, c.poster)}
    if plan.video and plan.video.source:
        wanted.add(plan.video.source)
    folder = run_dir / "site" / "videos"
    if folder.is_dir():
        for path in folder.iterdir():
            if f"videos/{path.name}" not in wanted:
                path.unlink()
    for rel in wanted:
        if not (run_dir / "site" / rel).is_file():
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(run_dir / "references" / Path(rel).name, run_dir / "site" / rel)


def complete_images(plan: Plan, images: list[ManifestImage], site_dir: Path) -> list[ManifestImage]:
    """One manifest entry per plan slot, in plan order: keep the given images, show the reference pictures and draw
    placeholders for the slots that have neither, and delete files in images/ that no slot uses (left over from an
    earlier plan)."""
    images_dir = site_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    have = {m.slot_id: m for m in images}
    out = [have.get(slot.id) or (save_reference_image(slot, site_dir) if slot.source else
                                 save_slot_image(placeholder_image(slot, plan.site.theme.colors), slot, site_dir, "placeholder"))
           for slot in plan.images]
    used = {m.file for m in out}
    for path in images_dir.iterdir():
        if f"images/{path.name}" not in used:
            path.unlink()
    return out


def write_manifest(run_dir: Path, images: list[ManifestImage], video: ManifestVideo | None = None,
                   logo: ManifestLogo | None = None, logos: list[ManifestLogo] = ()):
    manifest = Manifest(images=images, video=video, logo=logo, logos=list(logos))
    (run_dir / "manifest.json").write_text(manifest.model_dump_json(indent=2), encoding="utf-8")


def read_manifest(run_dir: Path) -> Manifest:
    path = run_dir / "manifest.json"
    return Manifest.model_validate_json(path.read_text(encoding="utf-8")) if path.is_file() else Manifest()


def zip_site(site_dir: Path, dest: Path):
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(site_dir.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(site_dir).as_posix())
