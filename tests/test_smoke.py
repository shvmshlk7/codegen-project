from __future__ import annotations

import unittest
import zipfile
from pathlib import Path

from src.codebase_docgen.analyzer import analyze_project
from src.codebase_docgen.changelog import generate_changelog
from src.codebase_docgen.context_builder import generate_context_report
from src.codebase_docgen.exporter import export_project_docs
from src.codebase_docgen.generator import generate_api_docs, generate_dependency_diagram, generate_readme
from src.codebase_docgen.web_app import RUNS_DIR, create_app


class SmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path("examples/mixed_repo").resolve()

    def test_analyzer_detects_multiple_languages(self) -> None:
        project = analyze_project(self.root)
        languages = {module.language for module in project.modules}
        self.assertIn("python", languages)
        self.assertIn("javascript", languages)
        self.assertIn("typescript", languages)

    def test_generators_produce_content(self) -> None:
        project = analyze_project(self.root)
        self.assertIn("Supported Languages", generate_readme(project))
        self.assertIn("API Documentation", generate_api_docs(project))
        self.assertIn("flowchart", generate_dependency_diagram(project))
        self.assertIn("Context Report", generate_context_report(project, "formatName"))

    def test_export_writes_usage_report(self) -> None:
        project = analyze_project(self.root)
        output_dir = (self.root / "docs_test").resolve()
        try:
            written = export_project_docs(project, output_dir)
            written_names = {path.name for path in written}
            self.assertIn("USAGE_REPORT.md", written_names)
            self.assertIn("docs_bundle.zip", written_names)
            self.assertIn("MANIFEST.md", written_names)
            self.assertTrue((output_dir / "html" / "README.generated.html").exists())
            self.assertTrue((output_dir / "docusaurus" / "docs" / "API.md").exists())
        finally:
            if output_dir.exists():
                for path in sorted(output_dir.rglob("*"), reverse=True):
                    if path.is_file():
                        path.unlink()
                    else:
                        path.rmdir()
                output_dir.rmdir()

    def test_changelog_gracefully_handles_non_git_folder(self) -> None:
        content = generate_changelog(self.root)
        self.assertIn("Changelog", content)

    def test_web_upload_flow_creates_downloadable_bundle(self) -> None:
        try:
            from fastapi.testclient import TestClient
        except RuntimeError as exc:
            self.skipTest(str(exc))

        archive_path = self.root.parent / "mixed_repo_upload_test.zip"
        if archive_path.exists():
            archive_path.unlink()

        with zipfile.ZipFile(archive_path, "w") as archive:
            for path in self.root.rglob("*"):
                if path.is_file():
                    archive.write(path, arcname=path.relative_to(self.root))

        client = TestClient(create_app())
        try:
            with archive_path.open("rb") as uploaded:
                response = client.post(
                    "/upload",
                    files={"archive": (archive_path.name, uploaded, "application/zip")},
                    data={"query": "formatName renderUser greet"},
                )
            self.assertEqual(response.status_code, 200)
            self.assertIn("docs_bundle.zip", response.text)

            run_dirs = sorted(RUNS_DIR.iterdir(), key=lambda item: item.stat().st_mtime, reverse=True)
            latest_job = run_dirs[0].name
            bundle = client.get(f"/download/{latest_job}/docs_bundle.zip")
            self.assertEqual(bundle.status_code, 200)
            nested = client.get(f"/download/{latest_job}/html/README.generated.html")
            self.assertEqual(nested.status_code, 200)
        finally:
            if archive_path.exists():
                archive_path.unlink()


if __name__ == "__main__":
    unittest.main()
