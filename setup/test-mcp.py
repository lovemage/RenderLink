"""Exercise a real stdio MCP handshake, tool discovery and optional encode."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.argv[1], args=["mcp"])
    async with (
        stdio_client(params) as (reader, writer),
        ClientSession(reader, writer) as session,
    ):
        print((await session.initialize()).serverInfo)
        names = [t.name for t in (await session.list_tools()).tools]
        print(names)
        assert set(names) == {
            "renderlink_plan",
            "renderlink_render",
            "renderlink_doctor",
            "renderlink_capture",
            "renderlink_hyperframes",
        }
        info = await session.call_tool("renderlink_doctor", {})
        print(info.content[0].text)
        assert (
            not info.isError and json.loads(info.content[0].text)["local"]["encoders"]
        )
        if len(sys.argv) > 2:
            args = {
                "inputs": [str(Path(p).resolve()) for p in sys.argv[3:]],
                "output_dir": str(Path(sys.argv[2]).resolve()),
                "target": "auto",
            }
            plan = await session.call_tool("renderlink_plan", args)
            assert not plan.isError, plan.content
            result = await session.call_tool("renderlink_render", args)
            print(result.content[0].text)
            assert not result.isError and json.loads(result.content[0].text)["ok"]


asyncio.run(main())
