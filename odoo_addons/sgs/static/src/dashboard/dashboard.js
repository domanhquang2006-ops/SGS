/** @odoo-module **/

import { Component, onMounted, onPatched, useRef, useState } from "@odoo/owl";
import { session } from "@web/session";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { dashboardSummary } from "../core/contracts";
import { registerFeature } from "../core/feature_registry";
import { CHAT_MODE } from "../chat/chat_features";
import { ChatPanel, proposalLabel, useProposalClock } from "../chat/chat_panel";
import { ProductSearch, ViewState, WarehousePicker } from "../components/controls";

registerFeature({
    key: "dashboard.summary", route: "/sgs/home/summary",
    operation: "read", contract: dashboardSummary,
});

export class Dashboard extends Component {
    static target = "fullscreen";
    static template = "sgs.Dashboard";
    static components = { ChatPanel, ProductSearch, ViewState, WarehousePicker };
    static props = ["*"];

    setup() {
        this.chat = useService("sgs.chat_session");
        this.chat.checkScope();
        this.conversation = useState(this.chat.state);
        this.menu = this.env.services.menu;
        this.canTransfer = session.sgs_can_transfer === true;
        this.isAdmin = user.isAdmin;
        this.demo = CHAT_MODE === "demo";
        this.pages = [
            [_t("Tổng quan"), "th-large"], [_t("Tồn kho"), "archive"],
            [_t("Sản phẩm"), "cube"], [_t("Điều chuyển"), "exchange"],
            [_t("Cảnh báo"), "bell-o"], [_t("Báo cáo"), "bar-chart"],
            [_t("Quyền truy cập"), "lock"], [_t("Giai đoạn 2"), "clone"],
        ];
        this.workspace = useRef("workspace");
        this.chatButton = useRef("chatButton");
        this.sgs = useService("sgs");
        this.labels = { positive: _t("Còn hàng"), zero: _t("Hết hàng"), negative: _t("Tồn âm") };
        this.format = new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 });
        this.s = useState({
            page: 0, menuOpen: false, transfer: null,
            chatOpen: Boolean(this.props.action && window.matchMedia("(min-width: 1191px)").matches), warehouses: [], products: [], warehouse: "", search: "", filter: "",
            busy: true, error: "", time: "", detail: null,
        });
        this.clock = useProposalClock(() => this.s.page === 3 &&
            this.proposals.some(entry => entry.proposal.state === "pending"));
        this.requestId = 0;
        onPatched(() => {
            if (this.focusEntry) {
                const entry = this.workspace.el.querySelector('[data-entry="' + this.focusEntry + '"]');
                entry?.scrollIntoView({ block: "nearest" });
                this.focusEntry = null;
            }
            if (this.restoreChatFocus && !this.s.chatOpen) {
                this.restoreChatFocus = false;
                this.chatButton.el?.focus();
            }
        });
        onMounted(() => { this.load(); });
    }

    navigate(page, filter = "") {
        Object.assign(this.s, {
            page, filter, search: "", detail: null, transfer: null, menuOpen: false,
        });
    }

    get proposals() {
        return this.conversation.entries.filter(entry => entry.proposal).reverse();
    }

    get otherApps() {
        return (this.menu?.getApps() || []).filter(app =>
            app.actionID && app.xmlid !== "sgs.menu_sgs_root" && app.name !== "SGS");
    }

    // Odoo only returns menus the user may open, so access is not decided here.
    get shortcuts() {
        const icons = { "sgs.menu_transfers": "file-text-o", "sgs.menu_users": "users" };
        return (this.menu?.getAll() || []).filter(menu => icons[menu.xmlid])
            .map(({ id, name, xmlid }) => ({ id, name, icon: icons[xmlid] }));
    }

    get hasRoutes() {
        return this.s.warehouses.length > 1 && this.s.warehouses.every(w => w.code);
    }

    openTransfer() {
        const { warehouses, products, warehouse } = this.s;
        if (!this.canTransfer || !this.hasRoutes || !products.length) return;
        const source = warehouses.find(w => String(w.id) === warehouse) || warehouses[0];
        this.navigate(3);
        this.s.transfer = {
            product: products[0].sku, quantity: "1", source: source.code,
            destination: warehouses.find(w => w.id !== source.id).code,
        };
    }

    proposalText(proposal) {
        return proposal.picking_name || proposalLabel(proposal, this.clock.now);
    }

    get invalidDemoCode() {
        const form = this.s.transfer;
        return this.demo && !!form && [form.product, form.source, form.destination]
            .some(code => !code || /\s/.test(code));
    }

    get selection() {
        const form = this.s.transfer;
        if (!form) return null;
        const products = this.s.products.filter(p => p.sku === form.product);
        const sources = this.s.warehouses.filter(w => w.code === form.source);
        const destinations = this.s.warehouses.filter(w => w.code === form.destination);
        if (products.length !== 1 || sources.length !== 1 || destinations.length !== 1) return null;
        return {
            product_id: products[0].id,
            source_warehouse_id: sources[0].id,
            destination_warehouse_id: destinations[0].id,
            quantity: Number(String(form.quantity).replace(",", ".")),
        };
    }

    prepare() {
        const form = this.s.transfer;
        const state = this.conversation;
        if (!form || !this.canTransfer || this.invalidDemoCode || state.busy || state.draft ||
            form.source === form.destination || !form.source || !form.destination ||
            !this.selection ||
            !/^\d+([.,]\d{1,3})?$/.test(form.quantity) ||
            !(Number(String(form.quantity).replace(",", ".")) > 0)) return;
        this.s.chatOpen = true;
        if (!state.live) this.chat.selectMode(true);
        if (!state.live) return;
        state.selection = this.selection;
        state.draft = ["Chuyển", form.product, form.quantity, form.source, form.destination].join(" ");
        this.s.transfer = null;
    }

    showProposal(id) {
        if (this.s.chatOpen) {
            this.workspace.el.querySelector('[data-entry="' + id + '"]')?.scrollIntoView({ block: "nearest" });
        } else {
            this.focusEntry = id;
            this.s.chatOpen = true;
        }
    }

    closeChat() {
        this.restoreChatFocus = true;
        this.s.chatOpen = false;
    }

    async load() {
        const id = ++this.requestId;
        const selected = this.s.warehouse;
        Object.assign(this.s, {
            busy: true, error: "", time: "", detail: null, transfer: null, warehouses: [], products: [],
        });
        try {
            let result = await this.sgs.call("dashboard.summary", { include_identifiers: true });
            if (id !== this.requestId) return;
            // Older controllers reject optional fields. Only replay this read.
            if (result.status === "error" && result.error_code === "INVALID_INPUT") {
                result = await this.sgs.call("dashboard.summary", {});
            }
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
        this.s.transfer = null;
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
        const normalize = str => str.toLocaleLowerCase().normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "").replaceAll("đ", "d");
        const query = normalize(this.s.search.trim());
        const list = rows.filter(r => (!this.s.filter || this.s.filter === r.key)
            && (this.s.page !== 4 || r.key !== "positive")
            && normalize([r.sku, r.name, r.barcode].join(" ")).includes(query));
        const allocation = this.s.warehouses
            .filter(w => !this.s.warehouse || String(w.id) === this.s.warehouse)
            .map((w, i) => {
                const qty = rows.reduce((n, p) => n + p.parts[i].qty, 0);
                const available = rows.reduce((n, p) => n + p.parts[i].available, 0);
                const share = qty > 0 ? Math.min(100, Math.max(0, 100 * available / qty)) : 0;
                return { ...w, qty, available, share };
            });
        const total = rows.length || 1;
        const end = 100 * counts.positive / total;
        const mid = 100 * (counts.positive + counts.zero) / total;
        return {
            list, allocation, alerts: counts.zero + counts.negative, size: rows.length,
            ring: "background:conic-gradient(#097d76 0 " + end + "%,#ebb053 " + end + "% "
                + mid + "%,#da604d " + mid + "% 100%)",
            categories: Object.keys(this.labels).map(k => ({ key: k, name: this.labels[k], n: counts[k] })),
            cards: [
                [_t("Tồn thực tế"), totals[0], "cube", "blue", _t("%s mã hàng", rows.length)],
                [_t("Đã giữ"), totals[1], "lock", "gold", _t("Cho đơn đang chờ")],
                [_t("Chưa giữ"), totals[2], "check", "teal", _t("Tồn trừ đã giữ")],
                [_t("Cần kiểm tra"), counts.zero + counts.negative, "bell-o", "rose",
                    _t("%s tồn âm · %s hết hàng", counts.negative, counts.zero)],
            ],
        };
    }
}

registry.category("actions").add("sgs.dashboard", Dashboard);
