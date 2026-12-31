/** @odoo-module **/

import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { expect, test } from "@odoo/hoot";
import { animationFrame } from "@odoo/hoot-dom";
import { mountWithCleanup, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { rpc } from "@web/core/network/rpc";
import { Dashboard } from "@sgs/dashboard/dashboard";
import { SgsShell } from "@sgs/shell/shell";

defineMailModels();

const data = {
    warehouses: [{ id: 1, name: "A", code: "WHA" }, { id: 2, name: "B", code: "WHB" }],
    products: [{ id: 9, sku: "SKU-9", name: "Tea", barcode: "8931", stock: { 1: [7, 2], 2: [1, 3] } }],
};

async function mountDashboard(...responses) {
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route !== "/sgs/home/summary") return super._rpc(route, params, settings);
            expect(params).toEqual({ include_identifiers: true });
            const next = responses.shift();
            return {
                status: next ? "ok" : "error", data: next,
                error_code: next ? null : "ACCESS_DENIED", message: "internal",
                correlation_id: "dashboard-test",
            };
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    return app;
}

test("SGS27 - switching warehouse preserves signed stock and closes details", async () => {
    const app = await mountDashboard(data);
    expect(app.report.list[0].available).toBe(3);
    app.s.detail = 9;
    app.selectWarehouse("2");
    await animationFrame();
    expect(app.s.detail).toBe(null);
    expect(app.report.list[0].available).toBe(-2);
    expect(".inventory .negative").toHaveCount(1);
});

test("SGS27 - access loss clears previous stock and retry restores authorized data", async () => {
    const app = await mountDashboard(data, null, data);
    await app.load();
    await animationFrame();
    expect(".inventory").toHaveCount(0);
    expect("[role=alert]").toHaveCount(1);
    expect(app.s.error.includes("internal")).toBe(false);
    await app.load();
    await animationFrame();
    expect(".inventory").toHaveCount(1);
});

test("SGS28 - no warehouse shows an empty state without totals", async () => {
    await mountDashboard({ warehouses: [], products: [] });
    expect(".metrics").toHaveCount(0);
    expect(".sgs-dashboard [role=status]").toHaveCount(1);
});

test("SGS28 - search filters rows without changing stock totals", async () => {
    const app = await mountDashboard(data);
    app.search("coffee");
    await animationFrame();
    expect(".inventory tbody tr").toHaveCount(0);
    expect(app.report.size).toBe(1);
    app.search(" tea ");
    await animationFrame();
    expect(".inventory tbody tr").toHaveCount(1);
});

test("SGS workspace - alerts follow warehouse and barcode filters", async () => {
    const app = await mountDashboard(data);
    app.navigate(4);
    expect(app.report.list.length).toBe(0);
    app.selectWarehouse("2");
    app.search("8931");
    expect(app.report.list.length).toBe(1);
    expect(app.report.allocation[0].available).toBe(-2);
    app.navigate(2);
    expect(app.s.search).toBe("");
});

test("SGS workspace - transfer form never sends automatically", async () => {
    const app = await mountDashboard(data);
    app.canTransfer = false;
    app.openTransfer();
    expect(app.s.transfer).toBe(null);
    app.canTransfer = true;
    app.openTransfer();
    app.conversation.live = true;
    app.prepare();
    expect(app.conversation.draft).toBe("Chuyển SKU-9 1 WHA WHB");
    expect(app.conversation.entries.length).toBe(0);
});

test("SGS43 - unsupported demo identifiers leave the form open", async () => {
    const app = await mountDashboard(data);
    app.canTransfer = app.demo = true;
    app.openTransfer();
    app.s.transfer.source = "WH A";
    app.prepare();
    await animationFrame();
    expect(".sgs-order [role=alert]").toHaveCount(1);
    expect(app.s.transfer.source).toBe("WH A");
    expect(app.conversation.draft).toBe("");
    app.s.transfer.source = "WHA";
    app.s.transfer.destination = "WH B";
    expect(app.invalidDemoCode).toBe(true);
    app.s.transfer.destination = "WHB";
    app.s.transfer.product = "SKU A";
    expect(app.invalidDemoCode).toBe(true);
});

test("SGS43 - proposal list computes expiry without changing server state", async () => {
    const app = await mountDashboard(data);
    app.navigate(3);
    const proposal = { quantity: 1, product_name: "Tea", state: "pending", expires_at: new Date(Date.now() - 1000).toISOString() };
    app.conversation.entries.push({ id: 1, proposal });
    await animationFrame();
    expect(".sgs-line button").toHaveText(/Đã hết hạn/);
    expect(proposal.state).toBe("pending");
});

test("SGS43 - a legacy summary retries only the read and disables routes without codes", async () => {
    const calls = [];
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route !== "/sgs/home/summary") return super._rpc(route, params, settings);
            calls.push(params);
            const legacy = { ...data, warehouses: data.warehouses.map(({ id, name }) => ({ id, name })) };
            return {
                status: calls.length === 1 ? "error" : "ok", data: calls.length === 1 ? null : legacy,
                error_code: calls.length === 1 ? "INVALID_INPUT" : null, message: "", correlation_id: "legacy",
            };
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    expect(calls).toEqual([{ include_identifiers: true }, {}]);
    expect(app.report.size).toBe(1);
    app.canTransfer = true;
    app.openTransfer();
    expect(app.s.transfer).toBe(null);
});

test("SGS43 - selection keeps exact IDs and quantity outside the text", async () => {
    const app = await mountDashboard(data);
    app.canTransfer = app.conversation.live = true;
    app.openTransfer();
    app.prepare();
    expect(app.conversation.selection).toEqual({
        product_id: 9, source_warehouse_id: 1, destination_warehouse_id: 2, quantity: 1,
    });
});

test("SGS43 - ambiguous SKU cannot enter the composer", async () => {
    const app = await mountDashboard({ ...data, products: [...data.products, { ...data.products[0], id: 11 }] });
    app.canTransfer = app.conversation.live = true;
    app.openTransfer();
    app.prepare();
    expect(app.conversation.draft).toBe("");
    expect(app.selection).toBe(null);
});

test("SGS menu - sidebar shows only the shortcuts Odoo grants", async () => {
    const app = await mountDashboard(data);
    expect(".sgs-rail .fa-users").toHaveCount(0);
    expect(".sgs-rail .fa-shopping-cart").toHaveCount(0);
    expect(".sgs-rail .fa-truck").toHaveCount(0);
    expect(".sgs-rail .fa-check-square-o").toHaveCount(0);
    app.menu = {
        getApps: () => [],
        getAll: () => [
            { id: 71, name: "Quản lý người dùng", xmlid: "sgs.menu_users" },
            { id: 72, name: "Khác", xmlid: "stock.menu_stock_root" },
            { id: 74, name: "Kiểm kê tồn kho", xmlid: "sgs.menu_inventory_adjustments" },
            { id: 73, name: "Phiếu nhập kho", xmlid: "sgs.menu_incoming_pickings" },
            { id: 70, name: "Đơn mua hàng", xmlid: "sgs.menu_purchase_orders" },
        ],
        selectMenu: id => expect.step("menu " + id),
    };
    app.navigate(1);
    await animationFrame();
    const shortcutIcons = [...app.workspace.el.querySelectorAll(".sgs-rail .fa-shopping-cart, .sgs-rail .fa-truck, .sgs-rail .fa-check-square-o, .sgs-rail .fa-users")]
        .map(el => el.className);
    expect(shortcutIcons).toEqual([
        "fa fa-fw fa-shopping-cart",
        "fa fa-fw fa-truck",
        "fa fa-fw fa-check-square-o",
        "fa fa-fw fa-users",
    ]);
    app.workspace.el.querySelector(".sgs-rail .fa-shopping-cart").parentElement.click();
    app.workspace.el.querySelector(".sgs-rail .fa-truck").parentElement.click();
    app.workspace.el.querySelector(".sgs-rail .fa-check-square-o").parentElement.click();
    app.workspace.el.querySelector(".sgs-rail .fa-users").parentElement.click();
    expect.verifySteps(["menu 70", "menu 73", "menu 74", "menu 71"]);
});

test("SGS shell - sidebar stays on Odoo screens and hides on the dashboard", async () => {
    const app = await mountWithCleanup(SgsShell);
    app.menu = {
        getApps: () => [{ id: 1, name: "SGS", xmlid: "sgs.menu_sgs_root", actionID: 5 },
            { id: 2, name: "Tồn kho", xmlid: "stock.menu_stock_root", actionID: 6 }],
        getAll: () => [],
    };
    app.action = { doAction: (name, options) => expect.step(name + " " + options.props.page) };
    expect(".sgs-rail").toHaveCount(0);
    app.env.bus.trigger("ACTION_MANAGER:UI-UPDATED", "current");
    await animationFrame();
    expect(".sgs-rail").toHaveCount(1);
    expect(".sgs-rail option").toHaveCount(2);
    document.querySelectorAll(".sgs-rail > button")[1].click();
    expect.verifySteps(["sgs.action_dashboard 1"]);
    app.env.bus.trigger("ACTION_MANAGER:UI-UPDATED", "fullscreen");
    await animationFrame();
    expect(".sgs-rail").toHaveCount(0);
});
