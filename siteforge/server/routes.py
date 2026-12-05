# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""GET /siteforge/preview/{run_id}/{path}, GET /siteforge/zip/{run_id} and GET/POST /siteforge/style/{run_id}, confined
to output/siteforge/, and GET /siteforge/models with POST /siteforge/models/download and /siteforge/models/cancel."""
from aiohttp import web
from pydantic import ValidationError
from server import PromptServer

from ..builder.export import RUN_ID, read_manifest, site_file, zip_path
from ..builder.render import restyle
from . import downloads
from ..nodes import out_root
from ..schemas.plan import BACKGROUNDS, CURSORS, IMAGE_EFFECTS, TEXT_EFFECTS, Effects, Plan, Theme

routes = PromptServer.instance.routes


@routes.get("/siteforge/preview/{run_id}/{path:.*}")
async def preview(request: web.Request):
    file = site_file(out_root(), request.match_info["run_id"], request.match_info["path"] or "index.html")
    if file is None:
        raise web.HTTPNotFound()
    return web.FileResponse(file, headers={"Cache-Control": "no-cache"})


@routes.get("/siteforge/zip/{run_id}")
async def download_zip(request: web.Request):
    run_id = request.match_info["run_id"]
    file = zip_path(out_root() / run_id) if RUN_ID.fullmatch(run_id) else None
    if file is None or not file.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(file, headers={"Content-Disposition": f'attachment; filename="{file.name}"', "Cache-Control": "no-cache"})


def _run_dir(request: web.Request):
    run_id = request.match_info["run_id"]
    run_dir = out_root() / run_id
    if not RUN_ID.fullmatch(run_id) or not (run_dir / "plan.json").is_file():
        raise web.HTTPNotFound()
    return run_dir


@routes.get("/siteforge/style/{run_id}")
async def style_choices(request: web.Request):
    """What the pickers above the preview offer: the logo candidates (site-relative files) and the index of the one in
    use (-1 for the user's own logo or none), the palettes with both modes' colours and the index of the one in use
    (-1 for a plan without palettes), the start mode, and the effects in use with every option."""
    run_dir = _run_dir(request)
    manifest = read_manifest(run_dir)
    site = Plan.model_validate_json((run_dir / "plan.json").read_text(encoding="utf-8")).site
    theme = site.theme
    files = [m.file for m in manifest.logos]
    palettes = [{"name": p.name, "modes": {mode: c.model_dump() for mode, c in Theme(**{**theme.model_dump(), "colors": p.colors}).modes().items()}}
                for p in theme.palettes]
    return web.json_response({
        "logos": files, "logo": files.index(manifest.logo.file) if manifest.logo and manifest.logo.file in files else -1,
        "bg": theme.colors.bg, "palettes": palettes,
        "palette": next((i for i, p in enumerate(theme.palettes) if p.colors == theme.colors), -1), "start": theme.start,
        "effects": site.effects.model_dump(),
        "effect_options": {"background": BACKGROUNDS, "cursor": CURSORS, "images": IMAGE_EFFECTS, "text": TEXT_EFFECTS}})


@routes.post("/siteforge/style/{run_id}")
async def choose_style(request: web.Request):
    """Body: any of {"logo": index, "palette": index, "start": "system" | "light" | "dark", "effects": {"background" |
    "cursor" | "images" | "text": option}}."""
    run_dir = _run_dir(request)
    body = await request.json()
    site = Plan.model_validate_json((run_dir / "plan.json").read_text(encoding="utf-8")).site
    theme = site.theme
    limits = {"logo": len(read_manifest(run_dir).logos), "palette": len(theme.palettes)}
    for key, count in limits.items():
        if key in body and not (isinstance(body[key], int) and 0 <= body[key] < count):
            raise web.HTTPBadRequest(text=f"{key} must be the index of one of the run's {key}s")
    if "start" in body and body["start"] not in ("system", "light", "dark"):
        raise web.HTTPBadRequest(text="start must be system, light or dark")
    effects = None
    if "effects" in body:
        try:
            effects = Effects.model_validate(site.effects.model_dump() | body["effects"])
        except (TypeError, ValidationError) as e:
            raise web.HTTPBadRequest(text=f"effects: {e}")
    restyle(run_dir, body.get("logo"), body.get("palette"), body.get("start"), effects)
    return await style_choices(request)


@routes.get("/siteforge/models")
async def models(request: web.Request):
    return web.json_response(downloads.listing())


@routes.post("/siteforge/models/download")
async def download_models(request: web.Request):
    """Body: {"names": [file names from GET /siteforge/models]}; others are ignored."""
    names = (await request.json()).get("names")
    if not isinstance(names, list):
        raise web.HTTPBadRequest(text="names must be a list of model file names")
    downloads.queue([n for n in names if isinstance(n, str)])
    return web.json_response(downloads.listing())


@routes.post("/siteforge/models/cancel")
async def cancel_models(request: web.Request):
    downloads.cancel()
    return web.json_response(downloads.listing())
