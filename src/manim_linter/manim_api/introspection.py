from __future__ import annotations

import importlib
import inspect
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from types import ModuleType
from typing import Any


def get_manim_version() -> str | None:
    try:
        return version("manim")
    except PackageNotFoundError:
        return None


@lru_cache(maxsize=1)
def import_manim() -> ModuleType | None:
    try:
        return importlib.import_module("manim")
    except Exception:
        return None


def resolve_runtime_object(qualified_name: str) -> Any | None:
    if not qualified_name.startswith("manim."):
        return None
    manim_module = import_manim()
    if manim_module is None:
        return None
    obj: Any = manim_module
    for part in qualified_name.split(".")[1:]:
        try:
            obj = getattr(obj, part)
        except Exception:
            return None
    return obj


@lru_cache(maxsize=2048)
def get_signature(qualified_name: str) -> inspect.Signature | None:
    obj = resolve_runtime_object(qualified_name)
    if obj is None:
        return None
    try:
        return inspect.signature(obj)
    except (TypeError, ValueError):
        return None


def resolve_scene_method_qualified_name(method_name: str) -> str | None:
    """若 manim.Scene 上存在该方法，返回稳定限定名 manim.Scene.<method>。"""
    if not method_name:
        return None
    manim_module = import_manim()
    if manim_module is None:
        return None
    try:
        scene_cls = getattr(manim_module, "Scene")
        if not inspect.isclass(scene_cls):
            return None
        if getattr(scene_cls, method_name, None) is None:
            return None
    except Exception:
        return None
    return f"manim.Scene.{method_name}"


@lru_cache(maxsize=512)
def get_source_code(qualified_name: str) -> str | None:
    """Return the source code of a runtime object, or None if unavailable."""
    obj = resolve_runtime_object(qualified_name)
    if obj is None:
        return None
    try:
        return inspect.getsource(obj)
    except (TypeError, OSError):
        return None


def resolve_method_on_class(class_qualified_name: str, method_name: str) -> str | None:
    """在指定 manim 类上解析实例方法；不存在时回退 manim.Mobject。"""
    if not class_qualified_name.startswith("manim.") or not method_name:
        return None
    candidates = [class_qualified_name]
    if class_qualified_name != "manim.Mobject":
        candidates.append("manim.Mobject")
    for cls_qn in candidates:
        obj = resolve_runtime_object(cls_qn)
        if obj is None or not inspect.isclass(obj):
            continue
        if getattr(obj, method_name, None) is None:
            continue
        return f"{cls_qn}.{method_name}"
    return None
