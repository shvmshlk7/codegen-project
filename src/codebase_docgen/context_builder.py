from __future__ import annotations

from collections import Counter

from .models import ContextChunk, ProjectInfo


def generate_context_report(project: ProjectInfo, query: str, limit: int = 5) -> str:
    ranked = retrieve_relevant_chunks(project, query, limit=limit)
    lines = ["# Context Report", "", f"Query: `{query}`", ""]

    if not ranked:
        lines.append("No relevant semantic chunks were found.")
        return "\n".join(lines) + "\n"

    for score, chunk in ranked:
        lines.append(f"## `{chunk.symbol}`")
        lines.append("")
        lines.append(f"- Module: `{chunk.module_name}`")
        lines.append(f"- Path: `{chunk.path}`")
        lines.append(f"- Kind: `{chunk.kind}`")
        lines.append(f"- Relevance score: `{score}`")
        lines.append(f"- Summary: {chunk.summary}")
        lines.append("")
        lines.append("Snippet:")
        lines.append("```python")
        lines.append(_shorten(chunk.text))
        lines.append("```")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def generate_project_context_index(project: ProjectInfo) -> str:
    lines = ["# Context Index", ""]
    lines.append(f"Semantic chunks: `{len(project.chunks)}`")
    lines.append("")
    lines.append("## Modules")
    lines.append("")

    for module in project.modules:
        lines.append(f"- `{module.module_name}`")
        lines.append(f"  Path: `{module.path}`")
        if module.internal_dependencies:
            lines.append(f"  Internal deps: {', '.join(f'`{item}`' for item in module.internal_dependencies)}")
        else:
            lines.append("  Internal deps: none")

    lines.append("")
    lines.append("## Chunk Types")
    lines.append("")
    counts = Counter(chunk.kind for chunk in project.chunks)
    for kind, count in sorted(counts.items()):
        lines.append(f"- `{kind}`: {count}")

    return "\n".join(lines).rstrip() + "\n"


def retrieve_relevant_chunks(
    project: ProjectInfo, query: str, *, limit: int = 5
) -> list[tuple[int, ContextChunk]]:
    query_terms = _normalize(query)
    if not query_terms:
        return []

    ranked: list[tuple[int, ContextChunk]] = []
    for chunk in project.chunks:
        haystack = " ".join([chunk.symbol, chunk.summary, chunk.text, " ".join(chunk.keywords)]).lower()
        score = sum(3 for term in query_terms if term in chunk.symbol.lower())
        score += sum(2 for term in query_terms if term in chunk.summary.lower())
        score += sum(1 for term in query_terms if term in haystack)
        if score:
            ranked.append((score, chunk))

    ranked.sort(key=lambda item: (-item[0], item[1].chunk_id))
    return ranked[:limit]


def _normalize(text: str) -> list[str]:
    seen: list[str] = []
    for piece in text.lower().replace(".", " ").replace("_", " ").split():
        cleaned = piece.strip()
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    return seen


def _shorten(text: str, max_lines: int = 12) -> str:
    lines = text.strip().splitlines()
    if len(lines) <= max_lines:
        return "\n".join(lines)
    visible = lines[:max_lines]
    visible.append("...")
    return "\n".join(visible)
