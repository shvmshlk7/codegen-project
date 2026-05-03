from __future__ import annotations

from collections import Counter

from .models import FunctionInfo, ModuleInfo, ProjectInfo


def generate_readme(project: ProjectInfo) -> str:
    language_summary = ", ".join(_supported_languages(project))
    top_imports = _top_imports(project)
    badges = _generate_badges(project)
    structure_lines = "\n".join(
        f"- `{module.path}`: {describe_module(module)}" for module in project.modules
    ) or "- No Python modules found."

    return f"""# {project.root.name}

{badges}

## Project Description
This repository contains {project.module_count} Python module(s), {project.class_count} class(es), and {project.function_count} function/method definition(s). The current MVP analyzer focuses on static code understanding and generated developer documentation.

## Supported Languages
- {language_summary}

## Installation
```bash
python -m venv .venv
source .venv/bin/activate
# PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e .
```

## Usage
```bash
codebase-docgen readme --path .
codebase-docgen api --path .
codebase-docgen missing-docstrings --path .
codebase-docgen diagram --path .
codebase-docgen context-index --path .
codebase-docgen context --path . --query "dependency graph"
```

## Project Structure
{structure_lines}

## Key Dependencies
{top_imports}

## Notes
- README content is synthesized from AST analysis.
- Inline docstring generation currently produces ready-to-apply suggestions.
- Week 2 includes semantic chunks and retrieval-ready project context.
- Week 3 includes architecture visualization and exportable documentation artifacts.
- The architecture is designed to grow into RAG, diagrams, and multi-language adapters.
"""


def generate_api_docs(project: ProjectInfo) -> str:
    lines = ["# API Documentation", ""]
    if not project.modules:
        lines.append("No Python modules were found.")
        return "\n".join(lines)

    for module in project.modules:
        lines.extend(_render_module_docs(module))

    return "\n".join(lines).rstrip() + "\n"


def generate_missing_docstrings(project: ProjectInfo) -> str:
    lines = ["# Missing Docstrings", ""]
    missing_found = False

    for module in project.modules:
        missing = []
        for function in module.functions:
            if not function.docstring:
                missing.append((function.name, function.signature, suggest_docstring(function)))
        for cls in module.classes:
            for method in cls.methods:
                if not method.docstring:
                    missing.append(
                        (
                            f"{cls.name}.{method.name}",
                            method.signature,
                            suggest_docstring(method),
                        )
                    )
        if missing:
            missing_found = True
            lines.append(f"## `{module.path}`")
            lines.append("")
            for name, signature, suggestion in missing:
                lines.append(f"### `{name}`")
                lines.append("")
                lines.append(f"Signature: `{signature}`")
                lines.append("")
                lines.append("Suggested docstring:")
                lines.append('```python')
                lines.append(suggestion)
                lines.append('```')
                lines.append("")

    if not missing_found:
        lines.append("All discovered functions and methods already have docstrings.")

    return "\n".join(lines).rstrip() + "\n"


def generate_dependency_diagram(project: ProjectInfo) -> str:
    lines = ["flowchart LR"]
    module_names = {module.module_name for module in project.modules}
    edges: set[tuple[str, str]] = set()

    for module in project.modules:
        for imported in module.imports:
            normalized = _resolve_import(module.module_name, imported)
            if normalized in module_names:
                edges.add((module.module_name, normalized))

    if not edges:
        lines.append('    A["No internal Python dependencies found"]')
        return "\n".join(lines) + "\n"

    for source, target in sorted(edges):
        lines.append(f'    "{source}" --> "{target}"')

    return "\n".join(lines) + "\n"


def generate_architecture_diagram(project: ProjectInfo) -> str:
    chunk_count = len(project.chunks)
    return "\n".join(
        [
            "flowchart TD",
            '    A["Repository Input"] --> B["Parser Layer\\nPython AST analyzer"]',
            f'    B --> C["Project Model\\n{project.module_count} modules / {project.function_count} callable definitions"]',
            f'    C --> D["Context Builder\\n{chunk_count} semantic chunks"]',
            '    C --> E["Dependency Graph\\nInternal module links"]',
            '    D --> F["Documentation Engine\\nREADME / API / Docstrings"]',
            '    E --> G["Visualization\\nMermaid diagrams"]',
            '    F --> H["Output Artifacts\\nMarkdown exports"]',
        ]
    ) + "\n"


def suggest_docstring(function: FunctionInfo) -> str:
    subject = f"{function.parent}.{function.name}" if function.parent else function.name
    return f'''"""Summarize what `{subject}` does.

Args:
    TODO: document parameters.

Returns:
    TODO: describe the returned value.
"""'''


def describe_module(module: ModuleInfo) -> str:
    if module.docstring:
        return module.docstring.splitlines()[0].strip()

    fragments = []
    if module.classes:
        fragments.append(f"{len(module.classes)} class(es)")
    if module.functions:
        fragments.append(f"{len(module.functions)} top-level function(s)")
    if module.imports:
        fragments.append(f"imports {len(module.imports)} module(s)")
    if module.internal_dependencies:
        fragments.append(f"{len(module.internal_dependencies)} internal dependency link(s)")
    return ", ".join(fragments) if fragments else "module summary unavailable"


def _render_module_docs(module: ModuleInfo) -> list[str]:
    lines = [f"## `{module.module_name}`", ""]
    lines.append(module.docstring or describe_module(module))
    lines.append("")
    if module.internal_dependencies:
        lines.append(f"Internal dependencies: {', '.join(f'`{item}`' for item in module.internal_dependencies)}")
        lines.append("")

    if module.functions:
        lines.append("### Functions")
        lines.append("")
        for function in module.functions:
            lines.extend(_render_function_docs(function))

    if module.classes:
        lines.append("### Classes")
        lines.append("")
        for cls in module.classes:
            lines.append(f"#### `{cls.name}`")
            lines.append("")
            lines.append(cls.docstring or "No class docstring available.")
            lines.append("")
            for method in cls.methods:
                lines.extend(_render_function_docs(method, heading_level="#####"))

    return lines


def _render_function_docs(function: FunctionInfo, heading_level: str = "####") -> list[str]:
    example_name = function.parent or "module"
    return [
        f"{heading_level} `{function.name}`",
        "",
        f"Signature: `{function.signature}`",
        "",
        function.docstring or "No docstring available.",
        "",
        "Example:",
        "```python",
        f"# Example call for {example_name}.{function.name}",
        f"{function.name}(...)",
        "```",
        "",
    ]


def _top_imports(project: ProjectInfo) -> str:
    counter = Counter()
    for module in project.modules:
        counter.update(module.imports)
    if not counter:
        return "- No imports detected."
    return "\n".join(f"- `{name}` ({count})" for name, count in counter.most_common(8))


def _generate_badges(project: ProjectInfo) -> str:
    languages = "-".join(_supported_languages(project)).lower()
    badges = [
        f"![modules](https://img.shields.io/badge/modules-{project.module_count}-0a7bbb)",
        f"![classes](https://img.shields.io/badge/classes-{project.class_count}-1d8348)",
        f"![functions](https://img.shields.io/badge/callables-{project.function_count}-b9770e)",
        f"![language](https://img.shields.io/badge/language-{languages}-3776ab)",
    ]
    return " ".join(badges)


def _supported_languages(project: ProjectInfo) -> list[str]:
    languages = sorted({module.language.capitalize() for module in project.modules})
    return languages or ["Python"]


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
