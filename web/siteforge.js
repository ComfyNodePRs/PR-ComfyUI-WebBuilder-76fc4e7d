// SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const CSS = `
.siteforge-preview { display: flex; flex-direction: column; gap: 6px; width: 100%; height: 100%; box-sizing: border-box; }
.siteforge-preview__bar { display: flex; gap: 6px; }
.siteforge-preview__bar button { flex: 1; padding: 5px 8px; border-radius: 6px; cursor: pointer;
  border: 1px solid var(--border-color, #444); background: var(--comfy-input-bg, #222); color: var(--input-text, #ddd); font: inherit; font-size: 12px; }
.siteforge-preview__bar button:disabled { opacity: .45; cursor: default; }
.siteforge-preview__frame { flex: 1; min-height: 0; position: relative; border-radius: 6px; overflow: hidden; background: #0b0d12; }
.siteforge-preview__frame iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: #fff; }
.siteforge-preview__frame p { margin: 0; position: absolute; inset: 0; display: grid; place-items: center; color: #8a96ab; font-size: 12px; }
.siteforge-preview__row { display: flex; gap: 6px; overflow-x: auto; align-items: stretch; }
.siteforge-preview__row[hidden] { display: none; }
.siteforge-preview__row > button { flex: 0 0 auto; padding: 4px; border-radius: 6px; cursor: pointer; font: inherit; font-size: 11px;
  border: 2px solid transparent; outline: 1px solid var(--border-color, #444); background: var(--comfy-input-bg, #222); color: var(--input-text, #ddd); }
.siteforge-preview__row > button[aria-pressed="true"] { border-color: #4a9eff; outline-color: #4a9eff; }
.siteforge-preview__row button:disabled { cursor: wait; opacity: .6; }
.siteforge-preview__logo { width: 96px; height: 54px; display: grid; place-items: center; }
.siteforge-preview__logo img { max-width: 100%; max-height: 100%; object-fit: contain; }
.siteforge-preview__palette { width: 118px; display: grid; gap: 3px; text-align: left; }
.siteforge-preview__palette span { display: flex; height: 24px; border-radius: 4px; overflow: hidden; }
.siteforge-preview__palette i { flex: 1; }
.siteforge-preview__palette i:first-child { flex: 3; }
.siteforge-preview__palette b { font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.siteforge-preview__start { display: grid; gap: 3px; align-content: center; flex: 0 0 auto; font-size: 11px; color: var(--descrip-text, #999); }
.siteforge-preview__start div { display: flex; }
.siteforge-preview__start button { padding: 4px 8px; cursor: pointer; font: inherit; border: 1px solid var(--border-color, #444);
  background: var(--comfy-input-bg, #222); color: var(--input-text, #ddd); }
.siteforge-preview__start button:first-child { border-radius: 6px 0 0 6px; }
.siteforge-preview__start button:last-child { border-radius: 0 6px 6px 0; }
.siteforge-preview__start button[aria-pressed="true"] { background: #4a9eff; border-color: #4a9eff; color: #fff; }
.siteforge-preview__row label { display: grid; gap: 3px; flex: 0 0 auto; font-size: 11px; color: var(--descrip-text, #999); }
.siteforge-preview__row select { padding: 3px 4px; border-radius: 6px; font: inherit; border: 1px solid var(--border-color, #444);
  background: var(--comfy-input-bg, #222); color: var(--input-text, #ddd); }
`;

function addStyle() {
    const style = document.createElement("style");
    style.textContent = CSS;
    document.head.append(style);
}

function previewUrl(runId, path = "index.html") {
    return api.apiURL(`/siteforge/preview/${encodeURIComponent(runId)}/${path}`);
}

function zipUrl(runId) {
    return api.apiURL(`/siteforge/zip/${encodeURIComponent(runId)}`);
}

function buildPreview(node) {
    const root = document.createElement("div");
    root.className = "siteforge-preview";
    root.innerHTML = `
        <div class="siteforge-preview__bar">
            <button type="button" data-act="open" disabled>Open in browser</button>
            <button type="button" data-act="zip" disabled>Download ZIP</button>
        </div>
        <div class="siteforge-preview__row" data-row="logos" role="group" aria-label="Logo" hidden></div>
        <div class="siteforge-preview__row" data-row="palettes" role="group" aria-label="Palette" hidden></div>
        <div class="siteforge-preview__row" data-row="effects" role="group" aria-label="Effects" hidden></div>
        <div class="siteforge-preview__frame"><p>Queue the workflow to see the site here.</p></div>`;
    const frame = root.querySelector(".siteforge-preview__frame");
    const buttons = root.querySelectorAll(".siteforge-preview__bar button");
    const logos = root.querySelector('[data-row="logos"]');
    const palettes = root.querySelector('[data-row="palettes"]');
    const effects = root.querySelector('[data-row="effects"]');

    const reload = (runId) => {
        const iframe = frame.querySelector("iframe");
        if (iframe) iframe.src = `${previewUrl(runId)}?t=${Date.now()}`;
    };

    // Logo candidates, palettes, the start mode and the effects above the preview; a click rebuilds the site, no queue needed.
    const choose = async (runId, change) => {
        root.querySelectorAll(".siteforge-preview__row :is(button, select)").forEach((x) => (x.disabled = true));
        const res = await api.fetchApi(`/siteforge/style/${encodeURIComponent(runId)}`, {
            method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(change),
        });
        if (!res.ok) {
            root.querySelectorAll(".siteforge-preview__row :is(button, select)").forEach((x) => (x.disabled = false));
            return;
        }
        if ("start" in change) {
            // a mode the visitor toggled in the preview would hide the new start mode
            try { frame.querySelector("iframe")?.contentWindow.localStorage.removeItem("siteforge-theme"); } catch {}
        }
        showStyle(runId, await res.json());
        reload(runId);
    };

    const tile = (cls, title, pressed, onClick) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = cls;
        b.title = title;
        b.setAttribute("aria-pressed", String(pressed));
        b.addEventListener("click", onClick);
        return b;
    };

    const showStyle = (runId, state) => {
        logos.hidden = state.logos.length === 0;
        logos.replaceChildren(...state.logos.map((file, i) => {
            const b = tile("siteforge-preview__logo", `Use logo ${i + 1}`, i === state.logo, () => choose(runId, { logo: i }));
            b.style.background = state.bg;
            const img = document.createElement("img");
            img.src = `${previewUrl(runId, file)}?t=${Date.now()}`;
            img.alt = `Logo ${i + 1}`;
            b.append(img);
            return b;
        }));

        palettes.hidden = state.palettes.length === 0;
        const swatches = state.palettes.map((p, i) => {
            const b = tile("siteforge-preview__palette", `Use the ${p.name} palette (left: light, right: dark)`, i === state.palette,
                () => choose(runId, { palette: i }));
            const bar = document.createElement("span");
            for (const mode of ["light", "dark"]) {
                const c = p.modes[mode];
                for (const key of ["bg", "primary", "accent"]) {
                    const swatch = document.createElement("i");
                    swatch.style.background = c[key];
                    bar.append(swatch);
                }
            }
            const name = document.createElement("b");
            name.textContent = p.name;
            b.append(bar, name);
            return b;
        });
        const start = document.createElement("div");
        start.className = "siteforge-preview__start";
        start.innerHTML = "<span>Visitors start in</span><div></div>";
        start.lastElementChild.append(...["system", "light", "dark"].map((mode) => {
            const b = tile("", mode === "system" ? "Their system setting" : `${mode} mode`, mode === state.start,
                () => choose(runId, { start: mode }));
            b.textContent = mode[0].toUpperCase() + mode.slice(1);
            return b;
        }));
        palettes.replaceChildren(...swatches, start);

        effects.hidden = !state.effects;
        if (!state.effects) return;
        const names = { background: "Background", cursor: "Mouse", images: "Images", text: "Headlines" };
        effects.replaceChildren(...Object.entries(names).map(([key, label]) => {
            const field = document.createElement("label");
            const select = document.createElement("select");
            select.append(...state.effect_options[key].map((option) => new Option(option, option, false, option === state.effects[key])));
            select.addEventListener("change", () => choose(runId, { effects: { [key]: select.value } }));
            field.append(label, select);
            return field;
        }));
    };

    const loadStyle = async (runId) => {
        const res = await api.fetchApi(`/siteforge/style/${encodeURIComponent(runId)}`);
        showStyle(runId, res.ok ? await res.json() : { logos: [], palettes: [] });
    };

    root.querySelector(".siteforge-preview__bar").addEventListener("click", (e) => {
        const runId = node.properties.siteforge_run;
        const act = e.target.closest("button")?.dataset.act;
        if (!runId || !act) return;
        if (act === "open") {
            window.open(previewUrl(runId), "_blank", "noopener");
        } else {
            const a = document.createElement("a");
            a.href = zipUrl(runId);
            a.download = "";
            a.click();
        }
    });

    // Presentation only: an own `serialize = false` keeps it out of widgets_values (the option alone is ignored).
    const widget = node.addDOMWidget("siteforge_preview", "siteforge_preview", root, {
        serialize: false,
        getMinHeight: () => 320,
        getValue: () => "",
        setValue() {},
    });
    widget.serialize = false;

    return (runId) => {
        let iframe = frame.querySelector("iframe");
        if (!iframe) {
            frame.replaceChildren();
            iframe = document.createElement("iframe");
            iframe.title = "Site preview";
            frame.append(iframe);
        }
        iframe.src = `${previewUrl(runId)}?t=${Date.now()}`;
        buttons.forEach((b) => (b.disabled = false));
        loadStyle(runId);
    };
}

app.registerExtension({
    name: "SiteForge.Preview",
    setup: addStyle,
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "SiteForgePreviewExport") return;

        const onNodeCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            onNodeCreated?.apply(this, arguments);
            this.siteforgeShow = buildPreview(this);
            this.setSize([Math.max(this.size[0], 560), Math.max(this.size[1], 480)]);
        };

        const onExecuted = nodeType.prototype.onExecuted;
        nodeType.prototype.onExecuted = function (message) {
            onExecuted?.apply(this, arguments);
            const runId = message?.siteforge?.[0]?.run_id;
            if (!runId) return;
            this.properties.siteforge_run = runId;
            this.siteforgeShow(runId);
        };

        const onConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function () {
            onConfigure?.apply(this, arguments);
            if (this.properties?.siteforge_run) this.siteforgeShow(this.properties.siteforge_run);
        };
    },
});
