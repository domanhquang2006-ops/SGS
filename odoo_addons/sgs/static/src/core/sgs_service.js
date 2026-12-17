/** @odoo-module **/

import { registry } from "@web/core/registry";
import { FeatureError, hasFeature } from "./feature_registry";
import { ApiError, prepareFeature, requestFeature } from "./api_client";

const PROPOSAL_CALLS = new Set(["transfer.confirm", "transfer.cancel", "transfer.status"]);

export class SgsServiceError extends Error {
    constructor(code) {
        super(code);
        this.code = code;
    }
}

export const sgsService = {
    async: ["call"],

    start() {
        // Shared by components in this Odoo environment, never across sessions.
        const inFlight = new Set();
        const blocked = new Map();

        async function call(key, payload) {
            if (!PROPOSAL_CALLS.has(key)) {
                return requestFeature(key, payload);
            }

            const reading = key === "transfer.status";
            const request = prepareFeature(key, payload);
            if (request.operation !== (reading ? "read" : "write")) {
                throw new FeatureError("INVALID_FEATURE");
            }
            // Lock the same normalized ID that the API client will send.
            const id = request.proposalId;
            if (inFlight.has(id)) {
                throw new SgsServiceError("PROPOSAL_BUSY");
            }
            if (!reading && blocked.has(id)) {
                throw new SgsServiceError(blocked.get(id));
            }

            inFlight.add(id);
            try {
                const result = await request.send();
                if (blocked.get(id) === "PROPOSAL_CLOSED") {
                    if (result.status === "ok" && ["pending", "processing"].includes(result.data.state)) {
                        throw new SgsServiceError("PROPOSAL_CLOSED");
                    }
                    return result;
                }
                if (result.status === "ok") {
                    const { state, expires_at } = result.data;
                    if (state === "pending" && Date.parse(expires_at) > Date.now()) {
                        blocked.delete(id);
                    } else if (state === "processing" || state === "pending") {
                        // A local clock cannot prove expiry. A fresh status can clear this block.
                        blocked.set(id, "STATUS_REQUIRED");
                    } else {
                        blocked.set(id, "PROPOSAL_CLOSED");
                    }
                } else if (["PROPOSAL_EXPIRED", "PROPOSAL_CANCELLED"].includes(result.error_code)) {
                    blocked.set(id, "PROPOSAL_CLOSED");
                } else if (!reading || result.error_code === "ACCESS_DENIED") {
                    blocked.set(id, "STATUS_REQUIRED");
                }
                return result;
            } catch (error) {
                if (error instanceof ApiError && blocked.get(id) !== "PROPOSAL_CLOSED" &&
                    (error.outcomeUnknown || error.code === "ACCESS_DENIED")) {
                    blocked.set(id, "STATUS_REQUIRED");
                }
                throw error;
            } finally {
                inFlight.delete(id);
            }
        }

        return { has: hasFeature, call };
    },
};

registry.category("services").add("sgs", sgsService);
