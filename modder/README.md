# Agent Bridge for modders

Bridge runs repeatable tests in disposable Battle Brothers campaigns. Use this offline example to learn its plan format before preparing a game session.

## Run a plan offline

Use Python 3.11 or newer. From the extracted Bridge source directory, run the [example player-roster check](offline_suite.py). It uses the real plan runner with two canned observations.

```powershell
python -B -m modder.offline_suite --output artifacts/modder/roster-pass
python -B -m modder.offline_suite --changed --output artifacts/modder/roster-refusal
```

From the combined cookbook, supply the location of the matching extracted Bridge source.

```powershell
python -B bridge/modder/offline_suite.py --bridge-source '<Bridge source directory>' --output roster-pass
```

Each command needs a fresh output directory and writes `suite-report.json`. The first run passes both observations. The `--changed` run deliberately changes the second roster, exits with status 1 and retains the failed case. No game, credentials or Bridge host are needed.

## Adapt it to a disposable campaign

- Start with `examples/consumer/adapter.nut` in the Bridge source. It registers a read-only `sample.observe` action returning money, roster names and Ironman status. Keep consumer adapters under your own test files and supply them with the session's `--plugin` option.
- Use `examples/smoke.plan.json` for the campaign start, save and independent reload sequence. Keep the two observations on different sides of the save/load and wait for the fresh world epoch before the second observation.
- In `docs/TESTING.md`, follow the preparation, evidence and restoration procedure for an owned native session. Keep the consumer's fixture scripts outside its gameplay ZIP.

`expect` checks a known result independently. `save_as` and `same_as` compare observations of the same state across a transition. A passed offline example establishes the plan logic. The actual save/load behaviour needs an owned native session.
