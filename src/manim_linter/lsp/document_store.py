from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse, unquote


@dataclass(slots=True)
class TextDocumentState:
    uri: str
    path: str
    text: str
    version: int
    revision: int = 0


class DocumentStore:
    def __init__(self) -> None:
        self._docs: dict[str, TextDocumentState] = {}

    @staticmethod
    def uri_to_path(uri: str) -> str:
        parsed = urlparse(uri)
        if parsed.scheme != "file":
            return uri
        return unquote(parsed.path)

    def open(self, *, uri: str, text: str, version: int) -> TextDocumentState:
        state = TextDocumentState(uri=uri, path=self.uri_to_path(uri), text=text, version=version, revision=0)
        self._docs[uri] = state
        return state

    def update(self, *, uri: str, text: str, version: int) -> TextDocumentState | None:
        state = self._docs.get(uri)
        if state is None:
            return None
        state.text = text
        state.version = version
        state.revision += 1
        return state

    def get(self, uri: str) -> TextDocumentState | None:
        return self._docs.get(uri)

    def close(self, uri: str) -> None:
        self._docs.pop(uri, None)
