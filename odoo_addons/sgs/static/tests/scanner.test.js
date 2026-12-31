/** @odoo-module **/

import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { expect, test } from "@odoo/hoot";
import { animationFrame, click } from "@odoo/hoot-dom";
import { Deferred } from "@odoo/hoot-mock";
import { makeMockEnv, mountWithCleanup, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { rpc } from "@web/core/network/rpc";
import { Scanner } from "@sgs/barcode/scanner";

defineMailModels();

const line = { id: 7, sku: "SKU-7", name: "Trà", uom: "Hộp", done: 0, demand: 5 };
const picking = { id: 4, reference: "WHC/OUT/04", operation: "outgoing", warehouse: "WHC", lines: [line] };
const ok = (data) => ({
    status: "ok", data, message: "", error_code: null, correlation_id: "barcode-test",
});
const scanned = done => ok({ ...picking, line_id: 7, lines: [{ ...line, done }] });
const failure = error_code => ({
    status: "error", data: null, message: "private", error_code, correlation_id: "rejected",
});

async function mountScanner(responses, allowed = true) {
    const calls = [];
    const env = await makeMockEnv();
    patchWithCleanup(env.services.menu, {
        getAll: () => allowed ? [{ xmlid: "sgs.menu_barcode" }] : [],
    });
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (!route.startsWith("/sgs/barcode/")) return super._rpc(route, params, settings);
            calls.push([route, params]);
            return responses.shift();
        },
    });
    const app = await mountWithCleanup(Scanner);
    patchWithCleanup(app, { signal() {} });
    app.state.reference = picking.reference;
    await app.openDocument();
    await animationFrame();
    return { app, calls };
}

test("SGS33 - direct action without a menu grant sends no request", async () => {
    const { calls } = await mountScanner([], false);
    expect(calls).toEqual([]);
    expect(".sgs-scanner [role=alert]").toHaveCount(1);
    expect(".sgs-scanner input").toHaveCount(0);
});

test("SGS33 - rapid HID reads preserve leading zeros and server progress in order", async () => {
    const first = new Deferred();
    const { app, calls } = await mountScanner([ok(picking), first, scanned(4)]);
    expect("progress").toHaveAttribute("value", "0");
    const pending = app.enqueue("00123");
    await app.enqueue("00123");
    expect(calls.length).toBe(2);
    first.resolve(scanned(3));
    await pending;
    await animationFrame();
    const scan = ["/sgs/barcode/scan", { scope: "picking", id: 4, barcode: "00123" }];
    expect(calls).toEqual([
        ["/sgs/barcode/open", { scope: "picking", reference: picking.reference }], scan, scan,
    ]);
    expect("progress").toHaveAttribute("value", "4");
});

test("SGS33 - one capture per camera activation, explicit rescan allowed", async () => {
    const { app, calls } = await mountScanner([ok(picking), scanned(1), scanned(2)]);
    app.state.camera = true;
    app.capture("777");
    app.capture("777");
    await animationFrame();
    expect(calls.length).toBe(2);
    app.state.camera = true;
    app.capture("777");
    await animationFrame();
    expect("progress").toHaveAttribute("value", "2");
    app.cameraFailed();
    await animationFrame();
    expect(".scan-error").toHaveText(/camera/);
    expect(".scan-entry input").toHaveCount(1);
});

test("SGS33 - incorrect, unknown and excess scans keep counts and hide raw errors", async () => {
    const { app } = await mountScanner([ok(picking), failure("WRONG_SKU"),
        failure("BARCODE_NOT_FOUND"), failure("EXCEEDS_DEMAND")]);
    for (const message of [/không thuộc/, /Không tìm thấy/, /vượt nhu cầu/]) {
        await app.enqueue("777");
        await animationFrame();
        expect(".scan-error").toHaveText(message);
        expect("progress").toHaveAttribute("value", "0");
        expect(app.state.error.includes("private")).toBe(false);
    }
});

test("SGS33 - manual entry sends a single trimmed label and skips empty input", async () => {
    const { app, calls } = await mountScanner([ok(picking), scanned(1)]);
    await click(".scan-entry .primary");
    await animationFrame();
    expect(calls.length).toBe(1);
    expect(".scan-error").toHaveText(/nhập mã/);
    app.entry.el.value = " 00123 ";
    await click(".scan-entry .primary");
    await animationFrame();
    expect(calls.length).toBe(2);
    expect(calls[1][1].barcode).toBe("00123");
    expect(app.entry.el.value).toBe("");
    expect("progress").toHaveAttribute("value", "1");
});

test("SGS33 - mixed units summarize complete lines, never add boxes to kilograms", async () => {
    await mountScanner([ok({ ...picking, operation: "internal", lines: [
        line, { ...line, id: 8, uom: "kg", sku: "SKU-8", done: 1.5, demand: 1.5 },
    ] })]);
    expect(".scan-lines strong").toHaveText(/1 \/ 2 dòng đủ/);
    expect(".scan-line progress").toHaveCount(2);
});

test("SGS33 - unknown outcome pauses the queue and retry only reloads", async () => {
    const { app, calls } = await mountScanner([ok(picking), null, ok(picking)]);
    const pending = app.enqueue("007");
    await app.enqueue("008");
    await pending;
    await animationFrame();
    expect(".scan-entry").toHaveCount(0);
    expect(".blank").toHaveText(/1 mã chưa gửi/);
    await app.enqueue("009");
    await click(".blank button");
    await animationFrame();
    expect(calls.map(([route]) => route)).toEqual([
        "/sgs/barcode/open", "/sgs/barcode/scan", "/sgs/barcode/open",
    ]);
    expect(".scan-entry input").toHaveCount(1);
});

test("SGS33 - a response for another document cannot replace the current one", async () => {
    const other = scanned(1);
    other.data.id = 99;
    const { app } = await mountScanner([ok(picking), other]);
    await app.enqueue("007");
    await animationFrame();
    expect(".sgs-scanner [role=alert]").toHaveCount(1);
    expect("progress").toHaveCount(0);
    expect(app.state.document.id).toBe(picking.id);
});

test("SGS33 - access loss removes the previous document", async () => {
    const { app } = await mountScanner([ok(picking), failure("ACCESS_DENIED")]);
    await app.enqueue("777");
    await animationFrame();
    expect(".scan-lines").toHaveCount(0);
    expect(".scan-error").toHaveText(/quyền/);
});

test("SGS33 - ambiguous progress or extra cost fields cannot be shown as a successful scan", async () => {
    const invalidLines = [[line, line], [{ ...line, done: 6 }], [{ ...line, value: 500 }]];
    const responses = [ok(picking)];
    const { app } = await mountScanner(responses);
    for (const lines of invalidLines) {
        responses.push(ok({ ...picking, line_id: 7, lines }), ok(picking));
        await app.enqueue("00123");
        await animationFrame();
        expect(".scan-success").toHaveCount(0);
        expect(".scan-lines").toHaveCount(0);
        expect(app.state.uncertain).toBe(true);
        await app.openDocument();
        await animationFrame();
        expect(".scan-line").toHaveCount(1);
    }
});

test("SGS33 - inventory uses counts without a delivery limit or approval", async () => {
    const inventory = {
        ...picking, reference: "WHC/Stock", operation: "inventory",
        lines: [{ ...line, done: 20, demand: null }],
    };
    const { app, calls } = await mountScanner([ok({ ...picking, lines: [] }), ok(inventory)]);
    expect(".blank").toHaveText(/Chưa có dòng/);
    app.reset("inventory");
    app.state.reference = inventory.reference;
    await app.openDocument();
    await animationFrame();
    expect(calls[1][1]).toEqual({ scope: "inventory", reference: inventory.reference });
    expect(".scan-quantity").toHaveText(/20/);
    expect("progress").toHaveCount(0);
    expect(".scan-lines button").toHaveCount(0);
});
