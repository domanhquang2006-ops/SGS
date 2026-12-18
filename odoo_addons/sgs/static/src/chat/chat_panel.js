/** @odoo-module **/

import { Component, useEffect, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";

export class ChatPanel extends Component {
    static template = "sgs.ChatPanel";
    static props = { onClose: Function };

    setup() {
        this.chat = useService("sgs.chat_session");
        this.chat.checkScope();
        this.s = useState(this.chat.state);
        this.input = useRef("composer");
        this.log = useRef("log");
        this.summary = _t("Tổng quan tồn kho");
        useEffect(() => {
            const log = this.log.el;
            log.scrollTop = log.scrollHeight;
        }, () => [this.s.entries.length, this.s.busy, this.s.error]);
        useEffect(() => { this.input.el.focus(); }, () => []);
    }

    get hint() {
        return this.s.live ? _t("Nhập câu hỏi…") : _t("Nhập mã SKU hoặc tên sản phẩm…");
    }

    get length() {
        return Array.from(this.s.draft.trim()).length;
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
}
