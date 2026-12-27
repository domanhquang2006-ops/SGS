/** @odoo-module **/

import { reactive } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { CHAT_API_READY, CHAT_MODE } from "./chat_features";

function scope() {
    return JSON.stringify([user.userId, user.context.allowed_company_ids]);
}

function formatNumber(value) {
    return new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 }).format(value);
}

// In C.1 only read the same authorized inventory as the Dashboard.
function lookup(data, query) {
    if (!data.warehouses.length) return _t("Chưa có kho được cấp quyền.");
    const key = query.toLocaleLowerCase();
    const all = key === _t("Tổng quan tồn kho").toLocaleLowerCase();
    const exact = data.products.filter(p => p.sku.toLocaleLowerCase() === key);
    const rows = all ? data.products : exact.length ? exact : data.products.filter(
        p => (p.sku + " " + p.name).toLocaleLowerCase().includes(key)
    );
    if (!rows.length) return _t("Không tìm thấy sản phẩm trong phạm vi Dashboard. Thử mã SKU khác.");
    if (!all && rows.length > 1) {
        return _t("Có nhiều kết quả. Nhập tên hoặc mã cụ thể hơn.") + "\n" +
            rows.slice(0, 5).map(p => p.sku + " · " + p.name).join("\n");
    }
    const title = all ? _t("Tổng quan tồn kho") : rows[0].sku + " · " + rows[0].name;
    const lines = data.warehouses.map(w => {
        let qty = 0, held = 0;
        for (const p of rows) {
            const [onHand, reserved] = p.stock[w.id] || [0, 0];
            qty += onHand;
            held += reserved;
        }
        return _t("%s · Tồn %s · Đã giữ %s · Chưa giữ %s",
            w.name, formatNumber(qty), formatNumber(held), formatNumber(qty - held));
    });
    return [title, ...lines].join("\n");
}

function createProposalState(proposal) {
    return {
        ...proposal,
        state: "pending",
        busy: false,
        statusRequired: false,
        error: "",
        picking_id: null,
        picking_name: "",
        picking_state: "",
        failure_code: "",
    };
}

function refersToPreviousTransfer(message) {
    const plain = message.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replaceAll("đ", "d");
    return /^(?:(?:ban|hay|vui long|giup minh) )*(?:tao lai|lap lai|xem lai|mo lai|hien lai|cho (?:minh|toi) xem lai) (?:cai )?phieu(?: dieu chuyen| chuyen kho)?(?: do| cu| truoc| vua roi| vua tao| nay)?(?: giup (?:minh|toi))?(?: nhe)?[.!?]*$/.test(plain.replace(/\s+/g, " "));
}

function proposalErrorMessage(code, correlationId) {
    const suffix = correlationId ? " · " + correlationId : "";
    const messages = {
        PROPOSAL_EXPIRED: _t("Đề xuất đã hết hạn."),
        PROPOSAL_CANCELLED: _t("Đề xuất đã bị hủy."),
        BUSINESS_CONDITION_CHANGED: _t("Điều kiện tồn kho hoặc quyền đã thay đổi trước khi tạo phiếu."),
        OPERATION_FAILED: _t("Không thể xử lý đề xuất trên máy chủ."),
        INVALID_PROPOSAL_STATE: _t("Trạng thái đề xuất đã thay đổi. Vui lòng kiểm tra lại."),
        NOT_FOUND: _t("Không tìm thấy đề xuất hoặc bạn không có quyền truy cập."),
    };
    return (messages[code] || _t("Không thể cập nhật đề xuất. Vui lòng kiểm tra trạng thái.")) + suffix;
}

export function createChatSession(sgs, live = false, getScope = scope, available = CHAT_API_READY) {
    const emptyLookup = { lookupId: "", looking: false, found: null, lookupError: "" };
    const state = reactive({
        live, selection: null, entries: [], warehouses: [], draft: "", busy: false, error: "", ...emptyLookup,
    });
    let lookupVersion = 0;
    let owner = getScope();
    let sequence = 0;

    function clear(resetWarehouses = false) {
        sequence++;
        lookupVersion++;
        owner = getScope();
        Object.assign(state, {
            live: false,
            selection: null,
            ...emptyLookup,
            entries: [],
            draft: "",
            busy: false,
            error: "",
            ...(resetWarehouses ? { warehouses: [] } : {}),
        });
    }

    function setWarehouses(warehouses) {
        if (Array.isArray(warehouses)) {
            state.warehouses = warehouses;
        }
    }

    function checkScope() {
        if (owner !== getScope()) {
            clear(true);
            return false;
        }
        return true;
    }

    function selectMode(useAI) {
        if (!checkScope() || state.busy || state.entries.length || state.draft) return;
        if (typeof useAI !== "boolean" || (useAI && !available)) return;
        state.live = useAI;
        state.error = "";
    }

    async function send(value) {
        if (!checkScope() || state.busy || state.entries.some(e => e.proposal?.busy)) return;
        const message = value.trim();
        if (!message || Array.from(message).length > 2000) return;
        const selection = state.selection;
        const history = state.entries.filter(item => item.content)
            .slice(-10).map(({ role, content }) => ({ role, content: Array.from(content).slice(0, 2000).join("") }));
        const id = ++sequence;
        state.busy = true;
        state.error = "";
        state.draft = "";
        try {
            const recall = state.live && refersToPreviousTransfer(message);
            let result;
            if (recall) {
                const last = state.entries.findLast(e => e.proposal || e.recalled);
                const previous = last?.recalled || last?.proposal;
                if (!previous) {
                    state.draft = message;
                    state.error = _t("Bạn muốn xem phiếu nào? Hãy nhập số đề xuất ở mục Tra cứu đề xuất.");
                    return;
                }
                result = await sgs.call("transfer.status", { proposal_id: previous.proposal_id });
            } else if (state.live) {
                result = await sgs.call("chat.send", { message, history, expected_mode: CHAT_MODE });
            } else {
                result = await sgs.call("dashboard.summary", {});
            }
            if (!checkScope() || id !== sequence) return;
            if (result.status === "error") {
                // The API client only retains approved chat validation messages.
                if (state.live && result.error_code === "INVALID_INPUT" && result.message) {
                    state.draft = message;
                    state.error = result.message;
                    return;
                }
                throw Object.assign(new Error(result.error_code), {
                    code: result.error_code, correlation_id: result.correlation_id,
                });
            }
            const answer = { id: id * 2 + 1, role: "assistant" };
            if (recall) {
                answer.recalled = result.data;
                answer.content = _t("Kết quả tra cứu đề xuất #%s", result.data.proposal_id);
            } else if (!state.live) {
                setWarehouses(result.data.warehouses);
                answer.content = lookup(result.data, message);
            } else if (result.status === "needs_input") {
                answer.choices = result.data;
                answer.content = result.data ? _t("Chọn sản phẩm cần tra cứu.") : result.message;
            } else {
                answer.content = result.data.reply;
                if (result.data.proposal) {
                    answer.proposal = createProposalState(result.data.proposal);
                    answer.request = message;
                    const previous = state.entries.find(e =>
                        e.proposal?.proposal_id === answer.proposal.proposal_id);
                    if (previous) {
                        answer.proposal.mismatch = previous.proposal.mismatch;
                        answer.proposal.statusRequired = previous.proposal.statusRequired;
                        previous.content = _t("Đã chuyển thẻ đề xuất #%s xuống dưới.", answer.proposal.proposal_id);
                        delete previous.proposal;
                    }
                    if (selection && Object.entries(selection).some(([k, v]) => answer.proposal[k] !== v)) {
                        answer.proposal.mismatch = true;
                    }
                }
            }
            // Clarification is part of the same transfer, even across multiple turns.
            if (result.status !== "needs_input") state.selection = null;
            state.entries.push({ id: id * 2, role: "user", content: message }, answer);
            state.entries = state.entries.slice(-40);
        } catch (error) {
            if (!checkScope() || id !== sequence) return;
            if (error.code === "ACCESS_DENIED") {
                clear();
                state.error = _t("Không đủ quyền. Kiểm tra lại quyền kho với quản trị viên.");
                return;
            }
            state.draft = message;
            if (error.code === "CHAT_MODE_CHANGED" || (state.live && error.code === "INVALID_INPUT")) {
                const unresolved = state.entries.some(e => e.proposal &&
                    (e.proposal.statusRequired || e.proposal.busy || ["pending", "processing"].includes(e.proposal.state)));
                state.error = unresolved
                    ? _t("Chưa gửi lại. Kiểm tra đề xuất cũ và ghi số đề xuất trước khi tải lại. Sau đó dùng Tra cứu đề xuất để xem kết quả.")
                    : _t("Kiểm tra nội dung và chế độ Chat. Nếu phiên bản đã thay đổi, hãy tải lại trang trước khi gửi.");
                return;
            }
            if (error.code === "AI_UNAVAILABLE" && !error.outcomeUnknown) {
                state.error = _t("AI chưa sẵn sàng. Nội dung được giữ lại và chưa gửi lại.");
                return;
            }
            state.error = error.outcomeUnknown
                ? _t("Chưa rõ kết quả. Kiểm tra đề xuất trước khi gửi lại.")
                : _t("Không nhận được kết quả. Kiểm tra kết nối và thử lại.");
            if (error.correlation_id) state.error += " · " + error.correlation_id;
        } finally {
            if (id === sequence) state.busy = false;
        }
    }

    async function runProposalAction(entryId, featureKey) {
        if (!checkScope()) return;
        const entry = state.entries.find(item => item.id === entryId && item.proposal);
        if (!entry) return;
        const card = entry.proposal;
        if (state.busy || card.busy || (card.mismatch && featureKey === "transfer.confirm")) return;
        const isStatus = featureKey === "transfer.status";
        if (!isStatus && (card.statusRequired || card.state !== "pending")) return;

        const id = sequence;
        card.busy = true;
        card.error = "";
        try {
            const result = await sgs.call(featureKey, { proposal_id: card.proposal_id });
            if (!checkScope() || id !== sequence) return;
            if (result.status === "error") {
                if (result.error_code === "ACCESS_DENIED") {
                    clear();
                    state.error = _t("Không đủ quyền. Kiểm tra lại quyền kho với quản trị viên.");
                    return;
                }
                if (result.error_code === "PROPOSAL_EXPIRED") {
                    card.state = "expired";
                    card.statusRequired = false;
                } else if (result.error_code === "PROPOSAL_CANCELLED") {
                    card.state = "cancelled";
                    card.statusRequired = false;
                } else if (result.error_code === "BUSINESS_CONDITION_CHANGED") {
                    card.state = "failed";
                    card.failure_code = "BUSINESS_CONDITION_CHANGED";
                    card.statusRequired = false;
                } else {
                    card.statusRequired = !isStatus;
                }
                card.error = proposalErrorMessage(result.error_code, result.correlation_id);
                return;
            }

            const data = result.data;
            card.statusRequired = false;
            if (data.state === "pending") {
                Object.assign(card, data, {
                    previous: data.previous,
                    error: data.review_stock ? _t("Tồn kho đã thay đổi. Vui lòng xem lại số lượng trước khi xác nhận.") : "",
                });
            } else if (data.state === "succeeded") {
                Object.assign(card, {
                    state: "succeeded",
                    picking_id: data.picking_id,
                    picking_name: data.picking_name,
                    picking_state: data.picking_state,
                    error: "",
                });
            } else if (data.state === "processing") {
                card.state = "processing";
                card.statusRequired = true;
                card.error = _t("Đề xuất đang được xử lý trên máy chủ. Bấm Kiểm tra trạng thái để cập nhật.");
            } else if (data.state === "failed") {
                card.state = "failed";
                card.failure_code = data.failure_code || "OPERATION_FAILED";
                card.error = proposalErrorMessage(card.failure_code, result.correlation_id);
            } else {
                card.state = data.state;
            }
        } catch (error) {
            if (!checkScope() || id !== sequence) return;
            if (error.code === "ACCESS_DENIED") {
                clear();
                state.error = _t("Không đủ quyền. Kiểm tra lại quyền kho với quản trị viên.");
                return;
            }
            if (error.code === "PROPOSAL_BUSY") return;
            if (error.code === "STATUS_REQUIRED" || error.outcomeUnknown) {
                card.statusRequired = true;
                card.error = _t("Chưa rõ kết quả từ máy chủ. Bấm Kiểm tra trạng thái trước khi thao tác tiếp.") +
                    (error.correlation_id ? " · " + error.correlation_id : "");
                return;
            }
            if (error.code === "PROPOSAL_CLOSED") {
                card.statusRequired = false;
                card.error = _t("Đề xuất này đã kết thúc và không thể thao tác thêm.");
                return;
            }
            card.error = _t("Không thể xử lý đề xuất. Kiểm tra kết nối và thử lại.") +
                (error.correlation_id ? " · " + error.correlation_id : "");
        } finally {
            if (id === sequence) card.busy = false;
        }
    }

    // Recovery is read-only. Never replay a lost confirmation or persist chat data.
    async function lookupStatus() {
        if (!checkScope() || state.looking) return;
        const proposal_id = Number(state.lookupId);
        const version = ++lookupVersion;
        Object.assign(state, { looking: true, found: null, lookupError: "" });
        try {
            const result = await sgs.call("transfer.status", { proposal_id });
            if (!checkScope() || version !== lookupVersion) return;
            if (result.status === "ok") state.found = result.data;
            else state.lookupError = proposalErrorMessage(result.error_code, result.correlation_id);
        } catch {
            if (checkScope() && version === lookupVersion) {
                state.lookupError = _t("Không tra cứu được đề xuất. Kiểm tra số đề xuất và kết nối.");
            }
        } finally {
            if (version === lookupVersion) state.looking = false;
        }
    }

    function confirmProposal(entryId) {
        return runProposalAction(entryId, "transfer.confirm");
    }

    function cancelProposal(entryId) {
        return runProposalAction(entryId, "transfer.cancel");
    }

    function refreshProposalStatus(entryId) {
        return runProposalAction(entryId, "transfer.status");
    }

    return {
        state,
        available,
        get live() { return state.live; },
        selectMode,
        setWarehouses,
        send,
        confirmProposal,
        cancelProposal,
        refreshProposalStatus,
        lookupStatus,
        clear,
        checkScope,
    };
}

registry.category("services").add("sgs.chat_session", {
    dependencies: ["sgs"],
    start(env, { sgs }) {
        return createChatSession(sgs);
    },
});
