from __future__ import annotations

import re
from pathlib import Path

from .models import ClassInfo, ContextChunk, FunctionInfo, ModuleInfo

IMPORT_RE = re.compile(
    r'^\s*import\s+(?:[^"\']+\s+from\s+)?["\']([^"\']+)["\']|^\s*const\s+\w+\s*=\s*require\(["\']([^"\']+)["\']\)',
    re.MULTILINE,
)
CLASS_RE = re.compile(r"^\s*class\s+([A-Za-z_]\w*)", re.MULTILINE)
FUNCTION_RE = re.compile(
    r"^\s*(?:export\s+)?function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)|^\s*(?:export\s+)?const\s+([A-Za-z_]\w*)\s*=\s*\(([^)]*)\)\s*=>",
    re.MULTILINE,
)
METHOD_RE = re.compile(r"^\s*([A-Za-z_]\w*)\s*\(([^)]*)\)\s*\{", re.MULTILINE)


def parse_javascript_file(path: Path, root: Path) -> ModuleInfo:
    source = path.read_text(encoding="utf-8")
    rel_path = path.relative_to(root)
    module_name = ".".join(rel_path.with_suffix("").parts)
    language = "typescript" if path.suffix in {".ts", ".tsx"} else "javascript"
    imports = _extract_imports(source)
    module = ModuleInfo(
        path=rel_path,
        module_name=module_name,
        docstring=None,
        source=source,
        language=language,
        imports=imports,
    )

    module.classes = _extract_classes(source, language)
    module.functions = _extract_functions(source, language)
    return module


def build_javascript_chunks(modules: list[ModuleInfo]) -> list[ContextChunk]:
    chunks: list[ContextChunk] = []
    for module in modules:
        chunks.append(
            ContextChunk(
                chunk_id=f"{module.module_name}::module",
                module_name=module.module_name,
                path=module.path,
                kind="module",
                symbol=module.module_name,
                summary=f"{module.language} module with {len(module.functions)} function(s) and {len(module.classes)} class(es)",
                text=module.source,
                language=module.language,
                keywords=[module.language, module.module_name, *module.imports],
            )
        )
        for function in module.functions:
            chunks.append(
                ContextChunk(
                    chunk_id=f"{module.module_name}::function::{function.name}",
                    module_name=module.module_name,
                    path=module.path,
                    kind="function",
                    symbol=function.name,
                    summary=function.signature,
                    text=function.source,
                    language=function.language,
                    keywords=[function.name, function.signature, function.language],
                )
            )
        for cls in module.classes:
            chunks.append(
                ContextChunk(
                    chunk_id=f"{module.module_name}::class::{cls.name}",
                    module_name=module.module_name,
                    path=module.path,
                    kind="class",
                    symbol=cls.name,
                    summary=f"Class {cls.name}",
                    text=cls.source,
                    language=cls.language,
                    keywords=[cls.name, cls.language],
                )
            )
            for method in cls.methods:
                chunks.append(
                    ContextChunk(
                        chunk_id=f"{module.module_name}::method::{cls.name}.{method.name}",
                        module_name=module.module_name,
                        path=module.path,
                        kind="method",
                        symbol=f"{cls.name}.{method.name}",
                        summary=method.signature,
                        text=method.source,
                        language=method.language,
                        keywords=[cls.name, method.name, method.language],
                    )
                )
    return chunks


def _extract_imports(source: str) -> list[str]:
    imports: list[str] = []
    for match in IMPORT_RE.finditer(source):
        target = match.group(1) or match.group(2)
        if target:
            imports.append(target)
    return sorted(set(imports))


def _extract_functions(source: str, language: str) -> list[FunctionInfo]:
    functions: list[FunctionInfo] = []
    for match in FUNCTION_RE.finditer(source):
        name = match.group(1) or match.group(3)
        args = match.group(2) or match.group(4) or ""
        start = source.count("\n", 0, match.start()) + 1
        snippet = _slice_block(source, match.start())
        signature = f"function {name}({args.strip()})"
        functions.append(
            FunctionInfo(
                name=name,
                lineno=start,
                end_lineno=start + snippet.count("\n"),
                signature=signature,
                docstring=None,
                source=snippet,
                language=language,
            )
        )
    return functions


def _extract_classes(source: str, language: str) -> list[ClassInfo]:
    classes: list[ClassInfo] = []
    for match in CLASS_RE.finditer(source):
        name = match.group(1)
        start = source.count("\n", 0, match.start()) + 1
        snippet = _slice_block(source, match.start())
        methods = _extract_methods(snippet, language, class_name=name, start_line=start)
        classes.append(
            ClassInfo(
                name=name,
                lineno=start,
                end_lineno=start + snippet.count("\n"),
                docstring=None,
                source=snippet,
                language=language,
                methods=methods,
            )
        )
    return classes


def _extract_methods(source: str, language: str, class_name: str, start_line: int) -> list[FunctionInfo]:
    methods: list[FunctionInfo] = []
    for match in METHOD_RE.finditer(source):
        name = match.group(1)
        if name == "constructor":
            continue
        args = match.group(2)
        line = start_line + source.count("\n", 0, match.start())
        snippet = _slice_block(source, match.start())
        methods.append(
            FunctionInfo(
                name=name,
                lineno=line,
                end_lineno=line + snippet.count("\n"),
                signature=f"method {name}({args.strip()})",
                docstring=None,
                source=snippet,
                language=language,
                is_method=True,
                parent=class_name,
            )
        )
    return methods


def _slice_block(source: str, start: int) -> str:
    end = source.find("\n\n", start)
    if end == -1:
        return source[start:].strip()
    return source[start:end].strip()
