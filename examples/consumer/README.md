# Consumer starting point

Copy the structure into your own repository, not into the framework:

```text
mod/scripts/!mods_preload/mod_sample.nut
tests/native/adapter.nut
tests/native/plan.json
docs/FEATURES.md
docs/VALIDATION.md
artifacts/                 ignored
```

`adapter.nut` registers test actions after `AgentBridge` exists. Pass it to session preparation with `--plugin`. It is a developer dependency only and must not enter the normal consumer ZIP. Add the consumer's exact candidate ZIP to ignored local configuration's `packages` mappings. Use its real API or native actions and independently observe results.

Minimal plugin is included here as `adapter.nut`. Its observer has no dependency on a particular gameplay mod. A real consumer adds assertions for its own semantics without changing bridge transport or backup code. Write a feature inventory first, then group native tests by distinct effect, persistence and interruption mechanisms. Use driver checkpoints for destructive alternatives and preserve the failed parent attempt.

For Python scenarios, start from [native_smoke.py](../native_smoke.py) and read [busy-engine waits](../../docs/TESTING.md#wait-across-a-busy-engine-without-replaying-actions). Native world generation can temporarily stop heartbeats: retry only the bounded status observation, never the action which requested the transition. Use a fresh post-load epoch for readiness.

Normal runtime preload example:

```squirrel
local H=::Hooks.register("mod_sample","0.1.0","Sample");
H.require("mod_modern_hooks >= 0.6.0","mod_msu >= 1.9.0");
H.queue(">mod_msu",function(){
    // Include only owned production modules and preserve native behavior.
});
```

Check authored runtime syntax with the compatible `sq.exe`, build only owned files into a fresh ZIP outside game data, and separate offline/browser commands from explicit installation. When using BBBuilder templates, inspect their preload: old template hooks must be replaced with Modern Hooks before use.
