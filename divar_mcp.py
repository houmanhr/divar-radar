
import json
import urllib.request

ENDPOINT = "https://divar-mcp.mmdju2.workers.dev/mcp"


def rpc(method, params=None, rid=1):
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": rid,
        "method": method,
        "params": params or {}
    }).encode("utf-8")

    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "divar-radar/1.0"
        },
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read().decode("utf-8")

    data_lines = [
        line[5:].strip()
        for line in raw.splitlines()
        if line.startswith("data:")
    ]

    return json.loads(data_lines[-1] if data_lines else raw)


def search_phones(model, city=None, limit=30):
    rpc("initialize", {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {
            "name": "divar-radar",
            "version": "1.0"
        }
    }, 1)

    rpc("notifications/initialized", {}, 2)

    args = {
        "query": model,
        "category": "mobile-phones",
        "sort": "cheapest",
        "limit": min(limit, 30),
        "pages": 3
    }

    if city and city.strip():
        args["city"] = city.strip()

    result = rpc("tools/call", {
        "name": "search_ads",
        "arguments": args
    }, 3)

    if "error" in result:
        raise RuntimeError(result["error"])

    content = result.get("result", {}).get("content", [])

    for item in content:
        if item.get("type") == "text":
            return json.loads(item["text"])

    return result
