# Candidate verification

Verify the candidate from an installed wheel, not an editable source path. Use a fresh Python virtual environment and the pinned build requirements from pyproject.toml.

```sh
python -m pip install setuptools==84.2.1 wheel==0.48.0
python -m pip wheel --no-deps --no-build-isolation . --wheel-dir dist
python -c "import glob,sys,subprocess; subprocess.check_call([sys.executable,'-m','pip','install','--no-deps',*glob.glob('dist/*.whl')])"
python -m pip check
python -m unittest discover -s tests -v
agent-memory-framework demo
```

Use an empty dist directory and a clean environment. All default tests use fabricated inputs; HTTP integration tests for the router use synthetic loopback servers. Independent non-author review was performed on an earlier revision, found defects, and triggered regression additions. The exact candidate's requalification is recorded in its pull request with tree identity and test outcomes; do not infer a green CI status from this document.

CI targets Ubuntu with Python 3.11, 3.12 and 3.13, macOS Python 3.12, and Windows Python 3.12. Targets are not verified supported platforms until results are available. Runtime dependencies: Python standard library only. Build requirements and CI actions are pinned. See PROVENANCE.md and RELEASE-CHECKLIST.md.
