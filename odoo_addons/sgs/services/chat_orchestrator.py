"""End-to-end SGS Chat Orchestrator (SGS-21).

Implements the server-side contract defined in docs/architecture.md §20:
- Standardized envelope: status (ok|needs_input|error), data, error_code, message, correlation_id
- Server-side identity & permissions via env.user (never sudo())
- Strict tool whitelist (find_products, get_stock_summary, prepare_transfer_draft)
- Bounded tool-calling loop, graceful AI fallback/timeout handling, secret & traceback scrubbing
- Explicit proposal_id-only confirm/cancel orchestration (Human-in-the-loop)
"""
from __future__ import annotations

import importlib
import logging
import math
import re
import uuid
from typing import Any, Callable

from odoo.exceptions import AccessError, UserError, ValidationError

_logger = logging.getLogger(__name__)

ALLOWED_MVP_TOOLS = frozenset({
    "find_products",
    "get_stock_summary",
    "prepare_transfer_draft",
})

MAX_MESSAGE_LEN = 2000
MAX_QUERY_LEN = 120
MAX_FIND_LIMIT = 20
MAX_HISTORY_TURNS = 10
MAX_TOOL_ROUNDS = 4

_SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"xai-[0-9A-Za-z_\-]{16,}"),
    re.compile(r"sk-[0-9A-Za-z_\-]{16,}"),
    re.compile(r"(?i)bearer\s+[0-9A-Za-z._\-]{12,}"),
    re.compile(r"(?i)(api[_-]?key|password|passwd|secret|token)\s*[:=]\s*\S+"),
    re.compile(r"postgres(?:ql)?://\S+"),
)


class SgsContractError(Exception):
    """Domain/contract error mapped directly to architecture.md §20.8 error codes."""

    def __init__(self, error_code: str, message: str):
        super().__init__(message)
        self.error_code = error_code
        self.user_message = message


def _new_correlation_id() -> str:
    return f"sgs-{uuid.uuid4().hex[:12]}"


def redact_secrets(text: str) -> str:
    cleaned = str(text or "")
    for pat in _SECRET_PATTERNS:
        cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned


def make_envelope(
    status: str,
    *,
    data: Any = None,
    error_code: str | None = None,
    message: str = "",
    correlation_id: str | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "data": data,
        "error_code": error_code,
        "message": message,
        "correlation_id": correlation_id or _new_correlation_id(),
    }


def _is_strict_pos_int(val: Any) -> bool:
    return type(val) is int and val > 0


def _valid_proposal_result(result, action, proposal_id):
    """Accept only a matching SGS-18 response. A missing result is not success."""
    if not isinstance(result, dict) or not isinstance(result.get("message", ""), str):
        return False
    data = result.get("data")
    if result.get("status") == "error":
        code = result.get("error_code")
        return data is None and isinstance(code, str) and bool(code.strip())
    if result.get("status") != "ok" or result.get("error_code") is not None:
        return False
    if not isinstance(data, dict) or type(data.get("proposal_id")) is not int or data["proposal_id"] != proposal_id:
        return False
    state = data.get("state")
    if action == "confirm" and state != "succeeded" and not (
        state == "pending" and data.get("review_stock") is True
    ):
        return False
    if action == "cancel" and state != "cancelled":
        return False
    if state == "succeeded":
        return (
            _is_strict_pos_int(data.get("picking_id"))
            and all(isinstance(data.get(k), str) and data[k].strip() for k in ("picking_name", "picking_state"))
            and (action != "confirm" or data["picking_state"] == "draft")
        )
    if state == "pending":
        quantity = data.get("quantity")
        return (
            data.get("action") == "create_draft_transfer" and data.get("confirmation_required") is True
            and all(_is_strict_pos_int(data.get(k)) for k in (
                "product_id", "product_uom_id", "source_warehouse_id", "destination_warehouse_id"))
            and data["source_warehouse_id"] != data["destination_warehouse_id"]
            and type(quantity) in (int, float) and math.isfinite(quantity) and quantity > 0
            and all(isinstance(data.get(k), str) and data[k].strip() for k in (
                "product_name", "product_uom_name", "source_warehouse_name", "destination_warehouse_name", "expires_at"))
        )
    if state == "failed":
        return data.get("failure_code") in ("BUSINESS_CONDITION_CHANGED", "OPERATION_FAILED")
    return state in ("processing", "expired", "cancelled")


def _validate_tool_arguments(tool_name: str, args: Any) -> dict[str, Any]:
    """Validate & whitelist exact tool parameters per architecture.md §20.1, §20.3-20.5."""
    if tool_name not in ALLOWED_MVP_TOOLS:
        raise SgsContractError(
            "UNSUPPORTED_SCOPE",
            "Công cụ được yêu cầu không nằm trong phạm vi MVP được phép.",
        )
    if not isinstance(args, dict):
        raise SgsContractError("INVALID_INPUT", "Tham số công cụ không đúng định dạng JSON object.")

    if tool_name == "find_products":
        allowed_keys = {"query", "limit"}
        if set(args.keys()) - allowed_keys:
            raise SgsContractError("INVALID_INPUT", "Tham số thừa không hợp lệ cho find_products.")
        query = args.get("query")
        if not isinstance(query, str) or not query.strip():
            raise SgsContractError("INVALID_INPUT", "Vui lòng nhập từ khóa hoặc mã sản phẩm cần tìm.")
        q_clean = query.strip()
        if len(q_clean) > MAX_QUERY_LEN:
            raise SgsContractError("INVALID_INPUT", f"Từ khóa tìm kiếm quá dài (tối đa {MAX_QUERY_LEN} ký tự).")
        clean: dict[str, Any] = {"query": q_clean}
        if "limit" in args and args["limit"] is not None:
            limit = args["limit"]
            if not _is_strict_pos_int(limit) or limit > MAX_FIND_LIMIT:
                raise SgsContractError(
                    "INVALID_INPUT",
                    f"Tham số limit phải là số nguyên dương từ 1 đến {MAX_FIND_LIMIT}.",
                )
            clean["limit"] = limit
        return clean

    if tool_name == "get_stock_summary":
        allowed_keys = {"product_id", "warehouse_id"}
        if set(args.keys()) - allowed_keys:
            raise SgsContractError("INVALID_INPUT", "Tham số thừa không hợp lệ cho get_stock_summary.")
        pid = args.get("product_id")
        wid = args.get("warehouse_id")
        if not (_is_strict_pos_int(pid) and _is_strict_pos_int(wid)):
            raise SgsContractError("INVALID_INPUT", "product_id và warehouse_id phải là số nguyên dương.")
        return {"product_id": pid, "warehouse_id": wid}

    # prepare_transfer_draft
    allowed_keys = {"product_id", "source_warehouse_id", "destination_warehouse_id", "quantity"}
    if set(args.keys()) - allowed_keys:
        raise SgsContractError("INVALID_INPUT", "Tham số không được phép trong prepare_transfer_draft.")
    pid = args.get("product_id")
    src = args.get("source_warehouse_id")
    dst = args.get("destination_warehouse_id")
    qty = args.get("quantity")
    if not (_is_strict_pos_int(pid) and _is_strict_pos_int(src) and _is_strict_pos_int(dst)):
        raise SgsContractError("INVALID_INPUT", "ID sản phẩm, kho nguồn và kho đích phải là số nguyên dương.")
    if src == dst:
        raise SgsContractError("INVALID_INPUT", "Kho nguồn và kho đích không được trùng nhau.")
    if isinstance(qty, bool) or not isinstance(qty, (int, float)) or not math.isfinite(qty) or qty <= 0:
        raise SgsContractError("INVALID_INPUT", "Số lượng điều chuyển phải là số dương hợp lệ.")
    return {
        "product_id": pid,
        "source_warehouse_id": src,
        "destination_warehouse_id": dst,
        "quantity": float(qty),
    }


def _sanitize_history(history: Any) -> list[dict[str, str]]:
    """Keep only recent user/assistant turns; strip any client-injected system/tool roles."""
    if not isinstance(history, list):
        return []
    safe_turns: list[dict[str, str]] = []
    for item in history:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        text = content.strip()
        if not text:
            continue
        safe_turns.append({"role": role, "content": text[:MAX_MESSAGE_LEN]})
    return safe_turns[-MAX_HISTORY_TURNS:]


def _resolve_default_ai_adapter(env):
    """Discover SGS-16 AIAdapter when merged into odoo_addons/sgs/services/ai_adapter.py."""
    try:
        mod = importlib.import_module("odoo.addons.sgs.services.ai_adapter")
    except ModuleNotFoundError:
        return None
    for attr in ("get_ai_adapter", "AIAdapter"):
        obj = getattr(mod, attr, None)
        if callable(obj):
            return obj(env) if attr == "get_ai_adapter" else obj()
    return None


def _resolve_default_tool_dispatcher(env):
    """Discover SGS-16/18/19 tool_registry when merged into odoo_addons/sgs/services/tool_registry.py."""
    try:
        mod = importlib.import_module("odoo.addons.sgs.services.tool_registry")
    except ModuleNotFoundError:
        return None
    if hasattr(mod, "execute_tool"):
        return lambda tool_name, clean_args, correlation_id: mod.execute_tool(
            env, tool_name, clean_args, correlation_id=correlation_id
        )
    if hasattr(mod, "ToolRegistry"):
        reg = mod.ToolRegistry(env)
        return lambda tool_name, clean_args, correlation_id: reg.execute(
            tool_name, clean_args, correlation_id=correlation_id
        )
    return None


class ChatOrchestrator:
    """Coordinates Chat Controller <-> AIAdapter <-> 3 MVP Tools <-> Confirm/Cancel API."""

    def __init__(
        self,
        env,
        *,
        ai_adapter: Any = None,
        tool_dispatcher: Callable[[str, dict[str, Any], str], dict[str, Any]] | None = None,
        proposal_service: Any = None,
    ):
        self.env = env
        self.ai_adapter = ai_adapter
        self.tool_dispatcher = tool_dispatcher
        self.proposal_service = proposal_service

    def _ensure_chat_access(self) -> None:
        self.env.user._sgs_check_chat_access()

    def _allowed_tools_for_user(self) -> list[str]:
        """Expose only tools permitted for the current user's SGS role (ai_research.md §4, architecture.md §18.8)."""
        tools = ["find_products", "get_stock_summary"]
        if self.env.user.has_group("sgs.group_sgs_transfer_approver"):
            tools.append("prepare_transfer_draft")
        return sorted(tools)

    def _get_adapter(self):
        if self.ai_adapter is not None:
            return self.ai_adapter
        adapter = _resolve_default_ai_adapter(self.env)
        if adapter is None:
            raise SgsContractError(
                "AI_UNAVAILABLE",
                "Dịch vụ AI hiện chưa sẵn sàng. Vui lòng thử lại sau hoặc thao tác trực tiếp trên Odoo.",
            )
        return adapter

    def _dispatch_tool(self, tool_name: str, raw_args: Any, correlation_id: str) -> dict[str, Any]:
        clean_args = _validate_tool_arguments(tool_name, raw_args)
        # Defense-in-depth server-side permission checks before calling any tool (SRS FR-AUTH-002 / TC-SGS-006 / TC-SGS-017)
        if tool_name == "get_stock_summary":
            self.env.user._sgs_check_warehouse_access(clean_args["warehouse_id"])
        elif tool_name == "prepare_transfer_draft":
            self.env.user._sgs_check_transfer_access(
                clean_args["source_warehouse_id"],
                clean_args["destination_warehouse_id"],
            )

        dispatcher = self.tool_dispatcher or _resolve_default_tool_dispatcher(self.env)
        if dispatcher is None:
            raise SgsContractError(
                "OPERATION_FAILED",
                "Công cụ nghiệp vụ SGS chưa được kích hoạt đầy đủ trên máy chủ.",
            )
        result = dispatcher(tool_name, clean_args, correlation_id)
        if not isinstance(result, dict) or result.get("status") not in ("ok", "needs_input", "error"):
            raise SgsContractError(
                "OPERATION_FAILED",
                "Phản hồi công cụ nội bộ không hợp lệ.",
            )
        return result

    def handle_chat_message(
        self,
        message: Any,
        history: Any = None,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        cid = correlation_id or _new_correlation_id()
        try:
            self._ensure_chat_access()
        except AccessError:
            _logger.warning("SGS chat access denied user_id=%s cid=%s", self.env.user.id, cid)
            return make_envelope(
                "error",
                error_code="ACCESS_DENIED",
                message="Bạn không có quyền sử dụng Trợ lý AI SGS.",
                correlation_id=cid,
            )

        if not isinstance(message, str) or not message.strip():
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message="Vui lòng nhập nội dung câu hỏi hoặc yêu cầu.",
                correlation_id=cid,
            )
        user_msg = message.strip()
        if len(user_msg) > MAX_MESSAGE_LEN:
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message=f"Nội dung tin nhắn quá dài (tối đa {MAX_MESSAGE_LEN} ký tự).",
                correlation_id=cid,
            )

        messages = _sanitize_history(history) + [{"role": "user", "content": user_msg}]
        tool_traces: list[dict[str, Any]] = []
        latest_proposal: dict[str, Any] | None = None

        try:
            adapter = self._get_adapter()
            for round_idx in range(MAX_TOOL_ROUNDS + 1):
                try:
                    ai_resp = adapter.chat(
                        messages=messages,
                        allowed_tools=self._allowed_tools_for_user(),
                        correlation_id=cid,
                    )
                except SgsContractError:
                    raise
                except Exception as exc:  # noqa: BLE001
                    _logger.warning(
                        "SGS AI adapter failure cid=%s user=%s err=%s",
                        cid,
                        self.env.user.id,
                        redact_secrets(str(exc))[:240],
                    )
                    raise SgsContractError(
                        "AI_UNAVAILABLE",
                        "Trợ lý AI tạm thời gián đoạn hoặc quá thời gian phản hồi. Dữ liệu Odoo không bị ảnh hưởng; vui lòng thử lại sau.",
                    ) from exc

                if not isinstance(ai_resp, dict):
                    raise SgsContractError(
                        "AI_UNAVAILABLE",
                        "Phản hồi từ dịch vụ AI không đúng cấu trúc. Vui lòng diễn đạt lại yêu cầu.",
                    )

                tool_calls = ai_resp.get("tool_calls") or []
                reply_text = str(ai_resp.get("reply") or ai_resp.get("content") or "").strip()

                if not tool_calls:
                    if not reply_text and not latest_proposal:
                        raise SgsContractError(
                            "AI_UNAVAILABLE",
                            "Trợ lý AI chưa đưa ra được câu trả lời phù hợp. Vui lòng thử lại.",
                        )
                    payload_data: dict[str, Any] = {
                        "reply": reply_text,
                        "tools_used": [t["tool"] for t in tool_traces],
                    }
                    if latest_proposal is not None:
                        payload_data["proposal"] = latest_proposal
                        if latest_proposal.get("previous"):
                            payload_data["reply"] = "Đã có phiếu tương tự. Bạn có thể mở lại hoặc xác nhận tạo thêm."
                    return make_envelope(
                        "ok",
                        data=payload_data,
                        message="Hoàn tất xử lý yêu cầu.",
                        correlation_id=cid,
                    )

                if round_idx >= MAX_TOOL_ROUNDS:
                    raise SgsContractError(
                        "AI_UNAVAILABLE",
                        "Yêu cầu vượt quá số bước xử lý tự động cho phép. Vui lòng chia nhỏ câu hỏi.",
                    )

                if not isinstance(tool_calls, list):
                    raise SgsContractError(
                        "AI_UNAVAILABLE",
                        "Định dạng lời gọi công cụ từ AI không hợp lệ.",
                    )

                for call in tool_calls:
                    if not isinstance(call, dict):
                        raise SgsContractError("AI_UNAVAILABLE", "Cấu trúc tool call không hợp lệ.")
                    tool_name = str(call.get("name") or "").strip()
                    raw_args = call.get("arguments")
                    tool_res = self._dispatch_tool(tool_name, raw_args, cid)
                    tool_traces.append({"tool": tool_name, "status": tool_res["status"]})

                    if tool_res["status"] == "needs_input":
                        return make_envelope(
                            "needs_input",
                            data=tool_res.get("data"),
                            message=str(tool_res.get("message") or "Vui lòng cung cấp thêm thông tin để tiếp tục."),
                            correlation_id=cid,
                        )
                    if tool_res["status"] == "error":
                        return make_envelope(
                            "error",
                            error_code=tool_res.get("error_code") or "OPERATION_FAILED",
                            message=str(tool_res.get("message") or "Không thể thực hiện yêu cầu."),
                            correlation_id=cid,
                        )

                    if tool_name == "prepare_transfer_draft" and isinstance(tool_res.get("data"), dict):
                        latest_proposal = dict(tool_res["data"])
                        latest_proposal["confirmation_required"] = True

                    messages.append(
                        {
                            "role": "tool",
                            "name": tool_name,
                            "content": tool_res,
                        }
                    )

            raise SgsContractError("AI_UNAVAILABLE", "Không thể hoàn tất phản hồi AI.")

        except SgsContractError as exc:
            _logger.info(
                "SGS chat contract response cid=%s user=%s code=%s",
                cid,
                self.env.user.id,
                exc.error_code,
            )
            return make_envelope(
                "error",
                error_code=exc.error_code,
                message=exc.user_message,
                correlation_id=cid,
            )
        except AccessError:
            return make_envelope(
                "error",
                error_code="ACCESS_DENIED",
                message="Bạn không có quyền truy cập dữ liệu hoặc kho được yêu cầu.",
                correlation_id=cid,
            )
        except Exception as exc:  # noqa: BLE001
            _logger.error(
                "SGS chat unexpected error cid=%s user=%s err=%s",
                cid,
                self.env.user.id,
                redact_secrets(str(exc))[:240],
            )
            return make_envelope(
                "error",
                error_code="OPERATION_FAILED",
                message="Đã xảy ra lỗi hệ thống khi xử lý yêu cầu. Vui lòng thử lại sau.",
                correlation_id=cid,
            )

    def _call_proposal_action(self, action: str, proposal_id: Any, correlation_id: str | None = None) -> dict[str, Any]:
        cid = correlation_id or _new_correlation_id()
        try:
            self._ensure_chat_access()
            if action == "confirm" and not self.env.user.has_group("sgs.group_sgs_transfer_approver"):
                raise AccessError(self.env._("Transfer approval access denied."))
        except AccessError:
            return make_envelope(
                "error",
                error_code="ACCESS_DENIED",
                message="Bạn không có quyền thao tác với đề xuất SGS.",
                correlation_id=cid,
            )

        if not _is_strict_pos_int(proposal_id):
            return make_envelope(
                "error",
                error_code="INVALID_INPUT",
                message="Mã đề xuất (proposal_id) phải là số nguyên dương.",
                correlation_id=cid,
            )

        try:
            service = self.proposal_service
            if service is None:
                if "sgs.transfer.proposal" not in self.env:
                    raise SgsContractError(
                        "OPERATION_FAILED",
                        "Model sgs.transfer.proposal chưa được cài đặt (đang chờ tích hợp SGS-18).",
                    )
                service = self.env["sgs.transfer.proposal"]

            method_candidates = {
                "confirm": ("sgs_confirm_proposal", "action_confirm_proposal"),
                "cancel": ("sgs_cancel_proposal", "action_cancel_proposal"),
                "status": ("sgs_get_proposal_status", "get_proposal_status"),
            }[action]
            fn = None
            for cand in method_candidates:
                attr = getattr(service, cand, None)
                if callable(attr):
                    fn = attr
                    break
            if not callable(fn):
                raise SgsContractError("OPERATION_FAILED", "Hàm xử lý đề xuất chưa sẵn sàng trên máy chủ.")

            with self.env.cr.savepoint():
                result = fn(proposal_id)
                if not _valid_proposal_result(result, action, proposal_id):
                    raise SgsContractError("OPERATION_FAILED", "Không thể xác minh kết quả đề xuất.")
                return make_envelope(
                    result["status"],
                    data=result.get("data"),
                    error_code=result.get("error_code"),
                    message=result.get("message", ""),
                    correlation_id=cid,
                )
        except SgsContractError as exc:
            return make_envelope(
                "error",
                error_code=exc.error_code,
                message=exc.user_message,
                correlation_id=cid,
            )
        except AccessError:
            return make_envelope(
                "error",
                error_code="ACCESS_DENIED",
                message="Bạn không đủ quyền xác nhận hoặc hủy đề xuất này.",
                correlation_id=cid,
            )
        except (ValidationError, UserError) as exc:
            return make_envelope(
                "error",
                error_code="BUSINESS_CONDITION_CHANGED",
                message=redact_secrets(str(exc))[:240],
                correlation_id=cid,
            )
        except Exception as exc:  # noqa: BLE001
            _logger.error(
                "SGS proposal %s failed cid=%s pid=%s err=%s",
                action,
                cid,
                proposal_id,
                redact_secrets(str(exc))[:240],
            )
            return make_envelope(
                "error",
                error_code="OPERATION_FAILED",
                message="Không thể hoàn tất thao tác trên đề xuất. Vui lòng kiểm tra trạng thái đề xuất.",
                correlation_id=cid,
            )

    def confirm_proposal(self, proposal_id: Any, correlation_id: str | None = None) -> dict[str, Any]:
        return self._call_proposal_action("confirm", proposal_id, correlation_id=correlation_id)

    def cancel_proposal(self, proposal_id: Any, correlation_id: str | None = None) -> dict[str, Any]:
        return self._call_proposal_action("cancel", proposal_id, correlation_id=correlation_id)

    def get_proposal_status(self, proposal_id: Any, correlation_id: str | None = None) -> dict[str, Any]:
        return self._call_proposal_action("status", proposal_id, correlation_id=correlation_id)
