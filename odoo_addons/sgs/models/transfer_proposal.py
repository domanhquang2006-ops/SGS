from datetime import timedelta
from math import isfinite

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class TransferProposal(models.Model):
    """Keep the authenticated user's requested transfer and its single outcome."""

    _name = "sgs.transfer.proposal"
    _description = "SGS Transfer Proposal"
    _rec_name = "product_id"
    _check_company_auto = True

    def _default_expires_at(self):
        return fields.Datetime.now() + timedelta(minutes=10)

    user_id = fields.Many2one(
        "res.users", required=True, readonly=True, index=True,
        default=lambda self: self.env.user, ondelete="restrict",
    )
    company_id = fields.Many2one(
        "res.company", required=True, readonly=True, index=True,
        default=lambda self: self.env.company, ondelete="restrict",
    )
    product_id = fields.Many2one(
        "product.product", required=True, readonly=True,
        check_company=True, ondelete="restrict",
    )
    source_warehouse_id = fields.Many2one(
        "stock.warehouse", required=True, readonly=True,
        check_company=True, ondelete="restrict",
    )
    destination_warehouse_id = fields.Many2one(
        "stock.warehouse", required=True, readonly=True,
        check_company=True, ondelete="restrict",
    )
    quantity = fields.Float(required=True, readonly=True)
    product_uom_id = fields.Many2one(
        "uom.uom", required=True, readonly=True, ondelete="restrict",
    )
    state = fields.Selection(
        [
            ("pending", "Pending"),
            ("processing", "Processing"),
            ("succeeded", "Succeeded"),
            ("cancelled", "Cancelled"),
            ("expired", "Expired"),
            ("failed", "Failed"),
        ],
        required=True, default="pending", readonly=True, copy=False,
    )
    expires_at = fields.Datetime(
        required=True, default=_default_expires_at, readonly=True, copy=False,
    )
    picking_id = fields.Many2one(
        "stock.picking", readonly=True, copy=False,
        check_company=True, ondelete="restrict",
    )
    failure_code = fields.Char(readonly=True, copy=False)
    request_key = fields.Char(readonly=True, copy=False)
    previous_picking_id = fields.Many2one("stock.picking", readonly=True, copy=False,
                                         check_company=True, ondelete="set null")
    reviewed_shortage = fields.Float(readonly=True, copy=False)

    _unique_request = models.Constraint(
        "UNIQUE (request_key)", "This transfer request is already being prepared.",
    )

    _distinct_warehouses = models.Constraint(
        "CHECK (source_warehouse_id <> destination_warehouse_id)",
        "Source and destination warehouses must differ.",
    )
    _positive_quantity = models.Constraint(
        "CHECK (quantity > 0 AND quantity < 'Infinity'::float8)",
        "Quantity must be finite and positive.",
    )
    _consistent_result = models.Constraint(
        "CHECK ((state = 'succeeded') = (picking_id IS NOT NULL))",
        "Only a successful proposal must have a transfer.",
    )
    _unique_picking = models.Constraint(
        "UNIQUE (picking_id)",
        "A transfer can belong to only one proposal.",
    )

    @api.constrains("quantity", "product_id", "product_uom_id")
    def _check_product_quantity(self):
        for proposal in self:
            unit = proposal.product_uom_id
            if unit != proposal.product_id.uom_id:
                raise ValidationError(self.env._("Invalid product unit."))
            qty = proposal.quantity
            if not isfinite(qty) or qty <= 0 or unit.is_zero(qty):
                raise ValidationError(self.env._("Invalid transfer quantity."))

    def _is_expired(self):
        self.ensure_one()
        return fields.Datetime.now() >= self.expires_at

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("Use the SGS proposal workflow."))

    def write(self, vals):
        raise AccessError(self.env._("Direct proposal changes are forbidden."))

    def copy(self, default=None):
        raise AccessError(self.env._("Proposals cannot be copied."))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_module_uninstall(self):
        raise AccessError(self.env._("Proposals cannot be deleted."))

    def _sgs_check_proposal_access(self, operation="read"):
        self.ensure_one()
        if operation not in ("read", "write"):
            raise AccessError(self.env._("Invalid proposal operation."))

        user = self.env.user
        user._sgs_check_chat_access()
        self.check_access(operation)
        if self.user_id != user or self.company_id != self.env.company:
            raise AccessError(self.env._("Proposal access denied."))

        if operation == "write":
            user._sgs_check_transfer_access(
                self.source_warehouse_id.id,
                self.destination_warehouse_id.id,
            )

    @api.model
    def _sgs_create_proposal(
        self, *, product_id, source_warehouse_id, destination_warehouse_id, quantity,
        shortage=0.0,
    ):
        self.check_access("create")
        user = self.env.user
        source, destination = user._sgs_check_transfer_access(
            source_warehouse_id, destination_warehouse_id
        )
        if source == destination:
            raise ValidationError(self.env._("Warehouses must differ."))
        if type(product_id) is not int or product_id <= 0:
            raise ValidationError(self.env._("Invalid product."))
        if type(quantity) not in (int, float) or quantity <= 0:
            raise ValidationError(self.env._("Invalid transfer quantity."))
        try:
            qty = float(quantity)
        except OverflowError:
            raise ValidationError(self.env._("Invalid transfer quantity.")) from None
        if not isfinite(qty):
            raise ValidationError(self.env._("Invalid transfer quantity."))

        company = self.env.company
        product = self.env["product.product"].search([
            ("id", "=", product_id),
            ("active", "=", True),
            ("company_id", "in", [False, company.id]),
            ("type", "=", "consu"),
            ("is_storable", "=", True),
            ("tracking", "=", "none"),
        ], limit=1)
        if not product:
            raise AccessError(self.env._("Product unavailable."))

        domain = [
            ("user_id", "=", user.id), ("company_id", "=", company.id),
            ("product_id", "=", product.id), ("product_uom_id", "=", product.uom_id.id),
            ("source_warehouse_id", "=", source.id),
            ("destination_warehouse_id", "=", destination.id), ("quantity", "=", qty),
        ]
        latest = self.search(domain, order="id desc", limit=1)
        if latest.state == "pending" and not latest._is_expired():
            return latest
        if latest.state == "processing":
            raise ValidationError(self.env._("Đề xuất đang được xử lý. Hãy kiểm tra trạng thái."))

        # One successor per identical request, including simultaneous first requests.
        # Legacy rows have a NULL key. Cancelled/expired attempts start a new generation.
        key = (user.id, company.id, product.id, product.uom_id.id,
               source.id, destination.id, qty, latest.id or 0)
        previous = self.search(domain + [
            ("state", "=", "succeeded"), ("picking_id.state", "!=", "cancel"),
        ], order="id desc", limit=1).picking_id
        if previous:
            previous.check_access("read")
        return super().create([{
            "request_key": ":".join(map(str, key)),
            "previous_picking_id": previous.id,
            "reviewed_shortage": shortage,
            "user_id": user.id,
            "company_id": company.id,
            "product_id": product.id,
            "source_warehouse_id": source.id,
            "destination_warehouse_id": destination.id,
            "quantity": qty,
            "product_uom_id": product.uom_id.id,
            "state": "pending",
            "expires_at": self._default_expires_at(),
            "picking_id": False,
            "failure_code": False,
        }])

    def _sgs_review_shortage(self, shortage):
        """Require another explicit click if the source has lost available stock."""
        self.ensure_one()
        if self.product_uom_id.compare(shortage, self.reviewed_shortage) <= 0:
            return False
        super().write({"reviewed_shortage": shortage})
        return True

    def _sgs_plan_transition(self, event):
        self.ensure_one()
        self._sgs_check_proposal_access("read")
        state = self.state

        if state == "succeeded" and event == "confirm":
            return "reuse_result"
        if state == "cancelled" and event == "cancel":
            return "already_cancelled"
        if state == "pending" and event in ("confirm", "cancel", "replace"):
            if self._is_expired():
                return "expire"
            self._sgs_check_proposal_access("write")
            return event

        if state == "expired":
            return "expired"
        if state == "cancelled":
            return "cancelled"
        return "invalid_state"

    def _sgs_transition(self, target_state, *, picking=None, failure_code=None):
        self.ensure_one()
        self._sgs_check_proposal_access("write")

        transitions = {
            "pending": ("processing", "cancelled", "expired"),
            "processing": ("succeeded", "failed"),
        }
        if target_state not in transitions.get(self.state, ()):
            raise ValidationError(self.env._("Invalid proposal transition."))

        if self.state == "pending":
            expired = self._is_expired()
            if expired != (target_state == "expired"):
                raise ValidationError(self.env._("Invalid proposal expiration."))

        vals = {
            "state": target_state,
            "picking_id": False,
            "failure_code": False,
        }

        if target_state == "succeeded":
            if picking is None or failure_code is not None:
                raise ValidationError(self.env._("Invalid proposal result."))
            if picking._name != "stock.picking" or len(picking) != 1:
                raise ValidationError(self.env._("Invalid transfer."))
            transfer = self.env["stock.picking"].browse(picking.id).exists()
            if not transfer:
                raise ValidationError(self.env._("Transfer unavailable."))
            transfer.check_access("read")
            if transfer.company_id != self.company_id:
                raise ValidationError(self.env._("Invalid transfer company."))
            if transfer.state != "draft" or not transfer.move_ids:
                raise ValidationError(self.env._("Expected a draft transfer."))
            if any(move.state != "draft" for move in transfer.move_ids):
                raise ValidationError(self.env._("Expected draft moves."))
            vals["picking_id"] = transfer.id

        elif target_state == "failed":
            allowed_codes = (
                "BUSINESS_CONDITION_CHANGED",
                "OPERATION_FAILED",
            )
            if picking is not None or failure_code not in allowed_codes:
                raise ValidationError(self.env._("Invalid proposal failure."))
            vals["failure_code"] = failure_code

        elif picking is not None or failure_code is not None:
            raise ValidationError(self.env._("Unexpected proposal result."))

        return super().write(vals)

    def _sgs_expire_if_needed(self):
        self.ensure_one()
        self._sgs_check_proposal_access("read")

        if self.state == "expired":
            return True

        if self.state != "pending" or not self._is_expired():
            return False

        self._sgs_transition("expired")
        return True

    def _sgs_cancel_proposal(self):
        self.ensure_one()
        action = self._sgs_plan_transition("cancel")

        if action == "already_cancelled":
            return "already_cancelled"

        if action == "expire":
            self._sgs_expire_if_needed()
            return "expired"

        if action == "expired":
            return "expired"

        if action != "cancel":
            return "invalid_state"

        self._sgs_transition("cancelled")
        return "cancelled"

    def _sgs_replace_proposal(
        self, *, product_id, source_warehouse_id, destination_warehouse_id, quantity
    ):
        self.ensure_one()
        action = self._sgs_plan_transition("replace")

        if action == "expire":
            self._sgs_expire_if_needed()
            return "expired", None

        if action in ("expired", "cancelled"):
            return action, None

        if action != "replace":
            return "invalid_state", None

        with self.env.cr.savepoint():
            self._sgs_transition("cancelled")
            replacement = self.env[self._name]._sgs_create_proposal(
                product_id=product_id,
                source_warehouse_id=source_warehouse_id,
                destination_warehouse_id=destination_warehouse_id,
                quantity=quantity,
            )

        return "replaced", replacement

    def _sgs_mark_failed(self, *, failure_code):
        self.ensure_one()
        self._sgs_check_proposal_access("read")

        if self.state == "failed":
            return "already_failed", self.failure_code

        if self.state != "processing":
            return "invalid_state", None

        self._sgs_transition(
            "failed",
            failure_code=failure_code,
        )

        return "failed", self.failure_code

    @api.model
    def sgs_confirm_proposal(self, proposal_id):
        return self._sgs_execute("confirm", proposal_id)

    @api.model
    def sgs_cancel_proposal(self, proposal_id):
        return self._sgs_execute("cancel", proposal_id)

    @api.model
    def sgs_get_proposal_status(self, proposal_id):
        return self._sgs_execute("status", proposal_id)

    @api.model
    def _sgs_execute(self, event, proposal_id):
        from ..services.transfer_service import execute_proposal

        # Discard RPC defaults and custom flags before creating stock records.
        clean = self.with_context({}, allowed_company_ids=[self.env.company.id],
                                  lang=self.env.user.lang)
        return execute_proposal(clean.env, event, proposal_id)
