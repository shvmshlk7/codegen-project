# Codebase DocGen

Codebase DocGen is a documentation assistant for source code folders. You point it at a project, and it reads the code structure to generate developer docs like a README, API reference, missing-docstring suggestions, dependency diagrams, architecture diagrams, and a bundled docs export.

## What This Project Does

A user gives the tool a folder path such as `src` or a small repository. The tool scans supported code files, extracts modules, classes, functions, methods, and imports, then turns that information into readable documentation artifacts.

Today, the project can:

- analyze Python projects
- analyze basic JavaScript and TypeScript projects
- generate a README summary from the codebase structure
- generate API documentation from discovered functions and classes
- find missing docstrings and suggest what should be written
- generate Mermaid dependency and architecture diagrams
- build a searchable context index for the codebase
- export all generated docs into a docs folder
- export HTML pages and a Docusaurus-ready docs tree
- package the generated docs as one downloadable zip bundle
- generate a changelog when git history is available
- provide a web upload flow for zipped projects

## What A User Experiences

If someone uses this project, their flow is:

1. Pick a code folder.
2. Run one CLI command.
3. Read the generated output in the terminal or open the exported docs files.
4. Use the results to understand the codebase faster or improve project documentation.

What they will see:

- a summary of the project and its structure
- a list of functions, classes, and method signatures
- suggested docstrings for undocumented code
- Mermaid diagram text they can paste into Mermaid viewers
- a docs bundle saved to disk

## Quick Start

From the project root:

```powershell
python -m src.codebase_docgen.cli readme --path src
python -m src.codebase_docgen.cli api --path src
python -m src.codebase_docgen.cli missing-docstrings --path src
python -m src.codebase_docgen.cli diagram --path src
python -m src.codebase_docgen.cli architecture --path src
python -m src.codebase_docgen.cli context-index --path src
python -m src.codebase_docgen.cli context --path src --query "dependency graph"
python -m src.codebase_docgen.cli export --path src --output docs
```

## Main Commands

- `readme`: generate a project-level README summary
- `api`: generate API documentation
- `missing-docstrings`: list functions and methods that still need docs
- `diagram`: generate a Mermaid dependency graph
- `architecture`: generate a Mermaid architecture diagram
- `context-index`: show the internal searchable code chunks
- `context`: search the codebase with a query
- `export`: write all generated docs to a folder
- `changelog`: generate a git-based changelog when available

## Exported Files

The export command writes:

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

## Real-Life Testing

You can test it in two practical ways.

Test 1: run it on this project itself

```powershell
python -m src.codebase_docgen.cli export --path src --output docs
```

Then open the generated files inside `docs`.

Test 2: run it on the included mixed-language sample

```powershell
python -m src.codebase_docgen.cli export --path examples\mixed_repo --output docs_mixed
python -m src.codebase_docgen.cli context --path examples\mixed_repo --query "formatName renderUser greet"
```

Test 3: run it as a friendlier web app

```powershell
pip install -e ".[web]"
uvicorn src.codebase_docgen.web_app:create_app --factory --reload
```

Then open `http://127.0.0.1:8000/`, upload a `.zip` file of a project folder, and download the generated docs bundle from the results page.

## Deployment Notes

### GitHub

This folder can be initialized as a git repository and pushed to GitHub.

### Vercel

This repo now includes:

- `vercel.json`
- `api/index.py`
- `requirements.txt`

Important limitation:

- Vercel Functions currently have a 4.5 MB request body limit, so large zip uploads are not a good fit there.
- This deployment path is suitable for small project archives only.
- For larger uploads and long-running generation, Render, Railway, or a VPS-style deployment is a better fit.

## Is It Complete

This project is functional, but not fully complete against the original vision.

Completed and working now:

- CLI-based documentation generation
- Python analysis
- basic JavaScript/TypeScript analysis
- README and API generation
- missing-docstring suggestions
- dependency and architecture diagrams
- context search
- docs export
- HTML export
- Docusaurus-ready export
- downloadable zip bundle
- changelog generation when git is available
- smoke tests
- GitHub Action scaffold
- FastAPI upload UI

Still pending or only partially implemented:

- real embeddings plus vector database RAG
- stronger JS/TS parsing with `tree-sitter`
- true LLM-generated high-quality examples and summaries
- HTML, PDF, and Docusaurus-ready outputs
- full production web experience
- live CI execution and deployment setup
- PyPI publishing and public hosting

## More Helpful Docs

- [USER_GUIDE.md](C:/Users/acer/OneDrive/Desktop/New%20folder/USER_GUIDE.md)
- [SHOWCASE.md](C:/Users/acer/OneDrive/Desktop/New%20folder/SHOWCASE.md)
- [RELEASE_CHECKLIST.md](C:/Users/acer/OneDrive/Desktop/New%20folder/RELEASE_CHECKLIST.md)
