/** @odoo-module **/

import { session } from "@web/session";
import { chatSend, transferCancel, transferConfirm, transferStatus } from "../core/contracts";
import { registerFeature } from "../core/feature_registry";

// Server capability, never a permission grant or an automatic opt-in.
export const CHAT_MODE = session.sgs_chat_demo === true ? "demo" : "live";
export const CHAT_API_READY = session.sgs_chat_api_ready === true;

for (const [key, route, operation, contract] of [
    ["chat.send", "/sgs/chat/send", "write", chatSend],
    ["transfer.confirm", "/sgs/proposal/confirm", "write", transferConfirm],
    ["transfer.cancel", "/sgs/proposal/cancel", "write", transferCancel],
    ["transfer.status", "/sgs/proposal/status", "read", transferStatus],
]) {
    registerFeature({ key, route, operation, contract });
}
