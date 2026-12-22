@Library('platform') _
appPipeline(app: 'tc-vibe-coding', dockerfile: 'packaging/Dockerfile', deployBranch: 'dev',
            check: 'sh -c "python -m ruff check --no-cache . && python -m pytest -q -p no:cacheprovider --deselect tests/architecture/test_gate.py::test_claude_settings_register_the_gate --deselect tests/architecture/test_gate.py::test_powershell_is_guarded_too"')