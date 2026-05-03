from __future__ import annotations

from pathlib import Path

from .generic_parser import SUPPORTED_GENERIC_SUFFIXES, build_generic_chunks, parse_generic_file
from .javascript_parser import build_javascript_chunks, parse_javascript_file
from .models import ModuleInfo, ProjectInfo
from .python_parser import parse_python_file

SUPPORTED_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
}
SUPPORTED_SUFFIXES.update(SUPPORTED_GENERIC_SUFFIXES)


def analyze_project(root: Path) -> ProjectInfo:
    modules: list[ModuleInfo] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(_should_skip_part(part) for part in path.parts):
            continue
        language = SUPPORTED_SUFFIXES.get(path.suffix)
        if language == "python":
            modules.append(parse_python_file(path, root))
        elif language in {"javascript", "typescript"}:
            modules.append(parse_javascript_file(path, root))
        elif language:
            modules.append(parse_generic_file(path, root))

    module_names = {module.module_name for module in modules}
    for module in modules:
        module.internal_dependencies = [
            resolved
            for imported in module.imports
            if (resolved := _resolve_import(module.module_name, imported)) in module_names
        ]

    chunks = []
    python_modules = [module for module in modules if module.language == "python"]
    javascript_modules = [
        module for module in modules if module.language in {"javascript", "typescript"}
    ]
    generic_modules = [
        module
        for module in modules
        if module.language not in {"python", "javascript", "typescript"}
    ]
    if python_modules:
        from .python_parser import build_python_chunks

        chunks.extend(build_python_chunks(python_modules))
    if javascript_modules:
        chunks.extend(build_javascript_chunks(javascript_modules))
    if generic_modules:
        chunks.extend(build_generic_chunks(generic_modules))

    return ProjectInfo(root=root, modules=modules, chunks=chunks)


def _resolve_import(module_name: str, imported: str) -> str:
    if imported.startswith("."):
        level = len(imported) - len(imported.lstrip("."))
        remainder = imported.lstrip(".")
        module_parts = module_name.split(".")
        base_parts = module_parts[:-level] if level <= len(module_parts) else []
        return ".".join(base_parts + ([remainder] if remainder else []))

    normalized = imported.replace("/", ".").replace("\\", ".")
    if normalized.endswith(".js") or normalized.endswith(".ts"):
        normalized = normalized.rsplit(".", 1)[0]
    return normalized.lstrip(".")


def _should_skip_part(part: str) -> bool:
    return part.startswith(".") or part in {"__pycache__", ".venv", "venv", "node_modules", "docs"}
