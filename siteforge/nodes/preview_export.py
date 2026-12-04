# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

from comfy_api.latest import io

from ..builder.export import zip_path, zip_site
from . import Project


class SiteForgePreviewExport(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="SiteForgePreviewExport",
            display_name="SiteForge Preview & Export",
            category="Geekatplay Studio/SiteForge",
            description="Zips the built site and shows it live in the node, with Open in browser and Download ZIP.",
            inputs=[Project.Input("project", tooltip="The project from Site Builder.")],
            outputs=[io.String.Output(display_name="zip_path")],
            is_output_node=True,
        )

    @classmethod
    def execute(cls, project) -> io.NodeOutput:
        run_dir = Path(project["run_dir"])
        site_dir = run_dir / "site"
        if not (site_dir / "index.html").is_file():
            raise ValueError("Nothing to export yet: connect this to a Site Builder.")
        dest = zip_path(run_dir)
        zip_site(site_dir, dest)
        return io.NodeOutput(str(dest), ui={"siteforge": [{"run_id": run_dir.name}]})
