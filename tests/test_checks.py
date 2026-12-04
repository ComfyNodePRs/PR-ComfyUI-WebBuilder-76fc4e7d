# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from siteforge.builder.checks import check_site


def test_built_sample_passes(built_site):
    site_dir, _ = built_site
    assert check_site(site_dir) == []


def test_reports_each_problem(tmp_path):
    (tmp_path / "index.html").write_text(
        '<h1>a</h1><h1>b</h1><img src="images/x.webp"><script src="https://cdn.example/x.js"></script>'
        '<a href="#nowhere">x</a>',
        encoding="utf-8",
    )
    problems = "\n".join(check_site(tmp_path))
    assert "has no alt text" in problems
    assert "external script" in problems
    assert "missing file: images/x.webp" in problems
    assert "2 <h1> elements" in problems
    assert "#nowhere" in problems
