"""AI provider registry wrapping the verified codecs under services/ai/."""
from . import gemini, grok

PROVIDERS = {
    "gemini": gemini,
    "grok": grok,
}


def get_provider(name):
    """Return the provider module for `name` or raise KeyError if unknown."""
    return PROVIDERS[name]


__all__ = ("PROVIDERS", "gemini", "get_provider", "grok")
