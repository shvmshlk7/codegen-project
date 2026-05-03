# User Guide

## Who Is This For

This project is for:

- students who want to understand a codebase quickly
- developers who want automatic starter docs
- teams who want a simple way to inspect project structure
- people building a resume project around developer tooling and AI-assisted documentation

## What Problem It Solves

When you open a project for the first time, it is hard to know:

- what files matter
- what functions exist
- what the architecture looks like
- which parts are undocumented

This tool helps by reading the code and generating those answers automatically.

## What You Do As A User

### 1. Choose A Folder

You give the tool a folder path such as:

- `src`
- `examples\mixed_repo`
- another local project folder

### 2. Run A Command

Examples:

```powershell
python -m src.codebase_docgen.cli readme --path src
python -m src.codebase_docgen.cli api --path src
python -m src.codebase_docgen.cli export --path src --output docs
```

### 3. Read The Output

You can either:

- read the generated text directly in the terminal
- open the exported files in the output folder

## What Each Command Means

### `readme`

Best for: getting a quick understanding of the whole project.

You will get:

- project description
- supported languages
- structure summary
- dependency overview

### `api`

Best for: seeing functions, classes, methods, and signatures.

You will get:

- module names
- class names
- function signatures
- method signatures

### `missing-docstrings`

Best for: improving documentation coverage.

You will get:

- a list of undocumented functions and methods
- suggested starter docstrings

### `diagram`

Best for: seeing how files depend on each other.

You will get:

- Mermaid graph text for module dependencies

### `architecture`

Best for: understanding the overall system flow.

You will get:

- Mermaid graph text showing the project pipeline

### `context-index`

Best for: understanding how the tool chunked the project internally.

You will get:

- chunk counts
- module list
- internal dependency list

### `context`

Best for: searching the codebase with a question or keyword.

Example:

```powershell
python -m src.codebase_docgen.cli context --path examples\mixed_repo --query "formatName renderUser greet"
```

You will get:

- the most relevant code chunks
- their file path
- their symbol name
- a short snippet

### `export`

Best for: generating a full documentation bundle.

Example:

```powershell
python -m src.codebase_docgen.cli export --path src --output docs
```

You will get files like:

- `README.generated.md`
- `API.md`
- `MISSING_DOCSTRINGS.md`
- `CONTEXT_INDEX.md`
- `dependency_graph.mmd`
- `architecture.mmd`
- `USAGE_REPORT.md`
- `CHANGELOG.md`
- `html/*.html`
- `docusaurus/docs/*`
- `docs_bundle.zip`

### `changelog`

Best for: seeing recent git history in documentation form.

Example:

```powershell
python -m src.codebase_docgen.cli changelog --path .
```

You will get:

- recent commit messages when git history exists
- a graceful fallback message when the folder is not a git repository

## How To Test It In Real Life

### Option 1: Test On This Project

Run:

```powershell
python -m src.codebase_docgen.cli export --path src --output docs
python -m src.codebase_docgen.cli context --path src --query "dependency graph"
python -m unittest tests.test_smoke
```

What success looks like:

- files are created in the `docs` folder
- the context command returns relevant functions
- tests finish with `OK`

### Option 2: Test On The Included Example Repo

Run:

```powershell
python -m src.codebase_docgen.cli export --path examples\mixed_repo --output docs_mixed
python -m src.codebase_docgen.cli context --path examples\mixed_repo --query "formatName renderUser greet"
```

What success looks like:

- docs are created in `docs_mixed`
- output shows Python, JavaScript, and TypeScript analysis

### Option 3: Test As A Web App

Optional, because FastAPI is scaffolded but not required for CLI use.

Install:

```powershell
pip install -e ".[web]"
```

Run:

```powershell
uvicorn src.codebase_docgen.web_app:create_app --factory --reload
```

Then open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/readme?path=src`
- `http://127.0.0.1:8000/api?path=src`
- `http://127.0.0.1:8000/context?path=examples/mixed_repo&query=formatName`

Best experience:

- zip a project folder
- upload it from the homepage
- wait for generation
- download `docs_bundle.zip` or individual files

## What Is Finished And What Is Not

### Finished

- the CLI works
- docs generation works
- export works
- mixed-language fixture works
- smoke tests pass

### Not Fully Finished

- semantic search uses simple scoring, not embeddings yet
- JS/TS parsing is basic and not as strong as a full parser like `tree-sitter`
- output formats are mostly Markdown and Mermaid right now
- HTML export exists, but PDF is still not implemented
- the web app is much friendlier now, but still not a production-hosted SaaS product
- no live hosted demo is included yet

## Honest Final Status

This is a strong working prototype and a good resume project.

It is not yet a fully production-complete AI documentation platform.

If you want the next strongest improvements, build:

1. embeddings + vector DB
2. `tree-sitter` parsing
3. PDF export
4. polished hosted web UI
