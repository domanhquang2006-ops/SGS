/** @odoo-module **/

import { Component } from "@odoo/owl";

export class WarehousePicker extends Component {
    static template = "sgs.WarehousePicker";
    static props = { warehouses: Array, value: String, onChange: Function };
}

export class ProductSearch extends Component {
    static template = "sgs.ProductSearch";
    static props = { value: String, onInput: Function };
}

export class ViewState extends Component {
    static template = "sgs.ViewState";
    static props = {
        kind: String, message: String,
        onRetry: { type: Function, optional: true },
    };
}
