// SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
// Model downloads: opening a workflow with SiteForge nodes queues every model it lists (properties.models) that is
// missing, and a panel shows the progress; Extensions > SiteForge > Models opens it again. The server only downloads
// files that the shipped workflows list.
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const CSS = `
.siteforge-models { position: fixed; right: 16px; bottom: 16px; z-index: 1000; width: 440px; max-height: 70vh; overflow: auto;
  padding: 12px; border-radius: 8px; border: 1px solid var(--border-color, #444); background: var(--comfy-menu-bg, #1e1e1e);
  color: var(--input-text, #ddd); font-size: 12px; box-shadow: 0 8px 24px #0008; }
.siteforge-models h3 { margin: 0 0 8px; font-size: 13px; }
.siteforge-models p { margin: 4px 0; color: var(--descrip-text, #999); }
.siteforge-models__row { display: grid; gap: 3px; padding: 6px 0; border-top: 1px solid var(--border-color, #333); }
.siteforge-models__row b { font-weight: 500; overflow-wrap: anywhere; }
.siteforge-models__row progress { width: 100%; height: 6px; }
.siteforge-models__row .error { color: #ff7b72; overflow-wrap: anywhere; }
.siteforge-models__bar { display: flex; gap: 6px; justify-content: flex-end; margin-top: 10px; }
.siteforge-models button { padding: 4px 10px; border-radius: 6px; cursor: pointer; font: inherit;
  border: 1px solid var(--border-color, #444); background: var(--comfy-input-bg, #222); color: var(--input-text, #ddd); }
`;

const GB = 2 ** 30;
let panel = null;
let timer = null;

function workflowModels() {
    const names = new Set();
    const walk = (o) => {
        if (Array.isArray(o)) return o.forEach(walk);
        if (!o || typeof o !== "object") return;
        for (const m of o.properties?.models ?? []) names.add(m.name);
        Object.values(o).forEach(walk);
    };
    walk(app.graph.serialize());
    return names;
}

const usesSiteForge = () => app.graph.nodes.some((n) => n.type?.startsWith("SiteForge"));

async function call(path, body) {
    const r = await api.fetchApi(path, body ? { method: "POST", body: JSON.stringify(body) } : {});
    if (!r.ok) throw new Error(await r.text());
    return r.json();
}

function row(m) {
    const div = document.createElement("div");
    div.className = "siteforge-models__row";
    const name = document.createElement("b");
    name.textContent = `${m.name} (models/${m.directory})`;
    div.append(name);
    const line = document.createElement("span");
    if (m.installed) line.textContent = "Installed";
    else if (m.state === "downloading") {
        line.textContent = m.total ? `${(m.done / GB).toFixed(1)} of ${(m.total / GB).toFixed(1)} GB` : `${(m.done / GB).toFixed(1)} GB`;
        const bar = document.createElement("progress");
        bar.max = m.total || 1;
        bar.value = m.total ? m.done : 0;
        div.append(bar);
    } else if (m.state === "queued") line.textContent = "Waiting";
    else if (m.state === "error") {
        line.className = "error";
        line.textContent = m.error;
    } else line.textContent = "Missing";
    div.append(line);
    return div;
}

function render(list) {
    const used = workflowModels();
    const wanted = list.filter((m) => used.has(m.name));
    panel.replaceChildren();
    const title = document.createElement("h3");
    title.textContent = "SiteForge models";
    panel.append(title);
    if (wanted.length) wanted.forEach((m) => panel.append(row(m)));
    else panel.append(Object.assign(document.createElement("p"), { textContent: "This workflow lists no models." }));

    const bar = document.createElement("div");
    bar.className = "siteforge-models__bar";
    const button = (text, onclick) => Object.assign(document.createElement("button"), { textContent: text, onclick });
    const missing = wanted.filter((m) => !m.installed && !m.state);
    if (missing.length) bar.append(button("Download missing", () => call("/siteforge/models/download", { names: missing.map((m) => m.name) }).then(show)));
    if (list.some((m) => m.state === "queued" || m.state === "downloading")) bar.append(button("Cancel", () => call("/siteforge/models/cancel", {}).then(show)));
    bar.append(button("Close", close));
    panel.append(bar);
}

function close() {
    clearTimeout(timer);
    panel?.remove();
    panel = null;
}

function show(list) {
    if (!panel) {
        panel = document.createElement("div");
        panel.className = "siteforge-models";
        document.body.append(panel);
    }
    render(list);
    clearTimeout(timer);
    const busy = list.some((m) => m.state === "queued" || m.state === "downloading");
    if (busy) timer = setTimeout(() => call("/siteforge/models").then((next) => {
        if (!panel) return;
        if (!next.some((m) => m.state === "queued" || m.state === "downloading")) app.refreshComboInNodes();
        show(next);
    }), 1000);
}

app.registerExtension({
    name: "SiteForge.Models",
    setup() {
        const style = document.createElement("style");
        style.textContent = CSS;
        document.head.append(style);
    },
    commands: [{ id: "SiteForge.Models", label: "Models", function: () => call("/siteforge/models").then(show) }],
    menuCommands: [{ path: ["Extensions", "SiteForge"], commands: ["SiteForge.Models"] }],
    async afterConfigureGraph() {
        if (!usesSiteForge()) return;
        const used = workflowModels();
        const missing = (await call("/siteforge/models")).filter((m) => used.has(m.name) && !m.installed);
        if (missing.length) show(await call("/siteforge/models/download", { names: missing.map((m) => m.name) }));
    },
});
