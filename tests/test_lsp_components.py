from __future__ import annotations

import time
import unittest

from manim_linter.diagnostics import Diagnostic, Severity
from manim_linter.lsp.diagnostic_mapper import to_lsp_lite
from manim_linter.lsp.document_store import DocumentStore
from manim_linter.lsp.server import DebouncedScheduler, create_server


class DocumentStoreTest(unittest.TestCase):
    def test_open_update_close(self) -> None:
        store = DocumentStore()
        state = store.open(uri="file:///tmp/demo.py", text="a=1\n", version=1)
        self.assertEqual(state.path, "/tmp/demo.py")
        updated = store.update(uri="file:///tmp/demo.py", text="a=2\n", version=2)
        self.assertIsNotNone(updated)
        self.assertEqual(updated.revision, 1)  # type: ignore[union-attr]
        store.close("file:///tmp/demo.py")
        self.assertIsNone(store.get("file:///tmp/demo.py"))


class MapperTest(unittest.TestCase):
    def test_map_severity_and_range(self) -> None:
        diag = Diagnostic(
            code="ML101",
            message="bad arg",
            severity=Severity.ERROR,
            file_path="demo.py",
            line=3,
            column=5,
        )
        out = to_lsp_lite(diag)
        self.assertEqual(out.severity, 1)
        self.assertEqual(out.range["start"]["line"], 2)
        self.assertEqual(out.range["start"]["character"], 5)


class SchedulerTest(unittest.TestCase):
    def test_latest_revision_wins(self) -> None:
        scheduler = DebouncedScheduler(delay_s=0.05)
        calls: list[str] = []
        scheduler.schedule("u", 1, lambda: calls.append("r1"))
        scheduler.schedule("u", 2, lambda: calls.append("r2"))
        time.sleep(0.12)
        self.assertEqual(calls, ["r2"])
        self.assertTrue(scheduler.is_latest("u", 2))
        self.assertFalse(scheduler.is_latest("u", 1))


class ServerBootstrapTest(unittest.TestCase):
    def test_create_server_or_raise_runtime(self) -> None:
        try:
            server = create_server()
        except RuntimeError as exc:
            self.assertIn("pygls", str(exc))
        else:
            self.assertIsNotNone(server)


if __name__ == "__main__":
    unittest.main()
