# Bridge maintenance

Start with [README](README.md) and [Building](docs/BUILDING.md). Keep host and runtime changes compatible with [API 1](API.md), especially ownership, request identity, replay handling, and restoration.

- Keep consumer-specific adapters, game archives, saves, credentials, and native logs outside the source tree.
- Use the local Python, Node, and compatible Squirrel checks described in Building. Keep gameplay claims tied to source-bound evidence.
- Use the [native session procedure](docs/TESTING.md) for authorized tests. Preserve originals, work in the owned disposable campaign, and restore once the owned process has exited. Inspect unknown outcomes before retrying.
- Record reusable engine findings in the relevant [knowledge guide](docs/KNOWLEDGE.md).
