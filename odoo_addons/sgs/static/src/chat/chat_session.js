/** @odoo-module **/

import { reactive } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { CHAT_API_READY } from "./chat_features";

function scope() {
    return JSON.stringify([user.userId, user.context.allowed_company_ids]);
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
    const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 });
    const lines = data.warehouses.map(w => {
        let qty = 0, held = 0;
        for (const p of rows) {
            const [onHand, reserved] = p.stock[w.id] || [0, 0];
            qty += onHand;
            held += reserved;
        }
        return _t("%s · Tồn %s · Đã giữ %s · Chưa giữ %s",
            w.name, number.format(qty), number.format(held), number.format(qty - held));
    });
    return [title, ...lines].join("\n");
}

export function createChatSession(sgs, live = false, getScope = scope, available = CHAT_API_READY) {
    const state = reactive({ live, entries: [], draft: "", busy: false, error: "" });
    let owner = getScope();
    let sequence = 0;

    function clear() {
        sequence++;
        owner = getScope();
        Object.assign(state, { live: false, entries: [], draft: "", busy: false, error: "" });
    }

    function checkScope() {
        if (owner !== getScope()) {
            clear();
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
        if (!checkScope() || state.busy) return;
        const message = value.trim();
        if (!message || Array.from(message).length > 2000) return;
        const history = state.entries.filter(item => item.content)
            .slice(-10).map(({ role, content }) => ({ role, content: Array.from(content).slice(0, 2000).join("") }));
        const id = ++sequence;
        state.busy = true;
        state.error = "";
        state.draft = "";
        try {
            const result = state.live
                ? await sgs.call("chat.send", { message, history })
                : await sgs.call("dashboard.summary", {});
            if (!checkScope() || id !== sequence) return;
            if (result.status === "error") {
                throw Object.assign(new Error(result.error_code), {
                    code: result.error_code, correlation_id: result.correlation_id,
                });
            }
            const answer = { id: id * 2 + 1, role: "assistant" };
            if (!state.live) {
                answer.content = lookup(result.data, message);
            } else if (result.status === "needs_input") {
                answer.choices = result.data;
                answer.content = result.data ? _t("Chọn sản phẩm cần tra cứu.") : result.message;
            } else {
                answer.content = result.data.reply;
                answer.proposal = result.data.proposal;
            }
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
    return { state, available, get live() { return state.live; }, selectMode, send, clear, checkScope };
}

registry.category("services").add("sgs.chat_session", {
    dependencies: ["sgs"],
    start(env, { sgs }) {
        return createChatSession(sgs);
    },
});
