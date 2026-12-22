"""Keep wire names aligned with chat_orchestrator._validate_tool_arguments."""
from ..chat_orchestrator import MAX_FIND_LIMIT, MAX_QUERY_LEN

_ID = {"type": "integer", "minimum": 1}
_TOOLS = {
    "find_products": ("Find a storable product by SKU, name or barcode.", {
        "query": {"type": "string", "maxLength": MAX_QUERY_LEN},
        "limit": {"type": "integer", "minimum": 1, "maximum": MAX_FIND_LIMIT},
    }),
    "get_stock_summary": ("Read quantities in one permitted warehouse.", {
        "product_id": _ID, "warehouse_id": _ID,
    }),
    "prepare_transfer_draft": ("Propose a transfer for human confirmation only.", {
        "product_id": _ID, "source_warehouse_id": _ID, "destination_warehouse_id": _ID,
        "quantity": {"type": "number", "description": "Positive quantity in the product unit."},
    }),
}


def declarations(allowed_tools):
    return [
        {"name": name, "description": description, "parameters": {
            "type": "object", "properties": fields,
            "required": [field for field in fields if field != "limit"],
        }}
        for name, (description, fields) in _TOOLS.items() if name in allowed_tools
    ]
