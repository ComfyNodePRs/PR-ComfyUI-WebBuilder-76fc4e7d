# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
"""python -m siteforge.cli build examples/lunar-parks/plan.json [--creative creative.json] [--out output/siteforge]"""
import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from .builder.checks import check_site
from .builder.export import complete_images, new_run_dir, slugify, write_manifest, zip_path, zip_site
from .builder.render import render_site
from .schemas.creative import Creative
from .schemas.plan import Plan


def build(plan_path: Path, out_root: Path, creative_path: Path | None = None) -> int:
    try:
        plan = Plan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    except ValidationError as e:
        print(f"{plan_path} is not a valid plan:\n{e}", file=sys.stderr)
        return 1
    creative = None
    if creative_path:
        try:
            creative = Creative.model_validate_json(creative_path.read_text(encoding="utf-8"))
        except ValidationError as e:
            print(f"{creative_path} is not a valid creative.json:\n{e}", file=sys.stderr)
            return 1

    slug = slugify(plan.site.name)
    run_dir = new_run_dir(out_root, slug)
    site_dir = run_dir / "site"
    (run_dir / "plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    images = complete_images(plan, [], site_dir)
    write_manifest(run_dir, images)
    try:
        render_site(plan, images, site_dir, creative=creative)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    if creative:
        (run_dir / "creative.json").write_text(creative.model_dump_json(indent=2), encoding="utf-8")
    zip_site(site_dir, zip_path(run_dir))

    print(f"site: {(site_dir / 'index.html').resolve()}")
    print(f"zip:  {zip_path(run_dir).resolve()}")
    problems = check_site(site_dir)
    for p in problems:
        print(f"check failed: {p}", file=sys.stderr)
    return 1 if problems else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="siteforge")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="render a plan.json to a site folder and ZIP, with placeholder images")
    b.add_argument("plan", type=Path)
    b.add_argument("--creative", type=Path, help="creative.json to apply on top of the template")
    b.add_argument("--out", type=Path, default=Path("output/siteforge"), help="parent folder for the run folder")
    args = parser.parse_args(argv)
    return build(args.plan, args.out, args.creative)


if __name__ == "__main__":
    sys.exit(main())
