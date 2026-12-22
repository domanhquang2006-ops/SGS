import os
import sys
from importlib.util import find_spec

from odoo import models
from odoo.exceptions import AccessError


def _chat_api_ready(env):
    # Capability hint only. Every RPC still checks the authenticated user.
    if os.getenv("SGS_CHAT_API_ENABLED") != "1":
        return False
    if "sgs.transfer.proposal" not in env:
        return False
    if "odoo.addons.sgs.controllers.chat_controller" not in sys.modules:
        return False
    try:
        env.user._sgs_check_chat_access()
        from ..services.ai_adapter import is_configured
        return is_configured() and all(find_spec("odoo.addons.sgs.services." + name) is not None
                   for name in ("ai_adapter", "tool_registry"))
    except (AccessError, ImportError, ValueError):
        return False


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        info["sgs_chat_api_ready"] = _chat_api_ready(self.env)
        info["sgs_chat_demo"] = info["sgs_chat_api_ready"] and os.getenv("SGS_AI_MODE") == "demo"
        info["sgs_can_transfer"] = info["sgs_chat_api_ready"] and self.env.user.has_group(
            "sgs.group_sgs_transfer_approver"
        )
        return info
