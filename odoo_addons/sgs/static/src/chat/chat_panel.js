/** @odoo-module **/

import { CHAT_MODE } from "./chat_features";
import { user } from "@web/core/user";
import { Component, onWillStart, useEffect, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";

export function useProposalClock(enabled) {
    const clock = useState({ now: Date.now() });
    useEffect(() => {
        if (!enabled()) return;
        clock.now = Date.now();
        const timer = setInterval(() => { clock.now = Date.now(); }, 1000);
        return () => clearInterval(timer);
    }, () => [enabled()]);
    return clock;
}

function proposalExpired(proposal, now) {
    return proposal.state === "expired" ||
        (proposal.state === "pending" && !(Date.parse(proposal.expires_at) > now));
}

export function pickingState(state) {
    return {
        draft: _t("Nháp"), waiting: _t("Chờ thao tác trước"), confirmed: _t("Chờ đủ hàng"),
        assigned: _t("Sẵn sàng"), done: _t("Hoàn tất"), cancel: _t("Đã hủy"),
    }[state || "draft"] || state;
}

export function proposalLabel(proposal, now) {
    if (!proposal) return "";
    if (proposal.state === "succeeded") {
        return _t("Đã tạo phiếu (%s)", pickingState(proposal.picking_state));
    }
    if (proposal.state === "superseded") return _t("Đã thay thế");
    if (proposal.state === "cancelled") return _t("Đã hủy");
    if (proposal.state === "processing") return _t("Đang xử lý");
    if (proposal.state === "failed") return _t("Thất bại");
    if (proposalExpired(proposal, now)) return _t("Đã hết hạn");
    return _t("Chờ xác nhận");
}

export class ChatPanel extends Component {
    static template = "sgs.ChatPanel";
    static props = {
        onClose: Function,
        warehouses: { type: Array, optional: true },
        products: { type: Array, optional: true },
    };

    setup() {
        this.demo = CHAT_MODE === "demo";
        onWillStart(async () => {
            try {
                this.canRecover = await user.hasGroup("sgs.group_sgs_transfer_approver");
            } catch {
                this.canRecover = false;
            }
        });
        this.chat = useService("sgs.chat_session");
        this.action = useService("action");
        this.chat.checkScope();
        this.s = useState(this.chat.state);
        this.clock = useProposalClock(() => true);
        this.numberFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 });
        this.input = useRef("composer");
        this.log = useRef("log");
        this.summary = _t("Tổng quan tồn kho");
        useEffect(() => {
            if (Array.isArray(this.props.warehouses) && this.props.warehouses.length) {
                this.chat.setWarehouses(this.props.warehouses);
            }
        }, () => [this.props.warehouses]);
        useEffect(() => {
            const log = this.log.el;
            log.scrollTop = log.scrollHeight;
        }, () => [this.s.entries.length, this.s.busy, this.s.error]);
        useEffect(() => { this.input.el.focus(); }, () => []);
    }

    get hint() {
        if (this.s.live && this.demo) return _t("Tồn SKU-STD-01 WHA");
        return this.s.live ? _t("Nhập câu hỏi…") : _t("Nhập mã SKU hoặc tên sản phẩm…");
    }

    get length() {
        return Array.from(this.s.draft.trim()).length;
    }

    get activeWarehouses() {
        if (Array.isArray(this.props.warehouses) && this.props.warehouses.length) {
            return this.props.warehouses;
        }
        return this.s.warehouses || [];
    }

    get warehouseBanner() {
        const list = this.activeWarehouses;
        if (!list.length) return _t("Chưa có kho được cấp quyền");
        if (list.length === 1) return _t("Kho của bạn: %s", list[0].name);
        return _t("Phạm vi kho (%s): %s", list.length, list.map(w => w.name).join(", "));
    }

    formatQty(value) {
        return this.numberFormat.format(value);
    }

    sourceStockInfo(proposal) {
        if (!proposal) return null;
        if (proposal.source_stock) {
            const { on_hand, reserved, shortage } = proposal.source_stock;
            return {
                hasStock: true, qty: on_hand, held: reserved, available: on_hand - reserved,
                shortage, pendingOutgoing: null,
            };
        }
        const pendingOutgoing = Number.isFinite(proposal.pending_outgoing_qty)
            ? proposal.pending_outgoing_qty
            : null;
        const products = Array.isArray(this.props.products) ? this.props.products : [];
        const match = products.find(p => p.id === proposal.product_id);
        const pair = match && match.stock ? match.stock[String(proposal.source_warehouse_id)] : null;
        if (!pair && pendingOutgoing === null) return null;
        const qty = pair ? pair[0] : null;
        const held = pair ? pair[1] : null;
        return {
            hasStock: Boolean(pair),
            qty,
            held,
            available: pair ? qty - held : null,
            pendingOutgoing,
        };
    }

    remainingMs(proposal) {
        if (!proposal || !proposal.expires_at) return 0;
        const parsed = Date.parse(proposal.expires_at);
        return Number.isFinite(parsed) ? parsed - this.clock.now : 0;
    }

    isProposalExpired(proposal) {
        if (!proposal) return false;
        return proposalExpired(proposal, this.clock.now);
    }

    isActionDisabled(proposal) {
        if (!proposal) return true;
        return proposal.busy || proposal.statusRequired ||
            proposal.state !== "pending" || this.isProposalExpired(proposal);
    }

    countdownText(proposal) {
        if (!proposal) return "";
        if (proposal.state === "expired" || this.remainingMs(proposal) <= 0) {
            return _t("Đã hết hạn");
        }
        const totalSeconds = Math.ceil(this.remainingMs(proposal) / 1000);
        const minutes = Math.floor(totalSeconds / 60);
        const seconds = totalSeconds % 60;
        return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
    }

    statusLabel(proposal) {
        return proposalLabel(proposal, this.clock.now);
    }

    pickingState(state) { return pickingState(state); }

    openPicking(proposal) {
        if (!proposal || !proposal.picking_id) return;
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "stock.picking",
            res_id: proposal.picking_id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    submit() {
        this.chat.send(this.s.draft);
        this.input.el.value = this.s.draft;
        this.input.el.focus();
    }

    keydown(ev) {
        if (ev.isComposing || ev.keyCode === 229) return;
        if (ev.key === "Escape") this.props.onClose();
        if (ev.key === "Enter" && !ev.shiftKey && ev.target === this.input.el) {
            ev.preventDefault();
            this.submit();
        }
    }

    fill(text) {
        this.s.draft = text;
        this.input.el.focus();
    }

    adjust(entry) {
        this.s.selection = null;
        this.fill(entry.request);
        this.input.el.select();
    }
}
