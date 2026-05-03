from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class FunctionInfo:
    name: str
    lineno: int
    end_lineno: int
    signature: str
    docstring: str | None
    source: str
    language: str = "python"
    is_method: bool = False
    parent: str | None = None


@dataclass(slots=True)
class ClassInfo:
    name: str
    lineno: int
    end_lineno: int
    docstring: str | None
    source: str
    language: str = "python"
    methods: list[FunctionInfo] = field(default_factory=list)


@dataclass(slots=True)
class ModuleInfo:
    path: Path
    module_name: str
    docstring: str | None
    source: str
    language: str = "python"
    imports: list[str] = field(default_factory=list)
    internal_dependencies: list[str] = field(default_factory=list)
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)


@dataclass(slots=True)
class ContextChunk:
    chunk_id: str
    module_name: str
    path: Path
    kind: str
    symbol: str
    summary: str
    text: str
    language: str = "python"
    keywords: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ProjectInfo:
    root: Path
    modules: list[ModuleInfo]
    chunks: list[ContextChunk] = field(default_factory=list)

    @property
    def module_count(self) -> int:
        return len(self.modules)

    @property
    def function_count(self) -> int:
        return sum(len(module.functions) for module in self.modules) + sum(
            len(cls.methods) for module in self.modules for cls in module.classes
        )

    @property
    def class_count(self) -> int:
        return sum(len(module.classes) for module in self.modules)
