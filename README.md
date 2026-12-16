# Battle Brothers Agent Bridge

Agent Bridge 0.2.1 is a developer toolkit for inspecting Battle Brothers and testing mods in disposable campaigns. It provides a Python client, an authenticated loopback host, and a session-specific MSU connection. API and protocol versions are both 1.

Start with the [modder guide](modder/README.md) for a runnable offline example of Bridge's plan and report format.

## Start locally

Use Python 3.11 or newer. Run the host from the extracted source directory or a checkout. The host uses the Python standard library. Node runs the frontend tests.

```powershell
python -B -m unittest discover -s tests -v
node tests/frontend.cjs
python -B tools/check.py
```

With a game-compatible Squirrel compiler from BBBuilder, run the interpreter and disabled-package checks as described in [Building](docs/BUILDING.md). These checks work from a source ZIP and need no Git history, game installation, or extracted game files.

## Native test setup

A native session needs a licensed Windows installation of Battle Brothers, Modern Hooks 0.6.0 or newer, and MSU 1.9.0 or newer. Copy [the sample config](examples/bridge.example.json) to ignored `bridge.local.json` and fill in the actual game, profile, and compiler paths. Use quotes around paths with spaces.

```powershell
python -B -m bb_agent_bridge doctor --config bridge.local.json
```

Follow [Native testing](docs/TESTING.md) to prepare an owned session, verify the inputs, collect evidence, close the game, and restore the original files. The normal Bridge package is disabled. A prepared session enables its selected capabilities. Developer scripts and consumer plugins are trusted local code. A timed-out mutation needs an independent state check before any retry.

## Source map

| Area | Responsibility |
|---|---|
| `bb_agent_bridge/client.py`, `transport.py`, `suite.py` | Requests, acknowledgements, and plan assertions |
| `bb_agent_bridge/session.py`, `preserve.py`, `backup_reuse.py` | Session ownership, checkpoints, installation, and restoration |
| `bb_agent_bridge/build.py`, `tools/` | Compiler checks, deterministic packaging, and local pipelines |
| `mod/` | Native actions, MSU connection, and Coherent controls |
| `bb_agent_bridge/capture.py`, `evidence.py`, `native/` | Game-window capture and verification receipts |
| `tests/`, `examples/` | Host, frontend, interpreter regressions, and [consumer template](examples/consumer/README.md) |

See the [API](API.md), [architecture](ARCHITECTURE.md), [toolchain](docs/TOOLCHAIN.md), and [engine notes](docs/KNOWLEDGE.md). The [0.2.1 notes](release/0.2.1-notes.md) describe the source release. License and credits are in [LICENSE](LICENSE) and [NOTICE](NOTICE).
