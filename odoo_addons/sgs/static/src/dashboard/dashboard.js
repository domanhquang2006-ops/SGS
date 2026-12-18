/** @odoo-module **/

import { Component, onMounted, onPatched, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { dashboardSummary } from "../core/contracts";
import { registerFeature } from "../core/feature_registry";
import { ChatPanel } from "../chat/chat_panel";
import { ProductSearch, ViewState, WarehousePicker } from "../components/controls";

registerFeature({
    key: "dashboard.summary", route: "/sgs/home/summary",
    operation: "read", contract: dashboardSummary,
});

export class Dashboard extends Component {
    static template = "sgs.Dashboard";
    static components = { ChatPanel, ProductSearch, ViewState, WarehousePicker };
    static props = ["*"];

    setup() {
        this.chatButton = useRef("chatButton");
        this.sgs = useService("sgs");
        this.labels = { positive: _t("Còn hàng"), zero: _t("Hết hàng"), negative: _t("Tồn âm") };
        this.format = new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 });
        this.s = useState({
            chatOpen: false, warehouses: [], products: [], warehouse: "", search: "", filter: "",
            busy: true, error: "", time: "", detail: null,
        });
        this.requestId = 0;
        onPatched(() => {
            if (this.restoreChatFocus && !this.s.chatOpen) {
                this.restoreChatFocus = false;
                this.chatButton.el?.focus();
            }
        });
        onMounted(() => { this.load(); });
    }

    closeChat() {
        this.restoreChatFocus = true;
        this.s.chatOpen = false;
    }

    async load() {
        const id = ++this.requestId;
        const selected = this.s.warehouse;
        Object.assign(this.s, {
            busy: true, error: "", time: "", detail: null, warehouses: [], products: [],
        });
        try {
            const result = await this.sgs.call("dashboard.summary", {});
            if (id !== this.requestId) return;
            if (result.status !== "ok") {
                this.s.error = this.failure(result.error_code, result.correlation_id);
                return;
            }
            const { warehouses, products } = result.data;
            const found = warehouses.some(w => String(w.id) === selected);
            Object.assign(this.s, {
                warehouses, products, warehouse: found ? selected : "",
                time: new Date().toLocaleTimeString(),
            });
        } catch (error) {
            if (id === this.requestId) {
                this.s.error = this.failure(error.code, error.correlation_id);
            }
        } finally {
            if (id === this.requestId) this.s.busy = false;
        }
    }

    failure(code, trace) {
        const message = code === "ACCESS_DENIED"
            ? _t("Không đủ quyền xem tồn kho.")
            : code === "TRANSPORT_ERROR" ? _t("Mất kết nối với Odoo.")
            : _t("Không đọc được dữ liệu tồn kho.");
        return trace ? message + " · " + trace : message;
    }

    selectWarehouse(value) {
        this.s.warehouse = value;
        this.s.detail = null;
    }
    search(value) { this.s.search = value; }
    fmt(n) { return this.format.format(n); }
    label(key) { return this.labels[key]; }

    get report() {
        const totals = [0, 0, 0];
        const counts = { positive: 0, zero: 0, negative: 0 };
        const rows = this.s.products.map(p => {
            const parts = this.s.warehouses.map(w => {
                const [qty, held] = p.stock[w.id] || [0, 0];
                return { ...w, qty, held, available: qty - held };
            }).filter(w => !this.s.warehouse || String(w.id) === this.s.warehouse);
            const qty = parts.reduce((n, w) => n + w.qty, 0);
            const held = parts.reduce((n, w) => n + w.held, 0);
            const available = qty - held;
            const key = available > 0 ? "positive" : available < 0 ? "negative" : "zero";
            counts[key]++;
            totals[0] += qty;
            totals[1] += held;
            totals[2] += available;
            return { ...p, parts, qty, held, available, key };
        }).sort((a, b) => b.qty - a.qty || a.sku.localeCompare(b.sku));
        const query = this.s.search.toLocaleLowerCase().trim();
        const list = rows.filter(r => (!this.s.filter || this.s.filter === r.key)
            && (r.sku + " " + r.name).toLocaleLowerCase().includes(query));
        const top = rows.filter(r => r.qty > 0).slice(0, 5);
        const total = rows.length || 1;
        const end = 100 * counts.positive / total;
        const mid = 100 * (counts.positive + counts.zero) / total;
        return {
            list, top, size: rows.length,
            ring: "background:conic-gradient(#097d76 0 " + end + "%,#d6deea " + end + "% "
                + mid + "%,#da604d " + mid + "% 100%)",
            categories: Object.keys(this.labels).map(k => ({ key: k, name: this.labels[k], n: counts[k] })),
            cards: [
                [_t("Mã sản phẩm"), rows.length, "cubes", "purple"],
                [_t("Tồn thực tế"), totals[0], "archive", "blue"],
                [_t("Đã giữ chỗ"), totals[1], "lock", "gold"],
                [_t("Chưa giữ chỗ"), totals[2], "check-circle-o", "teal"],
            ],
        };
    }
}

registry.category("actions").add("sgs.dashboard", Dashboard);
