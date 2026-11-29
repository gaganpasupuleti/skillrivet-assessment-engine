# SkillRivet assessment engine

Trusted functional assessment for PY-002 and JV-009. Phase 7 ships a **local provider**; GitHub Actions workflows are prepared but **not activated** without authorization.

```bash
set PYTHONPATH=%cd%
python -m engine.cli --project-id PY-002 --fixture reference-py002-good
```

See factory `ASSESSMENT_ENGINE_GUIDE.md`.