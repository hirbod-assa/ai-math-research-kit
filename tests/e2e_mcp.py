"""End-to-end: start the server over stdio with the official client, list tools, call a few. Needs the `mcp` package."""
import asyncio, json, shutil, sys, tempfile
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = str(Path(__file__).resolve().parent.parent / "server" / "amr_server.py")

async def main():
    d = tempfile.mkdtemp()
    params = StdioServerParameters(command=sys.executable, args=[SERVER])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = sorted(t.name for t in (await s.list_tools()).tools)
            print("tools:", tools)
            assert len(tools) == 26, tools
            call = lambda n, a: s.call_tool(n, a)
            def txt(res): return res.content[0].text
            print(txt(await call("amr_init", {"path": d, "title": "demo", "field": "toy"}))[:80])
            print(txt(await call("amr_add_claim", {"path": d, "label": "a:t1", "kind": "theorem", "statement": "1+1=2", "channel": "F"})))
            bad = json.loads(txt(await call("amr_set_status", {"path": d, "label": "a:t1", "kind": "verdict", "value": "FULL"})))
            assert "error" in bad, bad
            print("refusal ok:", bad["error"][:90])
            print(txt(await call("amr_try_cheap_first", {"p_success": 0.05, "cost_cheap": 0.12, "cost_strong": 7.4}))[:120])
            print(txt(await call("amr_brief", {"role": "prover", "params": {"problem": "P1", "target": "T1", "statement": "x", "folder": "teams/P1"}}))[:60])
            print(json.loads(txt(await call("amr_summary", {"path": d})))["claims"], "claim(s)")
            nt = json.loads(txt(await call("amr_next_tasks", {"path": d})))
            assert "tasks" in nt and "gates" in nt, nt
            bad = json.loads(txt(await call("amr_hunt", {"path": d})))
            assert "error" in bad and "empty corpus" in bad["error"], bad
            print("new tools reachable; empty-corpus refusal ok")
    shutil.rmtree(d, ignore_errors=True)
    print("MCP OK")

asyncio.run(main())
