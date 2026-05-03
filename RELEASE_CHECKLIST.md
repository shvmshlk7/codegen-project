# Release Checklist

- Verify `python -m compileall src`
- Verify `python -m unittest tests.test_smoke`
- Generate docs with `python -m src.codebase_docgen.cli export --path src --output docs`
- Review `docs/USAGE_REPORT.md`
- Review `.github/workflows/docs.yml`
- Install optional web dependencies: `pip install fastapi uvicorn`
- Run web app: `uvicorn src.codebase_docgen.web_app:create_app --factory --reload`
- Update version in `pyproject.toml`
- Publish package to PyPI when ready
