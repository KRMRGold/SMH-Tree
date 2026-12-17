"""Validated inputs and results for a model's proposed tool actions."""

import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, field_validator


class ToolPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    content: str = Field(min_length=1, max_length=20_000)
    provider: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    model: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    allow_remote: bool = False
    has_workspace: bool
    observations: str | None = Field(default=None, min_length=1, max_length=16_000)

    @field_validator("content")
    @classmethod
    def require_request_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Describe what the tools should do.")
        return value


_INVALID_PATH_CHAR = re.compile(r'[<>:"\\|?*\x00-\x1f\x7f]')
_RESERVED_PATH_NAME = re.compile(r"(?i)^(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)")


def _check_path(path: str) -> str:
    if _INVALID_PATH_CHAR.search(path) or any(
        not part or part.endswith((" ", ".")) or _RESERVED_PATH_NAME.match(part)
        for part in path.split("/")
    ):
        raise ValueError("Use a workspace-relative path with forward slashes.")
    return path


WorkspacePath = Annotated[
    str, StringConstraints(min_length=1, max_length=1024), AfterValidator(_check_path),
]


class _Action(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ListFilesAction(_Action):
    kind: Literal["list_files"]
    path: WorkspacePath | Literal["."] | None = None


class ReadFileAction(_Action):
    kind: Literal["read_file"]
    path: WorkspacePath


class WriteFileAction(_Action):
    kind: Literal["write_file"]
    path: WorkspacePath
    content: str = Field(max_length=12_000)


class CreateFolderAction(_Action):
    kind: Literal["create_folder"]
    path: WorkspacePath


class WebSearchAction(_Action):
    kind: Literal["web_search"]
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class WebPageAction(_Action):
    kind: Literal["web_page"]
    url: str = Field(min_length=1, max_length=2048)

    @field_validator("url")
    @classmethod
    def require_https_url(cls, url: str) -> str:
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.port not in {None, 443}
            or parsed.username is not None or parsed.password is not None
            or "\\" in url or any(ord(character) <= 32 or ord(character) == 127 for character in url)
        ):
            raise ValueError("Use a public HTTPS URL without embedded credentials.")
        return url


ToolAction = Annotated[
    ListFilesAction | ReadFileAction | WriteFileAction | CreateFolderAction | WebSearchAction | WebPageAction,
    Field(discriminator="kind"),
]
WorkspaceAction = ListFilesAction | ReadFileAction | WriteFileAction | CreateFolderAction


class ToolPlanResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    actions: list[ToolAction] = Field(max_length=4)
