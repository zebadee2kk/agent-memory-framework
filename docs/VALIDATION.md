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

Use an empty dist directory and a clean environment. All default tests use fabricated inputs; HTTP integration tests for the router use synthetic loopback servers. Independent non-author review was performed on an earlier revision, found defects, and triggered regression additions. The exact candidate's requalification is recorded in its pull request with tree identity and test outcomes; for current results, see the [latest CI runs on main](https://github.com/zebadee2kk/agent-memory-framework/actions/workflows/ci.yml?query=branch%3Amain). This document gives no test counts, because they change.

CI targets Ubuntu with Python 3.11, 3.12 and 3.13, macOS Python 3.12, and Windows Python 3.12. Targets are not verified supported platforms until results are available. Runtime dependencies: Python standard library only. Build requirements and CI actions are pinned. See PROVENANCE.md and RELEASE-CHECKLIST.md.

## Recorded candidate evidence (19 December 2026)

PR #11 public source RC; merged commit `7ada70b72db011de675a91410ce3bb6d855abaff`, tree `25c270adae5778d671fbe1b4fbdc6269a3797841`. [Main CI run](https://github.com/zebadee2kk/agent-memory-framework/actions/runs/50516464233) passed all five configured jobs (Ubuntu 3.11/3.12/3.13, macOS 3.12, Windows 3.12). The test suite passed per locally installed Linux Python 3.12/3.13 wheel, and independent synthetic regression probes passed. Windows POSIX-permission test and DST test without system timezone data are conditionally skipped; the Windows fixture cleanup failure was fixed and the full matrix reran green. This is the tested RC environment matrix, not a claim for arbitrary runtime/OS combinations. The current docs-only update does not introduce new runtime behaviour.

## Portable integration refinement — 2026-12-20

From this package root, local Python 3.12.16 on Linux x86_64:

- `PYTHONPATH=src python3 -B -m unittest discover -s tests -q`: all passed.
- With pip 26.3, setuptools 84.2.1 and wheel 0.48.0 already installed, `PIP_NO_INDEX=1 python3 -m pip wheel --no-build-isolation --no-deps . --wheel-dir <temporary-dir>` built a wheel.
- Fresh temporary venv: install the wheel with `PIP_NO_INDEX=1 python -m pip install --no-deps <wheel>`; then `python -B -m unittest discover -s tests -q`, `python -m pip check` and `agent-memory-framework demo`: tests, dependency check and CLI demo passed. No package downloads or real provider/account access.

These are author-run local checks on synthetic fixtures, not independent acceptance, cross-platform qualification of this revision, or stable release approval. Broader work packages remain open.
