# Architecture

```mermaid
flowchart LR
 A[Agent CLI or Python] --> Q[Private filesystem mailbox]
 Q <--> H[Authenticated loopback HTTP]
 H <--> J[Independent Coherent bridge]
 J <--> S[MSU Squirrel connection]
 S --> N[Native named actions and consumer plugins]
 N --> G[Game callbacks and state]
 G --> E[Plain observations and receipts]
 E --> Q
 C[Authorized screenshot tool] --> V[Separate visual review]
```

The host is standard-library Python. It does not need an AI SDK or a cloud service. The in-game bridge is a separately installed developer mod, with no gameplay-mod imports. Consumer action handlers, semantic assertions, story prerequisites and product-specific visuals stay in their own repositories. The frontend is ES5 for the game's Coherent runtime.

## Boundaries

| Module | Owns |
| --- | --- |
| `files`, `preserve`, `process`, `session` | Explicit local configuration, regular contained files, immutable baselines, journaled installation, process checks and restoration |
| `build` | Owned runtime/plugin bytes, native compile gate, deterministic ZIP and source/payload identities |
| `transport`, `client`, `suite` | Local authentication, bounded ordered commands, expected facts, pending outcomes and retained reports |
| `evidence` | Structured native error rows, distinct driver failures and private log retention |
| `runtime.nut` | Epoch/ownership, action registration, bounded plain data, request retirement, job queue and failure state |
| `actions`, `helpers`, `hooks` | Native game actions, checkpoint/calendar/combat fixtures and lifecycle observers |
| screen + `bridge.js` | One independent MSU connection, async transport and actual frontend controls/geometry |

## Native lifecycle

The disabled release config exits before hooks or frontend registration. `prepare` creates a private enabled config with one company name, session/token, port and explicit capabilities. Modern Hooks queues initialization after MSU in VeryLate. Main-menu, world and tactical update observers preserve original methods and update current context. Native init/deserialization/finish advance the epoch. Connection creation waits for MSU's actual settings handle.

The separately opted-in [MSU update handshake](docs/MSU_UPDATES.md) pairs a fixed frontend content/identity observation with fresh native menu/popup checks. It exposes no arbitrary menu selectors or scripts. Native hide is requested once and settlement is independently observed. Its asynchronous race limits and candidate status are explicit; generic UI actions retain their owned-campaign boundary.

The bridge screen owns a hidden, noninteractive DOM node. It does not push a menu backstep, claim keyboard input, replace a gameplay screen, or write campaign data. Coherent polls only the session's loopback host. Squirrel executes native handlers on the game thread. Acknowledgements return detached values. UI effects reserve their request before frontend dispatch and finalize through a separate acknowledgement.

## Persistence and recovery

The framework stores no campaign counters, economy or gameplay receipts. Native serializers and consumer namespaces own these. Framework jobs, tokens, UI handles and native references are transient. Host evidence and original backups are private files outside the game/profile. A save restores one native campaign timeline; it is not a framework migration adapter.

Before installation, originals and backups are hash-checked and the game must be closed. A lock reserves the installation. Every candidate destination is journaled before copies. Restoration first validates backups and the exact installed candidates, retains changed originals and owned new saves, then restores originals and verifies their hashes/inventory. Unknown new profile files/packages halt restoration. It never recursively deletes game/profile paths. A partial installation retains its lock and journal for recovery.

## Evidence integrity

Runtime, candidate packages, plugin bytes and baselines are identified separately. Modified runtime requires a fresh campaign or explicitly justified migration experiment; earlier receipts do not certify changed code. A failed whole session remains failed. A documented completed prefix may support only its named scopes, with a separate focused replacement for the failed check. Native errors, failed product assertions, private fixture failures, interrupted actions and human review are distinct fields.

The framework is powerful local developer code, not a security boundary against malicious plugins or scripts. Tokens prevent accidental/unauthorized loopback use; they do not sandbox code the user elects to run. No raw reference extraction or private evidence enters public CI/artifacts.
