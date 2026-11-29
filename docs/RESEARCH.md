# Research and prior art

Navigation catalog for research candidates, not an implementation plan. The [architecture](../Distributed-Cognitive-Architecture.md) owns design details; the [build specification](../Build-spec.md) owns MVP scope. References below are collected from existing architecture documentation; inclusion does not establish independent verification, compatibility or adoption.

| Domain | Reference | Research purpose |
| --- | --- | --- |
| Knowledge and memory | [Mimir-0](https://github.com/gurgon-ai/mimir-0) | Provenance, typed memory, consolidation and failure safeguards |
| Context engineering | [Contextual Discovery and Consideration Architecture](https://github.com/KRMRGold/Meta-Modules/blob/main/modules/contextual-discovery-and-consideration.md) | Scoped discovery and selection |
| Cognitive orchestration | [HashiCorp Agent Skills](https://github.com/hashicorp/agent-skills) | Skill packaging, routing and evaluation |
| Model intelligence | [Inkling 2 Mini](https://thinkingmachines.ai/news/inkling-2-mini/) | Compute-adaptive inference and internal recurrence |
| Human interaction | [Cursor Design Mode](https://cursor.com/blog/design-mode), [Put-That-There](https://doi.org/10.1145/800250.807503), [Sketch-n-Sketch](https://ravichugh.github.io/sketch-n-sketch/), [Design Mode](https://github.com/SandeepBaskaran/design-mode), [Onlook](https://github.com/onlook-dev/onlook), [DragDiffusion](https://github.com/Yujun-Shi/DragDiffusion) | Shared attention, direct manipulation and precise editing |
| Human interaction | [Application Property Inspector](https://github.com/KRMRGold/Meta-Modules/blob/main/modules/application-property-inspector.md) | Reusable inspector contracts |
| Observability and evaluation | [Arize Phoenix](https://github.com/Arize-ai/phoenix) | Traces, evaluation and debugging |
| Infrastructure and security | [Cloud AI Roadmap](https://github.com/KRMRGold/Meta-Modules/blob/main/roadmaps/SMH-Tree-Cloud-AI-Roadmap.md) | Local/cloud experiments, infrastructure and learning |

## Detailed reading

- Mimir-0: [design](https://github.com/gurgon-ai/mimir-0/blob/main/DESIGN.md), [field notes](https://github.com/gurgon-ai/mimir-0/blob/main/research/field_notes_local_model_cognition.md), [extensibility](https://github.com/gurgon-ai/mimir-0/blob/main/docs/EXTENSIBILITY.md), [API](https://github.com/gurgon-ai/mimir-0/blob/main/docs/API.md).
- Phoenix: [tracing](https://arize.com/docs/phoenix/get-started/get-started-tracing), [self-hosting](https://arize.com/docs/phoenix/self-hosting).
- External task iteration: the architecture section 7.9 records the user-supplied anecdote and proposed controlled experiment; it is not benchmark evidence.

## Research handling

Keep new references indexed here and substantive design implications in the relevant architecture section. Record experiments and measured results separately from hypotheses. Adoption requires an explicit decision and applicable verification; no catalog entry changes MVP acceptance criteria.
