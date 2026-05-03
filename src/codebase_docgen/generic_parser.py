from __future__ import annotations

import re
from pathlib import Path

from .models import ContextChunk, ModuleInfo

SUPPORTED_GENERIC_SUFFIXES = {
    ".java": "java",
    ".kt": "kotlin",
    ".go": "go",
    ".rs": "rust",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".php": "php",
    ".rb": "ruby",
    ".swift": "swift",
    ".scala": "scala",
}

IMPORT_PATTERNS = [
    re.compile(r"^\s*import\s+([A-Za-z0-9_.*./\\-]+)", re.MULTILINE),
    re.compile(r"^\s*using\s+([A-Za-z0-9_.*./\\-]+)", re.MULTILINE),
    re.compile(r"^\s*package\s+([A-Za-z0-9_.-]+)", re.MULTILINE),
    re.compile(r'^\s*require\s+[("\']?([A-Za-z0-9_./\\:-]+)', re.MULTILINE),
    re.compile(r'^\s*#include\s+[<"]([^>"]+)', re.MULTILINE),
]


def parse_generic_file(path: Path, root: Path) -> ModuleInfo:
    source = path.read_text(encoding="utf-8", errors="ignore")
    rel_path = path.relative_to(root)
    language = SUPPORTED_GENERIC_SUFFIXES.get(path.suffix.lower(), "text")
    module_name = ".".join(rel_path.with_suffix("").parts)
    imports = _extract_imports(source)
    return ModuleInfo(
        path=rel_path,
        module_name=module_name,
        docstring=None,
        source=source,
        language=language,
        imports=imports,
    )


def build_generic_chunks(modules: list[ModuleInfo]) -> list[ContextChunk]:
    chunks: list[ContextChunk] = []
    for module in modules:
        line_count = len(module.source.splitlines())
        chunks.append(
            ContextChunk(
                chunk_id=f"{module.module_name}::module",
                module_name=module.module_name,
                path=module.path,
                kind="module",
                symbol=module.module_name,
                summary=f"{module.language} source file with {line_count} line(s)",
                text=module.source,
                language=module.language,
                keywords=[module.language, module.module_name, *module.imports],
            )
        )
    return chunks


def _extract_imports(source: str) -> list[str]:
    imports: list[str] = []
    for pattern in IMPORT_PATTERNS:
        imports.extend(match.group(1) for match in pattern.finditer(source))
    deduped: list[str] = []
    for item in imports:
        normalized = item.strip()
        if normalized and normalized not in deduped:
            deduped.append(normalized)
    return deduped
