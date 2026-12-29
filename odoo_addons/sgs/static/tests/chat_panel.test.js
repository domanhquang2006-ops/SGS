/** @odoo-module **/

import { defineMailModels } from "@mail/../tests/mail_test_helpers";
import { expect, test } from "@odoo/hoot";
import { animationFrame, click } from "@odoo/hoot-dom";
import { Deferred } from "@odoo/hoot-mock";
import { makeMockEnv, mountWithCleanup, patchWithCleanup } from "@web/../tests/web_test_helpers";
import { rpc } from "@web/core/network/rpc";
import { CHAT_MODE } from "@sgs/chat/chat_features";
import { createChatSession } from "@sgs/chat/chat_session";
import { chatSend } from "@sgs/core/contracts";
import { getFeature } from "@sgs/core/feature_registry";
import { Dashboard } from "@sgs/dashboard/dashboard";

defineMailModels();

const stock = {
    status: "ok", data: {
        warehouses: [{ id: 2, name: "East" }],
        products: [{ id: 3, sku: "SKU-3", name: "Tea", stock: { 2: [4, 7] } }],
    }, message: "", error_code: null, correlation_id: "c1",
};
const reply = { ...stock, data: { reply: "Tea", tools_used: [] } };

test("C1 - register each route once with its operation", () => {
    for (const [key, operation, route] of [
        ["chat.send", "write", "/sgs/chat/send"],
        ["transfer.confirm", "write", "/sgs/proposal/confirm"],
        ["transfer.cancel", "write", "/sgs/proposal/cancel"],
        ["transfer.status", "read", "/sgs/proposal/status"],
    ]) {
        const feature = getFeature(key);
        expect([feature.operation, feature.route]).toEqual([operation, route]);
    }
});

test("C1 - dashboard opens, collapses and restores the session", async () => {
    const summaries = [];
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route !== "/sgs/home/summary") return super._rpc(route, params, settings);
            summaries.push(params);
            return stock;
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    app.s.search = "tea";
    await click(".sgs-assistant-toggle");
    await animationFrame();
    expect(".sgs-chat textarea").toHaveCount(1);
    await click(".sgs-chat .welcome .fa-bar-chart");
    await animationFrame();
    expect(summaries).toEqual([{ include_identifiers: true }, {}]);
    expect(".sgs-chat .assistant").toHaveText(/-3/);
    await click(".sgs-chat .close-chat");
    await animationFrame();
    expect(".sgs-chat").toHaveCount(0);
    expect(app.s.search).toBe("tea");
    await click(".sgs-assistant-toggle");
    await animationFrame();
    expect(".sgs-chat .assistant").toHaveCount(1);
    await click(".sgs-chat .meta button");
    await animationFrame();
    expect(".sgs-chat .bubble").toHaveCount(0);
});

test("C1 - local SKU lookup reads only authorized dashboard data", async () => {
    await makeMockEnv();
    const chat = createChatSession({ call(key, args) {
        expect(key).toBe("dashboard.summary");
        expect(args).toEqual({});
        return stock;
    } }, false);
    await chat.send(" sku-3 ");
    expect(chat.state.entries[1].content.includes("East")).toBe(true);
    expect(chat.state.entries[1].content.includes("-3")).toBe(true);
});

test("C1 - live chat forwards only the last ten previous messages", async () => {
    const calls = [];
    const chat = createChatSession({ call(key, params) {
        calls.push({ key, params });
        return reply;
    } }, true);
    await chat.send("   ");
    await chat.send("x".repeat(2001));
    for (let i = 0; i < 7; i++) await chat.send("item" + i);
    expect(calls.length).toBe(7);
    expect(calls[0]).toEqual({ key: "chat.send", params: { message: "item0", history: [], expected_mode: CHAT_MODE } });
    expect(calls[6].params.history.length).toBe(10);
    expect(calls[6].params.history[0]).toEqual({ role: "user", content: "item1" });
});

test("C1 - an in-flight send cannot be duplicated or leak to another company", async () => {
    const hold = new Deferred();
    let scope = 1, count = 0;
    const chat = createChatSession({ call() { count++; return hold; } }, true, () => scope);
    const sending = chat.send("Tea");
    await chat.send("Tea");
    scope = 2;
    hold.resolve(reply);
    await sending;
    expect(count).toBe(1);
    expect(chat.state.entries).toEqual([]);
    expect(chat.state.busy).toBe(false);
});

test("C1 - access revocation removes earlier responses", async () => {
    await makeMockEnv();
    const responses = [reply, { status: "error", error_code: "ACCESS_DENIED", message: "private" }];
    const chat = createChatSession({ call: () => responses.shift() }, true);
    await chat.send("Tea");
    await chat.send("Coffee");
    expect(chat.state.entries.length).toBe(0);
    expect(chat.state.error.includes("private")).toBe(false);
    expect(Boolean(chat.state.error)).toBe(true);
});

test("C1 - allow only bounded, typed product choices", () => {
    const choice = { product_id: 1, code: "SKU-1", name: "Tea" };
    const parse = data => chatSend.validateOutput({ ...reply, status: "needs_input", message: "Which product?", data }, {});
    expect(parse(null).data).toBe(null);
    expect(parse([choice]).data).toEqual([choice]);
    for (const data of [[], [choice, choice], [{ ...choice, action: "write" }],
        [{ ...choice, product_id: false }], Array.from({ length: 21 }, (_, i) => ({ ...choice, product_id: i + 1 }))]) {
        expect(() => parse(data)).toThrow(/INVALID_RESPONSE/);
    }
});

test("C1 - never retry an uncertain write", async () => {
    await makeMockEnv();
    let count = 0;
    const chat = createChatSession({ call() {
        count++;
        throw Object.assign(new Error("private"), { outcomeUnknown: true });
    } }, true);
    await chat.send("Tea");
    expect(count).toBe(1);
    expect(chat.state.draft).toBe("Tea");
    expect(chat.state.error.includes("private")).toBe(false);
    expect(chat.state.entries.length).toBe(0);
});

test("C2 - an unavailable API cannot receive chat input", async () => {
    await makeMockEnv();
    const chat = createChatSession({ call(key) {
        expect(key).toBe("dashboard.summary");
        return stock;
    } }, false, () => "scope", false);
    chat.selectMode(true);
    expect(chat.live).toBe(false);
    await chat.send("SKU-3");
    expect(chat.state.entries.length).toBe(2);
});

test("C2 - local text stays local until a new empty conversation opts in", async () => {
    await makeMockEnv();
    const calls = [];
    const chat = createChatSession({ call(key, params) {
        calls.push([key, params]);
        return key === "chat.send" ? reply : stock;
    } }, false, () => "scope", true);
    chat.state.draft = "private";
    chat.selectMode(true);
    expect(chat.live).toBe(false);
    chat.state.draft = "";
    await chat.send("SKU-3");
    chat.selectMode(true);
    expect(chat.live).toBe(false);
    chat.clear();
    chat.selectMode(true);
    await chat.send("Tea");
    expect(calls).toEqual([["dashboard.summary", {}], ["chat.send", { message: "Tea", history: [], expected_mode: CHAT_MODE }]]);
    chat.clear();
    expect(chat.live).toBe(false);
});

test("C2 - AI outage preserves input without retry or silent fallback", async () => {
    await makeMockEnv();
    const calls = [];
    const chat = createChatSession({ call(key) {
        calls.push(key);
        return { status: "error", error_code: "AI_UNAVAILABLE", message: "private" };
    } }, false, () => "scope", true);
    chat.selectMode(true);
    await chat.send("Tea");
    expect(calls).toEqual(["chat.send"]);
    expect(chat.state.draft).toBe("Tea");
    expect(chat.state.error.includes("private")).toBe(false);
    expect(chat.state.entries.length).toBe(0);
});

test("C2 - panel shows the active mode and reset restores local lookup", async () => {
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route === "/sgs/home/summary") return stock;
            if (route === "/sgs/chat/send") throw new Error("Unexpected chat send");
            return super._rpc(route, params, settings);
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    const chat = app.env.services["sgs.chat_session"];
    patchWithCleanup(chat, { available: true, selectMode(value) { chat.state.live = value; } });
    await click(".sgs-assistant-toggle");
    await animationFrame();
    await click(".sgs-chat .sgs-mode");
    await animationFrame();
    expect(chat.state.live).toBe(true);
    expect(".sgs-chat .fa-bar-chart").toHaveCount(0);
    await click(".sgs-chat .meta button");
    await animationFrame();
    expect(chat.state.live).toBe(false);
    expect(".sgs-chat .fa-bar-chart").toHaveCount(1);
});

const futureExpiry = new Date(Date.now() + 10 * 60 * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");
const sampleProposal = {
    proposal_id: 15,
    product_id: 3,
    product_name: "Tea",
    product_uom_id: 1,
    product_uom_name: "Units",
    source_warehouse_id: 2,
    source_warehouse_name: "East",
    destination_warehouse_id: 5,
    destination_warehouse_name: "West",
    quantity: 4,
    action: "create_draft_transfer",
    expires_at: futureExpiry,
    confirmation_required: true,
};
const proposalReply = {
    status: "ok",
    data: {
        reply: "Đề xuất điều chuyển 4 Units Tea từ East sang West.",
        tools_used: ["prepare_transfer_draft"],
        proposal: sampleProposal,
    },
    error_code: null,
    message: "",
    correlation_id: "prop-1",
};

test("Repeat request reuses the pending card and recall reads the original picking", async () => {
    await makeMockEnv();
    const calls = [];
    const success = { ...reply, data: {
        proposal_id: 15, state: "succeeded", picking_id: 42,
        picking_name: "WH/INT/00042", picking_state: "draft",
    } };
    const chat = createChatSession({
        async call(key, params) {
            calls.push([key, params.proposal_id]);
            return key === "chat.send" ? proposalReply : success;
        },
    }, true, () => "owner", true);
    await chat.send("Chuyển SKU-3 4 East West");
    await chat.send("Chuyển SKU-3 4 East West");
    expect(chat.state.entries.filter(e => e.proposal).length).toBe(1);
    await chat.confirmProposal(chat.state.entries.at(-1).id);
    await chat.send("Tạo lại phiếu đó");
    expect(chat.state.entries.at(-1).recalled.picking_name).toBe("WH/INT/00042");
    expect(calls.map(([key]) => key)).toEqual(["chat.send", "chat.send", "transfer.confirm", "transfer.status"]);
    expect(calls.at(-1)[1]).toBe(15);
    chat.clear();
    chat.selectMode(true);
    await chat.send("tạo lại phiếu vừa rồi");
    expect(chat.state.error).toMatch(/Tra cứu đề xuất/);
    expect(calls.length).toBe(4);
});

test("Server shortage, duplicate link and stock recheck require explicit review", async () => {
    const card = {
        ...sampleProposal,
        source_stock: { on_hand: 10, reserved: 7, shortage: 1 },
        previous: { picking_id: 32, picking_name: "WH/32", picking_state: "draft" },
    };
    let confirms = 0;
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route === "/sgs/home/summary") return stock;
            if (route === "/sgs/chat/send") {
                return { ...proposalReply, data: { ...proposalReply.data, proposal: card } };
            }
            if (route === "/sgs/proposal/confirm") {
                confirms++;
                return { ...reply, data: {
                    ...card, state: "pending", review_stock: true,
                    source_stock: { on_hand: 10, reserved: 9, shortage: 3 },
                } };
            }
            return super._rpc(route, params, settings);
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    const chat = app.env.services["sgs.chat_session"];
    chat.state.live = true;
    await click(".sgs-assistant-toggle");
    await chat.send("Chuyển SKU-3 4 East West");
    await animationFrame();
    expect(".proposal-stock").toHaveText(/Thiếu 1/);
    expect(".proposal-previous").toHaveText(/WH\/32/);
    expect(".proposal-confirm").toHaveText(/Tạo thêm phiếu mới/);
    expect(confirms).toBe(0);
    await click(".proposal-confirm");
    await animationFrame();
    expect(confirms).toBe(1);
    expect(".proposal-stock").toHaveText(/Thiếu 3/);
    expect(".sgs-proposal-card.state-pending").toHaveCount(1);
    await click(".proposal-adjust");
    await animationFrame();
    expect(chat.state.draft).toBe("Chuyển SKU-3 4 East West");
});

test("SGS20 - shows warehouse scope, locks confirm against double click and opens draft picking", async () => {
    const confirmHold = new Deferred();
    const rpcCalls = [];
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route === "/sgs/home/summary") return stock;
            if (route === "/sgs/chat/send") return proposalReply;
            if (route === "/sgs/proposal/confirm") {
                rpcCalls.push({ route, params });
                return confirmHold;
            }
            return super._rpc(route, params, settings);
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    const actions = [];
    patchWithCleanup(app.env.services.action, {
        async doAction(actionRequest) {
            actions.push(actionRequest);
        },
    });
    const chat = app.env.services["sgs.chat_session"];
    patchWithCleanup(chat, { available: true, selectMode(value) { chat.state.live = value; } });

    await click(".sgs-assistant-toggle");
    await animationFrame();
    expect(".sgs-chat-scope").toHaveText(/East/);

    await click(".sgs-chat .sgs-mode");
    await animationFrame();
    await chat.send("Chuyển 4 Tea sang West");
    await animationFrame();
    expect(".sgs-proposal-card").toHaveCount(1);
    expect(".sgs-proposal-card .proposal-stock").toHaveText(/Tồn 4/);

    await click(".sgs-proposal-card .proposal-confirm");
    await animationFrame();
    expect(".sgs-proposal-card .proposal-confirm").toHaveAttribute("disabled");
    await chat.confirmProposal(chat.state.entries[1].id);
    expect(rpcCalls).toEqual([{ route: "/sgs/proposal/confirm", params: { proposal_id: 15 } }]);

    confirmHold.resolve({
        status: "ok",
        data: {
            proposal_id: 15,
            state: "succeeded",
            picking_id: 42,
            picking_name: "WH/INT/00042",
            picking_state: "draft",
        },
        error_code: null,
        message: "",
        correlation_id: "confirm-1",
    });
    await animationFrame();
    expect(".sgs-proposal-card.state-succeeded").toHaveCount(1);
    await click(".sgs-proposal-card .proposal-open-picking");
    expect(actions).toEqual([{
        type: "ir.actions.act_window",
        res_model: "stock.picking",
        res_id: 42,
        views: [[false, "form"]],
        target: "current",
    }]);
});

test("SGS20 - cancels pending proposal with proposal_id only", async () => {
    const cancelCalls = [];
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route === "/sgs/home/summary") return stock;
            if (route === "/sgs/chat/send") return proposalReply;
            if (route === "/sgs/proposal/cancel") {
                cancelCalls.push(params);
                return {
                    status: "ok",
                    data: { proposal_id: 15, state: "cancelled" },
                    error_code: null,
                    message: "",
                    correlation_id: "cancel-1",
                };
            }
            return super._rpc(route, params, settings);
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    const chat = app.env.services["sgs.chat_session"];
    patchWithCleanup(chat, { available: true, selectMode(value) { chat.state.live = value; } });

    await click(".sgs-assistant-toggle");
    await animationFrame();
    await click(".sgs-chat .sgs-mode");
    await animationFrame();
    await chat.send("Chuyển 4 Tea sang West");
    await animationFrame();

    await click(".sgs-proposal-card .proposal-cancel");
    await animationFrame();
    expect(cancelCalls).toEqual([{ proposal_id: 15 }]);
    expect(".sgs-proposal-card.state-cancelled").toHaveCount(1);
    expect(".sgs-proposal-card .proposal-confirm").toHaveCount(0);
});

test("SGS20 - uncertain confirm requires status check and recovers picking", async () => {
    await makeMockEnv();
    const calls = [];
    const chat = createChatSession({
        call(key, params) {
            calls.push([key, params]);
            if (key === "chat.send") return proposalReply;
            if (key === "transfer.confirm") {
                throw Object.assign(new Error("timeout"), { outcomeUnknown: true, correlation_id: "t1" });
            }
            if (key === "transfer.status") {
                return {
                    status: "ok",
                    data: {
                        proposal_id: 15,
                        state: "succeeded",
                        picking_id: 42,
                        picking_name: "WH/INT/00042",
                        picking_state: "draft",
                    },
                    error_code: null,
                    message: "",
                    correlation_id: "st-1",
                };
            }
            return stock;
        },
    }, true);

    await chat.send("Chuyển 4 Tea sang West");
    const entryId = chat.state.entries[1].id;
    await chat.confirmProposal(entryId);
    expect(chat.state.entries[1].proposal.statusRequired).toBe(true);
    await chat.confirmProposal(entryId);
    expect(calls.filter(([k]) => k === "transfer.confirm").length).toBe(1);

    await chat.refreshProposalStatus(entryId);
    expect(calls[calls.length - 1]).toEqual(["transfer.status", { proposal_id: 15 }]);
    expect(chat.state.entries[1].proposal.state).toBe("succeeded");
    expect(chat.state.entries[1].proposal.picking_id).toBe(42);
});

test("SGS20 - expired proposal disables confirm and exposes status check", async () => {
    const expiredAt = "2030-01-01T12:10:00Z";
    patchWithCleanup(Date, { now: () => Date.parse("2030-01-01T12:15:00Z") });
    const expiredReply = {
        ...proposalReply,
        data: {
            ...proposalReply.data,
            proposal: { ...sampleProposal, expires_at: expiredAt },
        },
    };
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route === "/sgs/home/summary") return stock;
            if (route === "/sgs/chat/send") return expiredReply;
            return super._rpc(route, params, settings);
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    const chat = app.env.services["sgs.chat_session"];
    patchWithCleanup(chat, { available: true, selectMode(value) { chat.state.live = value; } });

    await click(".sgs-assistant-toggle");
    await animationFrame();
    await click(".sgs-chat .sgs-mode");
    await animationFrame();
    await chat.send("Chuyển 4 Tea sang West");
    await animationFrame();

    expect(".sgs-proposal-card .proposal-confirm").toHaveCount(0);
    expect(".sgs-proposal-card .proposal-refresh").toHaveCount(1);
});

test("QA-04 - chat shows only approved transfer errors and keeps the input for correction", async () => {
    const quantity = "Số lượng điều chuyển phải là số dương hợp lệ.";
    const warehouses = "Kho nguồn và kho đích không được trùng nhau.";
    const fallback = "Kiểm tra nội dung và chế độ Chat. Nếu phiên bản đã thay đổi, hãy tải lại trang trước khi gửi.";
    const calls = [];
    let response;
    patchWithCleanup(rpc, {
        async _rpc(route, params, settings) {
            if (route === "/sgs/home/summary") return stock;
            if (route !== "/sgs/chat/send") return super._rpc(route, params, settings);
            calls.push(params.message);
            return response;
        },
    });
    const app = await mountWithCleanup(Dashboard);
    await animationFrame();
    const chat = app.env.services["sgs.chat_session"];
    chat.state.live = true;
    await click(".sgs-assistant-toggle");
    await animationFrame();
    const cases = [
        ["Chuyển SKU-STD-01 0 WHA WHB", "INVALID_INPUT", quantity, quantity],
        ["Chuyển SKU-STD-01 3 WHA WHA", "INVALID_INPUT", warehouses, warehouses],
        ["Lỗi khác", "INVALID_INPUT", quantity + " Traceback: private details", fallback],
        ["Đổi chế độ", "CHAT_MODE_CHANGED", warehouses, fallback],
    ];
    for (const [input, error_code, message, expected] of cases) {
        response = { ...stock, status: "error", data: null, error_code, message };
        await chat.send(input);
        await animationFrame();
        expect(".sgs-chat [role='alert']").toHaveText(expected);
        expect(".sgs-chat textarea").toHaveValue(input);
        expect(chat.state.entries.length).toBe(0);
        expect(chat.state.busy).toBe(false);
    }
    expect(calls).toEqual(cases.map(([input]) => input));
});

test("SGS43 - a stale tab cannot silently retry a changed chat mode", async () => {
    await makeMockEnv();
    const calls = [];
    const chat = createChatSession({ call(key, params) {
        calls.push([key, params.expected_mode]);
        return { status: "error", error_code: "CHAT_MODE_CHANGED" };
    } }, true);
    await chat.send("Tea");
    expect(calls).toEqual([["chat.send", CHAT_MODE]]);
    expect(chat.state.draft).toBe("Tea");
    expect(chat.state.entries.length).toBe(0);
    expect(chat.state.error.includes("tải lại")).toBe(true);
});

test("SGS43 - mismatched choice blocks confirmation but leaves cancellation available", async () => {
    await makeMockEnv();
    for (const field of ["product_id", "source_warehouse_id", "destination_warehouse_id", "quantity"]) {
        const calls = [];
        const chat = createChatSession({ call(key) {
            calls.push(key);
            return key === "chat.send" ? proposalReply : { status: "ok", data: { state: "cancelled" } };
        } }, true);
        chat.state.selection = { [field]: 99 };
        await chat.send("Chuyển SKU-9 4 WHA WHB");
        const entry = chat.state.entries[1];
        expect(entry.proposal.mismatch).toBe(true);
        await chat.confirmProposal(entry.id);
        await chat.cancelProposal(entry.id);
        expect(calls).toEqual(["chat.send", "transfer.cancel"]);
    }
});

test("SGS43 - a reload recovers a draft by ID without replaying a write", async () => {
    await makeMockEnv();
    const calls = [];
    const chat = createChatSession({ call(key, params) {
        calls.push([key, params]);
        return { status: "ok", data: { proposal_id: 15, state: "succeeded", picking_id: 17 } };
    } });
    chat.state.lookupId = "15";
    await chat.lookupStatus();
    expect(chat.state.found.picking_id).toBe(17);
    expect(calls).toEqual([["transfer.status", { proposal_id: 15 }]]);
    chat.clear();
    expect(chat.state.found).toBe(null);
});

test("SGS43 - denied lookups remove previous results", async () => {
    await makeMockEnv();
    const chat = createChatSession({ call() { return { status: "error", error_code: "ACCESS_DENIED" }; } });
    chat.state.found = { picking_id: 17 };
    chat.state.lookupId = "15";
    await chat.lookupStatus();
    expect(chat.state.found).toBe(null);
    expect(Boolean(chat.state.lookupError)).toBe(true);
});

test("SGS43 - server mode changes keep unresolved cards accessible", async () => {
    await makeMockEnv();
    const chat = createChatSession({ call() { return { status: "error", error_code: "CHAT_MODE_CHANGED" }; } }, true);
    chat.state.entries = [{ id: 1, proposal: { ...sampleProposal, state: "pending", statusRequired: true } }];
    await chat.send("Tea");
    expect(chat.state.entries[0].proposal.proposal_id).toBe(15);
    expect(chat.state.error.includes("ghi số đề xuất")).toBe(true);
});

const transferSelection = {
    product_id: 3, source_warehouse_id: 2, destination_warehouse_id: 5, quantity: 4,
};
const clarification = {
    status: "needs_input",
    data: [{ product_id: 3, code: "A", name: "Tea" }, { product_id: 8, code: "AA", name: "Tea A" }],
};

test("SGS43 - repeated clarifications cannot bypass transfer selection checks", async () => {
    await makeMockEnv();
    for (const field of Object.keys(transferSelection)) {
        const calls = [];
        const replies = [
            clarification,
            { status: "needs_input", data: null, message: "Which warehouse?" },
            { ...proposalReply, data: { ...proposalReply.data, proposal: { ...sampleProposal, [field]: 8 } } },
            { status: "ok", data: { state: "cancelled" } },
        ];
        const chat = createChatSession({ call(key) {
            calls.push(key);
            return replies.shift();
        } }, true);
        chat.state.selection = { ...transferSelection };
        await chat.send("Chuyển A 4 WHA WHB");
        await chat.send("Tea A AA");
        expect(chat.state.selection).toEqual(transferSelection);
        await chat.send("WHA");
        const entry = chat.state.entries.at(-1);
        expect(entry.proposal.mismatch).toBe(true);
        expect(chat.state.selection).toBe(null);
        await chat.confirmProposal(entry.id);
        await chat.cancelProposal(entry.id);
        expect(calls).toEqual(["chat.send", "chat.send", "chat.send", "transfer.cancel"]);
    }
});

test("SGS43 - matching clarification allows explicit confirmation once", async () => {
    await makeMockEnv();
    const calls = [];
    const replies = [clarification, proposalReply, {
        status: "ok",
        data: { proposal_id: 15, state: "succeeded", picking_id: 7, picking_name: "WH/7", picking_state: "draft" },
    }];
    const chat = createChatSession({ call(key) {
        calls.push(key);
        return replies.shift();
    } }, true);
    chat.state.selection = { ...transferSelection };
    await chat.send("Chuyển A 4 WHA WHB");
    await chat.send("Tea A");
    const entry = chat.state.entries.at(-1);
    expect(chat.state.selection).toBe(null);
    expect(calls).toEqual(["chat.send", "chat.send"]);
    await chat.confirmProposal(entry.id);
    await chat.confirmProposal(entry.id);
    expect(calls).toEqual(["chat.send", "chat.send", "transfer.confirm"]);
    expect(entry.proposal.picking_id).toBe(7);
});

test("SGS43 - ending a clarification without a proposal releases the selection", async () => {
    await makeMockEnv();
    const replies = [clarification, { status: "ok", data: { reply: "Tea", tools_used: [] } }];
    const chat = createChatSession({ call: () => replies.shift() }, true);
    chat.state.selection = { ...transferSelection };
    await chat.send("Chuyển A 4 WHA WHB");
    expect(chat.state.selection).toEqual(transferSelection);
    await chat.send("Tea A");
    expect(chat.state.selection).toBe(null);
});

test("SGS43 - clear and company changes discard unfinished selections", async () => {
    await makeMockEnv();
    let scope = "A";
    const chat = createChatSession({ call: () => clarification }, true, () => scope, true);
    chat.state.selection = { ...transferSelection };
    await chat.send("Chuyển A 4 WHA WHB");
    chat.clear();
    expect(chat.state.selection).toBe(null);
    chat.selectMode(true);
    chat.state.selection = { ...transferSelection };
    await chat.send("Chuyển A 4 WHA WHB");
    scope = "B";
    expect(chat.checkScope()).toBe(false);
    expect(chat.state.selection).toBe(null);
    expect(chat.state.entries.length).toBe(0);
});
