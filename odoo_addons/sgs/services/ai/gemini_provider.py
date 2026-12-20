"""Gemini generateContent. Preserve signed function calls within one request."""


def request(model, key, prompt, turns, tools):
    contents = []
    for turn in turns:
        if turn["role"] == "tool":
            call = turn["call"]
            contents.append(call["native"])
            result = {"name": call["name"], "response": {"result": turn["data"]}}
            if call.get("id"):
                result["id"] = call["id"]
            contents.append({"role": "user", "parts": [{"functionResponse": result}]})
        else:
            role = "model" if turn["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": turn["content"]}]})
    return (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {"x-goog-api-key": key},
        {"systemInstruction": {"parts": [{"text": prompt}]}, "contents": contents,
         "tools": [{"functionDeclarations": tools}]},
    )


def decode(payload):
    candidate, = payload["candidates"]
    if candidate.get("finishReason") != "STOP":
        raise ValueError("Incomplete candidate")
    content = candidate["content"]
    parts = content["parts"]
    calls = [part["functionCall"] for part in parts if "functionCall" in part]
    if calls:
        call, = calls
        args = call.get("args", {})
        if not isinstance(args, dict):
            raise ValueError("Invalid functionCall args")
        return {"name": call["name"], "arguments": args, "id": call.get("id"),
                "native": content}
    return {"reply": "".join(p.get("text", "") for p in parts if not p.get("thought"))}
