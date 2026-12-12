# SMH-Tree

A local-first desktop platform for persistent, branching, memory-backed AI conversations with an epistemic record of claims, evidence, and contradictions.

Explore alternative lines of thought while retaining the context and evidence behind each conversation.

**Core mechanics:** Branch conversations from existing context, checkpoint workflows, and explicitly extract claims. See the recorded project status for the distinction between accepted and candidate functionality.

**Development:** Human-directed architecture and AI-assisted implementation using a Python backend, uv, and an Electron desktop shell. The specifications, setup instructions and verification records below describe the current scope.


## Project status

**Recorded accepted baseline:** M7 — Checkpointed workflows and explicit claim extraction (backend 0.7.0; 83 CI tests and 83 user-reported Windows tests passed).

**Recorded active candidate:** M8 — Desktop shell (backend 0.8.1, desktop 0.8.3), not yet accepted. CI and partial Windows verification are recorded; remaining Windows backend and manual checks are outstanding. See the maintenance checkpoint for exact evidence and next steps. Local checkout state is not established by this README.

## Documentation map

| Document | Authority |
| --- | --- |
| [Build specification](Build-spec.md) | MVP requirements, sequencing and acceptance criteria |
| [Distributed Cognitive Architecture](Distributed-Cognitive-Architecture.md) | Long-term vision and proposed subsystem designs |
| [Maintenance](docs/MAINTENANCE.md) | Current recorded state and resume checkpoint |
| [Test record](docs/TEST_RECORD.md) | Candidate-specific verification evidence |
| [Decisions](docs/decisions.md) | Accepted engineering decisions |
| [Research catalog](docs/RESEARCH.md) | Prior art and research navigation |
| [Guidance adoptions](guidance-adoptions.yml) | Adopted external guidance revisions |

The build specification governs MVP scope; research proposals do not imply implementation or acceptance.

## Backend development

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

From the backend/ directory:

```powershell
uv sync --dev
$env:COGPLAT_API_TOKEN = (python -c "import secrets; print(secrets.token_urlsafe(32))")
uv run uvicorn cogplat.main:create_app --factory --host 127.0.0.1 --port 8000
```

The backend refuses to start without COGPLAT_API_TOKEN. Set COGPLAT_DATA_DIR to override the platform's default application-data directory.

Every API request, including health and OpenAPI, requires:

```text
Authorization: Bearer <COGPLAT_API_TOKEN>
```

The API binds to loopback only. Do not expose it to a network interface.

Run tests from backend/:

```powershell
uv run pytest
```

## API

All routes require bearer authentication.

- GET /v1/health — backend, package, and database status.
- GET /v1/openapi.json — authenticated OpenAPI schema.
- GET/POST /v1/projects — list and create projects.
- GET/POST /v1/conversations — list and create conversations; creation also creates the root branch.
- GET /v1/conversations/{id}/branches — list a conversation's branches.
- POST /v1/branches — fork a branch from a visible message.
- GET /v1/branches/{id}/messages — resolved inherited history.
- POST /v1/branches/{id}/messages — append a message to a branch.

The backend also provides Ollama and OpenAI-compatible provider adapters, streamed chat, remote-transmission authorization and audit, and scoped memory APIs with search and lifecycle management. The recorded M7 baseline also includes context compilation, epistemic records and checkpointed workflows. M8 desktop acceptance is pending; consult the maintenance record.
