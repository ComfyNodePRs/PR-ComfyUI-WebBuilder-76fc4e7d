# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from comfy_api.latest import ComfyExtension, io

from .siteforge.nodes.brief import SiteForgeBrief
from .siteforge.nodes.images import SiteForgeImageCollector, SiteForgeImagePromptList, SiteForgeReferenceLatent
from .siteforge.nodes.layout_planner import SiteForgeLayoutPlanner
from .siteforge.nodes.logos import SiteForgeLogoCollector, SiteForgeLogoPromptList
from .siteforge.nodes.ollama_config import SiteForgeOllamaConfig
from .siteforge.nodes.prd_writer import SiteForgePrdWriter
from .siteforge.nodes.preview_export import SiteForgePreviewExport
from .siteforge.nodes.references import SiteForgeReferences
from .siteforge.nodes.site_builder import SiteForgeSiteBuilder
from .siteforge.nodes.video import SiteForgeVideoSource, SiteForgeVideoCollector
from .siteforge.server import routes  # noqa: F401  registers the /siteforge/* routes

WEB_DIRECTORY = "./web"


class SiteForgeExtension(ComfyExtension):
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [SiteForgeOllamaConfig, SiteForgeReferences, SiteForgeBrief, SiteForgePrdWriter, SiteForgeLayoutPlanner,
                SiteForgeImagePromptList, SiteForgeReferenceLatent, SiteForgeImageCollector, SiteForgeLogoPromptList, SiteForgeLogoCollector,
                SiteForgeVideoSource, SiteForgeVideoCollector,
                SiteForgeSiteBuilder, SiteForgePreviewExport]


async def comfy_entrypoint() -> SiteForgeExtension:
    return SiteForgeExtension()
