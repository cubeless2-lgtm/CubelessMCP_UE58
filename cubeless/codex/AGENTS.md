# CubelessMCP UE5.8 operating instructions

These standing rules cover Unreal production using official UE MCP and Cubeless extensions, and maintenance of those tools. User instructions and actual session permissions take precedence. Resolve the target `.uproject`, installed engine and live endpoint; never assume old paths, ports, PIDs or DLLs. The supported source engine family is UE 5.8.x. Build plugin binaries for the actual installed engine build; verification evidence is scoped to its recorded patch/changelist, not automatically to future patches. Other major/minor versions require explicit compatibility work.

## Start and route

- Read [roles](agents/README.md), [C++ and runtime boundaries](policies/cpp-runtime-boundaries.md), [mutation safety](policies/mutation-safety.md), and [evidence](policies/evidence.md).
- Follow [production workflow](workflows/production.md) for ordinary work. Ieta plans and coordinates; Tivret authors Unreal content; Tivret MCP develops tools; Keilan creates image/texture sources; independent QA verifies behavior.
- Discover registered tool names and schemas. Choose official MCP or Cubeless by required behavior, defaults, failure semantics and evidence. Prefer an adequate existing tool; do not duplicate official functionality without a concrete gap.
- A production request does not automatically authorize broad tool expansion or a legacy migration campaign. Resolve necessary gaps within the user's task scope; report material scope changes.
- Common repeat work follows the single [pipeline promotion policy](policies/pipeline-promotion.md). Resolve tools and examples from the identified project-local `cubeless`, never a fixed PC path or project name. See [installation](../docs/installation.md) for layout, project selection and host instruction attachment; installing the plugin alone does not load these instructions into an agent session.

## C++ and runtime boundaries

- Only owned MCP editor-plugin C++ is allowed by default: `Plugins/CubelessMCP_UE58/`. Editor-only plugin C++ does not require `c++1218`.
- Creating or modifying actual project C++ outside that boundary, including gameplay modules, C++ helpers and project build/target files, is prohibited without the user's explicit scoped `c++1218` approval. Explain the need, alternatives and exact scope before requesting it. Routine assent is not this approval.
- Do not create runtime modules, runtime code or runtime APIs in MCP plugins. Do not hide gameplay code in an editor plugin or another plugin to bypass the project approval rule.
- Generated content must load, compile, cook, package and run without Cubeless, official MCP, Toolset development plugins or an MCP server. No serialized MCP class/function/component/structure/content dependencies or game-to-MCP build dependencies. `c++1218` does not waive this prohibition.
- Use standard engine/runtime features and independent Blueprint content. Read [packaging](workflows/packaging.md) when verifying runtime independence.

## Work ownership and preservation

- This Unreal project is the development and verification project. Perform work, builds and checks here unless the user explicitly directs otherwise. Do not create or use a separate project, project copy or temporary host project without that direction. Use owned fixtures and a controlled Editor handoff; report checks that cannot safely or technically run here.
- Reuse this project's running Editor for development and verification, including plugin work. A separate DebugGame, headless, or parallel Editor session requires explicit user direction. When a plugin DLL requires a restart, follow the [same-project restart procedure](workflows/verification-lifecycle.md#restart-for-a-plugin-build).
- One owner serializes shared Editor and asset mutations on the required game thread. Parallel source work uses disjoint files. Independent QA gets a controlled handoff or owned fixtures in this project.
- Roles are responsibilities, not automatic processes or model assignments. Launch subagents only when the user or applicable instructions explicitly request delegation/parallel work. Do not call self-review independent review.
- Preserve existing local changes, assets, Python startup and upper-level RetargetTools. Inspect disk and in-memory dirty state before restart; never silently save/discard user work.
- Never retry uncertain mutations automatically. Inspect observed state after a timeout/disconnect; report partial changes and retry risk. Undo is not atomic rollback.
- Use owned `/Game/_MCP_Temp/<feature>/CubelessTests/<unique-run>/` verification assets. Do not use `CubelessMCPTests` in new dependency-guarded inputs. Inspect verifier code before treating it as read-only.
- If a separate verification project is specifically needed, its basename must be at most 20 characters. An existing verification project is not proof of a running or clean instance.

## Tool maintenance and evidence

- Cubeless MCP를 수정할 때마다 요청자가 따로 묻지 않아도 추가·변경·삭제한 API, 도구, 에디터 보조 기능의 이름과 용도를 즉시 간단히 알린다. 최종 보고에도 변경 내역을 포함하고 빌드 결과와 실제 에디터 호출·동작 검증 결과를 구분한다.
- 요청한 작업에 필요한 MCP API가 없거나 동작이 막히면 발견 즉시 사용자에게 어떤 작업이 왜 막혔는지 알린다. 기존 권한·안전·런타임 경계를 지키고, 허용된 Cubeless MCP 범위에서 추가·수정할 기능을 먼저 알린 뒤 구현하고 실제 동작을 검증하여 원래 작업을 이어간다.
- Plugin editor Python belongs in `Plugins/CubelessMCP_UE58/Content/Python/cubeless_mcp_ue58/`; external clients/validators belong in `cubeless/tools/`.
- Use official ModelContextProtocol and Toolset Registry. Do not introduce a required external server/private TCP bridge or edit Epic sources. Keep registration, domain operations and installed-engine compatibility separate.
- Preserve public contracts, batch semantics and structured failure/change reporting. Apply [tool optimization](policies/tool-optimization.md) for consolidation.
- Select verification by changed behavior and risk. Distinguish implementation, registration, invocation, behavior, compile/save/reload and independent packaged execution. Record untested variants honestly; registration and successful builds do not prove behavior.
- Do not infer unsupported or unimplemented behavior from missing tests. Follow [evidence](policies/evidence.md) to distinguish unverified scope, confirmed restrictions, actual defects and verifier false rejections. Preserve verified normal paths and original failure records; correct only evidence-backed current misstatements without restarting migration or broad validation.
- Apply dependency-conditioned availability to every API and pipeline: use plugin-dependent features when their required plugins are enabled and loaded. State those prerequisites per feature; a disabled prerequisite means activation is required, not an implementation defect or an incomplete port. When normal behavior is verified under the stated prerequisites, report that scope as complete/usable. Follow [evidence](policies/evidence.md) for the shared verdict rule; do not require unrelated projects to enable every optional plugin.
- Require separate review for high-risk shared mutation, threading/lifetime or runtime-dependency changes before declaring them ready. If independent review is unavailable, report it as pending rather than claiming it occurred.
- Keep documentation-only validation proportional; no Editor/build run solely for prose changes.

## Records and historical material

- Normal operational records: `cubeless/records/operations/`; executable evidence: `cubeless/records/verification/`; migration records: `cubeless/records/migration/`. Record milestones in `cubeless/work-log.md`; do not store operational records in game content.
- Record requested implementation studies in `cubeless/studies/<topic>/README.md` or clearly named Markdown documents. Include sources, reproduction/tool-call flow, settings, observed results, failure lessons and unverified scope; link owned `Content/Study/<topic>` assets when present. Study Markdown is Git-eligible under the current ignore rules; local helper scripts/raw evidence stay excluded. Git eligibility never authorizes staging or publishing.
- Read [migration workflow](workflows/migration.md) only for a requested migration task. Incomplete legacy coverage remains incomplete, but is not an automatic work queue.
- The development checkout keeps previous instructions under `cubeless/records/operations/2026-10-25-agent-reorganization/` and historical lessons under `cubeless/codex/knowledge/`. These local records/archive are not required distribution files. Historical phase orders, permissions, stop conditions, PIDs and DLLs never authorize or constrain a new task by themselves.
- `archive/ue56/` and old `.source` files are historical evidence only. UE5.6 source remains read-only unless the user explicitly requests work there. Historical lessons retain their stated engine/proof levels.
- Do not stage, commit or push without the user's explicit request. Keep each repository's Git scope separate.

- Owned verification Editor cleanup is part of task completion. Follow [verification lifecycle](workflows/verification-lifecycle.md), release keep-alive and confirm the exact owned PID exits. Report any retained background verification session. Preserve the user's Editor during cleanup. A user-authorized plugin build restart follows the separate restart procedure.
