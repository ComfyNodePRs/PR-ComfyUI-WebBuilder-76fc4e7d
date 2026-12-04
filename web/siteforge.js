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
.siteforge-preview__logos { display: flex; gap: 6px; overflow-x: auto; }
.siteforge-preview__logos[hidden] { display: none; }
.siteforge-preview__logos button { flex: 0 0 auto; width: 96px; height: 54px; padding: 4px; border-radius: 6px; cursor: pointer;
  border: 2px solid transparent; outline: 1px solid var(--border-color, #444); display: grid; place-items: center; }
.siteforge-preview__logos button[aria-pressed="true"] { border-color: #4a9eff; outline-color: #4a9eff; }
.siteforge-preview__logos button:disabled { cursor: wait; opacity: .6; }
.siteforge-preview__logos img { max-width: 100%; max-height: 100%; object-fit: contain; }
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
        <div class="siteforge-preview__logos" role="group" aria-label="Logo" hidden></div>
        <div class="siteforge-preview__frame"><p>Queue the workflow to see the site here.</p></div>`;
    const frame = root.querySelector(".siteforge-preview__frame");
    const buttons = root.querySelectorAll(".siteforge-preview__bar button");
    const logos = root.querySelector(".siteforge-preview__logos");

    const reload = (runId) => {
        const iframe = frame.querySelector("iframe");
        if (iframe) iframe.src = `${previewUrl(runId)}?t=${Date.now()}`;
    };

    // The generated logo candidates, on the site's background; a click rebuilds the site with that one, no queue needed.
    const showLogos = (runId, state) => {
        logos.hidden = state.logos.length === 0;
        logos.replaceChildren(...state.logos.map((file, i) => {
            const b = document.createElement("button");
            b.type = "button";
            b.title = `Use logo ${i + 1}`;
            b.style.background = state.bg;
            b.setAttribute("aria-pressed", String(i === state.chosen));
            const img = document.createElement("img");
            img.src = `${previewUrl(runId, file)}?t=${Date.now()}`;
            img.alt = `Logo ${i + 1}`;
            b.append(img);
            b.addEventListener("click", async () => {
                logos.querySelectorAll("button").forEach((x) => (x.disabled = true));
                const res = await api.fetchApi(`/siteforge/logo/${encodeURIComponent(runId)}`, {
                    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ index: i }),
                });
                if (res.ok) {
                    showLogos(runId, await res.json());
                    reload(runId);
                } else {
                    logos.querySelectorAll("button").forEach((x) => (x.disabled = false));
                }
            });
            return b;
        }));
    };

    const loadLogos = async (runId) => {
        const res = await api.fetchApi(`/siteforge/logo/${encodeURIComponent(runId)}`);
        showLogos(runId, res.ok ? await res.json() : { logos: [] });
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
        loadLogos(runId);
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
