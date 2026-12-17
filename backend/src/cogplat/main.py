"""FastAPI application factory and authenticated API endpoints."""

from __future__ import annotations

import json
import secrets
from collections.abc import Mapping

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from cogplat import __version__
from cogplat.config import Settings, ensure_data_dir, load_settings
from cogplat.db.connection import apply_migrations, connect_db
from cogplat.domain.chat import ChatRequest, ClaimExtractionRequest
from cogplat.domain.context import ContextCompileError
from cogplat.domain.memory import MemoryCreate, MemoryLifecycleUpdate
from cogplat.domain.time import utc_now
from cogplat.domain.tool_plan import ToolPlanRequest, ToolPlanResult
from cogplat.domain.epistemic import (
    ClaimAssessmentCreate, ClaimCreate, ClaimRelationCreate, ClaimStatusCreate,
    EvidenceCreate, OpenQuestionCreate, OpenQuestionUpdate, SourceCreate,
)
from cogplat.domain.conversation import (
    BranchFork,
    ConversationCreate,
    MessageCreate,
    ProjectCreate,
)
from cogplat.providers.base import ModelProvider, ProviderError
from cogplat.providers.registry import build_registry
from cogplat.repos import context_snapshots as snapshot_repo
from cogplat.repos import runs as run_repo
from cogplat.repos import transmissions as transmission_repo
from cogplat.services import chat as chat_service
from cogplat.services import conversations as conversation_service
from cogplat.services import memory as memory_service
from cogplat.services import epistemic as epistemic_service
from cogplat.services import remote_gate
from cogplat.services import tool_plan as tool_plan_service
from cogplat.services import workflows as workflow_service
from cogplat.services import search as search_service
from cogplat.services import web_tools
from cogplat.services.permissions import InvalidAccessContext, build_access_context


class WebPageToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    url: str = Field(min_length=1, max_length=2048)


class WebSearchToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    server_url: str = Field(min_length=1, max_length=2048)
    query: str = Field(min_length=1, max_length=300)


def invoke_web_tool(tool, *arguments):
    try:
        return tool(*arguments)
    except web_tools.ToolInputError as exc:
        raise HTTPException(
            status_code=400, detail={"code": "invalid_tool_input", "message": str(exc)}
        ) from exc
    except web_tools.ToolUnavailableError as exc:
        raise HTTPException(
            status_code=502, detail={"code": "web_tool_unavailable", "message": str(exc)}
        ) from exc


def create_app(
    settings: Settings | None = None,
    providers: Mapping[str, ModelProvider] | None = None,
) -> FastAPI:
    """Create the API, prepare its local database, and require bearer auth."""

    runtime_settings = settings if settings is not None else load_settings()
    data_dir = ensure_data_dir(runtime_settings.data_dir)
    database_path = data_dir / "app.db"

    connection = connect_db(database_path)
    try:
        schema_version = apply_migrations(connection)
    finally:
        connection.close()

    app = FastAPI(
        title="SMH-Tree API",
        version=__version__,
        openapi_url=None,
        docs_url=None,
        redoc_url=None,
    )
    app.state.database_path = database_path
    app.state.checkpoint_path = data_dir / "checkpoints.db"
    app.state.providers = dict(providers) if providers is not None else build_registry(runtime_settings)
    bearer = HTTPBearer(auto_error=False)

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict):
            error = {
                "code": detail.get("code", "http_error"),
                "message": detail.get("message", "Request failed."),
                "details": detail.get("details", {}),
            }
        else:
            error = {"code": "http_error", "message": str(detail), "details": {}}
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": error},
            headers=exc.headers,
        )

    def require_token(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> None:
        if credentials is None or not secrets.compare_digest(
            credentials.credentials, runtime_settings.api_token
        ):
            raise HTTPException(
                status_code=401,
                detail={"code": "unauthorized", "message": "A valid bearer token is required."},
                headers={"WWW-Authenticate": "Bearer"},
            )

    def open_database():
        # FastAPI may run dependency setup, the handler, and cleanup on
        # different workers. This connection is used sequentially by one request.
        connection = connect_db(app.state.database_path, check_same_thread=False)
        try:
            yield connection
        finally:
            connection.close()

    def not_found(message: str = "Resource not found.") -> HTTPException:
        return HTTPException(
            status_code=404,
            detail={"code": "not_found", "message": message},
        )

    @app.post("/v1/tools/web-page", dependencies=[Depends(require_token)])
    def read_web_page(payload: WebPageToolRequest):
        return invoke_web_tool(web_tools.read_web_page, payload.url)

    @app.post("/v1/tools/web-search", dependencies=[Depends(require_token)])
    def search_web(payload: WebSearchToolRequest):
        return invoke_web_tool(web_tools.search_web, payload.server_url, payload.query)

    @app.get("/v1/health", dependencies=[Depends(require_token)])
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "version": __version__,
            "schema_version": schema_version,
            "capabilities": {
                "sqlite": True,
                "sqlite_fts5": True,
                "branching": True,
                "chat": True,
                "streaming": True,
                "memory": True,
                "epistemic": True,
                "workflows": runtime_settings.workflows_enabled,
            },
        }

    @app.get("/v1/projects", dependencies=[Depends(require_token)])
    def get_projects(connection=Depends(open_database)) -> dict[str, object]:
        return {"items": conversation_service.list_projects(connection)}

    @app.post("/v1/projects", status_code=201, dependencies=[Depends(require_token)])
    def post_project(
        payload: ProjectCreate, connection=Depends(open_database)
    ) -> dict[str, object]:
        with connection:
            project = conversation_service.create_project(
                connection, payload.name, payload.description
            )
        return project

    @app.get("/v1/conversations", dependencies=[Depends(require_token)])
    def get_conversations(
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ) -> dict[str, object]:
        return {"items": conversation_service.list_conversations(connection, project_id)}

    @app.post("/v1/conversations", status_code=201, dependencies=[Depends(require_token)])
    def post_conversation(
        payload: ConversationCreate, connection=Depends(open_database)
    ) -> dict[str, object]:
        try:
            return conversation_service.create_conversation(
                connection, payload.title, payload.project_id
            )
        except conversation_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc

    @app.get(
        "/v1/conversations/{conversation_id}/branches",
        dependencies=[Depends(require_token)],
    )
    def get_branches(
        conversation_id: str, connection=Depends(open_database)
    ) -> dict[str, object]:
        try:
            return {"items": conversation_service.list_branches(connection, conversation_id)}
        except conversation_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc

    @app.post("/v1/branches", status_code=201, dependencies=[Depends(require_token)])
    def post_branch(
        payload: BranchFork, connection=Depends(open_database)
    ) -> dict[str, object]:
        try:
            return conversation_service.fork_branch(
                connection, payload.parent_branch_id, payload.fork_message_id, payload.name
            )
        except conversation_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except conversation_service.InvalidFork as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "invalid_fork", "message": str(exc)},
            ) from exc

    @app.get(
        "/v1/branches/{branch_id}/messages",
        dependencies=[Depends(require_token)],
    )
    def get_messages(
        branch_id: str, connection=Depends(open_database)
    ) -> dict[str, object]:
        try:
            return {"items": conversation_service.resolve_history(connection, branch_id)}
        except conversation_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc

    @app.post(
        "/v1/branches/{branch_id}/messages",
        status_code=201,
        dependencies=[Depends(require_token)],
    )
    def post_message(
        branch_id: str,
        payload: MessageCreate,
        connection=Depends(open_database),
    ) -> dict[str, object]:
        try:
            return conversation_service.append_message(
                connection, branch_id, payload.role, payload.participant,
                payload.content, payload.model_ref,
            )
        except conversation_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except Exception as exc:
            import sqlite3
            if isinstance(exc, sqlite3.IntegrityError):
                raise HTTPException(
                    status_code=409,
                    detail={"code": "message_conflict", "message": "Message could not be appended."},
                ) from exc
            raise

    @app.get("/v1/providers", dependencies=[Depends(require_token)])
    def get_providers() -> dict[str, object]:
        return {
            "items": [
                {"id": key, "label": provider.label, "is_remote": provider.is_remote}
                for key, provider in app.state.providers.items()
            ]
        }

    @app.get("/v1/providers/{provider_id}/models", dependencies=[Depends(require_token)])
    async def get_provider_models(
        provider_id: str,
        x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    ) -> dict[str, object]:
        provider = app.state.providers.get(provider_id)
        if provider is None:
            raise not_found("Provider not found.")
        try:
            if provider.is_remote:
                models = await provider.list_models(api_key=x_provider_api_key)
            else:
                models = await provider.list_models()
            return {"items": models}
        except ProviderError as exc:
            raise HTTPException(
                status_code=502,
                detail={"code": "provider_error", "message": str(exc)},
            ) from exc

    @app.post(
        "/v1/branches/{branch_id}/tool-plan",
        dependencies=[Depends(require_token)],
        response_model=ToolPlanResult,
        response_model_exclude_none=True,
    )
    async def post_tool_plan(
        branch_id: str,
        payload: ToolPlanRequest,
        x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    ) -> ToolPlanResult:
        provider = app.state.providers.get(payload.provider)
        if provider is None:
            raise not_found("Provider not found.")
        if provider.is_remote and not payload.allow_remote:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "remote_not_allowed",
                    "message": "Remote transmission is disabled for this tool plan.",
                },
            )
        connection = connect_db(app.state.database_path)
        try:
            return await tool_plan_service.propose_tools(
                connection, branch_id, payload, provider, x_provider_api_key,
            )
        except LookupError as exc:
            raise not_found(str(exc)) from exc
        except remote_gate.RemoteNotAllowed as exc:
            raise HTTPException(
                status_code=403,
                detail={"code": "remote_not_allowed", "message": str(exc)},
            ) from exc
        except tool_plan_service.ToolPlanUnavailable as exc:
            raise HTTPException(
                status_code=502,
                detail={"code": "tool_plan_unavailable", "message": str(exc)},
            ) from exc
        finally:
            connection.close()

    @app.post(
        "/v1/branches/{branch_id}/chat",
        dependencies=[Depends(require_token)],
    )
    async def post_chat(
        branch_id: str,
        payload: ChatRequest,
        request: Request,
        x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    ):
        provider = app.state.providers.get(payload.provider)
        if provider is None:
            raise not_found("Provider not found.")
        if provider.is_remote and not payload.allow_remote:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "remote_not_allowed",
                    "message": "Remote transmission is disabled for this chat turn.",
                },
            )

        connection = connect_db(app.state.database_path)
        if runtime_settings.workflows_enabled:
            try:
                run, initial_state = workflow_service.start_chat(
                    connection, branch_id, payload.content, payload.provider,
                    payload.model, payload.allow_remote, images=payload.images,
                    tool_results=payload.tool_results,
                )
            except LookupError as exc:
                connection.close()
                raise not_found(str(exc)) from exc

            async def workflow_event_stream():
                try:
                    async for event, data in workflow_service.stream_chat_workflow(
                        str(app.state.database_path), str(app.state.checkpoint_path), connection, provider, initial_state,
                        provider_label=provider.label, provider_is_remote=provider.is_remote,
                        api_key=x_provider_api_key,
                        max_input_tokens=runtime_settings.default_max_input_tokens,
                        reserve_output_tokens=runtime_settings.default_reserve_output_tokens,
                    ):
                        yield f"event: {event}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"
                except ContextCompileError as exc:
                    yield f"event: error\ndata: {json.dumps({'run_id': str(run['id']), 'code': exc.code, 'message': str(exc)[:500]}, separators=(',', ':'))}\n\n"
                except Exception as exc:
                    yield f"event: error\ndata: {json.dumps({'run_id': str(run['id']), 'code': 'provider_error', 'message': (str(exc) or 'Workflow failed.')[:500]}, separators=(',', ':'))}\n\n"
                finally:
                    connection.close()

            return StreamingResponse(
                workflow_event_stream(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        try:
            run, step, messages = chat_service.prepare_chat(
                connection, branch_id, payload.content, payload.provider,
                payload.model, payload.allow_remote,
                runtime_settings.default_max_input_tokens,
                runtime_settings.default_reserve_output_tokens,
                provider.label,
                provider.is_remote,
                images=payload.images,
                tool_results=payload.tool_results,
            )
        except chat_service.ResourceNotFound as exc:
            connection.close()
            raise not_found(str(exc)) from exc
        except ContextCompileError as exc:
            connection.close()
            raise HTTPException(
                status_code=422,
                detail={"code": exc.code, "message": str(exc), "details": exc.details},
            ) from exc
        except Exception:
            connection.close()
            raise

        async def event_stream():
            try:
                async for event, data in chat_service.stream_chat_events(
                    connection, run, step, branch_id, payload.provider, provider,
                    payload.model, messages, api_key=x_provider_api_key,
                ):
                    yield f"event: {event}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"
            finally:
                connection.close()

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post(
        "/v1/messages/{message_id}/extract-claims",
        dependencies=[Depends(require_token)],
    )
    async def post_extract_claims(
        message_id: str,
        payload: ClaimExtractionRequest,
        x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    ):
        if not runtime_settings.workflows_enabled:
            raise HTTPException(status_code=503, detail={
                "code": "workflows_disabled", "message": "LangGraph workflows are disabled."
            })
        provider = app.state.providers.get(payload.provider)
        if provider is None:
            raise not_found("Provider not found.")
        if provider.is_remote and not payload.allow_remote:
            raise HTTPException(status_code=403, detail={
                "code": "remote_not_allowed",
                "message": "Remote transmission is disabled for this extraction.",
            })
        connection = connect_db(app.state.database_path)
        try:
            run, initial_state = workflow_service.create_extraction_run(
                connection, message_id, payload.provider, payload.model, payload.allow_remote
            )
            return await workflow_service.run_extraction_workflow(
                str(app.state.database_path), str(app.state.checkpoint_path), connection, provider, initial_state,
                provider_label=provider.label, api_key=x_provider_api_key,
            )
        except LookupError as exc:
            raise not_found(str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_extraction_output", "message": str(exc)
            }) from exc
        except workflow_service.remote_gate.RemoteNotAllowed as exc:
            raise HTTPException(status_code=403, detail={
                "code": "remote_not_allowed", "message": str(exc)
            }) from exc
        except ProviderError as exc:
            raise HTTPException(status_code=502, detail={
                "code": "provider_error", "message": str(exc)
            }) from exc
        finally:
            connection.close()


    @app.post(
        "/v1/runs/{run_id}/resume",
        dependencies=[Depends(require_token)],
    )
    async def post_resume_run(
        run_id: str,
        x_provider_api_key: str | None = Header(default=None, alias="X-Provider-API-Key"),
    ):
        if not runtime_settings.workflows_enabled:
            raise HTTPException(status_code=503, detail={
                "code": "workflows_disabled", "message": "LangGraph workflows are disabled."
            })
        connection = connect_db(app.state.database_path)
        run = None
        streaming = False
        try:
            run = run_repo.get_run(connection, run_id)
            if run is None:
                raise not_found("Run not found.")
            if run["kind"] not in {"chat_turn", "extract_claims"}:
                raise HTTPException(status_code=422, detail={
                    "code": "unsupported_run_kind", "message": "This run kind cannot be resumed."
                })
            if run["status"] == "succeeded":
                raise HTTPException(status_code=409, detail={
                    "code": "run_already_succeeded", "message": "A succeeded run cannot be resumed."
                })
            run_input = run.get("input_json") or {}
            provider_id = str(run_input.get("provider", ""))
            provider = app.state.providers.get(provider_id)
            if provider is None:
                raise not_found("The run's provider is not available.")
            if provider.is_remote and not bool(run.get("allow_remote")):
                raise HTTPException(status_code=403, detail={
                    "code": "remote_not_allowed", "message": "Remote transmission was not authorized for this run."
                })
            with connection:
                connection.execute(
                    "UPDATE runs SET status='running', error=NULL, finished_at=NULL WHERE id=?",
                    (run_id,),
                )
            if run["kind"] == "chat_turn":
                async def resumed_event_stream():
                    try:
                        async for event, data in workflow_service.stream_chat_workflow(
                            str(app.state.database_path), str(app.state.checkpoint_path), connection, provider, None,
                            provider_label=provider.label, provider_is_remote=provider.is_remote,
                            api_key=x_provider_api_key,
                            max_input_tokens=runtime_settings.default_max_input_tokens,
                            reserve_output_tokens=runtime_settings.default_reserve_output_tokens,
                            resume_run_id=run_id,
                        ):
                            yield f"event: {event}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"
                    except Exception as exc:
                        yield f"event: error\ndata: {json.dumps({'run_id': run_id, 'code': 'workflow_error', 'message': (str(exc) or 'Workflow failed.')[:500]}, separators=(',', ':'))}\n\n"
                    finally:
                        connection.close()
                streaming = True
                return StreamingResponse(
                    resumed_event_stream(), media_type="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
                )
            result = await workflow_service.run_extraction_workflow(
                str(app.state.database_path), str(app.state.checkpoint_path), connection, provider, None,
                provider_label=provider.label, api_key=x_provider_api_key,
                resume_run_id=run_id,
            )
            return result
        except LookupError as exc:
            raise not_found(str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_workflow_output", "message": str(exc)
            }) from exc
        except workflow_service.remote_gate.RemoteNotAllowed as exc:
            raise HTTPException(status_code=403, detail={
                "code": "remote_not_allowed", "message": str(exc)
            }) from exc
        except ProviderError as exc:
            raise HTTPException(status_code=502, detail={
                "code": "provider_error", "message": str(exc)
            }) from exc
        finally:
            # Streaming responses own the connection until the generator closes.
            if not streaming:
                connection.close()


    @app.get("/v1/memory", dependencies=[Depends(require_token)])
    def get_memory_items(
        q: str | None = Query(default=None, max_length=500),
        scope: str | None = Query(default=None),
        state: str = Query(default="active"),
        project_id: str | None = Query(default=None),
        conversation_id: str | None = Query(default=None),
        branch_id: str | None = Query(default=None),
        agent_id: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        connection=Depends(open_database),
    ) -> dict[str, object]:
        try:
            context = build_access_context(
                connection, project_id=project_id, conversation_id=conversation_id,
                branch_id=branch_id, agent_id=agent_id,
            )
            items = memory_service.list_memory(
                connection, context, query=q, scope=scope, state=state,
                limit=limit, offset=offset,
            )
            return {"items": items}
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_memory_context", "message": str(exc)
            }) from exc
        except memory_service.InvalidMemoryScope as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_memory_filter", "message": str(exc)
            }) from exc

    @app.post("/v1/memory", status_code=201, dependencies=[Depends(require_token)])
    def post_memory_item(payload: MemoryCreate, connection=Depends(open_database)):
        try:
            return memory_service.create_memory(connection, payload)
        except memory_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except memory_service.InvalidMemoryScope as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_memory_scope", "message": str(exc)
            }) from exc

    @app.get("/v1/memory/{memory_id}", dependencies=[Depends(require_token)])
    def get_memory_item(
        memory_id: str,
        project_id: str | None = Query(default=None),
        conversation_id: str | None = Query(default=None),
        branch_id: str | None = Query(default=None),
        agent_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(
                connection, project_id=project_id, conversation_id=conversation_id,
                branch_id=branch_id, agent_id=agent_id,
            )
            return memory_service.get_memory(connection, memory_id, context)
        except (memory_service.ResourceNotFound, InvalidAccessContext) as exc:
            raise not_found(str(exc)) from exc

    @app.patch("/v1/memory/{memory_id}", dependencies=[Depends(require_token)])
    def patch_memory_item(
        memory_id: str, payload: MemoryLifecycleUpdate,
        connection=Depends(open_database),
    ):
        try:
            return memory_service.update_memory_lifecycle(connection, memory_id, payload)
        except memory_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except memory_service.InvalidMemoryTransition as exc:
            raise HTTPException(status_code=409, detail={
                "code": "invalid_memory_transition", "message": str(exc)
            }) from exc



    @app.get("/v1/sources", dependencies=[Depends(require_token)])
    def get_sources(
        project_id: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return {"items": epistemic_service.list_sources(connection, context, limit, offset)}
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_context", "message": str(exc)
            }) from exc

    @app.post("/v1/sources", status_code=201, dependencies=[Depends(require_token)])
    def post_source(payload: SourceCreate, connection=Depends(open_database)):
        try:
            return epistemic_service.create_source(connection, payload)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except epistemic_service.InvalidEpistemicRecord as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_record", "message": str(exc)
            }) from exc

    @app.get("/v1/claims", dependencies=[Depends(require_token)])
    def get_claims(
        q: str | None = Query(default=None, max_length=500),
        project_id: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return {"items": epistemic_service.list_claims(
                connection, context, query=q, limit=limit, offset=offset
            )}
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_context", "message": str(exc)
            }) from exc

    @app.post("/v1/claims", status_code=201, dependencies=[Depends(require_token)])
    def post_claim(payload: ClaimCreate, connection=Depends(open_database)):
        try:
            return epistemic_service.create_claim(connection, payload)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc

    @app.get("/v1/claims/{claim_id}", dependencies=[Depends(require_token)])
    def get_claim(
        claim_id: str,
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return epistemic_service.get_claim(connection, claim_id, context)
        except (epistemic_service.ResourceNotFound, InvalidAccessContext) as exc:
            raise not_found(str(exc)) from exc

    @app.post("/v1/claims/{claim_id}/status", status_code=201, dependencies=[Depends(require_token)])
    def post_claim_status(
        claim_id: str,
        payload: ClaimStatusCreate,
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return epistemic_service.append_claim_status(connection, claim_id, payload, context)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except (epistemic_service.InvalidEpistemicRecord, InvalidAccessContext) as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_record", "message": str(exc)
            }) from exc

    @app.post("/v1/claims/{claim_id}/assessments", status_code=201, dependencies=[Depends(require_token)])
    def post_claim_assessment(
        claim_id: str,
        payload: ClaimAssessmentCreate,
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return epistemic_service.append_claim_assessment(connection, claim_id, payload, context)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_context", "message": str(exc)
            }) from exc

    @app.post("/v1/claims/{claim_id}/evidence", status_code=201, dependencies=[Depends(require_token)])
    def post_claim_evidence(
        claim_id: str,
        payload: EvidenceCreate,
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return epistemic_service.add_evidence(connection, claim_id, payload, context)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_context", "message": str(exc)
            }) from exc

    @app.post("/v1/claims/{claim_id}/relations", status_code=201, dependencies=[Depends(require_token)])
    def post_claim_relation(
        claim_id: str,
        payload: ClaimRelationCreate,
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return epistemic_service.add_relation(connection, claim_id, payload, context)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except (epistemic_service.InvalidEpistemicRecord, InvalidAccessContext) as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_record", "message": str(exc)
            }) from exc

    @app.get("/v1/open-questions", dependencies=[Depends(require_token)])
    def get_open_questions(
        project_id: str | None = Query(default=None),
        state: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            if state is not None and state not in {"open", "investigating", "answered", "dropped"}:
                raise HTTPException(status_code=422, detail={
                    "code": "invalid_question_state", "message": "Unknown open-question state."
                })
            return {"items": epistemic_service.list_open_questions(
                connection, context, state, limit, offset
            )}
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_epistemic_context", "message": str(exc)
            }) from exc

    @app.post("/v1/open-questions", status_code=201, dependencies=[Depends(require_token)])
    def post_open_question(payload: OpenQuestionCreate, connection=Depends(open_database)):
        try:
            return epistemic_service.create_open_question(connection, payload)
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc

    @app.patch("/v1/open-questions/{question_id}", dependencies=[Depends(require_token)])
    def patch_open_question(
        question_id: str,
        payload: OpenQuestionUpdate,
        project_id: str | None = Query(default=None),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(connection, project_id=project_id)
            return epistemic_service.update_open_question(
                connection, question_id, payload, context
            )
        except epistemic_service.ResourceNotFound as exc:
            raise not_found(str(exc)) from exc
        except (epistemic_service.InvalidEpistemicRecord, InvalidAccessContext) as exc:
            raise HTTPException(status_code=409, detail={
                "code": "invalid_question_transition", "message": str(exc)
            }) from exc



    @app.get("/v1/search", dependencies=[Depends(require_token)])
    def get_search(
        q: str = Query(min_length=1, max_length=500),
        project_id: str | None = Query(default=None),
        conversation_id: str | None = Query(default=None),
        branch_id: str | None = Query(default=None),
        scope: str | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=100),
        connection=Depends(open_database),
    ):
        try:
            context = build_access_context(
                connection, project_id=project_id, conversation_id=conversation_id,
                branch_id=branch_id,
            )
            return search_service.search_records(
                connection, context, q, memory_scope=scope, limit=limit
            )
        except InvalidAccessContext as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_search_context", "message": str(exc)
            }) from exc
        except memory_service.InvalidMemoryScope as exc:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_search_scope", "message": str(exc)
            }) from exc

    @app.get("/v1/settings", dependencies=[Depends(require_token)])
    def get_settings(connection=Depends(open_database)) -> dict[str, object]:
        rows = connection.execute(
            "SELECT key, value_json FROM settings WHERE key IN "
            "('share_global_memory_remote', 'share_user_memory_remote')"
        ).fetchall()
        values = {str(row["key"]): json.loads(str(row["value_json"])) for row in rows}
        return {
            "share_global_memory_remote": values.get("share_global_memory_remote", False),
            "share_user_memory_remote": values.get("share_user_memory_remote", False),
        }

    @app.patch("/v1/settings", dependencies=[Depends(require_token)])
    def patch_settings(
        payload: dict[str, StrictBool] = Body(...),
        connection=Depends(open_database),
    ) -> dict[str, object]:
        allowed = {"share_global_memory_remote", "share_user_memory_remote"}
        if not payload or set(payload) - allowed or any(type(value) is not bool for value in payload.values()):
            raise HTTPException(status_code=422, detail={
                "code": "invalid_settings", "message": "Only boolean remote-memory sharing settings may be updated."
            })
        with connection:
            for key, value in payload.items():
                connection.execute(
                    "INSERT INTO settings(key, value_json, updated_at) VALUES (?, ?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json, "
                    "updated_at=excluded.updated_at",
                    (key, json.dumps(value), utc_now()),
                )
        return get_settings(connection)

    @app.get("/v1/transmissions", dependencies=[Depends(require_token)])
    def get_transmissions(connection=Depends(open_database)) -> dict[str, object]:
        return {"items": transmission_repo.list_transmissions(connection)}

    @app.get("/v1/branches/{branch_id}/runs/latest", dependencies=[Depends(require_token)])
    def get_latest_branch_run(
        branch_id: str, connection=Depends(open_database)
    ) -> dict[str, object]:
        branch = connection.execute(
            "SELECT id FROM branches WHERE id = ?", (branch_id,)
        ).fetchone()
        if branch is None:
            raise not_found("Branch not found.")
        return {"run": run_repo.get_latest_chat_run_for_branch(connection, branch_id)}

    @app.get("/v1/runs/{run_id}", dependencies=[Depends(require_token)])
    def get_run(run_id: str, connection=Depends(open_database)) -> dict[str, object]:
        run = run_repo.get_run(connection, run_id)
        if run is None:
            raise not_found("Run not found.")
        return run

    @app.get("/v1/runs/{run_id}/context", dependencies=[Depends(require_token)])
    def get_run_context(run_id: str, connection=Depends(open_database)) -> dict[str, object]:
        run = run_repo.get_run(connection, run_id)
        if run is None:
            raise not_found("Run not found.")
        snapshot = snapshot_repo.get_snapshot(connection, run_id)
        if snapshot is None:
            raise not_found("Context snapshot not found for this run.")
        return snapshot

    @app.get("/v1/openapi.json", dependencies=[Depends(require_token)])
    def openapi_schema() -> dict[str, object]:
        return get_openapi(title=app.title, version=app.version, routes=app.routes)

    return app
