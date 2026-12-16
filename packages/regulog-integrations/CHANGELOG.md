# Changelog

All notable changes to `regulog-integrations` are recorded here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versioning: [SemVer](https://semver.org/spec/v2.0.0.html).

## [0.3.0] — 2026-04-30

### Added
- Initial extraction from the monolithic `regulog` package as part of the v1.0 modular workspace rollout.
- `regulog_integrations.base`: `BaseRegulogTool`, `BaseRegulogAgent`, `FrameworkAdapter` ABCs shared by every adapter.
- `regulog_integrations.langchain`: `RegulogComplianceTool`, `RegulogRegulationRetriever`, `RegulogDatalogExecutor`, `RegulogComplianceChain` — LangChain `BaseTool` and `Runnable` wrappers around the regulog verifier and retriever.
- `regulog_integrations.langgraph`: `ComplianceGraphBuilder`, `ComplianceState`, `build_compliance_graph` — pre-built three-node compliance state graph (search → verify → format).
- `regulog_integrations.crewai`: `ComplianceAgent`, `RegulationSearchTask`, `ComplianceVerifyTask`, `ComplianceCrew` — CrewAI agent and crew presets.
- `regulog_integrations.autogen`: `register_compliance_tools`, `RegulogComplianceAssistant` — AutoGen function registration plus a pre-configured assistant.
- `regulog_integrations.claude_sdk`: `regulog_tool` decorator, `RegulogMcpServer` — MCP-style tool registration for Claude Agent SDK pipelines.
- `regulog_integrations.agent_sdk_config`: `RegulogAgentOptions` — Claude Agent SDK preset tuned for regulog regulatory advisor workflows (was `regulog.agent_sdk.config`).

### Notes
- Each framework is an opt-in extra (`langchain`, `langgraph`, `crewai`, `autogen`, `claude`, `all`). Submodules whose extras are missing are simply absent from `regulog_integrations.__all__`; the top-level import always succeeds.
- All adapters now import exclusively from `regulog_core` (verifier, kernel) and `regulog_search` (retrieval). The legacy `regulog.tools.zvector_tool` and `regulog.verification.compliance_verifier` paths are no longer referenced.
