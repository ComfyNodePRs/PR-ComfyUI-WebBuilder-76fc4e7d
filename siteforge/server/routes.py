# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""GET /siteforge/preview/{run_id}/{path}, GET /siteforge/zip/{run_id} and GET/POST /siteforge/logo/{run_id}, confined
to output/siteforge/."""
from aiohttp import web
from server import PromptServer

from ..builder.export import RUN_ID, read_manifest, site_file, zip_path
from ..builder.render import pick_logo
from ..nodes import out_root
from ..schemas.plan import Plan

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


@routes.get("/siteforge/logo/{run_id}")
async def logo_choices(request: web.Request):
    """The run's logo candidates (site-relative files), the index of the one the site shows (-1 for the user's own
    logo or none) and the page background, for the picker above the preview."""
    run_dir = _run_dir(request)
    manifest = read_manifest(run_dir)
    bg = Plan.model_validate_json((run_dir / "plan.json").read_text(encoding="utf-8")).site.theme.colors.bg
    files = [m.file for m in manifest.logos]
    chosen = files.index(manifest.logo.file) if manifest.logo and manifest.logo.file in files else -1
    return web.json_response({"logos": files, "chosen": chosen, "bg": bg})


@routes.post("/siteforge/logo/{run_id}")
async def choose_logo(request: web.Request):
    run_dir = _run_dir(request)
    index = (await request.json()).get("index")
    if not isinstance(index, int) or not 0 <= index < len(read_manifest(run_dir).logos):
        raise web.HTTPBadRequest(text="index must be one of the run's logo candidates")
    pick_logo(run_dir, index)
    return await logo_choices(request)
