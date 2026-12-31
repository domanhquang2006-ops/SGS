/** @odoo-module **/

// SGS v1. Pure parsers, no RPC, registry writes or permission decisions.
// Only the signed-in UI can request proposal actions. These are never AI tools.
const ERROR_CODES = new Set([
    "CHAT_MODE_CHANGED", "INVALID_INPUT", "NOT_FOUND", "ACCESS_DENIED", "UNSUPPORTED_SCOPE",
    "PROPOSAL_EXPIRED", "PROPOSAL_CANCELLED", "INVALID_PROPOSAL_STATE",
    "BUSINESS_CONDITION_CHANGED", "AI_UNAVAILABLE", "OPERATION_FAILED",
]);

export class ContractError extends Error {
    constructor(code) {
        super(code);
        this.code = code;
    }
}

function check(condition, code = "INVALID_RESPONSE") {
    if (!condition) {
        throw new ContractError(code);
    }
}

function record(value) {
    return value !== null && typeof value === "object" &&
        [Object.prototype, null].includes(Object.getPrototypeOf(value));
}

function fields(value, required, optional = [], code = "INVALID_RESPONSE") {
    check(record(value) && required.every((k) => Object.hasOwn(value, k)) &&
        Object.keys(value).every((k) => required.includes(k) || optional.includes(k)), code);
}

function input(value, required, optional = []) {
    fields(value, required, optional, "INVALID_INPUT");
}

function isId(value) {
    return Number.isInteger(value) && value > 0 && value <= 2147483647;
}

function text(value) {
    return typeof value === "string" && value.trim().length > 0;
}

function message(value) {
    check(text(value) && Array.from(value.trim()).length <= 2000, "INVALID_INPUT");
    return value.trim();
}

function chatInput(params) {
    input(params, ["message", "expected_mode"], ["history"]);
    check(["demo", "live"].includes(params.expected_mode), "INVALID_INPUT");
    const history = Object.hasOwn(params, "history") ? params.history : [];
    check(Array.isArray(history) && history.length <= 10, "INVALID_INPUT");
    const turns = Array.from(history, (turn) => {
        input(turn, ["role", "content"]);
        check(["user", "assistant"].includes(turn.role), "INVALID_INPUT");
        return { role: turn.role, content: message(turn.content) };
    });
    return { message: message(params.message), history: turns, expected_mode: params.expected_mode };
}

function proposalInput(params) {
    input(params, ["proposal_id"]);
    check(isId(params.proposal_id), "INVALID_INPUT");
    return { proposal_id: params.proposal_id };
}

function dashboardData(data) {
    fields(data, ["warehouses", "products"]);
    check(Array.isArray(data.warehouses) && Array.isArray(data.products));
    const ids = new Set();
    for (const wh of data.warehouses) {
        fields(wh, ["id", "name"], ["code"]);
        check(wh.code === undefined || text(wh.code));
        check(isId(wh.id) && text(wh.name) && !ids.has(String(wh.id)));
        ids.add(String(wh.id));
    }
    check(ids.size > 0 || data.products.length === 0);
    const products = new Set();
    for (const p of data.products) {
        fields(p, ["id", "sku", "name", "stock"], ["barcode"]);
        check(p.barcode === undefined || typeof p.barcode === "string");
        check(isId(p.id) && !products.has(p.id) && text(p.sku) && text(p.name));
        products.add(p.id);
        check(record(p.stock));
        for (const [key, pair] of Object.entries(p.stock)) {
            check(ids.has(key) && Array.isArray(pair) && pair.length === 2 &&
                Number.isFinite(pair[0]) && Number.isFinite(pair[1]));
        }
    }
    return data;
}

const CARD_IDS = ["proposal_id", "product_id", "product_uom_id",
    "source_warehouse_id", "destination_warehouse_id"];
const CARD_NAMES = ["product_name", "product_uom_name",
    "source_warehouse_name", "destination_warehouse_name"];

function card(data, pending = false) {
    fields(data, [...CARD_IDS, ...CARD_NAMES, "quantity", "action", "expires_at",
        "confirmation_required", ...(pending ? ["state"] : [])],
        ["source_stock", "previous", ...(pending ? ["review_stock"] : [])]);
    if (data.source_stock !== undefined) {
        fields(data.source_stock, ["on_hand", "reserved", "shortage"]);
        const { on_hand, reserved, shortage } = data.source_stock;
        check([on_hand, reserved, shortage].every(Number.isFinite) && shortage >= 0);
    }
    if (data.previous !== undefined) {
        fields(data.previous, ["picking_id", "picking_name", "picking_state"]);
        check(isId(data.previous.picking_id) && text(data.previous.picking_name) &&
            text(data.previous.picking_state));
    }
    if (data.review_stock !== undefined) {
        check(data.review_stock === true && data.source_stock?.shortage > 0);
    }
    check(CARD_IDS.every((key) => isId(data[key])) && CARD_NAMES.every((key) => text(data[key])));
    check(data.source_warehouse_id !== data.destination_warehouse_id &&
        Number.isFinite(data.quantity) && data.quantity > 0 &&
        data.action === "create_draft_transfer" && data.confirmation_required === true);
    const utc = data.expires_at;
    check(typeof utc === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(utc) &&
        Number.isFinite(Date.parse(utc)) && new Date(utc).toISOString() === utc.slice(0, -1) + ".000Z");
    return data;
}

function chatData(data) {
    fields(data, ["reply", "tools_used"], ["proposal"]);
    const tools = ["find_products", "get_stock_summary", "prepare_transfer_draft"];
    check(typeof data.reply === "string" && Array.isArray(data.tools_used));
    for (const name of data.tools_used) {
        check(tools.includes(name));
    }
    if (Object.hasOwn(data, "proposal")) {
        check(data.tools_used.includes("prepare_transfer_draft"));
        card(data.proposal);
    } else {
        check(text(data.reply) && !data.tools_used.includes("prepare_transfer_draft"));
    }
    return data;
}

function transferData(operation) {
    return (data, params) => {
        check(record(data) && isId(data.proposal_id) && data.proposal_id === params.proposal_id);
        const { proposal_id, state } = data;
        if (operation === "confirm") {
            check(state === "succeeded" || (state === "pending" && data.review_stock === true));
        } else if (operation === "cancel") {
            check(state === "cancelled");
        }
        if (state === "succeeded") {
            fields(data, ["proposal_id", "state", "picking_id", "picking_name", "picking_state"],
                ["action"]);
            const { picking_id, picking_name, picking_state } = data;
            check(isId(picking_id) && text(picking_name) && text(picking_state));
            // An older picking may have advanced. Recover its current state via status.
            check(operation !== "confirm" || picking_state === "draft");
            // Never pass a server-supplied window action through to the browser.
            return { proposal_id, state, picking_id, picking_name, picking_state };
        }
        if (state === "pending") {
            return card(data, true);
        }
        if (state === "failed") {
            fields(data, ["proposal_id", "state", "failure_code"]);
            check(["BUSINESS_CONDITION_CHANGED", "OPERATION_FAILED"].includes(data.failure_code));
        } else {
            check(["processing", "expired", "cancelled"].includes(state));
            fields(data, ["proposal_id", "state"]);
        }
        return data;
    };
}

// A feature may define its own parser without editing the service.
// validateOutput receives the exact normalized params used for this RPC.
export function defineContract(validateInput, parseOk, parseNeedsInput = null, extraErrors = []) {
    return Object.freeze({
        validateInput,
        validateOutput(result, params) {
            fields(result, ["status", "data", "error_code", "message", "correlation_id"]);
            const { status, data, error_code, message, correlation_id } = result;
            check(typeof message === "string" && text(correlation_id));
            if (status === "error") {
                check(data === null && (ERROR_CODES.has(error_code) || extraErrors.includes(error_code)));
                return result;
            }
            if (status === "needs_input") {
                check(parseNeedsInput !== null && text(message) &&
                    (error_code === null || error_code === "INVALID_INPUT"));
                return { ...result, data: parseNeedsInput(data, params) };
            }
            check(status === "ok" && error_code === null && record(data));
            return { ...result, data: parseOk(data, params) };
        },
    });
}

// v1 is strict. Coordinate new fields with the receiving parser before rollout.
// JSON lines per signed-in UI operation: metadata, ok, needs_input, error.
// Only chat.send accepts needs_input. The other four are rejection fixtures.
// Transfer examples use proposal_id 15. No operation below is an AI tool.
// {"key":"dashboard.summary","userOnly":true,"compatibility":"Require both arrays, including for an empty scope."}
// {"status":"ok","data":{"warehouses":[],"products":[]},"error_code":null,"message":"","correlation_id":"demo-1"}
// {"status":"needs_input","data":null,"error_code":"INVALID_INPUT","message":"Which warehouse?","correlation_id":"demo-1"}
// {"status":"error","data":null,"error_code":"ACCESS_DENIED","message":"","correlation_id":"demo-1"}
// {"key":"chat.send","userOnly":true,"compatibility":"Clarifications carry null or 1-20 product choices. Only known prompts may be displayed."}
// {"status":"ok","data":{"reply":"OK","tools_used":[]},"error_code":null,"message":"","correlation_id":"demo-1"}
// {"status":"needs_input","data":null,"error_code":"INVALID_INPUT","message":"Which warehouse?","correlation_id":"demo-1"}
// {"status":"error","data":null,"error_code":"ACCESS_DENIED","message":"","correlation_id":"demo-1"}
// {"key":"transfer.confirm","userOnly":true,"compatibility":"Accept only a draft picking. Look up status after an uncertain write."}
// {"status":"ok","data":{"proposal_id":15,"state":"succeeded","picking_id":42,"picking_name":"WH/42","picking_state":"draft"},"error_code":null,"message":"","correlation_id":"demo-1"}
// {"status":"needs_input","data":null,"error_code":"INVALID_INPUT","message":"Which warehouse?","correlation_id":"demo-1"}
// {"status":"error","data":null,"error_code":"ACCESS_DENIED","message":"","correlation_id":"demo-1"}
// {"key":"transfer.cancel","userOnly":true,"compatibility":"Only cancelled confirms cancellation."}
// {"status":"ok","data":{"proposal_id":15,"state":"cancelled"},"error_code":null,"message":"","correlation_id":"demo-1"}
// {"status":"needs_input","data":null,"error_code":"INVALID_INPUT","message":"Which warehouse?","correlation_id":"demo-1"}
// {"status":"error","data":null,"error_code":"ACCESS_DENIED","message":"","correlation_id":"demo-1"}
// {"key":"transfer.status","userOnly":true,"compatibility":"Allow an existing picking to have progressed beyond draft."}
// {"status":"ok","data":{"proposal_id":15,"state":"processing"},"error_code":null,"message":"","correlation_id":"demo-1"}
// {"status":"needs_input","data":null,"error_code":"INVALID_INPUT","message":"Which warehouse?","correlation_id":"demo-1"}
// {"status":"error","data":null,"error_code":"ACCESS_DENIED","message":"","correlation_id":"demo-1"}
// Definitions only. Feature adapters register the routes when ready.
export const dashboardSummary = defineContract((params) => {
    input(params, [], ["include_identifiers"]);
    if (!Object.hasOwn(params, "include_identifiers")) return {};
    check(typeof params.include_identifiers === "boolean", "INVALID_INPUT");
    return { include_identifiers: params.include_identifiers };
}, dashboardData);

export const chatSend = defineContract(chatInput, chatData, (data) => {
    if (data === null) return null;
    check(Array.isArray(data) && data.length > 0 && data.length <= 20);
    const ids = new Set();
    return Array.from(data, (choice) => {
        fields(choice, ["product_id", "code", "name"]);
        const { product_id, code, name } = choice;
        check(isId(product_id) && !ids.has(product_id) && text(name) && name.length <= 256);
        check(code === null || code === false || (typeof code === "string" && code.length <= 128));
        ids.add(product_id);
        return { product_id, code: code || "", name };
    });
});

export const transferConfirm = defineContract(proposalInput, transferData("confirm"));
export const transferCancel = defineContract(proposalInput, transferData("cancel"));
export const transferStatus = defineContract(proposalInput, transferData("status"));

function barcodeInput(params, scanning) {
    input(params, scanning ? ["scope", "id", "barcode"] : ["scope", "reference"]);
    check(["picking", "inventory"].includes(params.scope), "INVALID_INPUT");
    const value = scanning ? params.barcode : params.reference;
    check(text(value) && value.trim().length <= 128, "INVALID_INPUT");
    if (scanning) {
        check(isId(params.id), "INVALID_INPUT");
        return { scope: params.scope, id: params.id, barcode: value.trim() };
    }
    return { scope: params.scope, reference: value.trim() };
}

function barcodeData(data, params) {
    const scanning = params.id !== undefined;
    const inventory = params.scope === "inventory";
    fields(data, ["id", "reference", "warehouse", "operation", "lines"], scanning ? ["line_id"] : []);
    check(isId(data.id) && text(data.reference) && text(data.warehouse));
    check(inventory ? data.operation === "inventory" :
        ["incoming", "outgoing", "internal"].includes(data.operation));
    check(Array.isArray(data.lines));
    const ids = new Set();
    for (const line of data.lines) {
        fields(line, ["id", "sku", "name", "uom", "done", "demand"]);
        check(isId(line.id) && !ids.has(line.id) && [line.sku, line.name, line.uom].every(text));
        check(Number.isFinite(line.done) && line.done >= 0);
        check(inventory ? line.demand === null :
            Number.isFinite(line.demand) && line.demand > 0 && line.done <= line.demand);
        ids.add(line.id);
    }
    if (scanning) {
        check(data.id === params.id && ids.has(data.line_id));
    } else {
        check(data.reference === params.reference);
    }
    return data;
}

export const barcodeOpen = defineContract(params => barcodeInput(params, false), barcodeData);
export const barcodeScan = defineContract(params => barcodeInput(params, true), barcodeData,
    null, ["BARCODE_NOT_FOUND", "WRONG_SKU", "EXCEEDS_DEMAND"]);
