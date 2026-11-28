"""MCP 서버를 실제 stdio로 띄워 initialize → tools/list → tools/call 을 확인한다."""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

APP = Path(__file__).resolve().parents[1]


async def run():
    params = StdioServerParameters(command=sys.executable, args=["-m", "onerecipe.server"], cwd=str(APP))
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            tools = await s.list_tools()
            names = sorted(t.name for t in tools.tools)
            assert names == ["check_access", "get_dataset", "search_datasets", "suggest_recipe"], names
            res = await s.call_tool("search_datasets", {"query": "화재", "mode": "data"})
            data = [json.loads(c.text) for c in res.content]
            assert all(d["kind"] == "데이터" for d in data), data
            res_all = await s.call_tool("search_datasets", {"query": "화재", "mode": "all"})
            kinds = [json.loads(c.text)["kind"] for c in res_all.content]
            assert "자료(영상·낱말·사진)" in kinds
            rec = await s.call_tool("suggest_recipe", {"question": "충남에서 주택화재 위험이 큰 시군은?"})
            rj = json.loads(rec.content[0].text)
            assert rj["join_unit"] == "시군구" and len(rj["steps"]) == 4
            acc = await s.call_tool("check_access", {"dataset_id": "100304349"})
            assert "유료" in json.loads(acc.content[0].text)["access"]
            print("server:", init.serverInfo.name, "| tools:", names)
            print("data-mode 화재:", [d["title"] for d in data])
            print("all-mode kinds:", kinds)
            print("recipe:", rj["join_unit"], [s_["title"] for s_ in rj["steps"]])
            print("ALL MCP CHECKS PASSED")


asyncio.run(run())
