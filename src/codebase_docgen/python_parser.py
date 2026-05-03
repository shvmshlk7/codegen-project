from __future__ import annotations

import ast
from pathlib import Path

from .models import ClassInfo, ContextChunk, FunctionInfo, ModuleInfo, ProjectInfo


def parse_python_project(root: Path) -> ProjectInfo:
    modules: list[ModuleInfo] = []
    for path in sorted(root.rglob("*.py")):
        if any(_should_skip_part(part) for part in path.parts):
            continue
        modules.append(parse_python_file(path, root))

    module_names = {module.module_name for module in modules}
    for module in modules:
        module.internal_dependencies = [
            resolved
            for imported in module.imports
            if (resolved := _resolve_import(module.module_name, imported)) in module_names
        ]

    chunks = build_python_chunks(modules)
    return ProjectInfo(root=root, modules=modules, chunks=chunks)


def parse_python_file(path: Path, root: Path) -> ModuleInfo:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    rel_path = path.relative_to(root)
    module = ModuleInfo(
        path=rel_path,
        module_name=_module_name(rel_path),
        docstring=ast.get_docstring(tree),
        source=source,
        imports=_extract_imports(tree),
    )

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module.functions.append(_parse_function(node, source))
        elif isinstance(node, ast.ClassDef):
            module.classes.append(_parse_class(node, source))

    return module


def _module_name(path: Path) -> str:
    return ".".join(path.with_suffix("").parts)


def _extract_imports(tree: ast.AST) -> list[str]:
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level + (node.module or "")
            imports.append(prefix)
    return sorted(set(imports))


def _parse_class(node: ast.ClassDef, source: str) -> ClassInfo:
    methods = [
        _parse_function(child, source, is_method=True, parent=node.name)
        for child in node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    return ClassInfo(
        name=node.name,
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", node.lineno),
        docstring=ast.get_docstring(node),
        source=ast.get_source_segment(source, node) or "",
        methods=methods,
    )


def _parse_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    source: str,
    *,
    is_method: bool = False,
    parent: str | None = None,
) -> FunctionInfo:
    return FunctionInfo(
        name=node.name,
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", node.lineno),
        signature=_build_signature(node),
        docstring=ast.get_docstring(node),
        source=ast.get_source_segment(source, node) or "",
        is_method=is_method,
        parent=parent,
    )


def _build_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = []
    positional = list(node.args.posonlyargs) + list(node.args.args)
    defaults = [None] * (len(positional) - len(node.args.defaults)) + list(node.args.defaults)

    for arg, default in zip(positional, defaults):
        args.append(_format_arg(arg, default))

    if node.args.vararg:
        args.append("*" + _format_arg(node.args.vararg))
    elif node.args.kwonlyargs:
        args.append("*")

    for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
        args.append(_format_arg(arg, default))

    if node.args.kwarg:
        args.append("**" + _format_arg(node.args.kwarg))

    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    returns = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"{prefix} {node.name}({', '.join(args)}){returns}"


def _format_arg(arg: ast.arg, default: ast.expr | None = None) -> str:
    rendered = arg.arg
    if arg.annotation:
        rendered += f": {ast.unparse(arg.annotation)}"
    if default is not None:
        rendered += f" = {ast.unparse(default)}"
    return rendered


def _resolve_import(module_name: str, imported: str) -> str:
    if not imported.startswith("."):
        return imported

    level = len(imported) - len(imported.lstrip("."))
    remainder = imported.lstrip(".")
    module_parts = module_name.split(".")
    base_parts = module_parts[:-level] if level <= len(module_parts) else []
    if remainder:
        return ".".join(base_parts + [remainder])
    return ".".join(base_parts)


def _build_context_chunks(modules: list[ModuleInfo]) -> list[ContextChunk]:
    chunks: list[ContextChunk] = []
    for module in modules:
        chunks.append(
            ContextChunk(
                chunk_id=f"{module.module_name}::module",
                module_name=module.module_name,
                path=module.path,
                kind="module",
                symbol=module.module_name,
                summary=_summarize_module(module),
                text=module.source,
                keywords=_collect_keywords(module.module_name, module.imports),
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
                    summary=function.docstring or function.signature,
                    text=function.source,
                    keywords=_collect_keywords(function.name, [function.signature]),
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
                    summary=cls.docstring or f"Class {cls.name} in {module.module_name}",
                    text=cls.source,
                    keywords=_collect_keywords(cls.name, [method.name for method in cls.methods]),
                )
            )
            for method in cls.methods:
                symbol = f"{cls.name}.{method.name}"
                chunks.append(
                    ContextChunk(
                        chunk_id=f"{module.module_name}::method::{symbol}",
                        module_name=module.module_name,
                        path=module.path,
                        kind="method",
                        symbol=symbol,
                        summary=method.docstring or method.signature,
                        text=method.source,
                        keywords=_collect_keywords(symbol, [method.signature]),
                    )
                )

    return chunks


def build_python_chunks(modules: list[ModuleInfo]) -> list[ContextChunk]:
    return _build_context_chunks(modules)


def _summarize_module(module: ModuleInfo) -> str:
    if module.docstring:
        return module.docstring.splitlines()[0].strip()

    fragments = []
    if module.functions:
        fragments.append(f"{len(module.functions)} top-level function(s)")
    if module.classes:
        fragments.append(f"{len(module.classes)} class(es)")
    if module.internal_dependencies:
        fragments.append(f"depends on {len(module.internal_dependencies)} internal module(s)")
    return ", ".join(fragments) if fragments else "Module summary unavailable"


def _collect_keywords(primary: str, extras: list[str]) -> list[str]:
    tokens = [primary, *extras]
    normalized: list[str] = []
    for token in tokens:
        for piece in token.replace("(", " ").replace(")", " ").replace(",", " ").replace(".", " ").split():
            clean = piece.strip().lower()
            if clean and clean not in normalized:
                normalized.append(clean)
    return normalized


def _should_skip_part(part: str) -> bool:
    return part.startswith(".") or part in {"__pycache__", ".venv", "venv", "node_modules"}
