// Node 22+, Chrome. See https://chromedevtools.github.io/devtools-protocol/
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

const [, , origin, db] = process.argv;
const password = process.env.SGS_TEST_PASS;
delete process.env.SGS_TEST_PASS;
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin) || !db || !password) {
    throw Error("Expected a loopback Odoo URL, test DB and SGS_TEST_PASS");
}

const dir = "odoo_addons/sgs/static/tests";
const files = readdirSync(dir).filter(name => name.endsWith(".test.js"));
const expected = files.reduce((n, name) =>
    n + (readFileSync(join(dir, name), "utf8").match(/^\s*test\s*\(/gm) || []).length, 0);
if (!expected) throw Error("No SGS tests found");

// Authenticate only against the temporary Odoo server. Never log the response.
const auth = await fetch(origin + "/web/session/authenticate", {
    method: "POST", redirect: "error", signal: AbortSignal.timeout(60000),
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", method: "call", id: 1,
        params: { db, login: "admin", password } }),
});
const sid = auth.headers.getSetCookie().find(s => s.startsWith("session_id="))?.split(";")[0].slice(11);
if (!sid || !(await auth.json()).result?.uid) throw Error("Odoo login failed");

const profile = mkdtempSync(join(process.env.RUNNER_TEMP || tmpdir(), "sgs-hoot-"));
const chrome = spawn(process.env.CHROME_BIN || "google-chrome", [
    "--headless", "--no-first-run", "--disable-background-networking", "--window-size=1480,950",
    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
    "--user-data-dir=" + profile, "--remote-debugging-port=0", "about:blank",
], { stdio: ["ignore", "pipe", "pipe"], windowsHide: true });

// https://developer.chrome.com/docs/automation-and-testing/debug-headless
// The endpoint can be announced before the port file. Never print browser output.
let announcedPort;
let diagnostic = "no startup diagnostic";
for (const stream of [chrome.stdout, chrome.stderr]) {
    let tail = "";
    stream.setEncoding("utf8").on("data", chunk => {
        if (announcedPort) return;
        tail = (tail + chunk).slice(-4096);
        announcedPort = Number(tail.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)\//)?.[1]);
        if (/No usable sandbox|Failed to move to new namespace/i.test(tail)) diagnostic = "sandbox unavailable";
        if (/error while loading shared libraries/i.test(tail)) diagnostic = "missing shared library";
        if (/Permission denied/i.test(tail)) diagnostic = "permission denied";
    });
}
let socket;
let id = 0;
async function call(method, params = {}) {
    socket.send(JSON.stringify({ id: ++id, method, params }));
    const signal = AbortSignal.timeout(15000);
    while (true) {
        const [event] = await once(socket, "message", { signal });
        const response = JSON.parse(event.data);
        if (response.id !== id) continue;
        if (response.error || response.result?.exceptionDetails) throw Error(method + " failed");
        return response.result;
    }
}

try {
    await once(chrome, "spawn");
    const portFile = join(profile, "DevToolsActivePort");
    const startupDeadline = Date.now() + 45000;
    let page;
    while (!page) {
        const status = chrome.exitCode ?? chrome.signalCode;
        if (status !== null) throw Error("Chrome exited " + status + ": " + diagnostic);
        if (Date.now() >= startupDeadline) throw Error("Chrome startup timed out: " + diagnostic);
        await sleep(100);
        const port = announcedPort || (existsSync(portFile) && Number(readFileSync(portFile, "utf8").split("\n")[0]));
        if (!port) continue;
        const url = "http://127.0.0.1:" + port + "/json/list";
        const pages = await fetch(url, { signal: AbortSignal.timeout(2000) }).then(r => r.json()).catch(() => []);
        page = pages.find(p => p.type === "page" && p.webSocketDebuggerUrl);
    }
    socket = new WebSocket(page.webSocketDebuggerUrl);
    await once(socket, "open", { signal: AbortSignal.timeout(10000) });
    const cookie = await call("Network.setCookie", {
        url: origin, name: "session_id", value: sid, httpOnly: true,
    });
    if (!cookie.success) throw Error("Cannot establish browser session");
    // Odoo 19 HOOT suite @sgs, including service, dashboard and chat.
    await call("Page.navigate", { url: origin + "/web/tests?id=001ed45f" });
    const deadline = Date.now() + 120000;
    while (true) {
        await sleep(500);
        if (Date.now() >= deadline) throw Error("No final HOOT result for @sgs");
        const { result } = await call("Runtime.evaluate", {
            // HOOT mounts its report in an open shadow root (setup_hoot_ui.js).
            expression: "document.querySelector('hoot-container')?.shadowRoot?.querySelector('main')?.innerText || ''",
            returnByValue: true,
        });
        const text = result.value.replace(/\s+/g, " ");
        if (/\d+ tests? failed/i.test(text)) throw Error("HOOT reported failing tests");
        const completed = text.match(/(\d+)\s*\/\s*(\d+)\s+tests? completed/i);
        const passed = text.match(/(\d+)\s+tests? passed/i);
        if (!completed || completed[1] !== completed[2] || !passed || !text.includes("@sgs")) continue;
        if ([completed[1], completed[2], passed[1]].some(n => Number(n) !== expected)) {
            throw Error("Incomplete HOOT run: " + passed[1] + " passed, expected " + expected);
        }
        console.log("HOOT @sgs: " + expected + "/" + expected + " passed");
        break;
    }
} finally {
    socket?.close();
    if (chrome.pid && chrome.exitCode === null && chrome.signalCode === null) {
        const exit = once(chrome, "exit");
        chrome.kill();
        await exit;
    }
    // Chrome helpers may still be flushing the temporary profile after exit.
    try {
        rmSync(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
    } catch (error) {
        console.warn("Temporary Chrome profile cleanup failed:", error.code);
    }
}
