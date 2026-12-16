# Validation scope

Use the commands in [README](../README.md) and [Building](BUILDING.md) to validate a clean source import.

| Lane | What it exercises |
|---|---|
| Python host | File preservation and restoration, session identity, checkpoint lineage, transport, evidence, and compiler error handling |
| Node frontend | Coherent control handlers with browser-side fixtures |
| Squirrel compiler and interpreter | Owned runtime compilation and the two runtime/menu fixtures with simulated engine state |
| Disabled build | ZIP integrity and the exact runtime payload emitted by the local toolchain |
| Native session | An explicitly run, source-bound scenario on a licensed local game installation |

Each native receipt applies to the host, runtime, configuration, plugins, and packages it records. Record observed results separately from fixture inputs. The validation checklist for a native run is in [Testing](TESTING.md). The [0.2.1 release note](../release/0.2.1-notes.md) describes the host changes introduced before this source handover.

A source-only maintenance pass can establish compiler and package reproducibility without an operating game. Gameplay or native host behavior still depends on the named session, installed game and framework versions, and the scenarios exercised.
