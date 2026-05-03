from __future__ import annotations

import html
import os
import time
import uuid
import zipfile
from pathlib import Path

try:
    from fastapi import FastAPI, File, Form, HTTPException, UploadFile
    from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
except ImportError:  # pragma: no cover
    FastAPI = None
    File = Form = UploadFile = None
    HTTPException = RuntimeError
    HTMLResponse = PlainTextResponse = FileResponse = None

from .analyzer import analyze_project
from .context_builder import generate_context_report
from .exporter import export_project_docs
from .generator import generate_api_docs, generate_readme

RUNS_DIR = Path(".web_runs")
MAX_UPLOAD_BYTES = int(os.getenv("DOCGEN_MAX_UPLOAD_BYTES", str(50 * 1024 * 1024)))
MAX_ARCHIVE_ENTRIES = int(os.getenv("DOCGEN_MAX_ARCHIVE_ENTRIES", "5000"))
MAX_EXTRACTED_BYTES = int(os.getenv("DOCGEN_MAX_EXTRACTED_BYTES", str(250 * 1024 * 1024)))
RUN_RETENTION_SECONDS = int(os.getenv("DOCGEN_RUN_RETENTION_SECONDS", str(24 * 60 * 60)))


def create_app() -> "FastAPI":
    if FastAPI is None:  # pragma: no cover
        raise RuntimeError(
            "FastAPI is not installed. Install it with `pip install fastapi uvicorn python-multipart`."
        )

    app = FastAPI(title="Codebase DocGen", version="0.2.0")
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        _cleanup_old_runs()
        return _render_home()

    @app.post("/upload", response_class=HTMLResponse)
    async def upload_project(
        archive: UploadFile = File(...),
        query: str = Form("dependency graph"),
    ) -> str:
        _cleanup_old_runs()
        if not archive.filename or not archive.filename.lower().endswith(".zip"):
            raise HTTPException(status_code=400, detail="Please upload a .zip file containing a code project.")

        job_id = uuid.uuid4().hex[:10]
        job_dir = RUNS_DIR / job_id
        source_dir = job_dir / "source"
        docs_dir = job_dir / "docs"
        job_dir.mkdir(parents=True, exist_ok=True)
        source_dir.mkdir(parents=True, exist_ok=True)

        archive_path = job_dir / archive.filename
        payload = await archive.read()
        if len(payload) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded archive exceeds the allowed size limit.")
        archive_path.write_bytes(payload)
        _extract_zip_safely(archive_path, source_dir)

        project_root = _choose_project_root(source_dir)
        project = analyze_project(project_root)
        written = export_project_docs(project, docs_dir)
        preview = generate_context_report(project, query, limit=4)
        return _render_result(job_id, docs_dir, project_root.name, preview, written)

    @app.get("/download/{job_id}/{artifact_path:path}")
    def download_artifact(job_id: str, artifact_path: str) -> FileResponse:
        file_path = (RUNS_DIR / job_id / "docs" / artifact_path).resolve()
        _ensure_within_runs(file_path)
        if not file_path.exists() or not file_path.is_file():
            raise HTTPException(status_code=404, detail="Artifact not found.")
        return FileResponse(path=file_path, filename=file_path.name)

    @app.get("/readme", response_class=PlainTextResponse)
    def readme(path: str = ".") -> str:
        project = analyze_project(Path(path).resolve())
        return generate_readme(project)

    @app.get("/api", response_class=PlainTextResponse)
    def api(path: str = ".") -> str:
        project = analyze_project(Path(path).resolve())
        return generate_api_docs(project)

    @app.get("/context", response_class=PlainTextResponse)
    def context(path: str = ".", query: str = "") -> str:
        if not query:
            raise HTTPException(status_code=400, detail="`query` is required.")
        project = analyze_project(Path(path).resolve())
        return generate_context_report(project, query)

    return app


def _render_home() -> str:
    return """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Codebase DocGen - Automated Documentation from Zip</title>
    <script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style data-purpose="typography-and-base">
      body {
        font-family: 'Inter', sans-serif;
        background: radial-gradient(circle at top left, #f8fafc, #e2e8f0);
      }
      .mono {
        font-family: 'JetBrains Mono', monospace;
      }
    </style>
    <style data-purpose="custom-decorations">
      .glass-card {
        background: rgba(255, 255, 255, 0.8);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.3);
      }
      .hero-gradient {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
      }
      .accent-glow:hover {
        box-shadow: 0 0 20px rgba(59, 130, 246, 0.4);
      }
    </style>
  </head>
  <body class="min-h-screen text-slate-900">
    <nav class="w-full py-6 px-8 flex justify-between items-center max-w-7xl mx-auto" data-purpose="main-navigation">
      <div class="flex items-center space-x-2" data-purpose="brand-logo">
        <div class="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
          <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"></path></svg>
        </div>
        <span class="font-bold text-xl tracking-tight text-slate-800">Codebase <span class="text-blue-600">DocGen</span></span>
      </div>
      <div class="hidden md:flex space-x-8 text-sm font-medium text-slate-600">
        <a class="hover:text-blue-600 transition-colors" href="#">GitHub</a>
      </div>
    </nav>
    <section class="max-w-7xl mx-auto px-6 pt-12 pb-16 text-center md:text-left" data-purpose="hero-header">
      <div class="inline-block px-4 py-1.5 mb-6 text-xs font-bold tracking-widest text-blue-600 uppercase bg-blue-50 rounded-full">
        Upload. Analyze. Download.
      </div>
      <h1 class="text-4xl md:text-6xl font-extrabold text-slate-900 mb-6 leading-tight">
        Generate documentation from <br class="hidden md:block"> a <span class="text-blue-600">zipped codebase</span>.
      </h1>
      <p class="text-lg md:text-xl text-slate-600 max-w-3xl leading-relaxed">
        Upload a <code class="bg-slate-100 px-1.5 py-0.5 rounded mono text-sm">.zip</code> of your folder. Our engine produces a README, API docs, docstring suggestions, Mermaid diagrams, and a Docusaurus-ready folder in seconds.
      </p>
    </section>
    <main class="max-w-7xl mx-auto px-6 pb-24" data-purpose="main-content">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div class="lg:col-span-7 space-y-6" data-purpose="interaction-form">
          <div class="glass-card p-8 rounded-3xl shadow-xl shadow-slate-200/50">
            <form action="/upload" class="space-y-8" method="post" enctype="multipart/form-data">
              <div data-purpose="field-zip-upload">
                <label class="block text-sm font-semibold text-slate-700 mb-3" for="zip-file">Project zip</label>
                <div class="relative group">
                  <input accept=".zip" class="hidden" id="zip-file" name="archive" type="file" required>
                  <label class="flex items-center justify-center w-full px-6 py-10 border-2 border-dashed border-slate-300 rounded-2xl cursor-pointer bg-slate-50 group-hover:border-blue-400 group-hover:bg-blue-50/30 transition-all" for="zip-file">
                    <div class="text-center">
                      <svg class="mx-auto h-12 w-12 text-slate-400 group-hover:text-blue-500 transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"></path>
                      </svg>
                      <p class="mt-4 text-sm font-medium text-slate-600">Click to upload or drag and drop</p>
                      <p class="mt-1 text-xs text-slate-400">ZIP files only (max. 50MB)</p>
                    </div>
                  </label>
                </div>
              </div>
              <div data-purpose="field-search-query">
                <label class="block text-sm font-semibold text-slate-700 mb-3" for="query">Preview search query</label>
                <div class="relative">
                  <div class="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                    <svg class="h-5 w-5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"></path></svg>
                  </div>
                  <input class="block w-full pl-11 pr-4 py-4 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all shadow-sm" id="query" name="query" placeholder="e.g. dependency graph" type="text" value="dependency graph">
                </div>
              </div>
              <button class="w-full md:w-auto px-10 py-4 bg-blue-600 text-white font-bold rounded-xl shadow-lg shadow-blue-200 hover:bg-blue-700 hover:-translate-y-0.5 active:translate-y-0 transition-all accent-glow flex items-center justify-center space-x-2" data-purpose="cta-button" type="submit">
                <span>Generate Documentation</span>
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path d="M13 7l5 5m0 0l-5 5m5-5H6" stroke-linecap="round" stroke-linejoin="round" stroke-width="2"></path></svg>
              </button>
            </form>
          </div>
          <div class="p-6 bg-slate-800 rounded-3xl text-slate-300" data-purpose="local-dev-footer">
            <div class="flex items-center space-x-3 mb-4">
              <div class="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
              <h3 class="text-sm font-semibold text-white uppercase tracking-wider">Local Development Endpoints</h3>
            </div>
            <div class="space-y-3 mono text-[13px]">
              <div class="flex items-center justify-between p-3 bg-slate-900/50 rounded-lg border border-slate-700">
                <span class="text-slate-500">README</span>
                <span class="text-blue-400">/readme?path=src</span>
              </div>
              <div class="flex items-center justify-between p-3 bg-slate-900/50 rounded-lg border border-slate-700">
                <span class="text-slate-500">API Docs</span>
                <span class="text-blue-400">/api?path=src</span>
              </div>
              <div class="flex items-center justify-between p-3 bg-slate-900/50 rounded-lg border border-slate-700">
                <span class="text-slate-500">Context Query</span>
                <span class="text-blue-400">/context?path=src&amp;query=...</span>
              </div>
            </div>
          </div>
        </div>
        <div class="lg:col-span-5" data-purpose="features-list">
          <div class="bg-white border border-slate-200 p-8 rounded-3xl shadow-sm h-full">
            <h2 class="text-2xl font-bold text-slate-900 mb-8">What you get</h2>
            <ul class="space-y-6">
              <li class="flex items-start space-x-4">
                <div class="mt-1 w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                  <svg class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20"><path clip-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" fill-rule="evenodd"></path></svg>
                </div>
                <div>
                  <h4 class="font-bold text-slate-800">README Summary</h4>
                  <p class="text-sm text-slate-500">High-level overview of your project structure and goals.</p>
                </div>
              </li>
              <li class="flex items-start space-x-4">
                <div class="mt-1 w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                  <svg class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20"><path clip-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" fill-rule="evenodd"></path></svg>
                </div>
                <div>
                  <h4 class="font-bold text-slate-800">API Documentation</h4>
                  <p class="text-sm text-slate-500">Auto-generated endpoints and interface definitions.</p>
                </div>
              </li>
              <li class="flex items-start space-x-4">
                <div class="mt-1 w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                  <svg class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20"><path clip-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" fill-rule="evenodd"></path></svg>
                </div>
                <div>
                  <h4 class="font-bold text-slate-800">Missing Docstring Suggestions</h4>
                  <p class="text-sm text-slate-500">AI-powered hints for undocumented functions and classes.</p>
                </div>
              </li>
              <li class="flex items-start space-x-4">
                <div class="mt-1 w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                  <svg class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20"><path clip-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" fill-rule="evenodd"></path></svg>
                </div>
                <div>
                  <h4 class="font-bold text-slate-800">Dependency &amp; Architecture Diagrams</h4>
                  <p class="text-sm text-slate-500">Visual Mermaid diagrams showing how your code flows.</p>
                </div>
              </li>
              <li class="flex items-start space-x-4">
                <div class="mt-1 w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                  <svg class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20"><path clip-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" fill-rule="evenodd"></path></svg>
                </div>
                <div>
                  <h4 class="font-bold text-slate-800">HTML &amp; Docusaurus-ready Markdown</h4>
                  <p class="text-sm text-slate-500">Export as clean static pages or drop into your blog.</p>
                </div>
              </li>
              <li class="flex items-start space-x-4">
                <div class="mt-1 w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0">
                  <svg class="w-4 h-4 text-blue-600" fill="currentColor" viewBox="0 0 20 20"><path clip-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" fill-rule="evenodd"></path></svg>
                </div>
                <div>
                  <h4 class="font-bold text-slate-800">One Zip Bundle for Download</h4>
                  <p class="text-sm text-slate-500">Everything packaged together for offline browsing or CI/CD.</p>
                </div>
              </li>
            </ul>
            <div class="mt-12 pt-8 border-t border-slate-100 hidden sm:block">
              <div class="bg-slate-50 rounded-2xl p-6 flex items-center justify-between">
                <div class="flex -space-x-2">
                  <div class="w-8 h-8 rounded-full bg-slate-300 border-2 border-white"></div>
                  <div class="w-8 h-8 rounded-full bg-blue-400 border-2 border-white"></div>
                  <div class="w-8 h-8 rounded-full bg-slate-400 border-2 border-white"></div>
                </div>
                <p class="text-xs font-medium text-slate-500">Used by 1,200+ developers</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
    <footer class="bg-slate-50 border-t border-slate-200 py-12 px-6" data-purpose="site-footer">
      <div class="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center space-y-6 md:space-y-0">
        <p class="text-slate-500 text-sm">© 2023 Codebase DocGen. Built for modern developer workflows.</p>
        <div class="flex space-x-6 text-sm font-medium text-slate-400"></div>
      </div>
    </footer>
    <script data-purpose="interaction-handlers">
      const fileInput = document.getElementById('zip-file');
      const dropZone = fileInput.nextElementSibling;

      fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
          const fileName = e.target.files[0].name;
          dropZone.querySelector('p.font-medium').innerText = `Selected: ${fileName}`;
          dropZone.classList.add('border-blue-500', 'bg-blue-50/50');
        }
      });

      ['dragenter', 'dragover'].forEach((eventName) => {
        dropZone.addEventListener(eventName, (e) => {
          e.preventDefault();
          dropZone.classList.add('border-blue-500', 'bg-blue-50/50');
        }, false);
      });

      ['dragleave', 'drop'].forEach((eventName) => {
        dropZone.addEventListener(eventName, (e) => {
          e.preventDefault();
          dropZone.classList.remove('border-blue-500', 'bg-blue-50/50');
        }, false);
      });
    </script>
  </body>
</html>"""


def _render_result(job_id: str, docs_dir: Path, project_name: str, preview: str, written: list[Path]) -> str:
    artifacts = sorted(path.relative_to(docs_dir).as_posix() for path in written if path.is_file())
    links = "\n".join(
        f'<li><a href="/download/{job_id}/{artifact}">{artifact}</a></li>' for artifact in artifacts
    )
    return f"""<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>Docs Ready</title>
    <style>
      body {{ margin: 0; font-family: 'Segoe UI', sans-serif; background: linear-gradient(180deg, #f6f7fb, #fff5eb); color: #1f2933; }}
      main {{ max-width: 1040px; margin: 0 auto; padding: 2rem 1rem 4rem; display: grid; gap: 1.25rem; }}
      section {{ background: white; border-radius: 22px; padding: 1.4rem; box-shadow: 0 18px 50px rgba(31, 41, 51, 0.08); }}
      pre {{ background: #111827; color: #f9fafb; padding: 1rem; border-radius: 14px; overflow: auto; }}
      a {{ color: #0f5ea8; font-weight: 600; }}
      ul {{ line-height: 1.8; }}
      .meta {{ display: grid; gap: 0.5rem; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }}
      .pill {{ background: #eef4fa; border-radius: 999px; padding: 0.5rem 0.8rem; font-weight: 600; }}
    </style>
  </head>
  <body>
    <main>
      <section>
        <h1 style="margin-top:0;">Documentation is ready for {html.escape(project_name)}</h1>
        <p>Download individual files below, or grab <a href="/download/{job_id}/docs_bundle.zip">docs_bundle.zip</a> for everything at once.</p>
        <div class="meta">
          <div class="pill">Artifacts: {len(artifacts)}</div>
          <div class="pill">Job ID: {job_id}</div>
          <div class="pill">Nested downloads enabled</div>
        </div>
        <ul>
          {links}
        </ul>
      </section>
      <section>
        <h2 style="margin-top:0;">Preview search result</h2>
        <pre>{preview}</pre>
      </section>
      <section>
        <a href="/">Analyze another project</a>
      </section>
    </main>
  </body>
</html>"""


def _extract_zip_safely(archive_path: Path, target_dir: Path) -> None:
    total_uncompressed = 0
    with zipfile.ZipFile(archive_path) as archive:
        if len(archive.infolist()) > MAX_ARCHIVE_ENTRIES:
            raise HTTPException(status_code=400, detail="Archive contains too many files.")
        for member in archive.infolist():
            destination = (target_dir / member.filename).resolve()
            if not str(destination).startswith(str(target_dir.resolve())):
                raise HTTPException(status_code=400, detail="Unsafe zip contents detected.")
            total_uncompressed += member.file_size
            if total_uncompressed > MAX_EXTRACTED_BYTES:
                raise HTTPException(status_code=400, detail="Archive expands beyond the allowed extracted size.")
        archive.extractall(target_dir)


def _choose_project_root(source_dir: Path) -> Path:
    children = [path for path in source_dir.iterdir() if path.is_dir()]
    if len(children) == 1:
        return children[0]
    return source_dir


def _ensure_within_runs(path: Path) -> None:
    runs_root = RUNS_DIR.resolve()
    if not str(path).startswith(str(runs_root)):
        raise HTTPException(status_code=400, detail="Invalid download path.")


def _cleanup_old_runs() -> None:
    if not RUNS_DIR.exists():
        return
    cutoff = time.time() - RUN_RETENTION_SECONDS
    for path in RUNS_DIR.iterdir():
        try:
            if path.is_dir() and path.stat().st_mtime < cutoff:
                for child in sorted(path.rglob("*"), reverse=True):
                    if child.is_file():
                        child.unlink()
                    else:
                        child.rmdir()
                path.rmdir()
        except OSError:
            continue
