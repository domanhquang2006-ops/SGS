import logging
from uuid import uuid4

from odoo import http
from odoo.exceptions import AccessError, UserError
from odoo.http import request

from ..services.barcode_service import ScanError, open_document, scan_barcode

_logger = logging.getLogger(__name__)


class SgsBarcode(http.Controller):
    @http.route("/sgs/barcode/open", type="jsonrpc", auth="user", methods=["POST"])
    def open(self, scope=None, reference=None, **extra):
        return self._response(request.env, extra, open_document, scope, reference)

    @http.route("/sgs/barcode/scan", type="jsonrpc", auth="user", methods=["POST"])
    def scan(self, scope=None, id=None, barcode=None, **extra):
        return self._response(request.env, extra, scan_barcode, scope, id, barcode)

    def _response(self, env, extra, action, *args):
        trace = uuid4().hex
        data, error = None, None
        try:
            if extra:
                raise ScanError("INVALID_INPUT")
            # Odoo retries the whole request when two scans update the same line.
            with env.cr.savepoint():
                data = action(env, *args)
        except ScanError as exc:
            error = exc.code
        except AccessError:
            error = "ACCESS_DENIED"
        except UserError:
            error = "BUSINESS_CONDITION_CHANGED"
        if error:
            _logger.info("SGS barcode %s %s", trace, error)
        return {
            "status": "error" if error else "ok", "data": data,
            "error_code": error, "message": "", "correlation_id": trace,
        }
