
import asyncio
import json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

ENDPOINT = "https://divar-mcp.mmdju2.workers.dev/mcp"


async def call_tool(name, arguments):
    async with streamablehttp_client(ENDPOINT) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)

            if result.isError:
                raise RuntimeError("خطا در جست‌وجوی دیوار")

            if result.structuredContent:
                return result.structuredContent

            output = []
            for item in result.content:
                if hasattr(item, "text"):
                    try:
                        output.append(json.loads(item.text))
                    except ValueError:
                        output.append(item.text)

            return output


def search_phones(model, city="tehran", limit=20):
    return asyncio.run(call_tool("search_ads", {
        "query": model,
        "category": "mobile-phones",
        "city": city,
        "condition": "used",
        "sort": "cheapest",
        "limit": min(limit, 30),
        "pages": 2
    }))


def check_market_price(model, city="tehran"):
    return asyncio.run(call_tool("market_price", {
        "category": "mobile-phones",
        "query": model,
        "city": city,
        "max_sample": 48
    }))
