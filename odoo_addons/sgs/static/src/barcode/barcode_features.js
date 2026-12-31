/** @odoo-module **/

import { barcodeOpen, barcodeScan } from "../core/contracts";
import { registerFeature } from "../core/feature_registry";

registerFeature({
    key: "barcode.open", route: "/sgs/barcode/open", operation: "read", contract: barcodeOpen,
});
registerFeature({
    key: "barcode.scan", route: "/sgs/barcode/scan", operation: "write", contract: barcodeScan,
});
