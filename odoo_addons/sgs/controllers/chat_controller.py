"""Odoo 19 JSON-RPC Controller for SGS AI Chat & Proposal Confirmation (SGS-21)."""
from __future__ import annotations

import os

from odoo import http
from odoo.http import request

from ..services.chat_orchestrator import ChatOrchestrator, make_envelope


class SgsChatController(http.Controller):
    @http.route("/sgs/chat/send", type="jsonrpc", auth="user", methods=["POST"])
    def chat_send(self, message=None, history=None, expected_mode=None, **extra):
        if extra:
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message="Yêu cầu chứa tham số không được phép.",
            )
        # Never forward an old tab's history after a change of provider mode.
        if expected_mode not in ("demo", "live") or expected_mode != os.getenv("SGS_AI_MODE"):
            return make_envelope(
                "error", error_code="CHAT_MODE_CHANGED",
                message="Chế độ Chat đã thay đổi. Hãy tải lại trang.",
            )
        orchestrator = ChatOrchestrator(request.env)
        return orchestrator.handle_chat_message(message=message, history=history)

    @http.route("/sgs/proposal/confirm", type="jsonrpc", auth="user", methods=["POST"])
    def proposal_confirm(self, proposal_id=None, **extra):
        # architecture.md §20.6: only accept proposal_id; reject arbitrary overrides
        if extra:
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message="Chỉ được gửi proposal_id khi xác nhận đề xuất.",
            )
        orchestrator = ChatOrchestrator(request.env)
        return orchestrator.confirm_proposal(proposal_id=proposal_id)

    @http.route("/sgs/proposal/cancel", type="jsonrpc", auth="user", methods=["POST"])
    def proposal_cancel(self, proposal_id=None, **extra):
        if extra:
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message="Chỉ được gửi proposal_id khi hủy đề xuất.",
            )
        orchestrator = ChatOrchestrator(request.env)
        return orchestrator.cancel_proposal(proposal_id=proposal_id)

    @http.route("/sgs/proposal/status", type="jsonrpc", auth="user", methods=["POST"])
    def proposal_status(self, proposal_id=None, **extra):
        # architecture.md §20.7 / TC-SGS-020: read-only status recovery after lost response
        if extra:
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message="Chỉ được gửi proposal_id khi tra cứu trạng thái đề xuất.",
            )
        orchestrator = ChatOrchestrator(request.env)
        return orchestrator.get_proposal_status(proposal_id=proposal_id)
