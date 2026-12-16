# API 1

Host screenshot API (0.1.6): prepare with `--allow-capture`, then call `Client.capture(label='frame', timeout=8)` or `capture --session DIR --label Record`. This returns a fresh PNG path/hash and native context, targeting only the exact session-owned game client. It uses a locally built Windows Graphics Capture helper; no general desktop/monitor or arbitrary window target is exposed. See [capture setup and limits](docs/GAME_CAPTURE.md). This host-only capability does not add a wire action or change protocol/API 1.

Framework version and protocol are separate. `AgentBridge.APIVersion == 1`; wire `Protocol == 1`. Actions return detached plain values, never native actor/item/UI objects. Unsupported capabilities fail explicitly. Local scripts are trusted code with full game access and are disabled unless session preparation uses `--allow-scripts`.

Frontend results are detached and checked **before** crossing Coherent's native SQ boundary. Functions, cycles, undefined members, opaque objects, malformed UTF-16 and unsupported numbers are refused. Bounds are depth 12, 8,192 value nodes, 131,072 UTF-8 bytes per string and 512 KiB for the encoded aggregate result. Project only needed primitive fields from UI datasets. A refused result completes that exact request as a cached failure; it does not replay a UI effect or leave the bridge waiting for an unmarshalable callback.

## CLI and Python

`python -B -m bb_agent_bridge --help` is authoritative for arguments. Commands:

| Command | Behavior |
| --- | --- |
| `doctor --config FILE` | Read-only path/package/compiler inspection; no installation |
| `build --output DIR [--sq EXE]` | Fresh deterministic disabled bridge ZIP; optional native compiler gate |
| `prepare --config FILE [--company NAME] [--allow-scripts] [--allow-msu-updates] [--plugin FILE]` | Baseline, private session, candidate identities and enabled session ZIP; no installation/launch |
| `install --session DIR` | Closed-game guarded installation, journal and installation lock |
| `serve --session DIR` | Local authenticated HTTP mailbox; keep terminal open |
| `launch --session DIR` | Start installed game, record PID; Steam/licensing prerequisites remain native |
| `status --session DIR` | Last native heartbeat; use its epoch/readiness before acting |
| `send --session DIR ACTION [--args-file FILE] [--epoch N] [--timeout SECONDS]` | One action; `--script FILE` selects `dev.eval` |
| `batch --session DIR --plan FILE` | Sequential schema-1 plan, independent expected values, retained first failure |
| `collect --session DIR` | Preserve log and classify native errors separately from driver failures; no blanket gameplay approval |
| `restore --session DIR` | Closed-game, lock-bound restoration and hash verification |

`Client.call(action,args,epoch=None,timeout=30,envelope=False)` returns `Result` or raises `ActionError` containing the full response. `Client.wait(id)` resumes waiting for an existing request. `Client.status()`, `wait_ready()` and `script(code)` provide the same behavior without shell quoting. Never automatically issue a new mutating request after a timeout. First inspect the original result, native state and checkpoint.

`wait_ready(timeout=60, after_epoch=None)` requires a heartbeat received after the wait began. Around campaign loads, capture `epoch = client.status()['Epoch']` **before** the load command, then use `client.wait_ready(after_epoch=epoch)`. This prevents the preceding campaign's ready heartbeat from satisfying a load wait. Readiness alone does not prove a requested gameplay outcome; compare the independent state after loading.

Cold continuation: `prepare --resume-session PARENT --checkpoint SUFFIX` imports only a checkpoint preserved by a closed/restored owned parent session. It retains that company name and rejects changed bridge runtime, plugin bytes, candidate packages or installed load composition. The imported file is hashed, journaled and removed again after private preservation. A changed token/port is a new bridge session, not a changed gameplay save. The native pipeline accepts the same continuation arguments.

Python callers can stage several exact saves from one restored parent with `prepare(..., resume=parent, checkpoint_inputs=[...])`. This optional keyword accepts one to 32 records containing only `company`, `name` and `sha256`. The digest must come from a verified warm save receipt; preparation independently hashes the actual preserved bytes. Names are plain owned `.sav` filenames, including exact native Ironman names. Every company must belong to the parent's unchanged ordered company allowlist; ambiguous prefixes, case-insensitive duplicates, links/reparse paths and existing destinations refuse. Inputs come only from that parent's `owned-profile/savegames`, never an arbitrary source path. The new keyword excludes `checkpoint` and `checkpoint_file`; their single-save schema and behavior remain unchanged. No new CLI flag is provided.

```python
inputs = [
    {"company": "AB batch A", "name": "AB batch A Before.sav", "sha256": verified_warm_hashes["AB batch A Before.sav"]},
    {"company": "AB batch A", "name": "AB batch A After.sav", "sha256": verified_warm_hashes["AB batch A After.sav"]},
    {"company": "AB batch B", "name": "AB batch B Before.sav", "sha256": verified_warm_hashes["AB batch B Before.sav"]},
]
child = session.prepare(config, resume=parent, checkpoint_inputs=inputs,
                        plugins=plugins, allow_scripts=True)
```

The config in this example already declares `AB batch B` in `companies`; capabilities and plugin bytes/order must match the parent. The batch path additionally verifies parent session/build/restoration/doctor records, each built ZIP against its own recorded hash and actual runtime/config/plugin payload, baseline/installation/compiler identity, current host/runtime source, candidate and installed packages, exclusions and all capability booleans. Install rechecks the current compiler and installed-package doctor record before acquiring the lock. Capture-enabled continuations retain source/compiler/SDK contracts and verify each helper's own binary digest; per-session capture binaries and session ZIPs need not have identical hashes. Prepare warm and cold sessions under the same frozen host source. Legacy single-save callers remain responsible for explicitly binding their parent host/toolchain lineage; the legacy selector does not add this stricter parent-host check.

Batch session records use `resume_parent`, `resume_inputs` and `resume_build_sha256`; staged files have fixed indexed names below `checkpoint-inputs/`. Install revalidates all inputs, current originals and lineage before reserving the lock or copying packages. It records every `profile_inputs` destination before its first profile copy, then records pending/copying/installed states. Exclusive creation prevents overwriting a late-created destination. A failure keeps the lock/journal for normal restoration, which preserves actual partial or conflicting owned-save bytes before removing owned additions and restoring originals. Never automatically retry a failed transfer. These host file checks do not establish native save/load or gameplay acceptance.

`prepare(..., allow_msu_updates=False)` / `--allow-msu-updates` independently enables the fixed [MSU update-notice handshake](docs/MSU_UPDATES.md). It is false in ordinary builds and legacy session manifests, does not enable developer scripts, and must remain identical for cold continuation. `Client.acknowledge_msu_updates(timeout=10)` performs one inspect, one acknowledgement intent, then read-only settlement checks. A timeout stops without replay. Version 0.1.7 passes the git history, including developer-scripts-disabled operation. It remains an explicit session capability; unsupported notices and general menu input remain refused.

Company names are bounded to 70 UTF-8 bytes and named checkpoint suffixes to 50. Both host preparation/import and native actions reject Windows-invalid filename characters, reserved device names and trailing dots/spaces. This validation runs before requesting native I/O.

## Native actions

| Action | Arguments / observation |
| --- | --- |
| `bridge.status` | Context: mode, epoch, ownership, ready, day, job/check/receipt/error counts |
| `bridge.actions` | Registered action names/scopes; frontend actions below are handled separately |
| `campaign.start` | Optional `Ironman`, `Origin`, `Seed`, `Difficulty`; menu and connected settings required; name comes only from session |
| `settings.accept_defaults` | Actual visible native new-campaign settings save handler; unchanged defaults |
| `menu.msu_updates.inspect` | `{}`; opted-in settled menu and recognized normal update rows only; returns opaque `Snapshot`, `Generation`, `Title`, `Updates:[{Name,Version}]`, `State:"Full"` |
| `menu.msu_updates.ack` | `{Snapshot}`; one-use unchanged frontend/native identity; normal native `MSU.Popup.hide()`; returns `{Requested:true,Snapshot}` |
| `menu.msu_updates.status` | `{Snapshot}` after acknowledgement; observation only; returns `{Requested:true,Settled:boolean,Snapshot}` after native hidden/nonanimating and frontend Small checks |
| `campaign.save`, `campaign.load` | `Suffix`; name is the configured company plus suffix; save is requested, verify actual file and cold reload |
| `campaign.autosave` | Actual enabled Ironman `world_state.autosave`; returns native `Name`, never substitutes a named manual checkpoint |
| `campaign.load_native` | Exact `Name` without extension under the declared `Company_` prefix; native engine file must exist |
| `campaign.exit` | Owned idle world; normal exit, including native autosave behavior |
| `application.quit` | Main menu only; acknowledges then quits after a short native-frame delay |
| `world.pause` | `Paused` boolean |
| `world.roster` | Actual current IDs, names, alive status and lifetime counters |
| `world.inventory` | Actual crowns and indexed items, condition, native constructor hash |
| `world.settlements` | Native IDs, names, discovery/alliance and coordinates; developer inspection can see hidden entities |
| `event.inspect` | Actual active event/screen/options and visibility/animation state |
| `event.choose` | Exact `Event` ID and zero-based `Index`; rejects a different event or an animating/hidden screen |
| `jobs.status` | Scheduled/completed jobs, checks, errors and explicitly recorded receipts |
| `dev.eval` | `Code`; opt-in trusted Squirrel function body bound to active native state; owned campaign required |

Most actions require the owned idle world. Inspection and event choice work during the owned event/modal; scripts may inspect tactical state. `campaign.load` works at the menu or in the owned campaign and only addresses the configured prefix. Inactive/foreign campaigns are rejected. Menus have no company owner until a new campaign starts. `Seed` accepts text or an integer, always passes bounded text to the native campaign handler, and refuses other types before starting a world.

Context also exposes `Ironman` and `NativeSave` for an owned campaign. Native Ironman files use an underscore after the company name. The native pipeline accepts `--resume-session PARENT --checkpoint-file "COMPANY_ID.sav"` instead of a synthetic suffix. This imports the exact preserved engine-created file with the same source/load checks; start its continuation with `campaign.load_native`. No named manual save is evidence of ordinary Ironman save availability.

For company-isolation suites, local config may explicitly declare additional disposable names in `companies`. `campaign.start` and `campaign.load` accept `Company` only from that allowlist. Queued jobs capture their actual company owner and cannot run against a different allowed company. Host restoration accepts only declared save prefixes, with a separating space for named checkpoints or underscore for native Ironman files. A normal session owns one company unless those additional names are explicitly configured.

## Coherent actions

`ui.inspect {Selector}` returns up to 300 elements with text, bounds, visibility, disabled state, overflow and scroll dimensions. `ui.click {Selector}` requires one visible enabled control and dispatches its actual frontend click handler. `ui.focus {Selector}`, `ui.scroll {Selector,Top}` and `ui.key {Selector,Code,Key}` operate inside Coherent. Synthetic handler keys do not simulate OS input or certify engine keyboard dispatch. `dev.js {Code}` is opt-in, runs a trusted JavaScript function body in the frontend and returns plain data.

A click dispatch is not proof of backend settlement. Query native state after animations/callbacks. Frontend requests reserve their identity before dispatch; pending or duplicate identities never repeat a frontend effect. A lost acknowledgement can require inspection/manual resolution of that disposable session.

## Consumer plugins and jobs

Pass owned `.nut` plugins to `prepare --plugin`. Their exact bytes are packaged privately under generic generated paths and bound to the build manifest. They load after bridge initialization in the VeryLate queue. They remain consumer code, not public framework dependencies.

```squirrel
::AgentBridge.register("sample.observe",function(args){
    return {Money=::World.Assets.getMoney()};
},"world");
```

Scopes are `any`, `menu`, `world` (owned idle), `owned` (including owned event/tactical). Never return live references. `AgentBridge.job(fn,ready=null)` schedules one native game-thread step; default readiness is idle world. A thrown assertion stops the queue, pauses the world, records an error and retains prior receipts. `require(condition,message)`, `receipt(id,facts)`, `save(suffix)`, `reload(suffix,verify)`, `waitSeconds(seconds)`, `waitDay(day,prepare=null)` and `event(id,choiceIndexes,verify=null)` support batches. Reacquire all actors/tiles/parties after reload.

Use a unique consumer prefix such as `sample.observe`. Built-in action namespaces are reserved; `ui.*` and `dev.js` are routed to the frontend rather than plugin backend functions. Keep complex JavaScript probes in a frozen scenario or an explicitly packaged consumer resource; registering a JS path does not copy an arbitrary source-folder file into the game.

`WorldStep` and `TacticalStep` are optional scenario callbacks. `fixtureBattle(party,id)` preserves native local combat discovery's exact NPC party/troop lists, including nearby allies. The target must be an admitted live non-player party; the troop-less player world entity never belongs in NPC cleanup. Isolate the site when a scenario requires a particular participant set. `IsolateEvents`, `IsolateAI` and `SuppressAutosaves` are explicit fixture switches, false by default. Suppressing autosaves invalidates autosave-order acceptance. Calendar acceleration needs consumer food/mood setup and does not establish ordinary pacing. Native jobs and callbacks are transient and never serialized by the bridge.

`withEvent(function(){ ... })` narrowly admits the requested native event or location-entry call while event isolation is active, restoring its previous permission even when the operation throws. Event isolation guards both scheduler updates and direct fires. `IsolateAI` also suspends the owned world's ambient background processing; leave it false when measuring real travel, AI, upkeep or scheduling. Coherent actions work in the owned world and tactical states; main-menu campaign controls remain separate.

`fields(table)` resolves bounded delegate chains; `method(object,key)` tests callable inherited members. `snapshotFields(item)` and `sameFields(snapshot,allowedFieldNames=null)` compare effective native fields, array contents and scalar flags while retaining exact object/constructor identity. They are transient, shallow snapshots: nested mutable object internals need an explicit consumer projection. `unwrap` normalizes native WeakTableRef and `landRoute(origin,target,maxDistance=18,maxSteps=64)` consumes a private bounded native land path.

## Wire contract

The private mailbox contains `{Protocol,Session,ID,Epoch,Action,Args,RequestHash}`. IDs strictly increase. SHA-256 binds the exact canonical command. The frontend adds the per-session token only for the game call. Results contain `{Protocol,Session,ID,RequestHash,Epoch,Success,Result,Error,Context}`. Results are accepted only against an existing matching command. Conflicting duplicates fail.

The server binds only `127.0.0.1`. `/poll`, `/heartbeat` and `/result` require the session token. Maximum HTTP body is 1 MiB. Native plain-data conversion caps depth at 12, nodes at 8,192, strings at 128 KiB and numeric magnitudes; functions/classes/live objects fail. The runtime retains 128 completed identities and a monotonic retirement boundary. Loading advances epoch. Old requests cannot become valid merely because their actor IDs still look familiar.

This is retry protection during one process, not durable exactly-once execution across crashes. Do not send arbitrary browser/network content to script mode. Session files and raw transport data are private and ignored.
