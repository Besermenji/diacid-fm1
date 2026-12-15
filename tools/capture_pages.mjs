// SPDX-License-Identifier: GPL-3.0-only
// The MCP section of the landing page and the emulator's panel, in a real Chrome (headless, over the DevTools
// protocol: no npm package, Node's own WebSocket and http):
//   * serves SITE on 127.0.0.1 and checks that what it serves is the build's index.html and emu/index.html, byte
//     for byte;
//   * with the network OFF (Network.emulateNetworkConditions offline, and no request seen after it), clicks every
//     copy button with a real mouse event and compares the clipboard with docs/MCP.md's snippets
//     (tools/make_pages.py --snippets), by the clipboard API and, with navigator.clipboard removed, by the
//     textarea/execCommand fallback;
//   * screenshots the landing's #claude section and the emulator's .mcp panel, dark and light, at 1200 px.
// The emulator is never switched on, so no PERF or AUDIO LOAD digits are on screen.
//   node tools/capture_pages.mjs [SITE=build/pages] [OUT=build/page-shots]      (exit 1 when a check fails)
// The pages' web fonts are blocked (they come from Google): the shots use the fallback fonts, and are the same on
// any machine with the same Chrome.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SITE = path.resolve(process.argv[2] || path.join(ROOT, "build/pages"));
const OUT = path.resolve(process.argv[3] || path.join(ROOT, "build/page-shots"));
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
let failed = 0;
const check = (ok, what) => { console.log((ok ? "  ok   " : "  FAIL ") + what); if (!ok) failed++; };

const made = spawnSync("python3", [path.join(ROOT, "tools/make_pages.py"), "--snippets"], { encoding: "utf-8" });
if (made.status !== 0) { console.error(`make_pages.py --snippets failed:\n${made.stderr || made.error}`); process.exit(1); }
const snip = JSON.parse(made.stdout);
const want = { landing: [snip.setup, ...snip.prompts], emu: [snip.setup] };

// ---- the site, as served
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".wasm": "application/wasm", ".css": "text/css" };
const served = {};
const server = http.createServer((req, res) => {
  let f;
  try { f = path.join(SITE, decodeURIComponent(new URL(req.url, "http://x").pathname)); } catch { res.writeHead(400).end(); return; }
  if (f !== SITE && !f.startsWith(SITE + path.sep)) { res.writeHead(403).end(); return; }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!fs.existsSync(f)) { res.writeHead(404).end(); return; }
  const body = fs.readFileSync(f);
  served[path.relative(SITE, f)] = body;
  res.writeHead(200, { "content-type": TYPES[path.extname(f)] || "application/octet-stream" }).end(body);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const ORIGIN = `http://127.0.0.1:${server.address().port}`;

// ---- Chrome
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "capture_pages-"));
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run",
  "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--force-device-scale-factor=2", "about:blank"], { stdio: "ignore" });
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
      const r = await tab.send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true, userGesture: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    },
    close: () => { ws.close(); return fetch(`http://127.0.0.1:${port}/json/close/${t.id}`); },
  };
  await tab.send("Page.enable");
  await tab.send("Network.enable");
  await tab.send("Emulation.setFocusEmulationEnabled", { enabled: true });
  await tab.send("Network.setBlockedURLs", { urls: ["*://fonts.googleapis.com/*", "*://fonts.gstatic.com/*"] });
  return tab;
}
async function open(tab, url, width = 1200, scheme = "dark") {
  await tab.send("Emulation.setDeviceMetricsOverride", { width, height: 900, deviceScaleFactor: 2, mobile: false });
  await tab.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: scheme }] });
  const loaded = new Promise((r) => tab.on((d) => d.method === "Page.loadEventFired" && r()));
  await tab.send("Page.navigate", { url });
  await loaded;
}
const rectOf = (tab, sel) => tab.eval(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); e.scrollIntoView({block: "center"});
  const r = e.getBoundingClientRect(); return {x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height, cx: r.x + r.width / 2, cy: r.y + r.height / 2}; })()`);
async function click(tab, sel) {
  const r = await rectOf(tab, sel);
  for (const type of ["mouseMoved", "mousePressed", "mouseReleased"])
    await tab.send("Input.dispatchMouseEvent", { type, x: r.cx, y: r.cy, button: "left", buttons: type === "mousePressed" ? 1 : 0, clickCount: 1 });
}

try {
  // what is served is what is built
  const probe = await newTab();
  await open(probe, ORIGIN + "/");
  await open(probe, ORIGIN + "/emu/");
  for (const f of ["index.html", "emu/index.html"])
    check(served[f] && Buffer.compare(served[f], fs.readFileSync(path.join(SITE, f))) === 0, `served ${f} is the build's, byte for byte`);
  await probe.close();

  await fs.promises.rm(OUT, { recursive: true, force: true });
  fs.mkdirSync(OUT, { recursive: true });
  await (async () => {
    const t = await newTab();
    await t.send("Browser.grantPermissions", { origin: ORIGIN, permissions: ["clipboardReadWrite", "clipboardSanitizedWrite"] }).catch(() => {});
    const pages = [["landing", "/#claude", "#claude"], ["emu", "/emu/", "section.mcp"]];
    // the copy buttons, the network off, by the clipboard API and then by the fallback
    for (const [how, strip] of [["clipboard API", false], ["textarea and execCommand", true]]) {
      for (const [name, url] of pages) {
        const reader = await newTab();                  // (a page that keeps navigator.clipboard, to read what was copied)
        await open(reader, ORIGIN + "/");
        const tab = await newTab();
        let script = null;
        if (strip) script = (await tab.send("Page.addScriptToEvaluateOnNewDocument", { source: "Object.defineProperty(navigator, 'clipboard', {value: undefined})" })).identifier;
        await open(tab, ORIGIN + url);
        check(await tab.eval("navigator.clipboard === undefined") === strip, `${name}: ${how}: navigator.clipboard is ${strip ? "removed" : "there"}`);
        await tab.send("Network.emulateNetworkConditions", { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
        const seen = [];
        tab.on((d) => d.method === "Network.requestWillBeSent" && seen.push(d.params.request.url));
        const buttons = await tab.eval(`[...document.querySelectorAll("button.copy")].map((b) => b.dataset.copy)`);
        check(buttons.length === want[name].length, `${name}: ${how}: ${buttons.length} copy buttons`);
        for (let i = 0; i < buttons.length; i++) {
          await reader.eval(`navigator.clipboard.writeText("not yet")`);
          await click(tab, `button.copy[data-copy="${buttons[i]}"]`);
          await new Promise((r) => setTimeout(r, 150));
          const clip = await reader.eval(`navigator.clipboard.readText()`);
          check(clip === want[name][i], `${name}: ${how}: offline, "${buttons[i]}" puts MCP.md's text on the clipboard (${clip.length} chars)`);
          check(await tab.eval(`document.querySelector('button.copy[data-copy="${buttons[i]}"]').textContent`) === "Copied", `${name}: ${how}: the button says Copied`);
        }
        check(seen.length === 0, `${name}: ${how}: no request after the network went off` + (seen.length ? ` (${seen.join(", ")})` : ""));
        await tab.close();
        await reader.close();
      }
    }
    // the screenshots
    for (const [name, url, sel] of pages) {
      for (const scheme of ["dark", "light"]) {
        const s = await newTab();
        await open(s, ORIGIN + url, 1200, scheme);
        const r = await rectOf(s, sel), pad = 16, x = Math.max(0, r.x - pad), y = Math.max(0, r.y - pad);
        const clip = { x, y, width: r.x + r.width + pad - x, height: r.y + r.height + pad - y, scale: 1 };
        const { data } = await s.send("Page.captureScreenshot", { format: "png", clip, captureBeyondViewport: true });
        const file = path.join(OUT, `${name}-mcp-${scheme}.png`);
        fs.writeFileSync(file, Buffer.from(data, "base64"));
        check(fs.statSync(file).size > 5000, `${path.relative(ROOT, file)} (${Math.round(clip.width)}x${Math.round(clip.height)} css px)`);
        await s.close();
      }
    }
  })();
} finally {
  const gone = new Promise((r) => chrome.once("exit", r));
  chrome.kill();
  await gone;
  server.close();
  fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
}
console.log(failed ? `capture_pages: ${failed} failed` : "capture_pages: all ok");
process.exit(failed ? 1 : 0);
