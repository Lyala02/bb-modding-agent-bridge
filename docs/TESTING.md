# Testing and evidence

## Four separate lanes

1. Hosted checks: Python unit/real-loopback protocol tests, deterministic packaging and restored file identity; Node frontend unit tests; generic-source hygiene. They need no game or extracted files.
2. Game-compatible Squirrel: `tools/check.py --sq ...` compiles every owned runtime file and executes `tests/runtime.nut` through the actual compiler/interpreter. It covers delegation, plain-data bounds, epoch/identity guards, duplicate and partially completed actions, pending frontend acknowledgement and bounded retirement. Engine state is explicitly faked.
3. Native pipeline: actual licensed game, exact packages/frameworks/plugins, native APIs/Coherent controls and real save files. For prepared `--allow-capture` sessions, use [the game-window capture tool](GAME_CAPTURE.md) and inspect its actual PNG/context receipts. Never call hosted checks native proof.
4. Human review/natural play: appearance, writing judgement and long-term pacing. An agent can inspect screenshots and perform natural progression trials; synthetic setups cannot establish enjoyment or every player's taste.

## Local native procedure

Discover paths, read the consumer's scope and pass appropriate offline/browser checks. Ensure no other agent/process owns the game. The human request must cover native testing on this PC. Announce a unique company name such as `AB Review 01`; all created save names start with that prefix.

1. Copy `examples/bridge.example.json` to ignored `bridge.local.json`. Fill real game/profile/compiler paths. Optional `packages` is an array of `{path,name}` mappings for exact candidate ZIPs. Optional `exclude_packages` lists exact installed baseline ZIP names to park for a standalone test; they are journaled and restored. Installed frameworks remain normal inputs. Plugins are explicitly supplied consumer `.nut` files.
2. Run `doctor`. Record actual game/DLC/framework versions. It checks package ZIP integrity and compiler identity; native hook/dependency admission supplies version enforcement at startup.
3. Run `prepare --company "AB Review 01" [--plugin FILE] [--allow-scripts]`. This captures a protected baseline, builds/compiles the session runtime/config/plugins and records hashes. It does not install or launch. Preserve the returned private session directory. Reusing a baseline by name requires originals still matching it.
4. Run `install --session DIR` while the game is closed. It reserves a lock and journals every destination before copying.
5. In a separate terminal run `serve --session DIR`. Then `launch --session DIR`. If the executable exits before a log/window appears, inspect the licensed launcher/Steam state rather than repeatedly relaunching or creating a bypass helper.
6. Wait for a fresh heartbeat. Use `campaign.start`. Some mod stacks show a new-campaign settings screen and others advance straight to the intro. Accept defaults only if settings are visible and settled. Wait for the settled exact intro and confirm that the engine reports the prepared company name before choosing. The game dropped a leading “The” from one disposable company name and Bridge correctly refused ownership. Unknown events require inspection.
7. Use named actions and consumer suites. Developer scripts are a separate explicit session capability. Native jobs run on the game thread and retain errors/receipts. Wait for settled native outcomes after UI dispatch. Keep screenshot pauses/checkpoints long enough for actual inspection.
8. Save, reload, rollback and cold-load exact-build checkpoints. Compare native crowns/items/roster/parties and consumer envelopes independently. Actual Ironman autosaves need automatic saves enabled and assertions around the real callback order/file, not only a named driver save.
9. Run `collect` before restoration. Exit the owned game normally. Stop the host with Ctrl+C. Run `restore --session DIR`. It retains changed inputs and owned new saves before restoring originals. Check `restored.json`, original file hashes and package/profile inventories.

Each new baseline has its own manifest and a complete set of backup paths. After verifying a copy, Bridge can share its storage with a matching file from a complete baseline for the same installation and profile. It verifies the donor's SHA-256 and checks file metadata before creating a hard link. Incompatible donors or filesystems leave the ordinary verified copy in place. Treat all baseline payloads as immutable, since several paths can refer to the same file. Installation and restoration copy files into the live installation and profile so later game writes are independent of the backups.

The equivalent automated pipeline is:

```powershell
python -B tools/native_pipeline.py --config bridge.local.json --plan examples/smoke.plan.json --company "AB Smoke 01" --run-game
```

Add `--plugin FILE`, `--allow-scripts` and, when authorized, `--terminate-owned-on-failure` for bounded local suites. The latter stops only the handles verified for that launch and waits through the remaining Steam discovery and exit grace once. The original failure and stop outcome have separate receipts. If a replacement is still live or its identity is uncertain, close the game normally, confirm stable absence and restore the same session. Without the flag, a failed live game remains open for inspection. The pipeline prints its session path before installation. It never runs untrusted pull-request code automatically.

Source pins such as a driver's `audit_sources` are evidence metadata, not plugin loading. Pass `--plugin FILE` to preparation/pipeline and verify the resulting build manifest's `plugins` map and packaged includes before launch. On 24 October 2026, a pinned but unsupplied plugin left that map empty and its named action was refused at the menu; the corrected preparation explicitly included it, including in the later cold continuation. Pinning a Python helper likewise does not import it.

For a Python SDK scenario use `--scenario FILE` instead of `--plan`. The trusted file is frozen into the private session before launch and must expose `run(client, session_directory)`, returning a nonempty `{schema:1,all_passed:true,cases:[{case:"name",passed:true,...}]}` report. Every named case must explicitly pass; the summary cannot override failed or incomplete cases. Keep helpers self-contained or bind their dependencies in the consumer's evidence. `examples/native_smoke.py` exercises native guards, actual frontend controls with an explicitly synthetic button, and real save/load; it needs `--allow-scripts --plugin examples/consumer/adapter.nut`. `examples/native_cold.py` continues its preserved Before checkpoint with the same plugin and exact runtime.

## Close a real native finish screen

A native retirement screen retains world mode while the idle-world guard is false. Sending `campaign.exit` from mode alone correctly produces a refusal before its body. A recent heartbeat can also predate an acknowledged retirement callback; cached `Ready=true` does not establish that the world is still idle.

When scripts were explicitly enabled, the pipeline now reads actual owned world identity, epoch, readiness and game-over state before choosing its closing route. An idle world keeps the normal guarded action. A settled native finish uses the actual unwrapped screen's Quit listener once. Ownership changes, unrelated modals, missing listeners and unknown outcomes stop without replay. Scripts-disabled sessions never execute developer code. After a world exit, only a menu heartbeat with a newer epoch admits completion; old or same-epoch menu samples keep waiting within the original deadline.

The git history used genuine native retirement, observed the finish screen, returned through its normal Quit callback from epoch 1 to 2, quit the application and restored all 502 originals. All nine requests acknowledged successfully, with no native script errors or failed actions. The 64 host tests include 23 closing controls; injected stale-heartbeat variants are host evidence. The first driver attempt requested an absent optional observation action and is retained as a failed attempt with its own restoration. Runtime/API and idle-world guards are unchanged.

## Plans and consumer assertions

### Match the native callback arity

Registered Bridge handlers receive one argument object as `Fn(args)`. Native Squirrel enforces callback arity: a delegate for a zero-argument method must explicitly invoke that method with zero arguments and the intended receiver. A compiled plugin can still forward an unwanted argument through syntactically valid dispatch code and fail before the target body runs. A 17 November native refusal retained that pre-body outcome (receipt SHA256 `cbe3ba2c8108d8292d2ff0cf1989026717b0d8c873f16d74e66a6c089e2cf3e6`); the dispatch source is bound by `8dd652f5cad64b5cfefe70048d01b9e52e9d797e86dcb5c889e13107d59d5e56`. Exercise the actual registered delegate as well as compiling it; preserve the refused request before a separately identified caller correction.

### Keep tactical continuations separate from world jobs

SDK jobs advance only from the world tick. Scheduling one does not create a tactical controller. A private owned `TacticalStep` continuation must preserve its original callback pair, fence campaign/session/epoch, callback ownership, tactical state/packet/registry and current scalar-ID/UID lifetime, and require quiet native queues before each genuine Next request. Retain a pending intent before dispatch; reconcile an actual actor/round change before another request. Bound advances, dispatches per frame and elapsed time, including clock reversal, and restore only callback slots still owned under the original context.

One 17 November controller completed three genuine native turn advances to its original target and restored both original callbacks, with no pending request or reconciliation flag. The source SHA256 is `2f62e7792513fde2b9fc17c8458397b118565c27266e372ea9e36e325bf52371`; qualification receipt `00ad93889b97f79f219de11fcdda968dd845021a610c6003d3b79e5f5d6bfd13` and final controller receipt `afb2e2d7f7eff19152ef47debfe117f081e247eed9e5c627b63856dfb0a96b52` retain that exact scope. This is a private consumer pattern, with no new SDK API, native-AI qualification or clean whole-lane claim. For callback-only probes versus actual paid-use observation, see [property consumers](knowledge/TACTICAL_COMBAT.md#property-consumer-calls-execute-callbacks).

### Admit an owned Character screen separately from idle-world readiness

Default Bridge `Ready` requires an empty native MenuStack. Actual world `showCharacterScreen()` pushes a backstep, so a consumer that requires idle-world readiness for a visible Character-screen action will refuse before its body. Keep that default guard. An explicitly owned private UI boundary can instead fence the original campaign/session/epoch, current world/screen/menu-stack identities and sole backstep created by the native open, with a visible unanimated stash screen, paused non-tactical world, no serialization/loading/input lock/event/combat and no foreign callbacks or jobs. Admit only the intended Character actions; normal reads, saves and battle queues retain idle-world admission after the real native close.

The [native stash-lookup continuation](knowledge/EQUIPMENT_AND_CONSUMABLES.md#native-function-lookup-can-differ-from-an-external-screen-member) preserved the already created actor/kit/attempt state, separately adopted two private helper guards and completed five actual drinks without replaying setup. It fenced the captured company stash against both actual World.Assets and the native global instead of requiring a nonexistent external screen field. This establishes that named private admission boundary, not a new SDK API or permission to admit foreign menus. Retain the failed observer and source/receipt identities before any such correction.

### Join scheduled work separately from idle-world readiness

`Ready` describes native world/input admission. It does not mean that every queued Bridge job has finished. A 12 November native calendar trial observed a fresh ready heartbeat immediately after scheduling nightfall; a following paused-world reader correctly refused while that job was running. The already acknowledged job later finished normally and was not replayed.

For a calendar or other queued operation, retain its original request and wait for the actual job index to reach the job count, with `Stopped=false` and no job errors, before using a helper that requires a paused world. Then verify the native target day/night or other requested postcondition. A heartbeat received after an acknowledgement can still carry an earlier native observation; a bounded read-only command on the game thread can establish the final queue and pause state. Do not treat a read refusal as permission to submit the earlier mutation again. Consumer-owned scheduler metadata may also need an explicit readback after completion.

`job(Fn, Ready)` calls the readiness predicate first and runs `Fn` only when that predicate returns true. It has no initializer/tick pair. Put progression needed by the predicate in the predicate itself, as `waitDay` does, and final pause/cleanup in `Fn`. A private 12 November clock prerequisite reversed these roles and remained healthy but paused. One normal unpause allowed the existing job to finish; the caller then paused again. The job was neither replaced nor replayed, and the native clock/cooldown fields were not assigned. This is a caller correction, not a scheduler repair; see the git history.

`tests/test_checkpoint_inputs.py` exercises Python batch checkpoint staging with real files inside disposable workspace fixture game/profile roots. It patches process inspection and native compilation; it never opens a game or a real profile. Controls cover three saves/two companies, exact legacy named/Ironman schema, strict new-path parent host/build/runtime/plugin/package/baseline/capability lineage, actual source/staged hashes, name/path/link/reparse refusals, all-input validation before protected writes, complete journal publication before copying, exclusive late-collision refusal, interrupted second-copy preservation/restoration, and unknown-file refusal. Actual ZIP payload controls bind runtime/config/plugin bytes to the recorded metadata, and a changed current compiler refuses before installation. Capture controls compare actual source/compiler/SDK contracts while allowing different per-session binary hashes. These are host integration checks, not native checkpoint qualification.

Run `python -B -m unittest tests.test_checkpoint_inputs -v`, then the complete host suite, frontend suite and `tools/check.py --sq ...` before using a changed host with a fresh warm/cold pair. Freeze the host, runtime, plugins and candidate packages before warm preparation. For batch cold input, retain each actual completed warm save's filename/hash and semantic expectations, use the Python `checkpoint_inputs` API documented in [API.md](../API.md), then compare every relevant state after real native loads within the allocated cold process. Do not infer a native pass from the file-copy tests or from several empty/default saves comparing equal. Legacy single-save imports preserve their existing source/load checks; callers must separately retain and compare the parent host/toolchain bindings.

A schema-1 plan contains named steps. An action step uses `case`, `action`, optional `args`, `timeout`, and `expect` mapping dotted result paths to exact expected values. `expect_error` names an expected refusal substring; the refusal must actually occur. A wait step uses `wait` mapping heartbeat paths to values and requires a new heartbeat after the step starts. `epoch_after_previous:true` additionally waits for a strictly newer epoch than the preceding action's acknowledgement; use it after load.

`accept_defaults:true` on a wait explicitly accepts a visible, unanimated native new-campaign settings prompt while waiting for the world. It permits one acceptance per wait, requires a newly received heartbeat and waits for another observation after the acknowledgement. A prompt that stays visible still consumes the deadline. The prompt is optional when no installed mod has campaign options; never require its appearance unconditionally. Busy native map generation may temporarily stop heartbeats; waits allow them to resume within their deadline, while new mutations still require a fresh heartbeat. A timed-out acceptance has an unknown outcome: retain its command ID and inspect it instead of replaying it.

`save_as` retains a detached observation under a plan-local name; `same_as` compares a later result against it. This supports independent before/after save facts without assigning product counters. For a fresh-process load, use `--resume-session PARENT --checkpoint SUFFIX` after the parent is closed/restored. Preparation verifies source/package/plugin/load composition and copies only that owned preserved checkpoint. Start the continuation plan with `campaign.load`, wait for the new epoch and query actual native state.

Example native smoke plan is in `examples/smoke.plan.json`. It requires the Southern quickstart origin/DLC available at the tested baseline. Other installations must supply an actually installed origin and its observed intro; an absent DLC scenario is a reported configuration mismatch, not permission to enable DLC content synthetically.

`examples/ironman.plan.json` requests an actual native Ironman autosave with suppression disabled. The context's `NativeSave` gives its engine filename without `.sav`. Owned native files are preserved under the declared company followed by `_`; named synthetic checkpoints use a space. Cold-import a real Ironman file with `--resume-session PARENT --checkpoint-file "COMPANY_ID.sav"` and begin with `campaign.load_native {Name:"COMPANY_ID"}`. Compare independent native transaction facts after the actual deserialization. Establish whether `World.presave` really wrote a file before interpreting a process interruption; its name alone is not disk-save evidence.

For complex tests use an owned plugin or Python `Client`: register named semantic actions, stage a batch once, poll `jobs.status`, compare native observations, and retain receipts. Reuse `snapshotFields`/`sameFields` for complete inherited native item-state comparisons, `unwrap` for native weak references and `landRoute` for a bounded private path probe. These are transient test helpers, not consumer save codecs. Native array comparisons preserve element identities and detect shallow element mutation; nested mutable objects need an explicit consumer projection.

## Failure and recovery

### Keep rich snapshots within the shared result budget

Both the native and frontend plain-data converters enforce depth 12 and 8,192 nodes. A rich sixteen-actor terminal snapshot refused with `Plain-data bound exceeded` during a 17 November consumer run. A detached control built from its initial admitted rows grew from 4,324 nodes to 8,556 when each cached row included a full last-live observation; that control does not reconstruct the failed payload. The separately observed terminal header and scalar cohort identities required only 57 nodes (receipt SHA256 `0d6e1ef63a67118d940729e13fed5a8491d8ef10a2be5be396cc1882fda40bab`). Actual result/world settlement then completed (`e72d6718eb44b1cfd99dcda65e1cf71de7de201dbf357a324fe2c9658c53b8ce`).

Preserve the failed response and use a compact source-bound projection, or separately bounded detached rows where their context still exists. Do not enlarge the default budget, discard unknown outcomes or repeat an earlier terminal effect to obtain a smaller response. A cached historical row remains historical; a smaller result is not permission to read removed actor bodies.

### Review unexpected profile inputs before restoration

An exact inventory guard can stop restoration after a normal game exit when files absent from the baseline appear during the session. Preserve that refusal and establish ownership per file. Do not broaden permitted save prefixes or treat an unknown filename as disposable merely because it resembles a test name.

On 17 November, eighteen unexpected saves matched earlier owned-session archives byte for byte. A per-file plan retained verified copies separately before removing only those proven inputs from the active profile; restoration then independently verified all 585 originals. The ownership-plan SHA256 is `c752808b63e2a9e4e4c3734ff0d6320a3bca6722cb6254fdc9a577802778016e`, and the recovery receipt is `5f6ee7f765daf25bb9e851e4ba82eaa1175237b8b5e6dc724eb08ea3dbde2ee4`. This establishes that bounded recovery, without identifying the external writer or weakening the default guard. Unproven inputs must remain untouched. Keep the already collected current-session log; recollecting a restored baseline log would corrupt its provenance.

The independent cold session encountered eighteen older owned saves again after a normal child exit. A new per-file proof and separate retained copies preceded restoration; all 585 originals and the exact normal six-package inventory then matched. The second plan SHA256 is `6219f9e791bc070be32d7db0ef56fbc21ebe252f35c2ebe066743c392be66d11`; recovery receipt `3b19ef4b86093f4dd463efb18acd238de60ab828b127d210be5b82358d2ae0a7`. Recurrence does not identify a sync service or other writer. Do not reuse a previous removal plan without rechecking current bytes and ownership.

### Inspect a pending platform launch before retrying

A native executable can exit while its licensed platform client is still handling the requested launch. In a retained 4 November attempt, the executable exited with code 53, no Bridge connection arrived, and the native log was unchanged. Time-aligned platform diagnostics separately recorded the launch waiting at `SynchronizingCloud` for a `cloudconflict` response. The conflict involved an update cache. This establishes that pending launcher prerequisite; the exit number alone does not establish a general error mapping or explain earlier failures.

Inspect bounded read-only launcher diagnostics after such an exit and retain their actual timestamps. Do not relaunch repeatedly, choose between cloud copies, disable sync, edit platform metadata or create a bypass. A queued platform launch must be cleared or cancelled with the human before the next owned test. Restoration of the local journal does not cancel a platform prompt: resolving it later may start the game against restored inputs, outside the prepared session. Recheck game absence, input hashes, the current baseline and composition before continuing. Keep launcher, native connection and campaign-load acceptance separate.

The process host keeps an unrequested parent exit pending throughout its
65-second startup/discovery window. A retained 12 November attempt had a parent
exit with code 53 followed by an exact-image child at 28.4 seconds; the earlier
10-second inactivity rule had incorrectly allowed the host to close before that
child appeared. Discovery and startup deadlines now use the monotonic clock.
NativeHandle still validates the actual executable and wall-clock creation time
within the original launch window (launch minus 2 seconds through plus 60 seconds).
After discovery ends, an ordinary unacknowledged exit retains the 10-second
inactivity grace. A launch without a child therefore settles within the bounded
startup window rather than remaining pending indefinitely. These bounds cannot
cancel a platform request or certify launches outside that ownership window.

After a successful `application.quit` acknowledgement, SDK callers must call
`handle.begin_close()` before `handle.wait(timeout=...)`. This explicit lifecycle
allows short menu-only checks to finish normally within their 30–45 second close
budget; a still-live process remains live and can still time out. The generic
pipeline performs this sequence in `close_application`. A failed, unknown or
unexpected acknowledgement must not release startup grace or be replayed.
`terminate()` stops only already verified handles and the owned launch parent.
It preserves the startup window unless native quit was already acknowledged:
even stopping a live verified launcher cannot cancel a queued platform child.
After that window ends, forced termination can skip the inactivity grace.
Fake-clock/process regressions
cover delayed children, bounded absence, wall-clock jumps, short acknowledged
closes and unknown quit outcomes. They establish host behavior, not a successful
native launch or connection for the repaired host.

`IsolateAI` suppresses selected background paths while native party updates and combat callbacks can still run. Use bounded, modal-aware waits and stop on actual combat/tactical ownership; retain the interrupted attempt. See [finding 52](KNOWLEDGE.md#ai-isolation-scope) for source scope and controlled-fixture limits.

In SDK 0.1.5, `evidence.require_clean` checks native error rows, Bridge driver-failure messages and command/response counts; it does not reject the collected `failed_actions` list. Its hygiene pass therefore does not certify that every action or host phase succeeded. Inspect every response's `Success` and the host reports separately. A 24 October batch retained two failed developer actions with zero native error rows and all commands acknowledged; only exact later named continuations supported acceptance, and the original lane remained a run with reconciled failures.

The 4 November host follow-up also requires `native_log_fresh` and `game_connection_observed`. The collector preserves log bytes and records their source modification time, owned launch time and baseline match. A matching current-session heartbeat must arrive after launch; unchanged baseline logs, predating logs and absent launch/connection evidence cannot pass hygiene. A pre-connection process exit can leave the restored baseline log untouched with zero errors. That count does not qualify the attempted startup. Legacy receipts without provenance remain historical evidence and cannot pass this newer qualification gate unchanged. These host regressions are separate from native acceptance.

### Check fixture constructors before a costly native run

Compilation verifies Squirrel syntax, not native script existence. A missing skill script can make `new` return null and the skill container then reports a misleading missing `isStacking` method. Inspect the preceding native log rows for the failed script path. Before launch, check literal fixture constructor paths against the installed ZIP/DAT resource inventory and owned mod payload. Check the actual skill ID too; a plausible trait name is not evidence that vanilla supplies it.

### Separate native counters from timing resolution

On the observed 1.5.2.3 baseline, `Time.getRealTimeF()` returned identical values before and after synchronous 50/500/5000-candidate scans in one native callback. Those zero deltas are unresolved timing samples, not evidence of zero-cost work. Record actual evaluated candidates, selector pools and provider reads independently. For coarse latency, measure each native action with the host's `time.perf_counter()` and explicitly include bridge polling, transport and scheduling overhead. Do not report that round trip as native frame time.

### Wait across a busy engine without replaying actions

Keep an observation interval's deadline separate from a dispatched command's
acknowledgement timeout. Check the deadline before submitting each new request;
once submitted, give it the normal acknowledgement budget. In a 23 October
controlled interval, shrinking the last read's timeout to 0.5 seconds produced a
host failure even though the same read later acknowledged successfully. The
driver retained that outcome, waited for its exact reply and finished cleanup
once no command remained pending. It did not replay the read or the earlier
effect. Deadline regressions should include a status read crossing the deadline
and a successful command whose reply arrives after the sampling interval. If a
whole-phase wall-time limit is strict, reserve acknowledgement time before the
last permitted submission instead of shortening its reply timeout.

`Client.status()` deliberately rejects a heartbeat older than five seconds. It is a freshness check, not a wait for world generation. An observed 1.5.2.3 map-generation run paused callbacks for more than that interval, so an unguarded polling loop aborted a healthy transition. Keep that failed run as a driver failure.

In a bounded observation loop, catch stale/missing status only around the read:

```python
deadline = time.monotonic() + 240
while time.monotonic() < deadline:
    try:
        state = client.status()
    except (TimeoutError, FileNotFoundError):
        time.sleep(.25)
        continue
    if expected(state):
        break
    time.sleep(.25)
else:
    raise TimeoutError('Expected native state did not arrive')
```

Keep mutations and predicate calls outside that exception handler. A command timeout has an unknown outcome and must not be replayed to repair a missing heartbeat. For campaign readiness after load, prefer `Client.wait_ready(after_epoch=previous_epoch)`. The native smoke example demonstrates bounded transition waits; copy its lifecycle behavior when building a consumer scenario.

The 0.1.5 host audit reproduced two violations in the prior helpers: a repeated settings heartbeat could dispatch acceptance twice or bypass a plan deadline, and the smoke example caught the acceptance timeout as if it were a failed read. Review also reproduced a status read returning after the deadline. Check the deadline again after reading, pass the already observed epoch when accepting settings, and limit the acknowledgement wait to the remaining budget. This avoids another implicit epoch read authorizing work after expiry. Production-helper regressions exercise these boundaries, repeated prompts, both freshness barriers, optional absence, busy reads and an unknown mutation outcome. These are detached host tests, not a new native run.

- A timeout leaves an outstanding identity. Inspect its result/native state and retain evidence. Do not silently create another request to repeat the effect.
- A driver assertion stops its queue. A native error row remains a native error even if later tests pass. A completed prefix supports only its named cases. Preserve the original failed report and run a separately identified focused correction.
- If restoration refuses unknown new files or changed candidates, retain them and investigate ownership before continuing. Do not widen a save prefix or delete a directory to make cleanup pass.
- After an interrupted install, use the same session lock/journal and baseline. Do not prepare a new baseline from the modified installation.
- Never upload raw game logs/saves to public CI. Publish sanitized named scopes and content hashes. Human approval, native acceptance, and hosted success are independent status fields.

Windows restricted-agent environments may create unusable ACLs on `tempfile.TemporaryDirectory` paths. Checks use ordinary directories under ignored workspace artifacts and validate the absolute cleanup target before deletion. Record an environment failure separately from a product regression.

### Budget ordinary food with shelf life

Food amount divided by the current roster/terrain consumption rate is an estimate,
not a guarantee that those provisions survive that many days. Before a long wait,
read the actual native food stacks and their remaining best-before times, and
budget ordinary purchases before either consumption or expiry exhausts them.
Keep bounded food-warning stops and record sudden losses separately from gradual
consumption. If expiry timestamps were not sampled, label spoilage as a supported
explanation rather than an individually proven cause. Native shelf-life source
inspection and retained ordinary observations support [knowledge finding 48](KNOWLEDGE.md).

### Publish complete cross-process JSON

Use the SDK's `files.write(..., exclusive=True)` for a new handoff or completion
packet. It serializes before publication, writes a temporary file and atomically
links the complete bytes into place; an existing destination is refused. Use the
normal replacement mode only for a deliberately replaceable record. A reader's
`exists()` check cannot make a producer's streaming final-path write safe.

Test a large packet with a separate reader while the temporary file is only
partly written, plus no-overwrite and failed-serialization/write cleanup. Preserve
an interrupted outer report even if its final JSON later parses. Recover the
same owned session after a host exit and inspect acknowledged command identities;
never repeat a native effect to repair JSON delivery. See [finding 50](KNOWLEDGE.md).

### Check fresh-world guards and calendar readbacks

Before the first battle, the native `Tactical` namespace may exist without a `State` slot. Test absent, null and genuinely active states before dereferencing it. Normalize both sides of weak-reference owner comparisons, including a skill's container and its actor's skill container; an observed raw comparison refused a valid owner before mutation.

Read global virtual time and the native world calendar independently. An acknowledged virtual-time change left later paused calendar reads on the original day. For an authorized controlled calendar prerequisite, use bounded native world progression with actual calendar checks and cleanup; retain any prior clock side effect instead of repeating the setter. These observations do not establish a universal calendar refresh delay.

### Separate tactical admission from settlement

After one acknowledged battle start, wait for the actual owned state and first post-loading callback rather than trusting the tactical heartbeat alone. Keep passive inspection, player actions and queue advancement under their own source-derived predicates: an enemy turn can legitimately lock input, while a later camera permission failure was observed without establishing its cause. Do not clear native locks or assign active actors, AP, rounds or spent flags to satisfy a fixture.

When a turn request acknowledged but its settlement wait timed out, retain both identities and inspect actual native modals before another turn dispatch. The [observed enemy-retreat continuation](knowledge/TACTICAL_COMBAT.md#a-native-modal-can-pause-an-acknowledged-turn-advance) resumed the original pending advance through the actual **No / Run them down!** handler, with the skill counter unchanged; **Yes / It's over** instead accepts enemy retreat. Neither label denotes the player's flee action. Confirm the exact owned dialog and settled native consequences under a separate intent, preserving the original timeout and forbidding automatic Next replay.

Project path costs to required scalars; native tables can contain engine tile instances. If an action paid before result projection or path settlement failed, preserve its exact attempt and reconcile that path without replaying payment. Actual source-matched continuation and later movement support this bounded repair, not every incomplete movement test. Write a ternary/root-qualifier boundary explicitly as `condition ? null : ::Namespace`: one tightly joined form compiled offline but was refused by the game evaluator. Compile the emitted wrapper and retain the native refusal; offline compilation is not native acceptance.

### A calendar deadline can precede the next asset update

On the inspected native baseline, the unpaused world update calls the asset manager before the later world-clock update. Bridge ticks afterward. An actual `waitDay` job therefore reached the new date and paused while a consumer's daily model still held the preceding date; further paused polling could not run another native asset update. The job was acknowledged and complete, with an idle owned world and no Bridge errors. This was not evidence that the consumer's daily producer had run.

Keep the original request, completed job and mismatching raw dates. A separately qualified same-owner continuation can allow bounded normal-speed native updates until the actual producer has observed the date, then pause and verify its model/cursor. Do not replay the original wait, assign its model date or invoke the consumer's daily callback directly. `waitDay` establishes its calendar deadline; downstream daily effects need their own source-bound settlement evidence.

A controlled native continuation subsequently settled seven genuine next-day updates through bounded real frames. It observed six funded-reserve steps and the first recovery state, then restored the original admission method, pause and speed settings. The original midnight timeout remains retained, with no repeated wait or direct model advance. This qualifies the observed daily boundary and recovery sequence; natural pacing, ordinary AI behavior and native reacquisition remain separate.

### Compare public and native asset owners after unwrapping

On the inspected native baseline, `World.State.m.Assets` was a table while public `World.Assets` was a `WeakTableRef` instance. A guard compared an unwrapped native receiver with the public wrapper and refused a valid owner before mutation. Read both representations and unwrap both sides before comparing the underlying native identity. Retain the exact original public wrapper as an additional owner fence, and recheck it through every queued continuation.

Temporary method wrappers also need exact slot restoration. Preserve whether the original method was owned or inherited, its prior value and its delegate. Restore the owned value or remove only the fixture's own shadow, after confirming the original delegate is unchanged. Callable equality alone does not prove the original slot shape was restored.

## Earlier owned files can reappear during a later session

A later native run ended normally, but restoration refused files outside its current baseline and owned company names. Each extra matched a prior owned session's archived filename, size and SHA256. This proves those particular files' earlier ownership; it does not establish why they reappeared or authorize a broad prefix exception.

Wait for the owned game and host to exit. Record the exact current extras, retain and verify separate copies, and bind each to its earlier owned archive before removing only those reviewed copies from the active profile. Then resume the original restoration and independently check original hashes, complete profile inventory and normal package inventory. Keep the original guard failure. An unfamiliar file remains untouched; do not recollect a restored baseline log as evidence for the completed test.

## A resumed campaign needs its own isolation check

A fresh Bridge process loaded a verified checkpoint into a ready, paused world. Both `IsolateAI` and `IsolateEvents` were still false, their startup values. An earlier test had enabled them as part of its private equipment setup. A consumer adapter copied from that test captured its owner, then refused its idle-world check. The loaded game and provider state were healthy.

Read readiness, pause, job and isolation conditions before binding a consumer that requires an isolated world. Set only the isolation controls required by the current test and record their original values. When a bind refuses after capturing its owner, inspect the existing owner and verify the current campaign and epoch before continuing. This preserves the original refusal and avoids binding twice. AI isolation also suspends ordinary entity-manager updates. A test that deliberately invokes a native manager boundary should record that it did so and check the game's own quota, cooldown and eligibility first.

## World manager cooldowns can use virtual time

The native mercenary manager set a three-second virtual-time cooldown after its first successful spawn. A 30-second host poll left the paused game's clock and cooldown unchanged. The continuation let normal-speed world frames run with a 15-second real-time bound, then restored the original pause, speed and auto-pause settings. The next read confirmed that the native cooldown had elapsed on the same world day.

Keep a random manager selection and a controlled eligibility test as separate receipts. The observed random call spawned a different company. The controlled call narrowed only the active native manager's candidate input to one existing eligible settlement. The manager still created the party, the consumer assigned it, and all other callers received the entire original settlement list. The scoped getter restored its original slot and delegate before the state checks. The new native party, captain and troop state matched on the first reload through a fresh stateless reader.

In this call, `getstackinfos(2)` identified the direct native function, source and current receiver. Forward the original input for unrecognized callers. A function name alone leaves out the native source and receiver checks that make this fixture safe to attribute.

## Register a nested action's intent at one boundary

A refit driver wrapped an existing adapter whose paid action already registered the caller's intent. Registering that same token in both adapters caused a duplicate refusal before the purchase. The outer adapter now records its own per-case attempt and the inner adapter registers the shared token once. Source-executed controls verify one purchase dispatch, refusal of both same-token and fresh-token repeats of the case, and refusal to replay an unknown outcome.

## Read the final offer after stock preparation

A meeting fixture checked a legacy cadence predicate after the producer had committed the meeting. The final rotating-stock step intentionally supplied an attachment service that the predicate did not describe. The failed assertion left the visit, current offer and supplied items in place. Read the saved account and item state after such a refusal. If the visit advanced and payment did not, continue from the current offer and its actual request. Reopening the visit would exercise a different offer and could invalidate the original evidence.

## Smoke test a new dependency with exact archives

Use the official dependency asset and verify its published SHA-256 when
available. Bind the ordinary game ZIPs and the complete expected ZIP inventory
per configuration. For a standalone case, exclude the sibling ZIPs through the
session journal and start a fresh owned campaign in its own process. Changing
ZIPs while the game is running leaves registered hooks and frontend code in
memory. Finish the current process and verify restoration before preparing the
next launch.

Read loaded versions inside Squirrel. With Modern Hooks 0.7.0, the native
Coherent frontend also exposes `Hooks.hasMod(id)` and
`Hooks.hasModVersion(id, "== 0.0.0")`. Substitute the exact expected version,
and include an absent sibling in a standalone probe. The four-mod smoke
observed all four shipping packages through both the Squirrel and Coherent
registries on Modern Hooks 0.7.0 and MSU 1.9.0. This checks registration and
frontend visibility. Verify each screen's real entry, visible content and
close separately.

Retain one acknowledged save request, the settled save's hash, and a small
pre/post reload projection from the new world epoch. Use stable identifiers or
values from the save schema. Review harmless typed refusals explicitly, for
example a strict MSU notice inspection reporting no visible popup. Match each
refusal to its command receipt and keep the native log hygiene gate. On exit,
read the owned game's result separately from any Steam launcher parent. The
combined smoke had an owned game exit code of 0 and a launcher parent exit
code of 53.

On the same run, restoration encountered earlier test saves outside the
current ownership set. After the owned game exited, exact archived bytes
identified all 33 additions, and the separate restore check verified 585
original files. Record the initial refusal and the matching copies as distinct
receipts. Keep an unfamiliar file in place and stop the matrix before starting
another process.

### Recover fixture checks from the live native state

Read the actual Coherent control's attributes before pairing consecutive UI
actions in one command. A visible Record label used a different internal
page key. The first guard rejected the pair before either click. Inspect the
same still-visible panel and verify the corrected selector exactly once.
Keep both receipts so an unexpected rejection cannot qualify as a harmless
fixture guard.

A world's discovery notification can run without setting the entity's
discovered state. The scouting fixture had already moved the disposable
company and populated an existing camp through native methods when the
readback failed. The continuation identified the exact original camp,
verified it was still out of sight, and used the native discovery setter
without spawning defenders again. Finish a fixture from the observed state.
Recheck the actual producer's eligibility and keep these fixture effects
distinct from ordinary play.
