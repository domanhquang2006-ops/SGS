/** @odoo-module **/

import { Component, useState, xml } from "@odoo/owl";
import { session } from "@web/session";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";
import { useBus, useService } from "@web/core/utils/hooks";

export const sgsPages = () => [
    [_t("Tổng quan"), "th-large"], [_t("Tồn kho"), "archive"],
    [_t("Sản phẩm"), "cube"], [_t("Điều chuyển"), "exchange"],
    [_t("Cảnh báo"), "bell-o"], [_t("Báo cáo"), "bar-chart"],
    [_t("Quyền truy cập"), "lock"], [_t("Giai đoạn 2"), "clone"],
];

const isSgs = app => app.xmlid === "sgs.menu_sgs_root" || app.name === "SGS";

export class SgsRail extends Component {
    static template = "sgs.Rail";
    static props = {
        menu: { optional: true },
        page: { type: Number, optional: true },
        alerts: { type: Number, optional: true },
        open: { type: Boolean, optional: true },
        onNavigate: Function,
    };

    setup() {
        this.pages = sgsPages();
        this.canTransfer = session.sgs_can_transfer === true;
        this.isAdmin = user.isAdmin;
    }

    get otherApps() {
        return (this.props.menu?.getApps() || []).filter(app => app.actionID && !isSgs(app));
    }

    // Odoo only returns menus the user may open, so access is not decided here.
    get shortcuts() {
        const order = [
            ["sgs.menu_purchase_orders", "shopping-cart"],
            ["sgs.menu_incoming_pickings", "truck"],
            ["sgs.menu_transfers", "file-text-o"],
            ["sgs.menu_inventory_adjustments", "check-square-o"],
            ["sgs.menu_barcode", "barcode"],
            ["sgs.menu_users", "users"],
        ];
        const byXmlid = new Map((this.props.menu?.getAll() || []).map(menu => [menu.xmlid, menu]));
        return order.flatMap(([xmlid, icon]) => {
            const menu = byXmlid.get(xmlid);
            return menu ? [{ id: menu.id, name: menu.name, icon }] : [];
        });
    }

    openApp(ev) {
        const id = Number(ev.target.value);
        ev.target.value = "";
        this.props.menu.selectMenu(id);
    }
}

// Keeps the SGS sidebar next to standard Odoo screens. The dashboard has its own.
export class SgsShell extends Component {
    static components = { SgsRail };
    static template = xml`<SgsRail t-if="state.visible" menu="menu" onNavigate.bind="open"/>`;
    static props = {};

    setup() {
        this.menu = useService("menu");
        this.action = useService("action");
        this.state = useState({ visible: false });
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", ({ detail: mode }) => {
            if (mode === "new") return;
            this.state.visible = mode !== "fullscreen" && this.menu.getApps().some(isSgs);
        });
    }

    open(page) {
        this.action.doAction("sgs.action_dashboard", { clearBreadcrumbs: true, props: { page } });
    }
}

registry.category("main_components").add("sgs.Shell", { Component: SgsShell });
