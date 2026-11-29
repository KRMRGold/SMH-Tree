# Maintenance

Current recorded state and resume instructions appear first. Historical architecture updates are retained below; exact verification evidence belongs in [TEST_RECORD.md](TEST_RECORD.md).

## Current resume checkpoint — cross-chat pilot

- **Checkpoint purpose:** Preserve the active M8 repair state so a fresh chat can resume without relying on prior conversation history. This is a project-document checkpoint, not an application feature or a claim that the local working tree was saved.
- **Remote repository snapshot inspected:** `main` at `03726d8f42619705665f284509644c92b610cdb6` (2026-11-16). This checkpoint documentation update creates a newer commit; re-read current `main` and this record before resuming.
- **Local working tree:** UNKNOWN — no access to the user's local checkout was available. Uncommitted or unpushed changes may exist and must be preserved and inspected locally before further implementation.
- **Last accepted backend state:** M7, backend `0.7.0`, commit `9d525efd333812abdbca17e1a22efff610f063d0`.
- **Active candidate:** M8 repair candidate, backend `0.8.1` and desktop `0.8.3`, implementation commit `e74a8f2cda43718ba91f2dd3a64abff474314400`. M8 remains **NOT ACCEPTED**.
- **Candidate source history:** `main` is 21 commits ahead of the implementation commit. The compared changes are documentation/roadmap updates plus the desktop backend-version test expectation correction; no later application implementation change was reported by the comparison.
- **Verification:** Backend CI PASS on the implementation commit; Desktop CI PASS on `f6a62352b20e3413ad7453f9e8dc29f0719b5e09`; user-reported Windows desktop tests PASS (16/16); Windows UI verification PARTIAL. Windows backend tests and remaining manual acceptance checks are outstanding. See `docs/TEST_RECORD.md`.
- **Existing runtime checkpoints:** M7 LangGraph checkpoints persist individual chat/extraction workflow state in `checkpoints.db`. They do not replace this project-level development checkpoint or a cross-chat handoff.
- **Guidance:** `guidance-adoptions.yml` records current Meta-Modules effective revisions. Initial workflow adoption provenance remains 1.6.0; current canonical workflow is 1.9.2.
- **Next action:** Resume M8 verification from the checklist in `docs/TEST_RECORD.md`: run Windows backend `uv run pytest`, then complete the remaining Windows desktop/runtime checks. Do not begin M9 until M8 is accepted.
- **Resume rule:** Verify current remote `main`, then inspect local `git status` and any local commits/unpushed changes before editing. Do not reset, clean, overwrite, or assume the remote snapshot includes local work.


## M8 — Desktop shell candidate (in progress)

- **Current repair candidate desktop version:** 0.8.3.
- **Current repair candidate backend version:** 0.8.1.
- **Repair candidate implementation commit:** `e74a8f2cda43718ba91f2dd3a64abff474314400` (the later application change is a desktop test expectation correction; subsequent commits update documentation).
- **CI verification:** Backend CI [#43558222708](https://github.com/KRMRGold/SMH-Tree/actions/runs/43558222708) passed on the exact implementation commit. Desktop CI [#43559522143](https://github.com/KRMRGold/SMH-Tree/actions/runs/43559522143) passed on `f6a62352b20e3413ad7453f9e8dc29f0719b5e09`; the only non-documentation change from the implementation commit is the corrected backend-version expectation in a desktop test. Both candidate tags exist and point to the implementation commit.
- **Implemented:** Electron main/preload/renderer foundation; backend process supervision; context inspector for the exact stored context snapshot; scoped memory list/filter/create/lifecycle controls; Claims search/detail inspection, status updates, evidence/assessment/relationship display, contradiction comparison, and open-question management; settings for remote memory sharing and provider credentials. The Claims panel does not currently provide manual claim/source/evidence/assessment/relationship authoring.
- **M8 panel synchronization repair:** latest context is now retrieved by selected branch from its newest persisted chat-run snapshot; selection/request sequence guards prevent stale conversation, context, or memory responses from overwriting current panel state; panel errors render in the relevant panel; memory scope visibility is explained; completed chat turns refresh an open Context panel.
- **Credential boundary:** provider keys are stored in an encrypted file under Electron user data using `safeStorage`; insecure `basic_text` fallback is rejected. Keys are injected by the main process only into requests for the matching provider and never exposed to renderer JavaScript, SQLite, logs, or context snapshots.
- **Remote-sharing settings:** authenticated API endpoints persist global/user memory-sharing flags in the existing `settings` table. Both default off; strict boolean input is required.
- **Repair candidate verification:** Backend CI and Desktop CI PASS for the candidate implementation/test state; user reports Windows `npm test` passes (16/16), and confirms Context restores saved context and newly added Memory items are visible. The exact local checkout SHA was not supplied. Backend tests on Windows and the remaining M8 manual checks are still outstanding. See `docs/TEST_RECORD.md`.
- **Not yet accepted:** Windows backend regression run, full Electron runtime/UI acceptance, Windows `safeStorage`/DPAPI behavior, and supervised Windows child-process-tree cleanup remain unverified. M8 must not be marked accepted until required checks pass.
- **Planned M9 (not implemented):** Epistemic Authoring UI for manual claim creation, source registration, evidence attachment, independent assessments, claim relationships, and explicit M7 message-to-claim extraction. The design and acceptance criteria are recorded in `Build-spec.md`; M9 begins only after M8 is accepted. **Deferred post-MVP (after M10):** Model Manager for Ollama service detection, installed/loaded model inventory, and explicit load/unload; and Model Router for transparent deterministic task-based selection, manual overrides, conversation pins, and later optional classifier assistance.
- **Next:** complete the remaining Windows M8 checklist: run backend `uv run pytest`; verify panel/selection/filter/error behavior; exercise the existing Claims search/detail/status/open-question workflows, settings, and credential storage; and confirm supervised backend shutdown. After M8 is accepted, begin M9 Epistemic Authoring UI. Packaging and installer work move to M10.

## Current accepted state

- **Project:** SMH-Tree
- **Last accepted backend version:** 0.7.0 (M7 — Checkpointed workflows and explicit claim extraction)
- **M5 implementation commit:** fdf74b171d0ff838db29002df5f38ac0dbe3b7b5
- **M5 candidate verification commit and release tag target:** 31ad365f2a94bbe69bed5772dd34449c5fd758ec (`backend-v0.5.0`)
- **M5 acceptance:** Accepted on 2026-11-12 after CI, user-reported Windows verification, and independent GitHub verification of the annotated `backend-v0.5.0` tag target. The tag points to `31ad365f2a94bbe69bed5772dd34449c5fd758ec`.
- **M6 acceptance:** Accepted on 2026-11-12 after CI (77 passed), user-reported Windows verification (all tests passed), and independent verification of both annotated tag targets. `backend-v0.6.0` points to failed candidate `d99a52e014e2471fe14e2e65892163871f810f42`; `backend-v0.6.1` points to passing candidate `0f3b8bdf0a321fb20a9f41f6797812e648b73187`.
- **M7 acceptance:** Accepted on 2026-11-12 after CI (83 passed), user-reported Windows verification (all 83 passed), and independent verification of annotated tag `backend-v0.7.0` pointing to `9d525efd333812abdbca17e1a22efff610f063d0`.
- **Failed-candidate tag:** `backend-v0.4.0` → 41ae1363fd2ceb79fa9e117b1d237d4db526dc84.
- **Accepted tag:** `backend-v0.4.1` → f4c6e9ad7bdee58623f60a0e5c3186b5b687d5a5.
- **M2 acceptance:** Accepted on 2026-11-11. Both `backend-v0.2.0` (failed candidate) and `backend-v0.2.1` (passing candidate) were created and independently verified against their exact commit targets.
- **M0 acceptance:** Accepted on 2026-11-11. The user explicitly chose to proceed without creating the required backend-v0.0.3 Git tag. This is a documented workflow exception, not a claim that the tag exists.
- **M1 acceptance:** Accepted on 2026-11-11. The required backend-v0.1.0 tag was created and verified. It points to 263c07c1568060a6cd44d1fb144cf06d5fb9601d, a documentation follow-up commit whose code tree retains the tested M1 implementation from b278b3b9c2e70b35ab76f4ed27ee8c1c3e706c00.
- **Workflow:** [Development State Machine Workflow](https://github.com/KRMRGold/Meta-Modules/blob/main/workflows/Development-State-Machine-Workflow.md), current canonical version 1.9.0. Initial project adoption provenance remains 1.6.0; see `guidance-adoptions.yml` for effective revisions.
- **Testing module:** Testing and Verification 0.1.2.
- **Continuity module:** Context Continuity 0.2.1.
- **Security module:** Cybersecurity and Secure Engineering 0.1.0.
- **Review/execution modules:** Code Review and Change Assurance 0.1.0; Sandboxing and Safe Execution 0.1.0.


## M3 — Remote gate and audit (accepted)

- **Failed candidate:** backend 0.3.0 (CI run 43113745788; 43 passed, 1 failed because the idempotency test retained the old schema-version expectation).
- **Accepted backend version:** 0.3.1
- **Implementation/tag commit:** c61c8a9398e3ce008c40da25a647806827e1df7a
- **Accepted tag:** `backend-v0.3.1` (verified against the exact commit above).
- **Failed-candidate tag:** `backend-v0.3.0` → 0d106009302e235cec68850b0a1c52892eb9bc34 (verified).
- **CI:** [Backend CI #14](https://github.com/KRMRGold/SMH-Tree/actions/runs/43113953986), Python 3.12.16, 44 passed in 2.30s.
- **Scope:** deterministic remote-transmission gate, global/user memory filtering policy, and append-only transmission audit.
- **Windows verification:** User-reported `uv run pytest`, Windows `win32`, Python 3.12.13, 44 passed in 6.23s.
- **Acceptance:** Accepted on 2026-11-11 after CI, Windows verification, and both tag targets were verified.
- **Schema:** Migration 0002 adds database-enforced update/delete rejection for the existing `remote_transmissions` ledger.

## Implemented behavior

### M0 — Skeleton (accepted)

- Python 3.12+ backend package managed with uv.
- FastAPI application factory with bearer-token authentication on all exposed endpoints.
- Authenticated health and OpenAPI endpoints; default public docs routes disabled.
- Platform-aware application-data directory resolution, with COGPLAT_DATA_DIR override.
- SQLite connection configured for foreign keys, WAL, and busy timeout.
- Transactional numbered SQL migration runner.
- Initial schema for projects, conversations, branches, messages, FTS5, memory, epistemic records, links, runs, provider configuration, context snapshots, transmission audit, and settings.
- FTS5 synchronization triggers for messages and memory.
- Verification: [Backend CI #4](https://github.com/KRMRGold/SMH-Tree/actions/runs/43106530591), Python 3.12.16, 15 tests passed.

### M1 — Conversations and branching (accepted)

- Create and list projects.
- Create and list conversations; creation atomically creates a root Main branch.
- List branches in a conversation.
- Append immutable messages to a branch with per-branch sequence numbers.
- Fork a branch at any message visible in its parent branch, including messages inherited from more distant ancestors.
- Resolve branch history without copying messages; parent messages after the fork and sibling messages are excluded.
- UUIDv7 IDs and UTC ISO-8601 timestamps are generated in Python.
- API endpoints are authenticated and use the standard error envelope for explicit HTTP errors.
- Verification: [Backend CI #7](https://github.com/KRMRGold/SMH-Tree/actions/runs/43107739858), exact implementation candidate commit b278b3b9c2e70b35ab76f4ed27ee8c1c3e706c00, Python 3.12.16, 30 tests passed.
- Tag: `backend-v0.1.0` points to 263c07c1568060a6cd44d1fb144cf06d5fb9601d, the documentation follow-up commit containing the same tested M1 code.
- Additional user-run verification: Windows 10/11 environment (`win32`), Python 3.12.13, `uv run pytest` — 30 passed in 3.39s. Reported by the user; the exact local checkout SHA was not independently captured in this session.

### M2 — Provider layer and chat streaming (accepted)

- Added the `ModelProvider` protocol and standard-library HTTP streaming helpers.
- Added Ollama newline-delimited JSON streaming and OpenAI-compatible SSE streaming adapters.
- Added environment-configurable provider base URLs: `COGPLAT_OLLAMA_BASE_URL` and `COGPLAT_OPENAI_COMPAT_BASE_URL`.
- Added authenticated provider listing and model discovery endpoints.
- Added authenticated `POST /v1/branches/{branch_id}/chat` SSE endpoint with ordered token events, completion event, and provider-error event.
- Chat runs and ordered run steps are persisted in the existing M0 schema; no migration was required.
- User messages are persisted before generation. The assistant response is persisted exactly once only after successful completion. Provider failures mark the run failed; cancellation marks it cancelled and does not persist partial assistant output.
- Remote provider requests are rejected unless `allow_remote=true` is explicitly supplied. Remote API keys are accepted through the per-request `X-Provider-API-Key` header and are not written to SQLite or run records.

- Verification: [Backend CI #12](https://github.com/KRMRGold/SMH-Tree/actions/runs/43111577117), implementation commit ee757c186acf20d31d3fcc0b5a20292cd80ee530, Python 3.12.16, 38 tests passed in 2.42s.
- Additional user-run verification: Windows (`win32`), Python 3.12.13, `uv run pytest` — 38 passed in 5.71s, reported by the user on the updated checkout.
- Tags: `backend-v0.2.0` points to failed candidate e1eb64313d312c530b866ddfca8eda59dc9391ce; `backend-v0.2.1` points to a6dd5a9808a9ea235befbd205a45fe70baf56067, the documentation follow-up commit containing the tested M2 implementation. Both refs were verified on GitHub.
- Provider configuration is currently environment-based; persistent provider creation via `POST /v1/providers` remains deferred.

### M3 implemented behavior

- Remote-provider transmission authorization is enforced in the chat service immediately before provider invocation; remote calls fail closed unless the run explicitly opts in.
- Each allowed remote request writes a durable audit record before provider network I/O. The record includes provider label, run ID, referenced message IDs, UTF-8 byte count of the compact role/content packet, and timestamp.
- Authenticated `GET /v1/transmissions` lists the audit records.
- Migration 0002 adds SQLite triggers that reject updates and deletes from `remote_transmissions`.
- Global and user memory are excluded by default by the deterministic remote-memory permission helper. Explicit per-scope settings enable sharing; the context compiler integration remains M5 work.
- Verification: [Backend CI #14](https://github.com/KRMRGold/SMH-Tree/actions/runs/43113953986), implementation/tag commit c61c8a9398e3ce008c40da25a647806827e1df7a, Python 3.12.16, 44 tests passed in 2.30s.
- Additional user-run verification: Windows (`win32`), Python 3.12.13, `uv run pytest` — 44 passed in 6.23s.
- Tags: `backend-v0.3.0` points to failed candidate 0d106009302e235cec68850b0a1c52892eb9bc34; `backend-v0.3.1` points to accepted candidate c61c8a9398e3ce008c40da25a647806827e1df7a. Both refs were independently fetched from GitHub and matched exact targets.

### M4 — Scoped memory (accepted)

- **Accepted backend version:** 0.4.1.
- **Implementation commit:** 0cfbbcc0d34a74264628a15f76275fe115ce787f.
- **Accepted documentation commit / tag target:** f4c6e9ad7bdee58623f60a0e5c3186b5b687d5a5.
- **Accepted tag:** `backend-v0.4.1`.
- **Failed-candidate tag:** `backend-v0.4.0` → 41ae1363fd2ceb79fa9e117b1d237d4db526dc84.
- **CI:** PASS — [Backend CI #15](https://github.com/KRMRGold/SMH-Tree/actions/runs/43116317844), Python 3.12.16, pytest 9.2.0, 55 passed in 3.15s.
- **Windows verification:** PASS — user-reported Windows (`win32`), Python 3.12.13, `uv run pytest`, 55 passed in 6.87s.
- **Tag evidence:** User confirmed both tags were pushed; prior session reported tag targets verified. The current connector cannot independently enumerate tag refs, so this record distinguishes that prior verification from a fresh check in this session.
- **Behavior:** authenticated scoped memory create/list/detail/lifecycle API under /v1/memory; global/user/project/conversation/branch/agent scopes; deterministic eligibility through branch ancestry with fork-time cutoffs and sibling exclusion; FTS5 search with scope/state filtering; immutable memory content with outdated, superseded, and archived lifecycle states; no hard-delete endpoint.
- **Schema:** migration 0003 enforces scope-id shape and same-scope active supersession links at the database boundary.
- **Acceptance:** ACCEPTED — CI, user-reported Windows verification, and release-tag completion have been recorded.

### M5 — Context compiler and inspector (accepted)

- **Candidate backend version:** 0.5.0.
- **Implementation commit:** fdf74b171d0ff838db29002df5f38ac0dbe3b7b5.
- **Latest candidate verification commit:** 31ad365f2a94bbe69bed5772dd34449c5fd758ec.
- **CI:** PASS — [Backend CI #64](https://github.com/KRMRGold/SMH-Tree/actions/runs/43131791949), Python 3.12.16, pytest 9.2.0, 64 passed in 2.98s. The run followed the candidate verification commit; it verifies the unchanged implementation plus documentation updates.
- **Windows verification:** PASS — user-reported `uv run pytest`, Windows 11 environment (`win32`), Python 3.12.13, pytest 9.2.0, 64 passed in 9.69s.
- **Accepted release tag:** Annotated tag `backend-v0.5.0` points to `31ad365f2a94bbe69bed5772dd34449c5fd758ec`. GitHub ref and annotated-tag object were fetched and independently checked.
- **Implemented:** deterministic provider-neutral context compilation; fixed mandatory system instructions; project description context; M4-scoped active memory with FTS relevance, importance/preference inclusion, stable ordering and remote-sharing filtering; M1 branch history selection; head-and-tail current-message truncation; token budgeting and omission metadata; immutable one-per-run snapshots via migration 0004; authenticated stored-packet inspector at `GET /v1/runs/{id}/context`.
- **Run lifecycle:** context compilation and provider streaming are separate run steps. A successfully compiled packet is snapshotted before remote authorization/audit and before provider I/O; snapshots remain after provider failure or cancellation.
- **Deferred:** epistemic sources (M6), model-specific context profiles, model-based ranking, embeddings, vector search, background memory curation, agents and LangGraph (M7).
- **Acceptance:** ACCEPTED on 2026-11-12 — implementation, CI, user-reported Windows verification, and release tag verified.

### M6 — Epistemic records and claim-aware context (accepted)

- **Current candidate version:** 0.6.1.
- **Failed candidate version:** 0.6.0; latest failed candidate commit `d99a52e014e2471fe14e2e65892163871f810f42` (CI run #43285511530 failed because same-second event timestamps plus random UUID ordering selected the wrong latest status/assessment).
- **Candidate verification commit:** `0f3b8bdf0a321fb20a9f41f6797812e648b73187`.
- **CI:** PASS — [Backend CI #43285806228](https://github.com/KRMRGold/SMH-Tree/actions/runs/43285806228), Python 3.12, 77 passed in 4.94s.
- **Windows verification:** PASS — user-reported Windows `uv run pytest`; all tests passed on the updated `main` checkout.
- **Failed-candidate tag:** `backend-v0.6.0` verified as an annotated tag pointing to `d99a52e014e2471fe14e2e65892163871f810f42`.
- **Accepted release tag:** `backend-v0.6.1` verified as an annotated tag pointing to `0f3b8bdf0a321fb20a9f41f6797812e648b73187`.
- **Acceptance:** ACCEPTED on 2026-11-12 — CI, user-reported Windows verification, and both tag targets verified.
- **Implemented:** source registration with metadata/hash validation; immutable claims and source records; provenance `derived_from` links; append-only scoped status events, assessments, evidence, and relations; per-dimension assessment projection; project/global visibility; contradiction relations and contested-partner context bundles; open-question state transitions; claim FTS; unified search over claims, active memory, and branch-visible messages; claim-aware context compilation with a 20% claim budget.
- **Migration:** 0005 adds claim FTS, search/scope indexes, and database-enforced append-only invariants. Existing migration 0001 was not rewritten.

### M7 — Checkpointed workflows and explicit claim extraction (accepted)

- **Accepted backend version:** 0.7.0.
- **Candidate implementation and annotated tag target:** `9d525efd333812abdbca17e1a22efff610f063d0`.
- **Accepted tag:** `backend-v0.7.0`; its GitHub ref resolves to an annotated tag object whose target is the exact candidate commit.
- **CI:** PASS — [Backend CI #157](https://github.com/KRMRGold/SMH-Tree/actions/runs/43291634423), Python 3.12.16, pytest 9.2.0, 83 passed in 6.35s.
- **Windows verification:** PASS — user-reported Windows `uv run pytest`, all 83 tests passed. The local checkout was `45175c2713f6edcb95833238a24cc70167c84a0f`, two documentation-only commits ahead of the tested candidate; GitHub comparison confirmed no application-code changes between them.
- **Implemented:** checkpointed LangGraph chat lifecycle; authenticated workflow resume; explicit claim extraction endpoint; strict provider-independent structured-output and exact-evidence validation; proposed claims with evidence and provenance links; remote extraction opt-in; feature-flag fallback to the existing chat path.
- **Persistence:** migration 0006 stores remote packet SHA-256 and enforces one audit row per run. Canonical product data remains in `app.db`; LangGraph checkpoints use a separate `checkpoints.db` to avoid SQLite lock contention.
- **Deferred:** argument/premise graphs, automated truth judgment, confidence scores, autonomous/background curation, graph database, vector search, and multi-agent orchestration.
- **Acceptance:** ACCEPTED on 2026-11-12 — CI, user-reported Windows verification, and annotated release tag independently verified.

## Architecture and invariants

- SQLite is the canonical store; no ORM.
- IDs and timestamps are generated by Python, not SQLite.
- Branch messages are append-only. Forking stores a parent branch and fork-message reference; it does not copy history.
- A branch's visible history is its own messages plus the inherited ancestry path ending at its fork message. A fork may target a message inherited from an ancestor; intermediate branches contribute no later messages.
- Sibling messages and parent messages appended after a fork are excluded.
- Per-branch message sequence uniqueness is enforced by SQLite. Appending obtains the next sequence in one INSERT...SELECT statement to avoid a read-then-write race.
- Every API route requires the per-launch bearer token.
- API is intended to bind to loopback only; desktop process supervision is not implemented until M8.

## Known limitations

- The M2 provider registry uses environment-configured endpoints; persistent provider configuration via POST /v1/providers remains deferred.
- M4 memory services, scope enforcement, FTS search, and lifecycle are accepted in backend 0.4.1. M5 context compiler and inspector are accepted in backend 0.5.0. M6 epistemic records and claim-aware context are accepted in backend 0.6.1. M7 checkpointed workflows and explicit claim extraction are accepted in backend 0.7.0.
- Desktop shell is M8; packaging and clean-machine checks are M10.
- M0's candidate tag was intentionally omitted with user acceptance.
- Windows local tests now pass for the M1 suite; desktop packaging and clean-machine checks remain M10 work.

## Test inventory

| Behavior | Verification |
|---|---|
| API authentication | pytest API integration tests |
| Config and data paths | pytest config unit tests |
| Migration idempotency and schema inventory | pytest database integration tests |
| FK and WAL pragmas | pytest database integration tests |
| Message, memory, and claim FTS triggers | pytest database integration tests |
| Epistemic claim/source/status/evidence/relation append-only invariants | pytest migration tests |
| Claim scope, status projections, assessments, evidence, provenance, and contradictions | pytest epistemic service tests |
| Open-question state transitions and project visibility | pytest epistemic service tests |
| Unified search across claims, memory, and branch-visible messages | pytest search API tests |
| Claim-aware context selection and contested contradiction partners | pytest context compiler tests |
| UUIDv7 generation | pytest domain test |
| Linear branch history | pytest service test |
| Fork cutoff and parent-after-fork exclusion | pytest service tests |
| Sibling isolation | pytest service test |
| Fork-of-fork and inherited-ancestor fork | pytest service tests |
| Depth-50 branch ancestry | pytest service test |
| Per-branch sequence uniqueness | pytest service test |
| Project/conversation creation and scoping | pytest service and API integration tests |
| Authenticated branch/message API | pytest API integration tests |
| Provider protocol, provider listing, and model discovery | pytest chat API tests |
| Ollama NDJSON stream parsing | pytest mocked HTTP server test |
| OpenAI-compatible SSE stream parsing | pytest mocked HTTP server test |
| Chat token ordering and single assistant persistence | pytest SSE integration test |
| Provider failure event and failed run | pytest SSE integration test |
| Cancellation and partial-output suppression | pytest async service test |
| Remote provider denied without explicit opt-in | pytest chat API test |
| Remote audit committed before provider invocation | pytest chat API test with independent DB read |
| Authenticated transmission audit listing | pytest API integration test |
| Transmission audit update/delete rejected | pytest database migration test |
| Global/user memory stripped by default and enabled per scope | pytest remote-gate unit tests |
| Memory scope CRUD and validation | pytest memory API integration tests |
| Memory FTS search and lifecycle transitions | pytest memory service and API tests |
| Project/conversation/agent scope eligibility | pytest memory scope tests |
| Branch ancestry fork-time cutoff and sibling exclusion | pytest memory scope tests, including fork-of-fork |
| Memory scope and supersession database invariants | pytest migration tests |

## Failed candidates

- **backend 0.0.1:** 15 tests passed on Python 3.12, but Starlette emitted a deprecation warning for the plain HTTPX test client.
- **backend 0.0.2:** failed because the health test still expected version 0.0.1 after the version bump; 14 passed, 1 failed.
- **backend 0.0.3:** repaired test-client dependency and version assertion; 15 passed on Python 3.12. Accepted as M0 with the user-approved tag exception.

## Current accepted milestone — M7

- **Accepted version:** backend 0.7.0.
- **Implementation / annotated tag target:** `9d525efd333812abdbca17e1a22efff610f063d0`.
- **Accepted tag:** `backend-v0.7.0` (annotated; tag object independently verified to target the candidate commit).
- **CI:** PASS — Backend CI #157, 83 passed in 6.35s.
- **Windows:** PASS — user-reported `uv run pytest`, all 83 passed on a checkout containing the same application code.
- **Next milestone:** M8 — desktop process supervision and shell integration, subject to the current Build-spec roadmap.

## Current work and next steps

- **Current accepted milestone:** M7 — Checkpointed workflows and explicit claim extraction (backend 0.7.0).
- **M5 decisions:** deterministic compiler; M4 permissions and branch-history resolution reused; current user message is head-and-tail truncated only when mandatory system + user content exceeds budget; system instructions are never truncated; one immutable snapshot per successfully compiled chat run; inspector reads the stored packet rather than recompiling.
- **M6 acceptance complete:** CI, user-run Windows tests, and both annotated release tags are verified.
- **M7 acceptance complete:** backend 0.7.0 is accepted. CI #157 passed 83 tests; user-reported Windows verification passed all 83 tests; annotated `backend-v0.7.0` points to the exact tested candidate commit.
- Keep this file as the single maintenance record; update it in place after each accepted milestone.

## Architecture documentation update — post-M10 model adaptation

- **Scope:** Documentation-only extension to the post-M10 model lifecycle and routing design.
- **Added:** Optional teacher/student workflows, synthetic-data provenance and review, supervised fine-tuning/LoRA/QLoRA and distillation as evidence-driven choices, candidate evaluation, model artifact versioning, controlled promotion/rollback, hardware-aware routing, and boundaries between learned behavior and external memory/retrieval/tools.
- **Schedule:** Explicitly post-M10. No change to M8 verification, M9 sequencing, M10 acceptance, or MVP implementation scope.
- **Implementation status:** NOT IMPLEMENTED. No training pipeline, application code, schema, dependency, model artifact, or runtime behavior changed.
- **Design principle:** Adapt weights only for demonstrated stable behavior gaps; keep changing knowledge, project state, permissions, and user memory in authoritative external systems.

## Architecture documentation update — post-M10 application capabilities

- **Scope:** Documentation-only extension to the distributed architecture and build roadmap.
- **Added:** Capability Registry, separate task/agent/model/capability routing responsibilities, interactive application-state integration, human-guided editing, targeted modifications, execution provenance, verification, and security boundaries.
- **Examples:** Blender, CAD, video editing, and audio production are illustrative future adapters, not selected dependencies.
- **Schedule:** Explicitly post-M10. No change to M8 verification, M9 sequencing, M10 acceptance, or MVP implementation scope.
- **Implementation status:** NOT IMPLEMENTED. No application code, schema, dependency, or runtime behavior changed.
- **Design principle:** Natural language expresses intent; direct manipulation provides precision; structured application state preserves continuity; independent verification checks results.
