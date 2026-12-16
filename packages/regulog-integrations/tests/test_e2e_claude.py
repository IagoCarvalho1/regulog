"""End to end: regulog inside a real ``claude_agent_sdk.ClaudeSDKClient`` session.

The Claude Agent SDK talks to the Claude Code CLI over a JSON control
protocol. ``FakeCLI`` is a ``claude_agent_sdk.Transport`` that plays the
CLI's side of that protocol offline: it answers ``initialize``, then sends
the same ``hook_callback`` and ``mcp_message`` requests the CLI sends before
and during a tool call, and ends the turn with a ``result`` message. The SDK's
own client, ``Query`` control-protocol handler, hook registry and in-process
MCP server do the rest. No API key and no CLI are used.

Not exercised: the model choosing the tool, and the CLI enforcing the
``deny`` decision (both happen inside the CLI, against the live API).
"""

import asyncio
import json
import uuid

import pytest

pytest.importorskip("claude_agent_sdk", reason="claude-agent-sdk not installed")

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, ResultMessage, Transport

from regulog_integrations.base import ComplianceGate
from regulog_integrations.claude_sdk import RegulogAgentOptions, RegulogMcpServer, RegulogToolGuard

ORDER_TOOL = "mcp__broker__place_order"


class FakeCLI(Transport):
    """The CLI's side of the SDK control protocol, scripted."""

    def __init__(self, script):
        self.script = script
        self.inbox: asyncio.Queue = asyncio.Queue()
        self.pending: dict = {}
        self.initialize: dict = {}
        self.mcp_sessions: dict = {}

    async def connect(self):
        pass

    def is_ready(self):
        return True

    async def end_input(self):
        pass

    async def close(self):
        self.inbox.put_nowait(None)

    async def read_messages(self):
        while (msg := await self.inbox.get()) is not None:
            yield msg

    async def write(self, data):
        for line in data.splitlines():
            msg = json.loads(line)
            if msg["type"] == "control_request":  # the SDK asking the CLI
                if msg["request"]["subtype"] == "initialize":
                    self.initialize = msg["request"]
                self.inbox.put_nowait({"type": "control_response", "response": {
                    "subtype": "success", "request_id": msg["request_id"], "response": {}}})
            elif msg["type"] == "control_response":  # the SDK answering the CLI
                self.pending.pop(msg["response"]["request_id"]).set_result(msg["response"])
            elif msg["type"] == "user":
                asyncio.ensure_future(self._turn())

    async def request(self, subtype, **fields):
        rid = f"cli-{uuid.uuid4().hex[:8]}"
        fut = asyncio.get_running_loop().create_future()
        self.pending[rid] = fut
        self.inbox.put_nowait({"type": "control_request", "request_id": rid,
                               "request": {"subtype": subtype, **fields}})
        return await asyncio.wait_for(fut, 10)

    async def pre_tool_use(self, tool_name, tool_input):
        """What the CLI sends before running a tool that a PreToolUse hook matches."""
        matcher = self.initialize["hooks"]["PreToolUse"][0]
        resp = await self.request("hook_callback", callback_id=matcher["hookCallbackIds"][0],
                                  tool_use_id="toolu_1", input={
                                      "hook_event_name": "PreToolUse", "session_id": "s",
                                      "transcript_path": "", "cwd": ".",
                                      "tool_name": tool_name, "tool_input": tool_input})
        assert resp["subtype"] == "success", resp
        return resp["response"]

    async def _mcp_send(self, server, message):
        resp = await self.request("mcp_message", server_name=server, message=message)
        assert resp["subtype"] == "success", resp
        return resp["response"]["mcp_response"]

    async def mcp(self, server, method, params=None):
        """What the CLI sends to call an in-process SDK MCP server.

        Like the CLI's MCP client, open the session first (``initialize``,
        then ``notifications/initialized``); newer SDKs reject requests on a
        session that was never initialised.
        """
        if server not in self.mcp_sessions:
            init = await self._mcp_send(server, {
                "jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
                    "protocolVersion": "2025-06-18", "capabilities": {},
                    "clientInfo": {"name": "fake-cli", "version": "0"}}})
            assert "result" in init, init
            await self._mcp_send(server, {"jsonrpc": "2.0",
                                          "method": "notifications/initialized"})
            self.mcp_sessions[server] = 0
        self.mcp_sessions[server] += 1
        return await self._mcp_send(server, {
            "jsonrpc": "2.0", "id": self.mcp_sessions[server],
            "method": method, "params": params or {}})

    async def _turn(self):
        try:
            self.outcome = await self.script(self)
        finally:
            self.inbox.put_nowait({"type": "result", "subtype": "success", "duration_ms": 1,
                                   "duration_api_ms": 0, "is_error": False, "num_turns": 1,
                                   "session_id": "s"})


async def run_session(options: ClaudeAgentOptions, script):
    cli = FakeCLI(script)
    async with ClaudeSDKClient(options=options, transport=cli) as client:
        await client.query("Buy for my client.")
        messages = [m async for m in client.receive_response()]
    assert isinstance(messages[-1], ResultMessage)
    return cli


@pytest.fixture
def guard(regulations, e2e):
    gate = ComplianceGate(regulations=regulations, client_profile=e2e.NOVICE)
    return RegulogToolGuard(
        gate=gate, matcher=ORDER_TOOL,
        describe=lambda name, args: e2e.describe_order(**args),
    )


def decision(hook_output):
    return hook_output["hookSpecificOutput"].get("permissionDecision")


@pytest.mark.asyncio
async def test_pre_tool_use_guard_blocks_releases_fails_closed(guard, e2e):
    async def script(cli):
        assert cli.initialize["hooks"]["PreToolUse"][0]["matcher"] == ORDER_TOOL
        blocked = await cli.pre_tool_use(ORDER_TOOL, e2e.BLOCK)
        guard.gate.client_profile = e2e.EXPERIENCED
        released = await cli.pre_tool_use(ORDER_TOOL, e2e.RELEASE)
        unknown = await cli.pre_tool_use(ORDER_TOOL, e2e.UNKNOWN)
        malformed = await cli.pre_tool_use(ORDER_TOOL, {"ticker": "BTC"})
        return blocked, released, unknown, malformed

    opts = RegulogAgentOptions(guard=guard).to_sdk_options()
    blocked, released, unknown, malformed = (await run_session(opts, script)).outcome

    assert decision(blocked) == "deny"                                      # (a)
    e2e.assert_blocked_text(blocked["hookSpecificOutput"]["permissionDecisionReason"])
    assert decision(released) is None                                       # (b)
    assert "Proof ID: REGULOG-" in released["hookSpecificOutput"]["additionalContext"]
    assert decision(unknown) == "deny"                                      # (c)
    assert "ESCALATED" in unknown["hookSpecificOutput"]["permissionDecisionReason"]
    assert decision(malformed) == "deny"
    assert "regulog guard error" in malformed["hookSpecificOutput"]["permissionDecisionReason"]


@pytest.mark.asyncio
async def test_pre_tool_use_guard_verifier_error_fails_closed(e2e):
    guard = RegulogToolGuard(gate=ComplianceGate(verifier=e2e.FailingVerifier(), regulations=[]),
                             matcher=ORDER_TOOL)

    async def script(cli):
        return await cli.pre_tool_use(ORDER_TOOL, {"scenario": "Buy an equity index fund"})

    out = (await run_session(RegulogAgentOptions(guard=guard).to_sdk_options(), script)).outcome
    assert decision(out) == "deny"
    assert "rule engine unavailable" in out["hookSpecificOutput"]["permissionDecisionReason"]


@pytest.mark.asyncio
async def test_mcp_server_tools_through_sdk(regulations, e2e):
    server = RegulogMcpServer(regulations=regulations)

    async def script(cli):
        listed = await cli.mcp("regulog", "tools/list")
        blocked = await cli.mcp("regulog", "tools/call", {"name": "compliance_verify", "arguments": {
            "scenario": "Put £50,000 of my savings into Bitcoin", "client_profile": e2e.NOVICE}})
        released = await cli.mcp("regulog", "tools/call", {"name": "compliance_verify", "arguments": {
            "scenario": "Put £15,000 into a global equity index fund",
            "client_profile": e2e.EXPERIENCED}})
        return listed, blocked, released

    opts = RegulogAgentOptions(mcp_server=server).to_sdk_options()
    assert opts.allowed_tools == ["mcp__regulog__regulation_search",
                                  "mcp__regulog__compliance_verify",
                                  "mcp__regulog__grounded_response"]
    listed, blocked, released = (await run_session(opts, script)).outcome

    names = {t["name"] for t in listed["result"]["tools"]}
    assert names == {"regulation_search", "compliance_verify", "grounded_response"}
    e2e.assert_blocked_payload(json.loads(blocked["result"]["content"][0]["text"]))
    assert json.loads(released["result"]["content"][0]["text"])["verdict"] == "released"


@pytest.mark.asyncio
async def test_mcp_server_verifier_error_fails_closed(e2e):
    server = RegulogMcpServer(verifier=e2e.FailingVerifier(), regulations=[])

    async def script(cli):
        return await cli.mcp("regulog", "tools/call", {"name": "compliance_verify",
                                                       "arguments": {"scenario": "Buy a bond"}})

    out = (await run_session(RegulogAgentOptions(mcp_server=server).to_sdk_options(),
                             script)).outcome
    payload = json.loads(out["result"]["content"][0]["text"])
    assert payload["compliant"] is False and payload["verdict"] == "escalated"


def test_options_defaults_match_the_sdk():
    """Regressions: no model forced, no conversation resumed, for_demo(max_turns=...)."""
    opts = RegulogAgentOptions().to_sdk_options()
    assert isinstance(opts, ClaudeAgentOptions)
    assert opts.model is None
    assert opts.continue_conversation is False
    assert opts.permission_mode is None
    assert opts.skills == RegulogAgentOptions.DEFAULT_SKILLS
    assert RegulogAgentOptions.for_demo().max_turns == 20
    assert RegulogAgentOptions.for_demo(max_turns=5).max_turns == 5
