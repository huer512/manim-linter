from __future__ import annotations

import threading
from dataclasses import asdict

from manim_linter.engine import LintOptions, lint_source
from manim_linter.lsp.diagnostic_mapper import to_lsp_lite
from manim_linter.lsp.document_store import DocumentStore

try:
    from lsprotocol.types import (
        DidChangeTextDocumentParams,
        DidCloseTextDocumentParams,
        DidOpenTextDocumentParams,
        DidSaveTextDocumentParams,
        Diagnostic,
        TEXT_DOCUMENT_DID_CHANGE,
        TEXT_DOCUMENT_DID_CLOSE,
        TEXT_DOCUMENT_DID_OPEN,
        TEXT_DOCUMENT_DID_SAVE,
    )
    from pygls.server import LanguageServer
except Exception:  # pragma: no cover
    LanguageServer = None  # type: ignore[assignment]


class DebouncedScheduler:
    def __init__(self, delay_s: float = 0.35) -> None:
        self.delay_s = delay_s
        self._timers: dict[str, threading.Timer] = {}
        self._revisions: dict[str, int] = {}

    def schedule(self, key: str, revision: int, callback) -> None:
        old = self._timers.pop(key, None)
        if old is not None:
            old.cancel()
        self._revisions[key] = revision
        timer = threading.Timer(self.delay_s, callback)
        self._timers[key] = timer
        timer.start()

    def is_latest(self, key: str, revision: int) -> bool:
        return self._revisions.get(key) == revision

    def cancel(self, key: str) -> None:
        old = self._timers.pop(key, None)
        if old is not None:
            old.cancel()
        self._revisions.pop(key, None)


def create_server() -> "LanguageServer":
    if LanguageServer is None:
        raise RuntimeError("pygls/lsprotocol 未安装，无法启动 LSP 服务。")
    server = LanguageServer("manim-linter", "0.2.0")
    docs = DocumentStore()
    scheduler = DebouncedScheduler(delay_s=0.35)

    def _publish(uri: str, revision: int) -> None:
        state = docs.get(uri)
        if state is None:
            return
        if not scheduler.is_latest(uri, revision):
            return
        result = lint_source(
            state.text,
            file_path=state.path,
            options=LintOptions(occlusion_geometry="manim_points"),
        )
        payload = [Diagnostic(**asdict(to_lsp_lite(d))) for d in result.diagnostics]
        server.publish_diagnostics(uri, payload)

    @server.feature(TEXT_DOCUMENT_DID_OPEN)
    def _did_open(ls: LanguageServer, params: DidOpenTextDocumentParams) -> None:
        item = params.text_document
        state = docs.open(uri=item.uri, text=item.text, version=item.version)
        _publish(item.uri, state.revision)

    @server.feature(TEXT_DOCUMENT_DID_CHANGE)
    def _did_change(ls: LanguageServer, params: DidChangeTextDocumentParams) -> None:
        if not params.content_changes:
            return
        content = params.content_changes[-1].text
        state = docs.update(uri=params.text_document.uri, text=content, version=params.text_document.version)
        if state is None:
            state = docs.open(uri=params.text_document.uri, text=content, version=params.text_document.version)
        scheduler.schedule(
            params.text_document.uri,
            state.revision,
            lambda: _publish(params.text_document.uri, state.revision),
        )

    @server.feature(TEXT_DOCUMENT_DID_SAVE)
    def _did_save(ls: LanguageServer, params: DidSaveTextDocumentParams) -> None:
        state = docs.get(params.text_document.uri)
        if state is None:
            return
        scheduler.cancel(params.text_document.uri)
        _publish(params.text_document.uri, state.revision)

    @server.feature(TEXT_DOCUMENT_DID_CLOSE)
    def _did_close(ls: LanguageServer, params: DidCloseTextDocumentParams) -> None:
        scheduler.cancel(params.text_document.uri)
        docs.close(params.text_document.uri)
        server.publish_diagnostics(params.text_document.uri, [])

    return server


def main() -> int:
    server = create_server()
    server.start_io()
    return 0
