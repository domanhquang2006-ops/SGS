import logging
from uuid import uuid4

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request

from ..services.inventory_service import product_domain, warehouse_totals

_logger = logging.getLogger(__name__)


class SgsDashboard(http.Controller):
    @http.route("/sgs/home/summary", type="jsonrpc", auth="user", methods=["POST"])
    def summary(self, **extra):
        return self._response(request.env, extra)

    def _response(self, env, extra):
        trace = uuid4().hex
        data, error = None, None
        try:
            env.user._sgs_check_chat_access()
            identifiers = extra.get("include_identifiers", False)
            if set(extra) - {"include_identifiers"} or type(identifiers) is not bool:
                error = "INVALID_INPUT"
            else:
                data = self._summary(env, identifiers)
        except AccessError:
            error = "ACCESS_DENIED"
        if error:
            _logger.info("SGS dashboard %s %s", trace, error)
        return {
            "status": "error" if error else "ok", "data": data,
            "error_code": error, "message": "", "correlation_id": trace,
        }

    def _summary(self, env, identifiers=False):
        user = env.user
        company = env.company.id
        warehouses = env["stock.warehouse"].search([
            ("id", "in", user.allowed_warehouse_ids.ids),
            ("company_id", "=", company), ("active", "=", True),
        ], order="name, id")
        if not warehouses:
            return {"warehouses": [], "products": []}

        products = env["product.product"].search(product_domain(env) + [
            ("default_code", "=like", "SKU-%"),
            ("uom_id", "=", env.ref("uom.product_uom_unit").id),
        ], order="default_code, id")
        stocks = {p.id: {} for p in products}
        for warehouse in warehouses:
            for pid, amounts in warehouse_totals(env, warehouse.id, products).items():
                stocks[pid][str(warehouse.id)] = amounts
        return {
            "warehouses": [{"id": w.id, "name": w.name, **({"code": w.code} if identifiers else {})}
                           for w in warehouses],
            "products": [{
                "id": p.id, "sku": p.default_code,
                "name": p.with_context(display_default_code=False).display_name,
                "stock": stocks[p.id],
                **({"barcode": p.barcode or ""} if identifiers else {}),
            } for p in products],
        }
