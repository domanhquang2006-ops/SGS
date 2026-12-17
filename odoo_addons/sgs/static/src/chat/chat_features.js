/** @odoo-module **/

import { chatSend, transferCancel, transferConfirm, transferStatus } from "../core/contracts";
import { registerFeature } from "../core/feature_registry";

// Switch only after the four controllers and the AI tools pass integration tests.
export const CHAT_API_READY = false;

for (const [key, route, operation, contract] of [
    ["chat.send", "/sgs/chat/send", "write", chatSend],
    ["transfer.confirm", "/sgs/proposal/confirm", "write", transferConfirm],
    ["transfer.cancel", "/sgs/proposal/cancel", "write", transferCancel],
    ["transfer.status", "/sgs/proposal/status", "read", transferStatus],
]) {
    registerFeature({ key, route, operation, contract });
}
