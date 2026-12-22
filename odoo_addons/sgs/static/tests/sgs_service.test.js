/** @odoo-module **/

import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { expect, test } from "@odoo/hoot";
import { Deferred } from "@odoo/hoot-mock";
import { Component, xml } from "@odoo/owl";
import { clearRegistry, mountWithCleanup, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { ConnectionLostError, rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { chatSend, dashboardSummary, transferCancel, transferConfirm, transferStatus } from "@sgs/core/contracts";
import { registerFeature } from "@sgs/core/feature_registry";
import { sgsService } from "@sgs/core/sgs_service";
defineMailModels();

const CONFIRM = "transfer.confirm";
const CANCEL = "transfer.cancel";
const STATUS = "transfer.status";
const proposal = { proposal_id: 15 };
const draft = { ...proposal, state: "succeeded", picking_id: 42, picking_name: "WH/42", picking_state: "draft" };
const dashboard = { key: "dashboard.summary", route: "/sgs/home/summary", operation: "read", contract: dashboardSummary };

function envelope(data, status = "ok", error_code = null) {
    return { status, data, error_code, message: "Fixture message", correlation_id: "sgs-test-31" };
}

class Probe extends Component {
    static props = {};
    static template = xml`<span>SGS</span>`;
    setup() {
        this.sgs = useService("sgs");
    }
}

async function setup(...responses) {
    // Odoo restores registry contents and patches after each test.
    clearRegistry(registry.category("sgs.features"));
    const { sgs } = await mountWithCleanup(Probe);
    const calls = [];
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (!route.startsWith("/sgs/")) {
                return super._rpc(route, params, settings);
            }
            calls.push({ route, params });
            if (!responses.length) {
                throw new Error("Unexpected SGS request");
            }
            const next = responses.shift();
            if (next instanceof Error) {
                throw next;
            }
            return next;
        },
    });
    return { sgs, calls };
}

function registerTransfers() {
    registerFeature({ key: CONFIRM, route: "/sgs/proposal/confirm", operation: "write", contract: transferConfirm });
    registerFeature({ key: CANCEL, route: "/sgs/proposal/cancel", operation: "write", contract: transferCancel });
    registerFeature({ key: STATUS, route: "/sgs/proposal/status", operation: "read", contract: transferStatus });
}

test("SGS31 - OWL resolves the service with an empty feature registry", async () => {
    const { sgs, calls } = await setup();
    expect(registry.category("services").get("sgs")).toBe(sgsService);
    expect(sgs.has("missing.action")).toBe(false);
    await expect(sgs.call("missing.action", {})).rejects.toThrow(/FEATURE_UNAVAILABLE/);
    expect(calls).toEqual([]);
});

test("SGS31 - late registration works and duplicate keys cannot override routes", async () => {
    const data = { warehouses: [], products: [] };
    const { sgs, calls } = await setup(envelope(data));
    registerFeature(dashboard);
    expect(sgs.has(dashboard.key)).toBe(true);
    expect(() => registerFeature({ ...dashboard, route: "/sgs/other" })).toThrow(/DUPLICATE_FEATURE/);
    const result = await sgs.call(dashboard.key, {});
    expect(result.status).toBe("ok");
    expect(result.data).toEqual(data);
    expect(result.correlation_id).toBe("sgs-test-31");
    expect(calls).toEqual([{ route: dashboard.route, params: {} }]);
});

test("SGS31 - invalid IDs and extra fields never reach RPC", async () => {
    const { sgs, calls } = await setup();
    registerTransfers();
    for (const payload of [{ proposal_id: "15" }, { proposal_id: true }, { ...proposal, quantity: 1 }]) {
        await expect(sgs.call(CONFIRM, payload)).rejects.toThrow(/INVALID_INPUT/);
    }
    expect(calls).toEqual([]);
});

test("SGS31 - chat needs_input is distinct from a successful reply", async () => {
    const ask = { ...envelope(null, "needs_input", "INVALID_INPUT"), message: "Which warehouse?" };
    const { sgs, calls } = await setup(ask, { ...ask, message: "<script>secret</script>" });
    registerFeature({ key: "chat.send", route: "/sgs/chat/send", operation: "write", contract: chatSend });
    const result = await sgs.call("chat.send", { message: "  SKU  ", expected_mode: "demo" });
    expect(result.status).toBe("needs_input");
    expect(result.data).toBe(null);
    expect(result.error_code).toBe("INVALID_INPUT");
    expect(result.message).toBe("Which warehouse?");
    expect(calls).toEqual([{ route: "/sgs/chat/send", params: { message: "SKU", history: [], expected_mode: "demo" } }]);
    const fallback = await sgs.call("chat.send", { message: "SKU", expected_mode: "live" });
    expect(fallback.message.includes("secret")).toBe(false);
});

test("SGS31 - access denied hides server text and preserves the trace ID", async () => {
    const { sgs } = await setup(envelope(null, "error", "ACCESS_DENIED"));
    registerTransfers();
    const result = await sgs.call(CONFIRM, proposal);
    expect(result).toEqual({ ...envelope(null, "error", "ACCESS_DENIED"), message: "" });
});

test("SGS31 - an incomplete success never proves a picking was created", async () => {
    const { sgs, calls } = await setup(envelope(proposal));
    registerTransfers();
    await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/INVALID_RESPONSE/);
    await expect(sgs.call(CANCEL, proposal)).rejects.toThrow(/STATUS_REQUIRED/);
    expect(calls.length).toBe(1);
});

test("SGS31 - a mismatched proposal ID is rejected", async () => {
    const { sgs } = await setup(envelope({ ...draft, proposal_id: 16 }));
    registerTransfers();
    await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/INVALID_RESPONSE/);
});

test("SGS31 - missing trace ID is rejected", async () => {
    const { sgs } = await setup({ ...envelope(draft), correlation_id: "" });
    registerTransfers();
    await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/INVALID_RESPONSE/);
});

test("SGS31 - simultaneous confirm and cancel share a per-proposal lock", async () => {
    const hold = new Deferred();
    const { sgs, calls } = await setup(hold, envelope({ proposal_id: 16, state: "cancelled" }));
    registerTransfers();
    const first = sgs.call(CONFIRM, proposal);
    try {
        await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/PROPOSAL_BUSY/);
        await expect(sgs.call(CANCEL, proposal)).rejects.toThrow(/PROPOSAL_BUSY/);
        const other = await sgs.call(CANCEL, { proposal_id: 16 });
        expect(other.data.state).toBe("cancelled");
    } finally {
        hold.resolve(envelope(draft));
    }
    expect((await first).data.picking_id).toBe(42);
    expect(calls.length).toBe(2);
});

test("SGS31 - a lost write is recovered only through a status lookup", async () => {
    const { sgs, calls } = await setup(new ConnectionLostError(), envelope(draft));
    registerTransfers();
    await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/TRANSPORT_ERROR/);
    await expect(sgs.call(CANCEL, proposal)).rejects.toThrow(/STATUS_REQUIRED/);
    await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/STATUS_REQUIRED/);
    expect((await sgs.call(STATUS, proposal)).data.picking_id).toBe(42);
    await expect(sgs.call(CONFIRM, proposal)).rejects.toThrow(/PROPOSAL_CLOSED/);
    expect(calls).toEqual([
        { route: "/sgs/proposal/confirm", params: proposal },
        { route: "/sgs/proposal/status", params: proposal },
    ]);
});

test("SGS31 - a pending status recovers from local expiry but never reopens a cancelled proposal", async () => {
    const pending = envelope({
        ...proposal, state: "pending", action: "create_draft_transfer", confirmation_required: true,
        product_id: 1, product_name: "Tea", product_uom_id: 1, product_uom_name: "Unit", quantity: 1,
        source_warehouse_id: 1, source_warehouse_name: "A", destination_warehouse_id: 2,
        destination_warehouse_name: "B", expires_at: "2030-01-01T12:10:00Z",
    });
    const cancelled = envelope({ ...proposal, state: "cancelled" });
    const { sgs, calls } = await setup(pending, pending, cancelled, pending);
    registerTransfers();
    let now = Date.parse(pending.data.expires_at);
    patchWithCleanup(Date, { now: () => now });
    await sgs.call(STATUS, proposal);
    await expect(sgs.call(CANCEL, proposal)).rejects.toThrow(/STATUS_REQUIRED/);
    now -= 60000;
    await sgs.call(STATUS, proposal);
    expect((await sgs.call(CANCEL, proposal)).data.state).toBe("cancelled");
    await expect(sgs.call(STATUS, proposal)).rejects.toThrow(/PROPOSAL_CLOSED/);
    expect(calls.length).toBe(4);
});

test("SGS31 - the proposal lock and RPC share a single normalization", async () => {
    const { sgs, calls } = await setup(envelope(draft));
    let passes = 0;
    const contract = {
        ...transferConfirm,
        validateInput: () => ({ proposal_id: 15 + passes++ }),
    };
    registerFeature({ key: CONFIRM, route: "/sgs/proposal/confirm", operation: "write", contract });
    const result = await sgs.call(CONFIRM, proposal);
    expect(passes).toBe(1);
    expect(calls[0].params).toEqual(proposal);
    expect(result.message).toBe("");
});

test("SGS43 - reject missing or unsupported chat modes before sending", () => {
    for (const expected_mode of [undefined, "other", true]) {
        expect(() => chatSend.validateInput({ message: "test", expected_mode })).toThrow(/INVALID_INPUT/);
    }
    expect(() => dashboardSummary.validateInput({ include_identifiers: "true" })).toThrow(/INVALID_INPUT/);
});
