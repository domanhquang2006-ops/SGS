/** @odoo-module **/

import {
    ConnectionAbortedError, ConnectionLostError, RequestEntityTooLargeError, RPCError, rpc,
} from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { getFeature } from "./feature_registry";

// Only transport and malformed response failures use this error type.
// FeatureError and ContractError raised before sending remain local to the caller.
export class ApiError extends Error {
    constructor(code, outcomeUnknown, correlationId = null) {
        super(code);
        this.code = code;
        this.outcomeUnknown = outcomeUnknown;
        this.correlation_id = correlationId;
    }
}

function traceId(result) {
    const id = result?.correlation_id;
    return typeof id === "string" && /^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(id) ? id : null;
}

function rpcFailure(error, writing) {
    if (error instanceof ConnectionLostError || error instanceof ConnectionAbortedError) {
        return new ApiError("TRANSPORT_ERROR", writing);
    }
    if (error instanceof RequestEntityTooLargeError) {
        return new ApiError("REQUEST_TOO_LARGE", false);
    }
    if (error instanceof RPCError && error.exceptionName === "odoo.exceptions.AccessError") {
        return new ApiError("ACCESS_DENIED", false);
    }
    // Do not forward raw exceptions, debug fields, URLs or server messages.
    return new ApiError("RPC_ERROR", writing);
}

// Only known clarification prompts may reach the UI as plain text.
// Never surface arbitrary AI output, diagnostics or links as a question.
const CLARIFICATIONS = new Set([
    "Which warehouse?", "Which source warehouse?", "Which destination warehouse?",
    "Which product?", "What quantity?", "Kho nào?", "Kho nguồn nào?",
    "Kho đích nào?", "Sản phẩm nào?", "Số lượng bao nhiêu?",
]);

// Match the entire validation message. Never pass through arbitrary diagnostics.
const TRANSFER_INPUT_ERRORS = new Set([
    "Số lượng điều chuyển phải là số dương hợp lệ.",
    "Kho nguồn và kho đích không được trùng nhau.",
]);

export function prepareFeature(key, payload) {
    const feature = getFeature(key);
    const params = feature.contract.validateInput(payload);
    return {
        operation: feature.operation,
        proposalId: params.proposal_id,
        send: () => sendRequest(feature, params),
    };
}

export async function requestFeature(key, payload) {
    return prepareFeature(key, payload).send();
}

async function sendRequest({ key, route, operation, contract }, params) {
    const writing = operation === "write";

    let raw;
    try {
        raw = await rpc(route, params);
    } catch (error) {
        throw rpcFailure(error, writing);
    }

    const id = traceId(raw);
    if (id === null) {
        throw new ApiError("INVALID_RESPONSE", writing);
    }
    let result;
    try {
        result = contract.validateOutput(raw, params);
    } catch {
        throw new ApiError("INVALID_RESPONSE", writing, id);
    }

    // The UI maps approved error codes to translated messages.
    // Never present a free-form status message as proof that a write succeeded.
    let message = "";
    if (result.status === "needs_input") {
        const prompt = result.message.trim();
        message = CLARIFICATIONS.has(prompt) ? prompt : _t("Chưa đủ thông tin. Hãy kiểm tra lại mã hàng, kho hoặc số lượng.");
    } else if (key === "chat.send" && result.status === "error" &&
        result.error_code === "INVALID_INPUT" && TRANSFER_INPUT_ERRORS.has(result.message)) {
        message = result.message;
    }
    return { ...result, message };
}
