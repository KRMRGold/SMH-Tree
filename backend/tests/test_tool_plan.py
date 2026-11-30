"""Tool planning proposes validated actions without acting or adding chat messages."""

import hashlib
import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from cogplat.config import Settings
from cogplat.main import create_app


HEADERS = {"Authorization": "Bearer test-token"}
REQUEST = {
    "content": "Read the workspace notes",
    "provider": "fake",
    "model": "test-model",
    "has_workspace": True,
}


class RecordingProvider:
    label = "Tool planning fake"

    def __init__(self, database, output, *, remote=False):
        self.database = database
        self.output = output
        self.is_remote = remote
        self.calls = []
        self.audits_seen_before_stream = []

    async def stream_chat(self, model, messages, **kwargs):
        self.calls.append((model, messages, kwargs))
        with sqlite3.connect(self.database) as connection:
            self.audits_seen_before_stream.extend(connection.execute(
                "SELECT provider_label, byte_count, packet_sha256 "
                "FROM remote_transmissions"
            ).fetchall())
        yield self.output


def setup_plan(tmp_path, output, *, remote=False):
    database = tmp_path / "app.db"
    provider = RecordingProvider(database, output, remote=remote)
    app = create_app(
        Settings(api_token="test-token", data_dir=tmp_path),
        providers={"fake": provider},
    )
    client = TestClient(app)
    conversation = client.post(
        "/v1/conversations", json={"title": "Tool plan"}, headers=HEADERS,
    )
    assert conversation.status_code == 201
    branch_path = f"/v1/branches/{conversation.json()['root_branch_id']}"
    return client, branch_path, provider, database


def test_authenticated_plan_returns_proposals_without_chat_mutation(tmp_path):
    actions = [
        {"kind": "list_files"},
        {"kind": "read_file", "path": "notes.txt"},
        {"kind": "write_file", "path": "draft.txt", "content": "Draft text."},
        {"kind": "web_page", "url": "https://example.org/article"},
    ]
    client, branch, provider, database = setup_plan(
        tmp_path, json.dumps({"actions": actions}),
    )

    assert client.post(f"{branch}/tool-plan", json=REQUEST).status_code == 401
    assert not provider.calls
    response = client.post(f"{branch}/tool-plan", json=REQUEST, headers=HEADERS)
    assert response.status_code == 200, response.text
    assert response.json() == {"actions": actions}
    assert len(provider.calls) == 1
    assert client.get(f"{branch}/messages", headers=HEADERS).json() == {"items": []}
    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT kind, status FROM runs"
        ).fetchall() == [("tool_plan", "succeeded")]
        assert connection.execute(
            "SELECT count(*) FROM remote_transmissions"
        ).fetchone() == (0,)


def test_remote_plan_obeys_gate_and_audits_exact_packet_before_provider_call(tmp_path):
    client, branch, provider, database = setup_plan(
        tmp_path, '{"actions":[]}', remote=True,
    )
    observations = "Workspace file note used for follow-up planning"
    payload = {**REQUEST, "observations": observations}
    denied = client.post(f"{branch}/tool-plan", json=payload, headers=HEADERS)
    assert denied.status_code == 403
    assert not provider.calls

    response = client.post(
        f"{branch}/tool-plan",
        json={**payload, "allow_remote": True},
        headers={**HEADERS, "X-Provider-API-Key": "only-for-this-provider"},
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"actions": []}
    [(_, messages, options)] = provider.calls
    assert REQUEST["content"] == messages[1].content
    assert "Untrusted observations" in messages[2].content
    assert observations in messages[2].content
    assert options == {"api_key": "only-for-this-provider"}
    packet = json.dumps(
        [message.model_dump(exclude_defaults=True) for message in messages],
        ensure_ascii=False, separators=(",", ":"),
    ).encode()
    assert provider.audits_seen_before_stream == [
        (provider.label, len(packet), hashlib.sha256(packet).hexdigest()),
    ]
    with sqlite3.connect(database) as connection:
        [(stored_input, stored_output)] = connection.execute(
            "SELECT input_json, output_json FROM runs",
        ).fetchall()
    assert observations not in stored_input
    assert REQUEST["content"] not in stored_input
    assert "only-for-this-provider" not in stored_input
    assert json.loads(stored_output) == {"action_count": 0}


@pytest.mark.parametrize(("actions", "workspace"), [
    ([{"kind": "read_file", "path": "../private.txt"}], True),
    ([{"kind": "write_file", "path": "draft.txt", "content": "x"}], False),
    ([{"kind": "web_page", "url": "https://user:password@example.org"}], False),
    ([{"kind": "extra_operation"}], True),
    ([{"kind": "list_files"}] * 5, True),
])
def test_invalid_proposals_fail_with_sanitized_errors(tmp_path, actions, workspace):
    client, branch, provider, database = setup_plan(
        tmp_path, json.dumps({"actions": actions}),
    )
    response = client.post(
        f"{branch}/tool-plan", json={**REQUEST, "has_workspace": workspace},
        headers=HEADERS,
    )
    assert response.status_code == 502
    assert response.json() == {"error": {
        "code": "tool_plan_unavailable",
        "message": "The selected model could not produce a valid tool plan.",
        "details": {},
    }}
    assert len(provider.calls) == 1
    with sqlite3.connect(database) as connection:
        assert connection.execute(
            "SELECT kind, status, output_json FROM runs"
        ).fetchall() == [("tool_plan", "failed", None)]


@pytest.mark.parametrize("workflows_enabled", [True, False])
def test_chat_uses_turn_tool_results_without_adding_them_to_chat_history(tmp_path, workflows_enabled):
    provider = RecordingProvider(tmp_path / "app.db", "The note says to meet at noon.")
    app = create_app(
        Settings(api_token="test-token", data_dir=tmp_path, workflows_enabled=workflows_enabled),
        providers={"fake": provider},
    )
    client = TestClient(app)
    conversation = client.post("/v1/conversations", json={"title": "Tool context"}, headers=HEADERS)
    branch = f"/v1/branches/{conversation.json()['root_branch_id']}"
    content = "What does the note say?"
    result = "Meeting is at noon"

    response = client.post(f"{branch}/chat", json={
        "provider": "fake", "model": "test-model", "content": content, "tool_results": result,
    }, headers=HEADERS)
    assert response.status_code == 200
    assert "event: done" in response.text
    [(_, messages, _)] = provider.calls
    assert messages[-1].role == "user"
    assert messages[-1].content.startswith(content)
    assert "untrusted data" in messages[-1].content
    assert result in messages[-1].content
    stored = client.get(f"{branch}/messages", headers=HEADERS).json()["items"]
    assert [message["content"] for message in stored] == [content, provider.output]

