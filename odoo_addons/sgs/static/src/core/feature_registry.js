/** @odoo-module **/

import { registry } from "@web/core/registry";

// UI operations only. AI tools and permissions are managed on the server.
const features = registry.category("sgs.features");
const KEY = /^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$/;
const ROUTE = /^\/sgs\/[a-z][a-z0-9_]*(?:\/[a-z][a-z0-9_]*)*$/;

export class FeatureError extends Error {
    constructor(code) {
        super(code);
        this.code = code;
    }
}

function validKey(key) {
    return typeof key === "string" && KEY.test(key);
}

export function registerFeature(definition) {
    const { key, route, operation, contract } = definition ?? {};
    if (!validKey(key) || typeof route !== "string" || !ROUTE.test(route) ||
        !["read", "write"].includes(operation) ||
        typeof contract?.validateInput !== "function" ||
        typeof contract?.validateOutput !== "function") {
        throw new FeatureError("INVALID_FEATURE");
    }
    if (features.contains(key)) {
        throw new FeatureError("DUPLICATE_FEATURE");
    }

    // Store only the supported properties. Never pass caller options to add().
    const validators = Object.freeze({
        validateInput: contract.validateInput,
        validateOutput: contract.validateOutput,
    });
    features.add(key, Object.freeze({ key, route, operation, contract: validators }));
}

export function hasFeature(key) {
    return validKey(key) && features.contains(key);
}

export function getFeature(key) {
    if (!hasFeature(key)) {
        throw new FeatureError("FEATURE_UNAVAILABLE");
    }
    return features.get(key);
}
