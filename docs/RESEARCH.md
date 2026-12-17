# Research and prior art

Navigation catalog for research candidates, not an implementation plan. The [architecture](../Distributed-Cognitive-Architecture.md) owns design details; the [build specification](../Build-spec.md) owns MVP scope. References below are collected from existing architecture documentation; inclusion does not establish independent verification, compatibility or adoption.

| Domain | Reference | Research purpose |
| --- | --- | --- |
| Intelligence augmentation | [Engelbart, Augmenting Human Intellect (1962)](https://www.dougengelbart.org/content/view/138/) | Human-directed reasoning, flexible symbol structures, branching and evaluation of the whole working system; architecture section 2.2. |
| Durable AI working environments | [Clief Notes](https://www.skool.com/cliefnotes/about) | Practitioner examples of file-based context and reusable model-independent methods; public description only, not adopted. |
| Knowledge and memory | [Mimir-0](https://github.com/gurgon-ai/mimir-0) | Provenance, typed memory, consolidation and failure safeguards |
| Context engineering | [Contextual Discovery and Consideration Architecture](https://github.com/KRMRGold/Meta-Modules/blob/main/modules/contextual-discovery-and-consideration.md) | Scoped discovery and selection |
| Context-first execution | [ICM Architect](https://github.com/RinDig/icm-architect), [ICM paper](https://arxiv.org/abs/2603.16021) | Selective context, explicit step contracts, single-agent baseline, persistent state and cold-start walk tests; architecture section 6.1. Method reviewed, performance untested; not adopted as a dependency. |
| Cognitive orchestration | [HashiCorp Agent Skills](https://github.com/hashicorp/agent-skills) | Skill packaging, routing and evaluation |
| Model intelligence | [Inkling 2 Mini](https://thinkingmachines.ai/news/inkling-2-mini/) | Compute-adaptive inference and internal recurrence |
| Human interaction | [Cursor Design Mode](https://cursor.com/blog/design-mode), [Put-That-There](https://doi.org/10.1145/800250.807503), [Sketch-n-Sketch](https://ravichugh.github.io/sketch-n-sketch/), [Design Mode](https://github.com/SandeepBaskaran/design-mode), [Onlook](https://github.com/onlook-dev/onlook), [DragDiffusion](https://github.com/Yujun-Shi/DragDiffusion) | Shared attention, direct manipulation and precise editing |
| Human interaction | [Application Property Inspector](https://github.com/KRMRGold/Meta-Modules/blob/main/modules/application-property-inspector.md) | Reusable inspector contracts |
| Observability and evaluation | [Arize Phoenix](https://github.com/Arize-ai/phoenix) | Traces, evaluation and debugging |
| Infrastructure and security | [Cloud AI Roadmap](https://github.com/KRMRGold/Meta-Modules/blob/main/roadmaps/SMH-Tree-Cloud-AI-Roadmap.md) | Local/cloud experiments, infrastructure and learning |
| Coding-agent harnesses | [Aider](https://github.com/Aider-AI/aider), [OpenHands](https://github.com/All-Hands-AI/OpenHands), [Cline](https://github.com/cline/cline), [SWE-agent](https://github.com/SWE-agent/SWE-agent) | Reusable coding-agent backends, editing, execution and verification |
| Repository intelligence | [Tree-sitter](https://tree-sitter.github.io/tree-sitter/), [Language Server Protocol](https://microsoft.github.io/language-server-protocol/) | Repository maps, syntax-aware context and semantic navigation |
| Execution environments | [Dev Containers](https://containers.dev/), [Docker](https://docs.docker.com/) | Environment discovery, reproducibility and isolation evaluation |
| Agent harnesses | [Deep Agents](https://github.com/langchain-ai/deepagents), [Pi](https://github.com/badlogic/pi-mono), [OpenCode](https://github.com/anomalyco/opencode) | Context compaction, delegation, minimal execution loops and provider-independent coding |
| Repository event signaling and durable queues | [GitHub webhook events](https://docs.github.com/en/webhooks/webhook-events-and-payloads), [Notifications API](https://docs.github.com/en/rest/activity/notifications), [Actions events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [GitHub issue search](https://docs.github.com/en/search-github/searching-on-github/searching-issues-and-pull-requests), [runner security](https://docs.github.com/en/actions/reference/security/secure-use) | Read-only polling, task/CI handoff signals, event deduplication and trust boundaries; architecture section 7.9. Use human-driven browser/GitHub workflow first. |
| Hybrid agent sessions | [OpenCode agents](https://opencode.ai/docs/agents/), [compaction](https://opencode.ai/docs/compaction/) | Coordinator/worker sessions, fresh scoped context, persistent task state and compression; extend existing orchestration rather than building a parallel engine. |
| Local model inference | [Splash](https://github.com/incoai/splash), [llama.cpp](https://github.com/ggml-org/llama.cpp), [MiniCPM5-15B-A2.5B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) | Evaluate Apple Silicon-specific acceleration, cross-platform serving and sparse local worker models; runtime/hardware compatibility and performance not tested. |
| Platform harnesses | [Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python), [Codex](https://github.com/openai/codex), [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) | Session persistence, checkpointing, app-server interfaces, planning and approvals |
| Orchestration | [LangGraph](https://github.com/langchain-ai/langgraph), [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | Durable graph execution, handoffs, guardrails and tracing |
| Provider routing | [LiteLLM](https://github.com/BerriAI/litellm), [OpenRouter](https://openrouter.ai/) | Unified model interfaces, fallback routing and cost visibility |
| AI gateway and agent configuration | [Magpie](https://github.com/yetone/magpie), [reference](https://github.com/yetone/magpie/blob/main/docs/reference.md) | Evaluate reusable provider routing, request middleware, privacy masking, quota/context observability and shared agent configuration; see architecture section 16.4. README claims only; not adopted. |
| Browser execution | [Browser Use](https://github.com/browser-use/browser-use), [Playwright](https://github.com/microsoft/playwright) | Authorized browser workflows, browser control and execution feedback within service policies |
| Tool interoperability | [Model Context Protocol](https://github.com/modelcontextprotocol) | Standardized tool discovery and integration |
| Skill orchestration | [Noodle](https://github.com/poteto/noodle), [scheduling](https://github.com/poteto/noodle/blob/main/docs/concepts/scheduling.md), [events](https://github.com/poteto/noodle/blob/main/docs/concepts/events.md) | Agent-selected task scheduling via skill metadata, backlog state, event logs and runtime routing. Evaluate as architectural prior art; automatic worktree/merge behavior conflicts with the current Git consent defaults. Documented agent providers may require paid access. |
| Durable memory and learning | [Brainmaxxing](https://github.com/poteto/brainmaxxing), [Continual Learning](https://github.com/poteto/plugins/tree/main/continual-learning) | Selective reusable memory, reflection and retrospective transcript mining; evaluate scoped access, provenance and explicit review before promotion. |
| Codebase comprehension and review | [How](https://github.com/poteto/how), [pstack](https://github.com/poteto/plugins/tree/main/pstack) | Scoped exploration, multi-model comparison, architectural sketches, decision/evidence trails and blinded behavior evaluation; compare within existing guidance. |
| Runtime verification | [Verification Skill Example](https://github.com/poteto/verification-skill-example) | Feature-oriented test inventory, real interaction paths, accessibility snapshots and observable side-effect tests; fictional example omits the UI driver. |

Documentation inspected through 2026-12-17; these are research candidates, not adopted tools or verified runtime capabilities.

## Detailed reading

- Mimir-0: [design](https://github.com/gurgon-ai/mimir-0/blob/main/DESIGN.md), [field notes](https://github.com/gurgon-ai/mimir-0/blob/main/research/field_notes_local_model_cognition.md), [extensibility](https://github.com/gurgon-ai/mimir-0/blob/main/docs/EXTENSIBILITY.md), [API](https://github.com/gurgon-ai/mimir-0/blob/main/docs/API.md).
- Phoenix: [tracing](https://arize.com/docs/phoenix/get-started/get-started-tracing), [self-hosting](https://arize.com/docs/phoenix/self-hosting).
- External task iteration: the architecture section 7.9 records the user-supplied anecdote and proposed controlled experiment; it is not benchmark evidence.

## Research handling

Keep new references indexed here and substantive design implications in the relevant architecture section. Record experiments and measured results separately from hypotheses. Adoption requires an explicit decision and applicable verification; no catalog entry changes MVP acceptance criteria.
