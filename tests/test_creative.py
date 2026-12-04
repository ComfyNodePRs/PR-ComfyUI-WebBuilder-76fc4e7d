# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import json

import pytest

from siteforge.builder.checks import check_site
from siteforge.builder.creative import check_creative
from siteforge.builder.render import render_site
from siteforge.llm import ollama_client
from siteforge.llm.creative import write_creative
from siteforge.llm.ollama_client import LLMConfig, OllamaError
from siteforge.schemas.creative import Creative
from siteforge.schemas.plan import VideoPlan

CFG = LLMConfig(url="http://ollama.test", model="m")


def about_html(plan, images, extra=""):
    """Markup for the sample's about section that keeps all of its copy and its image."""
    s = next(s for s in plan.sections if s.type == "about_split")
    src = next(m.file for m in images if plan.slot(m.slot_id).section == s.id)
    paras = "".join(f"<p data-reveal style=\"--i: {i}\">{p}</p>" for i, p in enumerate(s.text))
    bullets = "".join(f"<li>{b}</li>" for b in s.bullets)
    return s.id, (f'<div class="cv-story"><p class="eyebrow">{s.eyebrow}</p><h2 class="section-title">{s.heading}</h2>{paras}'
                  f'<ul class="ticks">{bullets}</ul><figure class="frame" data-parallax><div class="drift" data-speed="0.08">'
                  f'<img class="cover" src="{src}" alt="Lodge"></div></figure>{extra}</div>')


@pytest.fixture
def creative(plan, built_site):
    sid, html = about_html(plan, built_site[1])
    return Creative(sections=[{"section": sid, "html": html}],
                    css=f"#{sid} .cv-story {{ display: grid; }} @media (max-width: 760px) {{ #{sid} .cv-story {{ gap: 1rem; }} }}")


def test_valid_creative_is_rebuilt_with_image_attributes(plan, built_site, creative):
    out, problems = check_creative(creative, plan, built_site[1])
    assert problems == []
    html = out[creative.sections[0].section]
    assert 'width="1024" height="768" loading="lazy" decoding="async"' in html
    assert 'data-parallax' in html and 'style="--i: 0"' in html


def test_heading_may_be_broken_across_lines(plan, built_site):
    sid, html = about_html(plan, built_site[1])
    heading = next(s for s in plan.sections if s.id == sid).heading
    first, rest = heading.split(" ", 1)
    html = html.replace(f">{heading}</h2>", f">{first}<br><span class=\"cv-accent\">{rest}</span></h2>")
    creative = Creative(sections=[{"section": sid, "html": html}], css=f"#{sid} .cv-story {{ display: grid; }}")
    assert check_creative(creative, plan, built_site[1])[1] == []


def test_every_problem_is_reported(plan, built_site, creative):
    sid, html = about_html(plan, built_site[1], '<script>x()</script><p onclick="x()"><a href="#nowhere">a</a></p>'
                                                '<img src="../secret.png" alt="x"><span class="stat">1</span><h1>Big</h1>')
    stats = next(s for s in plan.sections if s.type == "stats_band")
    about = next(s for s in plan.sections if s.id == sid)
    bad = Creative(sections=[{"section": sid, "html": html.replace(about.heading, "New heading")},
                             {"section": plan.sections[0].id, "html": "<p>hero</p>"},
                             {"section": stats.id, "html": "<div><p>no copy</p>"}],
                   css=f"body {{ display: none }} @import 'x.css'; #{sid} p {{ background: url(https://x.test/a.png) }} @keyframes spin {{ }}")
    problems = "\n".join(check_creative(bad, plan, built_site[1])[1])
    for expected in ("<script> is not allowed", '<p onclick="x()"> is not allowed', 'href="#nowhere"',
                     '<img src="../secret.png"> is not one of the site images', 'class "stat": your own classes start with cv-',
                     "<h1> is not allowed", f"{plan.sections[0].id}: only these sections can be redesigned",
                     f"{stats.id}: <div> is never closed", f'{stats.id}: keep this copy word for word: "{stats.items[0].label}"',
                     f'{stats.id}: show the number {stats.items[0].value:g} as data-count',
                     'selector "body" must start with one of', "@import is not allowed in css",
                     "url(https://x.test/a.png) must point to a site image", "@keyframes spin is not allowed",
                     f"{stats.id}: the css has no rules for this section", f'{sid}: keep the heading "{about.heading}" as an <h2>'):
        assert expected in problems


def test_the_section_with_the_video_keeps_its_markup(monkeypatch, plan, built_site, creative):
    sid = creative.sections[0].section
    plan.video = VideoPlan(slot=next(s for s in plan.sections if s.id == sid).image, motion="dust drifts")
    assert f"{sid}: only these sections can be redesigned" in check_creative(creative, plan, built_site[1])[1][0]
    sent = []

    def request(url, path, body=None, timeout=900):
        sent.append(body)
        return {"models": []} if path == "/api/ps" else {"message": {"content": "{}"}}

    monkeypatch.setattr(ollama_client, "_request", request)
    with pytest.raises(OllamaError):
        write_creative(CFG, plan, built_site[1])
    offered = next(b for b in sent if b)["messages"][1]["content"]
    assert f'"id": "{sid}"' not in offered and '"type": "card_grid"' in offered


def test_creative_sections_replace_template_markup(plan, built_site, creative):
    site_dir, images = built_site
    sid = creative.sections[0].section
    html = render_site(plan, images, site_dir, creative=creative)
    assert f'<section id="{sid}" class="section creative creative--about_split">\n<div class="container"><div class="cv-story">' in html
    assert '<link rel="stylesheet" href="css/creative.css">' in html
    assert (site_dir / "css" / "creative.css").read_text(encoding="utf-8").startswith(f"#{sid} .cv-story")
    assert check_site(site_dir) == []
    html = render_site(plan, images, site_dir)
    assert "creative" not in html and not (site_dir / "css" / "creative.css").exists()


def test_write_creative_feeds_problems_back_then_gives_up(monkeypatch, plan, built_site, creative):
    good = creative.model_dump_json()
    bad = json.dumps({**creative.model_dump(), "css": "body { color: red }"})
    bodies = []

    def request(url, path, body=None, timeout=900):
        if path == "/api/ps":
            return {"models": []}
        bodies.append(body)
        return {"message": {"content": replies[len(bodies) - 1]}}

    monkeypatch.setattr(ollama_client, "_request", request)
    replies = [bad, good]
    assert write_creative(CFG, plan, built_site[1]) == creative
    assert 'selector "body"' in bodies[1]["messages"][-1]["content"]
    sid = creative.sections[0].section
    assert f'"id": "{sid}"' in bodies[0]["messages"][1]["content"] and '"src": "images/' in bodies[0]["messages"][1]["content"]

    bodies.clear()
    replies = [bad] * 3
    with pytest.raises(OllamaError, match="after 3 tries"):
        write_creative(CFG, plan, built_site[1])
