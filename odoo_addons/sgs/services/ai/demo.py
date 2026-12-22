"""Offline training commands. Only language interpretation is simulated."""
import re


def answer(turns, warehouses):
    message = next(t["content"] for t in reversed(turns) if t["role"] == "user")
    query = re.fullmatch(r"tồn (\S+) (\S+)", message, re.I)
    move = re.fullmatch(r"chuyển (\S+) (\d+(?:[.,]\d+)?) (\S+) (\S+)", message, re.I)
    if not query and not move:
        return {"reply": "[Demo] Tồn SKU-STD-01 WHA hoặc Chuyển SKU-STD-01 3 WHA WHB"}
    if turns[-1]["role"] != "tool":
        return {"name": "find_products", "arguments": {"query": (query or move)[1]}}
    last = turns[-1]
    data = last["data"]
    if last["call"]["name"] == "get_stock_summary":
        return {"reply": f"[Demo] Tồn {data['on_hand_qty']:g}, đã giữ {data['reserved_qty']:g}, "
                         f"chưa giữ {data['unreserved_qty']:g} {data['uom_name']}."}
    codes = {code.upper(): wid for code, wid in warehouses.items()}
    product = data[0]["product_id"]
    if query and query[2].upper() in codes:
        return {"name": "get_stock_summary", "arguments": {
            "product_id": product, "warehouse_id": codes[query[2].upper()]}}
    if move and move[3].upper() in codes and move[4].upper() in codes:
        return {"name": "prepare_transfer_draft", "arguments": {
            "product_id": product, "quantity": float(move[2].replace(",", ".")),
            "source_warehouse_id": codes[move[3].upper()],
            "destination_warehouse_id": codes[move[4].upper()]}}
    return {"reply": "[Demo] Kho không khả dụng."}
