# Contributing

Read AGENTS.md, API.md and docs/KNOWLEDGE.md. Keep generic infrastructure independent of consumers. Prefer an explicit action plus detached observations over a new general expression language. Preserve exact native method signatures and delegate original callbacks.

Run Python unit tests, frontend unit checks and `tools/check.py`. When native behavior changes, use the game-compatible compiler and a fresh source-bound disposable session; inspect actual screenshots. Reproduce a defect before fixing it, include an independent positive/negative control and retain failed evidence. Do not add tests that merely repeat implementation expressions.

Normal builds stay disabled. No scripts, tools, native sources, assets, token files, logs or saves from a user's installation belong in a PR. Consumer adapters/examples must use generic names. Release notes distinguish host, simulated, browser, native and human evidence. Keep API 1 compatible or explicitly version the protocol; do not silently change request identity, epoch, ownership or recovery behavior.
