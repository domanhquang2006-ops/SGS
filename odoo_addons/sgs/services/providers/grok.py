"""xAI Grok provider adapter (Responses API fallback endpoint)."""
from ..ai.grok_provider import decode, request

PROVIDER_NAME = "grok"
DEFAULT_MODEL = "grok-3-mini"
ENDPOINT = "https://api.x.ai/v1/responses"

__all__ = ("DEFAULT_MODEL", "ENDPOINT", "PROVIDER_NAME", "decode", "request")
