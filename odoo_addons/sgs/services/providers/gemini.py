"""Google Gemini provider adapter (AI Studio Free Tier generateContent endpoint)."""
from ..ai.gemini_provider import decode, request

PROVIDER_NAME = "gemini"
DEFAULT_MODEL = "gemini-2.5-flash"
ENDPOINT_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

__all__ = ("DEFAULT_MODEL", "ENDPOINT_TEMPLATE", "PROVIDER_NAME", "decode", "request")
