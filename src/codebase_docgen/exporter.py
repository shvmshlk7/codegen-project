from __future__ import annotations

import zipfile
from pathlib import Path

from .context_builder import generate_project_context_index
from .change_detector import detect_changed_files
from .changelog import generate_changelog
from .formatters import markdown_to_html, write_docusaurus_docs
from .generator import (
    generate_api_docs,
    generate_architecture_diagram,
    generate_dependency_diagram,
    generate_missing_docstrings,
    generate_readme,
)
from .models import ProjectInfo
from .usage_tracker import estimate_usage, render_usage_report


def export_project_docs(
    project: ProjectInfo,
    output_dir: Path,
    *,
    incremental: bool = False,
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    export_project = _select_project(project, incremental=incremental)
    markdown_artifacts = {
        "README.generated.md": generate_readme(export_project),
        "API.md": generate_api_docs(export_project),
        "MISSING_DOCSTRINGS.md": generate_missing_docstrings(export_project),
        "CONTEXT_INDEX.md": generate_project_context_index(export_project),
        "CHANGELOG.md": generate_changelog(export_project.root),
    }
    text_artifacts = {
        "dependency_graph.mmd": generate_dependency_diagram(export_project),
        "architecture.mmd": generate_architecture_diagram(export_project),
    }
    usage_input = markdown_artifacts | text_artifacts
    markdown_artifacts["USAGE_REPORT.md"] = render_usage_report(estimate_usage(usage_input))
    markdown_artifacts["MANIFEST.md"] = _render_manifest(export_project, markdown_artifacts, text_artifacts)

    written: list[Path] = []
    for name, content in markdown_artifacts.items():
        path = output_dir / name
        path.write_text(content, encoding="utf-8")
        written.append(path)
    for name, content in text_artifacts.items():
        path = output_dir / name
        path.write_text(content, encoding="utf-8")
        written.append(path)

    html_dir = output_dir / "html"
    html_dir.mkdir(parents=True, exist_ok=True)
    for name, content in markdown_artifacts.items():
        html_name = name.replace(".md", ".html")
        path = html_dir / html_name
        path.write_text(markdown_to_html(name, content), encoding="utf-8")
        written.append(path)

    written.extend(write_docusaurus_docs(output_dir, markdown_artifacts))
    bundle_path = output_dir / "docs_bundle.zip"
    _write_zip_bundle(output_dir, bundle_path)
    written.append(bundle_path)

    return written


def _select_project(project: ProjectInfo, *, incremental: bool) -> ProjectInfo:
    if not incremental:
        return project

    changed_files = detect_changed_files(project.root)
    if not changed_files:
        return project

    changed_paths = {path.resolve() for path in changed_files}
    selected_modules = [
        module
        for module in project.modules
        if (project.root / module.path).resolve() in changed_paths
    ]
    if not selected_modules:
        return project

    selected_module_names = {module.module_name for module in selected_modules}
    selected_chunks = [
        chunk for chunk in project.chunks if chunk.module_name in selected_module_names
    ]
    return ProjectInfo(root=project.root, modules=selected_modules, chunks=selected_chunks)


def _write_zip_bundle(output_dir: Path, bundle_path: Path) -> None:
    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(output_dir.rglob("*")):
            if not path.is_file() or path == bundle_path:
                continue
            archive.write(path, arcname=path.relative_to(output_dir))


def _render_manifest(
    project: ProjectInfo,
    markdown_artifacts: dict[str, str],
    text_artifacts: dict[str, str],
) -> str:
    languages = sorted({module.language for module in project.modules})
    lines = [
        "# Manifest",
        "",
        f"- Project root: `{project.root}`",
        f"- Modules analyzed: `{project.module_count}`",
        f"- Classes discovered: `{project.class_count}`",
        f"- Callables discovered: `{project.function_count}`",
        f"- Languages: `{', '.join(languages) if languages else 'none'}`",
        "",
        "## Markdown Artifacts",
        "",
    ]
    lines.extend(f"- `{name}`" for name in sorted(markdown_artifacts))
    lines.extend(["", "## Other Artifacts", ""])
    lines.extend(f"- `{name}`" for name in sorted(text_artifacts))
    lines.append("")
    return "\n".join(lines)
