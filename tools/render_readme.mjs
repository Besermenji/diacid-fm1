// SPDX-License-Identifier: GPL-3.0-only
// README.md as GitHub shows it, light and dark, in a real Chrome (headless, over the DevTools protocol, as
// tools/capture_pages.mjs does: no npm package, Node's own WebSocket and fetch):
//   * GitHub renders the Markdown: `gh api markdown` (mode markdown, as GitHub renders a README: a line break in a
//     paragraph is no break; in this repository's context), so what GitHub's sanitizer drops is dropped here too;
//   * GitHub's look: github-markdown-css (sindresorhus, MIT) at a pinned version, checked by its SHA-256, kept in
//     OUT; its colours follow prefers-color-scheme, as GitHub's own do;
//   * the images are the repository's files as they are now (committed or not), by a <base> on the working tree;
//   * screenshots the whole page at 1012 px with prefers-color-scheme light, then dark, and checks that every image
//     loaded and that the two themes differ.
//   node tools/render_readme.mjs [OUT=build/readme]      (exit 1 when a check fails)
// Needs gh (logged in) and the network for the render and the stylesheet's first download.
import { spawn, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUT = path.resolve(process.argv[2] || path.join(ROOT, "build/readme"));
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const CSS_URL = "https://cdn.jsdelivr.net/npm/github-markdown-css@5.8.1/github-markdown.css";
const CSS_SHA256 = "30d6a2994f02051441ecfb05af650c7373fa5fd5b82611d88fa9beab4572030d";
const CONTEXT = "Besermenji/diacid-fm1";
const WIDTH = 1012;
let failed = 0;
const check = (ok, what) => { console.log((ok ? "  ok   " : "  FAIL ") + what); if (!ok) failed++; };
const sha = (b) => crypto.createHash("sha256").update(b).digest("hex");

fs.mkdirSync(OUT, { recursive: true });
// ---- the stylesheet, pinned
const cssFile = path.join(OUT, "github-markdown-5.8.1.css");
if (!fs.existsSync(cssFile) || sha(fs.readFileSync(cssFile)) !== CSS_SHA256) {
  const r = await fetch(CSS_URL);
  if (!r.ok) { console.error(`${CSS_URL}: ${r.status}`); process.exit(1); }
  const b = Buffer.from(await r.arrayBuffer());
  if (sha(b) !== CSS_SHA256) { console.error(`${CSS_URL}: SHA-256 ${sha(b)}, not the pinned ${CSS_SHA256}`); process.exit(1); }
  fs.writeFileSync(cssFile, b);
}
check(sha(fs.readFileSync(cssFile)) === CSS_SHA256, "github-markdown-css 5.8.1, its SHA-256 as pinned");

// ---- GitHub's render of README.md
const gh = spawnSync("gh", ["api", "markdown", "-f", "mode=markdown", "-f", `context=${CONTEXT}`, "-F", `text=@${path.join(ROOT, "README.md")}`],
  { encoding: "utf-8", maxBuffer: 1 << 26 });
if (gh.status !== 0) { console.error(`gh api markdown failed:\n${gh.stderr || gh.error}`); process.exit(1); }
// a link GitHub made absolute to this repository's files points at the working tree instead (the <base>)
const body = gh.stdout.replace(new RegExp(`(src|href)="(?:https://github\\.com)?/${CONTEXT}/(?:raw|blob)/[^/"]+/`, "g"), '$1="');
const page = `<!doctype html><html><head><meta charset="utf-8"><title>README.md</title>
<base href="${pathToFileURL(ROOT).href}/">
<link rel="stylesheet" href="${pathToFileURL(cssFile).href}">
<style>body{margin:0}.markdown-body{box-sizing:border-box;min-width:200px;max-width:${WIDTH}px;margin:0 auto;padding:32px}</style>
</head><body class="markdown-body">
${body}
</body></html>`;
const html = path.join(OUT, "readme.html");
fs.writeFileSync(html, page);
check(/<img [^>]*src="docs\/img\/boot\.gif"/.test(page), "the render keeps the hero's <img> (GitHub's sanitizer did not drop it)");

// ---- Chrome
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "render_readme-"));
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run",
  "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--allow-file-access-from-files", "about:blank"], { stdio: "ignore" });
const portFile = path.join(profile, "DevToolsActivePort");
for (let i = 0; i < 100 && !fs.existsSync(portFile); i++) await new Promise((r) => setTimeout(r, 100));
if (!fs.existsSync(portFile)) { chrome.kill(); throw new Error(`${CHROME} did not start`); }
const port = fs.readFileSync(portFile, "utf-8").split("\n")[0];

async function newTab() {
  const t = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json();
  const ws = new WebSocket(t.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let id = 0;
  const pending = new Map(), handlers = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) { const [ok, bad] = pending.get(d.id); pending.delete(d.id); d.error ? bad(new Error(d.error.message)) : ok(d.result); }
    else if (d.method) handlers.forEach((h) => h(d));
  };
  const tab = {
    send: (method, params = {}) => new Promise((ok, bad) => { pending.set(++id, [ok, bad]); ws.send(JSON.stringify({ id, method, params })); }),
    on: (h) => handlers.push(h),
    eval: async (expression) => {
      const r = await tab.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    },
    close: () => { ws.close(); return fetch(`http://127.0.0.1:${port}/json/close/${t.id}`); },
  };
  await tab.send("Page.enable");
  return tab;
}

try {
  const bg = {};
  for (const scheme of ["light", "dark"]) {
    const tab = await newTab();
    await tab.send("Emulation.setDeviceMetricsOverride", { width: WIDTH, height: 900, deviceScaleFactor: 1, mobile: false });
    await tab.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: scheme }] });
    const loaded = new Promise((r) => tab.on((d) => d.method === "Page.loadEventFired" && r()));
    await tab.send("Page.navigate", { url: pathToFileURL(html).href });
    await loaded;
    check(await tab.eval(`matchMedia("(prefers-color-scheme: ${scheme})").matches`), `${scheme}: prefers-color-scheme is ${scheme}`);
    const imgs = await tab.eval(`Promise.all([...document.images].map((i) => i.decode().catch(() => 0)))
      .then(() => [...document.images].map((i) => [i.getAttribute("src"), i.naturalWidth]))`);
    for (const [src, w] of imgs) check(w > 0, `${scheme}: ${src} loaded (${w} px wide)`);
    bg[scheme] = await tab.eval(`getComputedStyle(document.body).backgroundColor`);
    const height = await tab.eval(`Math.ceil(document.documentElement.scrollHeight)`);
    await tab.send("Emulation.setDeviceMetricsOverride", { width: WIDTH, height, deviceScaleFactor: 1, mobile: false });
    const { data } = await tab.send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
    const shot = path.join(OUT, `readme-${scheme}.png`);
    fs.writeFileSync(shot, Buffer.from(data, "base64"));
    console.log(`  shot  ${path.relative(ROOT, shot)} (${WIDTH}x${height}, background ${bg[scheme]})`);
    await tab.close();
  }
  check(bg.light !== bg.dark, `light and dark differ (${bg.light} / ${bg.dark})`);
} finally {
  chrome.kill();
  await new Promise((r) => setTimeout(r, 300));
  fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
}
console.log(failed ? `render_readme: ${failed} failed` : `render_readme: all ok, in ${path.relative(ROOT, OUT)}`);
process.exit(failed ? 1 : 0);
