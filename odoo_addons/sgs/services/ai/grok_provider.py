"""Opt-in xAI Responses fallback. Rebuild tool turns without Gemini metadata."""
import json


def request(model, key, prompt, turns, tools):
    items = [{"role": "system", "content": prompt}]
    for turn in turns:
        if turn["role"] == "tool":
            call = turn["call"]
            cid = call["id"] if "native" not in call else f"sgs_{len(items)}"
            items.append({"type": "function_call", "name": call["name"], "call_id": cid,
                          "arguments": json.dumps(call["arguments"], allow_nan=False)})
            items.append({"type": "function_call_output", "call_id": cid,
                          "output": json.dumps(turn["data"], allow_nan=False)})
        else:
            items.append(turn)
    return (
        "https://api.x.ai/v1/responses", {"Authorization": f"Bearer {key}"},
        {"model": model, "input": items, "store": False, "parallel_tool_calls": False,
         "tools": [{"type": "function", **tool} for tool in tools]},
    )


def decode(payload):
    if payload["status"] != "completed":
        raise ValueError("Incomplete response")
    items = payload["output"]
    calls = [obj for obj in items if obj["type"] == "function_call"]
    if calls:
        call, = calls
        if not isinstance(call["call_id"], str) or not call["call_id"]:
            raise ValueError("Missing call id")
        return {"name": call["name"], "arguments": json.loads(call["arguments"]),
                "id": call["call_id"]}
    return {"reply": "".join(
        part["text"] for obj in items if obj["type"] == "message"
        for part in obj["content"] if part["type"] == "output_text"
    )}
