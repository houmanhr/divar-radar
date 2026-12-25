
import json
import urllib.request
import re
import statistics

ENDPOINT = "https://divar-mcp.mmdju2.workers.dev/mcp"

PROVINCES = [
    "آذربایجان شرقی", "آذربایجان غربی", "اردبیل", "اصفهان", "البرز",
    "ایلام", "بوشهر", "تهران", "چهارمحال و بختیاری", "خراسان جنوبی",
    "خراسان رضوی", "خراسان شمالی", "خوزستان", "زنجان", "سمنان",
    "سیستان و بلوچستان", "فارس", "قزوین", "قم", "کردستان",
    "کرمان", "کرمانشاه", "کهگیلویه و بویراحمد", "گلستان", "گیلان",
    "لرستان", "مازندران", "مرکزی", "هرمزگان", "همدان", "یزد"
]

def rpc(method, params=None, rid=1):
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": rid,
        "method": method,
        "params": params or {}
    }).encode()

    req = urllib.request.Request(
        ENDPOINT,
        data=body,
        headers={
            "content-type": "application/json",
            "accept": "application/json, text/event-stream"
        },
        method="POST"
    )

    with urllib.request.urlopen(req, timeout=60) as res:
        raw = res.read().decode("utf-8", "replace")

    payload = next(
        (line[5:].strip() for line in reversed(raw.splitlines())
         if line.startswith("data:")),
        raw
    )
    return json.loads(payload)


def call_tool(name, arguments, rid=4):
    result = rpc("tools/call", {
        "name": name,
        "arguments": arguments
    }, rid)

    if "error" in result:
        raise RuntimeError(str(result["error"]))

    content = result.get("result", {}).get("content", [])
    for item in content:
        if item.get("type") == "text":
            return json.loads(item["text"])

    return result.get("result", {})


def hunt_phones():
    all_ads = []
    errors = []

    for start in range(0, len(PROVINCES), 5):
        batch = PROVINCES[start:start + 5]

        try:
            data = call_tool("search_ads", {
                "category": "mobile-phones",
                "cities": batch,
                "condition": "used",
                "sort": "cheapest",
                "pages": 5,
                "limit": 30
            }, rid=start + 4)

            all_ads.extend(data.get("items", []))

        except Exception as e:
            errors.append(str(e))

    unique = {}
    for ad in all_ads:
        token = ad.get("token")
        if token:
            unique[token] = ad

    ads = list(unique.values())

    bad_words = [
        "تعمیر", "تعمير", "خراب", "معیوب", "معیوب",
        "آبخورده", "آب خورده", "شکسته", "قطعه",
        "برد", "ال سی دی", "ال‌سی‌دی", "تعویضی"
    ]

    clean = []
    for ad in ads:
        title = ad.get("title", "")
        price = ad.get("price_toman")

        if not isinstance(price, (int, float)) or price <= 0:
            continue
        if ad.get("price_is_placeholder"):
            continue
        if any(word in title for word in bad_words):
            continue

        clean.append(ad)

    groups = {}
    for ad in clean:
        title = ad.get("title", "").lower()
        title = re.sub(
            r"[\s\-_/]+", " ", title
        ).strip()
        groups.setdefault(title, []).append(ad)

    ranked = []
    for title, group in groups.items():
        prices = [a["price_toman"] for a in group]
        median = statistics.median(prices)

        for ad in group:
            ad["market_median"] = median
            ad["discount_percent"] = round(
                (median - ad["price_toman"]) / median * 100, 1
            ) if median else 0
            ad["comparable_count"] = len(group)
            ranked.append(ad)

    ranked.sort(
        key=lambda a: (
            a["comparable_count"] < 3,
            -a["discount_percent"],
            a["price_toman"]
        )
    )

    return {
        "items": ranked,
        "total_found": len(all_ads),
        "qualified": len(clean),
        "errors": errors
    }
