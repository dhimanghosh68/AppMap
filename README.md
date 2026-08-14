# AppMap

AppMap is a small, local application capability, execution, and debugging mapper. It combines whatever evidence is available from source code, executables, UI inspection, and runtime execution into one model.

It is intentionally purpose-agnostic: it can inspect scripts, CLI tools, desktop applications, executables, libraries/codebases, and more. It does not claim to understand everything. Anything it cannot satisfactorily resolve is retained as `UNRESOLVED` or `UNKNOWN` with evidence and logs instead of being discarded.

## Statuses

- `RESOLVED` — identified or successfully executed
- `FAILED` — execution was attempted and failed
- `UNRESOLVED` — behavior was detected but identity/cause could not be satisfactorily resolved
- `UNKNOWN` — insufficient information

All execution and investigation records are persisted. This makes AppMap useful for debugging as well as mapping.

## Install from GitHub

Using `pipx` (recommended):

```bash
pipx install 'git+ssh://git@github.com/dhimanghosh68/AppMap.git'
```

Or with a virtual environment:

```bash
python3 -m venv ~/.venvs/appmap
~/.venvs/appmap/bin/pip install 'git+ssh://git@github.com/dhimanghosh68/AppMap.git'
~/.venvs/appmap/bin/appmap --help
```

## Quick start

```bash
appmap analyze ./my-project
appmap show my-project
appmap functions my-project
appmap run my-project 'python3 -c "print(123)"'
appmap executions my-project
appmap investigations my-project
appmap investigations my-project --status FAILED
appmap logs my-project
appmap log my-project E123456789abc
appmap visualize my-project
appmap diff old-project new-project
```

Models and append-only investigation/execution logs are stored locally under `~/.appmap/<project>/`.

## Analysis layers

```text
Code ───────┐
Executable ─┼──> AppMap Model ──> Terminal / HTML Visual Map
UI ─────────┤             │
Runtime ────┘             └──> Evidence + Logs
```

The analyzers are deliberately replaceable. The common model does not depend on one programming language, UI toolkit, or application purpose.

## Scope

AppMap is not a full automated QA, fuzzing, symbolic-execution, vulnerability-scanning, or automatic bug-diagnosis system. Its job is to discover, connect, observe, preserve evidence, and make failures/unresolved behavior easy to inspect.
