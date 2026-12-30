from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ResUsers(models.Model):
    _inherit = "res.users"

    allowed_warehouse_ids = fields.Many2many(
        "stock.warehouse",
        "sgs_user_warehouse_rel",
        "user_id",
        "warehouse_id",
        string="Allowed Warehouses",
        groups="base.group_user",
        copy=False,
    )

    def _has_field_access(self, field, operation):
        allowed = super()._has_field_access(field, operation)

        if not allowed:
            return False

        if field.name != "allowed_warehouse_ids":
            return allowed

        if operation != "write":
            return allowed

        return self.env.user.has_group(
            "base.group_erp_manager"
        )

    def _sgs_validate_warehouse_commands(self, vals):
        key = "allowed_warehouse_ids"
        if key not in vals:
            return

        self._check_field_access(self._fields[key], "write")
        commands = vals[key]
        if commands is False:
            return

        invalid = self.env._("Invalid warehouse assignment.")
        if not isinstance(commands, (list, tuple)):
            raise ValidationError(invalid)

        requested = set()
        for command in commands:
            match command:
                case (
                    (fields.Command.LINK | fields.Command.UNLINK, wid)
                    | (fields.Command.LINK | fields.Command.UNLINK, wid, 0)
                ):
                    ids = [wid]
                case (fields.Command.SET, 0, list() | tuple()):
                    ids = command[2]
                case (fields.Command.CLEAR, 0, 0):
                    continue
                case _:
                    raise ValidationError(invalid)

            if any(type(wid) is not int or wid <= 0 for wid in ids):
                raise ValidationError(invalid)
            requested.update(ids)

        if requested:
            warehouses = self.env["stock.warehouse"].with_context(active_test=False)
            visible = warehouses.search([("id", "in", list(requested))])
            if set(visible.ids) != requested:
                raise AccessError(self.env._("Warehouse access denied."))

    def _prepare_create_values(self, vals_list):
        prepared = super()._prepare_create_values(vals_list)
        for vals in prepared:
            self._sgs_validate_warehouse_commands(vals)
        return prepared

    def write(self, vals):
        self._sgs_validate_warehouse_commands(vals)
        result = super().write(vals)
        if "allowed_warehouse_ids" in vals:
            # ir.rule caches domains containing the previous assignment.
            self.env.registry.clear_cache()
        return result

    @api.constrains("group_ids")
    def _check_sgs_roles(self):
        roles = self.env.ref("sgs.privilege_sgs_role", raise_if_not_found=False)
        if roles:
            for user in self:
                groups = user.all_group_ids
                if (groups & (self.env.ref("sgs.group_sgs_sales") | self.env.ref("sgs.group_sgs_warehouse"))
                        and groups & (self.env.ref("sgs.group_sgs_cost_viewer") | self.env.ref("purchase.group_purchase_user")
                                      | self.env.ref("stock.group_stock_manager") | self.env.ref("base.group_erp_manager"))):
                    raise ValidationError(self.env._("Vai trò Kho/Bán hàng không được kiêm quyền quản trị hoặc giá vốn."))
                if len(user.all_group_ids.filtered(lambda group: group.privilege_id == roles)) > 1:
                    raise ValidationError(self.env._("Chỉ chọn một vai trò SGS cho mỗi tài khoản."))

    def _sgs_visible_warehouses(self):
        """Sales can compare active warehouses in the current company."""
        self._sgs_check_chat_access()
        domain = [("company_id", "=", self.env.company.id), ("active", "=", True)]
        if not self.env.user.has_group("sgs.group_sgs_sales"):
            domain.append(("id", "in", self.env.user.allowed_warehouse_ids.ids))
        return self.env["stock.warehouse"].search(domain, order="name, id")

    @api.constrains("allowed_warehouse_ids", "company_ids")
    def _check_sgs_warehouse_assignment(self):
        for user in self:
            warehouses = user.with_context(
                active_test=False
            ).allowed_warehouse_ids

            for warehouse in warehouses:
                if not warehouse.active:
                    raise ValidationError(
                        self.env._(
                            "Archived warehouses cannot be assigned."
                        )
                    )

                if warehouse.company_id not in user.company_ids:
                    raise ValidationError(
                        self.env._(
                            "The warehouse must belong to one of "
                            "the user's allowed companies."
                        )
                    )

    def _sgs_check_chat_access(self):
        user = self.env.user
        if not (user.has_group("base.group_user")
                and user.has_group("sgs.group_sgs_chat_user")):
            raise AccessError(self.env._("SGS chat access denied."))

    def _sgs_check_warehouse_access(self, warehouse_id):
        self._sgs_check_chat_access()
        user = self.env.user
        if type(warehouse_id) is not int or warehouse_id <= 0:
            raise AccessError(self.env._("Warehouse access denied."))

        warehouse = self._sgs_visible_warehouses().filtered(lambda wh: wh.id == warehouse_id)
        if not warehouse:
            raise AccessError(self.env._("Warehouse access denied."))
        return warehouse

    def _sgs_check_transfer_access(self, source_warehouse_id, destination_warehouse_id):
        self._sgs_check_chat_access()
        if not self.env.user.has_groups(
            "sgs.group_sgs_transfer_approver,!sgs.group_sgs_warehouse,"
            "!sgs.group_sgs_sales,!sgs.group_sgs_purchase"
        ):
            raise AccessError(self.env._("Transfer approval access denied."))
        return (
            self._sgs_check_warehouse_access(source_warehouse_id),
            self._sgs_check_warehouse_access(destination_warehouse_id),
        )
