/** @odoo-module **/

import { Component, onError, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { BarcodeVideoScanner, isBarcodeScannerSupported } from "@web/core/barcode/barcode_video_scanner";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { ViewState } from "../components/controls";
import "./barcode_features";

const operations = {
    incoming: "Nhập kho", outgoing: "Xuất kho", internal: "Điều chuyển", inventory: "Kiểm kê",
};
const errors = {
    ACCESS_DENIED: "Bạn không có quyền quét mã tại kho này.",
    NOT_FOUND: "Không tìm thấy phiếu hoặc vị trí. Kiểm tra lại mã đã nhập.",
    BARCODE_NOT_FOUND: "Không tìm thấy sản phẩm có mã này.",
    WRONG_SKU: "Sản phẩm không thuộc phiếu đang mở.",
    EXCEEDS_DEMAND: "Số lượng sẽ vượt nhu cầu của phiếu.",
    INVALID_INPUT: "Kiểm tra lại mã đã nhập.",
    BUSINESS_CONDITION_CHANGED: "Dữ liệu đã thay đổi. Hãy tải lại trước khi quét tiếp.",
};

// One deliberate camera capture per unit, including consecutive units of the same SKU.
export class CameraCapture extends Component {
    static template = "sgs.CameraCapture";
    static components = { BarcodeVideoScanner };
    static props = { onRead: Function, onFailure: Function };

    setup() {
        onError(() => this.props.onFailure());
    }
}

export class Scanner extends Component {
    static template = "sgs.Scanner";
    static components = { CameraCapture, ViewState };
    static props = ["*"];

    setup() {
        this.sgs = useService("sgs");
        this.action = useService("action");
        this.allowed = useService("menu").getAll().some(menu => menu.xmlid === "sgs.menu_barcode");
        this.entry = useRef("entry");
        this.state = useState({
            scope: "picking", reference: "", document: null, loading: false,
            camera: false, pending: 0, error: "", success: "", uncertain: false,
        });
        this.queue = [];
        useEffect(() => {
            this.entry.el?.focus();
        }, () => [this.state.document?.id, this.state.camera, this.state.loading, this.state.scope]);
        onWillUnmount(() => {
            this.queue.length = 0;
            this.audio?.close();
        });
    }

    get operation() {
        return operations[this.state.document.operation];
    }

    get inventory() {
        return this.state.scope === "inventory";
    }

    get totals() {
        const lines = this.state.document.lines;
        const done = lines.reduce((sum, line) => sum + line.done, 0);
        const demand = lines.reduce((sum, line) => sum + (line.demand ?? 0), 0);
        const completed = lines.filter(line => line.done === line.demand).length;
        const sameUnit = lines.every(line => line.uom === lines[0].uom);
        return { done, demand, completed, sameUnit };
    }

    format(value) {
        return value.toLocaleString("vi-VN", { maximumFractionDigits: 6 });
    }

    reset(scope) {
        if (this.state.pending || this.state.loading) return;
        Object.assign(this.state, {
            document: null, reference: "", scope, camera: false, uncertain: false,
            error: "", success: "",
        });
    }

    async openDocument() {
        const state = this.state;
        if (!this.allowed || state.pending || state.loading) return;
        const reference = state.reference.trim();
        if (!reference) {
            state.error = this.inventory ? "Hãy nhập mã vị trí." : "Hãy nhập mã phiếu.";
            return;
        }
        Object.assign(state, { loading: true, camera: false, error: "", success: "", document: null });
        try {
            const result = await this.sgs.call("barcode.open", { scope: state.scope, reference });
            if (result.status === "ok") {
                state.document = result.data;
                state.uncertain = false;
            } else {
                state.error = errors[result.error_code] || "Không thể mở dữ liệu quét.";
            }
        } catch (error) {
            state.error = errors[error.code] || "Dịch vụ quét mã chưa sẵn sàng. Vui lòng thử lại sau.";
        } finally {
            state.loading = false;
        }
    }

    startCamera() {
        if (this.state.pending || this.state.uncertain) return;
        if (!isBarcodeScannerSupported()) {
            this.cameraFailed();
            return;
        }
        Object.assign(this.state, { camera: true, error: "", success: "" });
    }

    cameraFailed() {
        this.state.camera = false;
        this.state.success = "";
        this.state.error = "Không mở được camera. Kiểm tra quyền camera hoặc nhập mã bằng tay.";
    }

    capture(code) {
        if (!this.state.camera) return;
        this.state.camera = false;
        this.enqueue(code);
    }

    submit() {
        const input = this.entry.el;
        const code = input.value;
        input.value = "";
        input.focus();
        return this.enqueue(code);
    }

    async enqueue(value) {
        const state = this.state;
        if (!this.allowed || !state.document?.lines.length || state.uncertain || state.camera) return;
        const code = value.trim();
        if (!code) {
            if (!state.pending) {
                state.success = "";
                state.error = "Hãy quét hoặc nhập mã vạch sản phẩm.";
            }
            return;
        }
        this.queue.push(code);
        state.pending++;
        if (state.pending > 1) return;

        // A USB reader can finish several labels before the first RPC returns.
        while (this.queue.length) {
            const barcode = this.queue.shift();
            state.success = state.error = "";
            try {
                const result = await this.sgs.call("barcode.scan", {
                    scope: state.scope, id: state.document.id, barcode,
                });
                if (result.status === "error") {
                    this.rejectScan(result.error_code);
                    return;
                }
                const doc = result.data;
                if (doc.reference !== state.document.reference || doc.operation !== state.document.operation ||
                    doc.warehouse !== state.document.warehouse) {
                    this.rejectScan();
                    return;
                }
                state.document = doc;
                const line = doc.lines.find(item => item.id === doc.line_id);
                state.success = `Đã quét ${line.sku} · ${this.format(line.done)} ${line.uom}`;
            } catch (error) {
                this.rejectScan(error.code);
                return;
            }
            state.pending--;
            this.signal(true);
        }
    }

    rejectScan(code) {
        const state = this.state;
        const skipped = this.queue.length;
        this.queue.length = 0;
        state.pending = 0;
        state.success = "";
        state.error = errors[code] || "Chưa xác định được kết quả. Tải lại và kiểm tra số lượng trước khi quét tiếp.";
        if (skipped) state.error += ` Còn ${skipped} mã chưa gửi, cần quét lại.`;
        if (code === "ACCESS_DENIED" || code === "NOT_FOUND") {
            state.document = null;
        } else if (!["WRONG_SKU", "EXCEEDS_DEMAND", "BARCODE_NOT_FOUND", "INVALID_INPUT"].includes(code)) {
            state.uncertain = true;
        }
        this.signal(false);
    }

    signal(ok) {
        // Audio is optional. A browser may block playback until user interaction.
        try {
            this.audio ??= new AudioContext();
            const tone = this.audio.createOscillator();
            const gain = this.audio.createGain();
            tone.frequency.value = ok ? 880 : 220;
            gain.gain.value = 0.05;
            tone.connect(gain).connect(this.audio.destination);
            tone.start();
            tone.stop(this.audio.currentTime + (ok ? 0.08 : 0.18));
        } catch {
            // Text feedback is always available.
        }
    }

    viewPicking() {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: "stock.picking",
            res_id: this.state.document.id, views: [[false, "form"]], target: "current",
        });
    }
}

registry.category("actions").add("sgs.barcode", Scanner);
