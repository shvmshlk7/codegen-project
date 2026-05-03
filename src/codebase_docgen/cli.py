from __future__ import annotations

import argparse
from pathlib import Path

from .analyzer import analyze_project
from .context_builder import generate_context_report, generate_project_context_index
from .exporter import export_project_docs
from .generator import (
    generate_api_docs,
    generate_architecture_diagram,
    generate_dependency_diagram,
    generate_missing_docstrings,
    generate_readme,
)
from .changelog import generate_changelog


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="codebase-docgen",
        description="Analyze a Python codebase and generate documentation artifacts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for command in (
        "readme",
        "api",
        "missing-docstrings",
        "diagram",
        "architecture",
        "context-index",
        "changelog",
    ):
        subparser = subparsers.add_parser(command)
        subparser.add_argument("--path", type=Path, default=Path("."))

    context_parser = subparsers.add_parser("context")
    context_parser.add_argument("--path", type=Path, default=Path("."))
    context_parser.add_argument("--query", required=True)
    context_parser.add_argument("--limit", type=int, default=5)

    export_parser = subparsers.add_parser("export")
    export_parser.add_argument("--path", type=Path, default=Path("."))
    export_parser.add_argument("--output", type=Path, default=Path("docs"))
    export_parser.add_argument("--incremental", action="store_true")

    args = parser.parse_args()
    project = analyze_project(args.path.resolve())

    if args.command == "readme":
        print(generate_readme(project))
    elif args.command == "api":
        print(generate_api_docs(project))
    elif args.command == "missing-docstrings":
        print(generate_missing_docstrings(project))
    elif args.command == "diagram":
        print(generate_dependency_diagram(project))
    elif args.command == "architecture":
        print(generate_architecture_diagram(project))
    elif args.command == "context-index":
        print(generate_project_context_index(project))
    elif args.command == "changelog":
        print(generate_changelog(args.path.resolve()))
    elif args.command == "context":
        print(generate_context_report(project, args.query, limit=args.limit))
    elif args.command == "export":
        written = export_project_docs(project, args.output.resolve(), incremental=args.incremental)
        print("\n".join(str(path) for path in written))


if __name__ == "__main__":
    main()
