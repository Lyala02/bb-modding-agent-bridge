# Backgrounds and native event integration

Baseline inspected on 20 October 2026: game 1.5.2.3 with Modern Hooks 0.6.0/MSU 1.9.0. Private installed sources included character backgrounds, origins, event manager/base events, ambitions, retinue and profession-sensitive events. These are implementation facts, not permission to redistribute native scripts or certify every overhaul.

## Inherit a profession; audit its actual capabilities

Calling the native parent's `create()` retains its trait exclusions, excluded talents, appearance/name pools, equipment/attribute methods and category flags unless explicitly replaced. Inspect `IsLowborn`, `IsNoble`, `IsCombatBackground`, `IsOffendedByViolence`, ethnicity and native `onUpdate` benefits. A background can legitimately be neither lowborn nor noble. Do not turn every non-noble into lowborn: native origin admission and cultist conversion use that distinction.

The inspected militia hiring filter calls `background.isLowborn()`. Native ambitions also query lowborn/combat status. Cultist conversion combines social flags with traits/injuries and special/player/slave exclusions; one class flag is not its whole eligibility test. An overridden `onChangeAttributes` does not automatically make a civilian profession a combat profession. Make that design decision explicitly and verify the inherited methods actually run.

Use a per-background inventory: stable ID and native base; social/combat flags; stats/talents/trait exclusions; economic and XP modifiers; admission route; retirement endings; earned conversions; serialization and visibility. Instantiate real backgrounds in-game and compare the native getters, not just an authoring JSON field.

On this baseline, `player.setStartValuesEx(backgrounds, false)` skips **both** random traits and the ordinary talent/attribute-roll initialization: the second parameter is `_addTraits`, but the talent calls are inside that same branch. A deterministic special recruit must supply all eight talents and regenerate its unearned roll queues explicitly, or deliberately call native `fillTalentValues` followed by `fillAttributeLevelUpValues`. Otherwise UI/serialization or a later transformation can fail with a missing index. Native background creation can also supply starting levels/experience; a level-one transformation fixture must verify those, rather than assuming a newly created actor is wholly unearned.

### XP fixtures must account for the remaining native multipliers

The native player source inspected on 6 November still applies the small-roster penalty, veteran multiplier and current actor XP multiplier when `addXP(amount, false)` disables its optional scaling. A one-brother roster receives the small-roster factor 0.70 and two brothers 0.85; level 11 and later also use the native veteran factor. Origin-specific caps can refuse or limit XP. Dividing only by the actor multiplier can therefore change XP without unlocking the expected level. This was caught during source review before a new fixture was launched; it is not a newly observed gameplay defect.

Either include every applicable native factor and cap, or refuse unsupported cohorts before supplying any XP. A narrow fixture can require at least three brothers and a fresh actor below level 11. Call the actual native level update and consume three legal offered attribute rolls through `setAttributeLevelUpValues`, respecting their displayed maxima. The inspected MSU wrapper increments the actual `m.LevelUpsSpent` after that delegated setter. Observe that member separately from its serialization flag, and require a nonzero value across warm and cold checks when testing its transport. Source or interpreter preflight establishes neither an engine-level result nor a UI click.

## A valid background can still create a headless recruit

**Observed mistake.** A special recruit inherits bare `character_background`, supplies stats and equipment, and otherwise looks mechanically valid. His native character screen shows a torso without a head.

**Cause.** On the inspected native baseline, `character_background.setAppearance()` returns immediately when `m.HairColors` is null. The bare base leaves face, hair, hair-color and beard pools null. Defining a custom biography or sprite icon does not initialize the actor's actual head.

**Repair.** Supply the intended native appearance pools before ordinary recruit initialization, for example `Const.Faces.AllMale`, `Const.Hair.CommonMale`, `Const.HairColors.All` and `Const.Beards.All` for an ordinary northern male. Choose appropriate pools/ethnicity for the actual person. Do not inherit an unrelated profession merely to obtain its face: that may also add unwanted costs, traits, stats or equipment. An earned conversion that retains the existing actor should retain that actor's appearance instead of rerolling it.

**Regression.** Run the actual native `setStartValuesEx`, require `getSprite("head").HasBrush` and its nonempty brush name, inspect the real character screen, then compare after save/reload and cold load. Static pool checks are a guard, not final rendered acceptance. The missing-pool cause is source-confirmed and was observed in-game; final appearance acceptance belongs to the owning consumer's exact-build receipt.

## ScenarioOnly hides the icon

**Observed mistake.** An event-only or transformed background sets `IsScenarioOnly=true` to keep it out of settlement pools. The native background's `isHidden()` also returns true, hiding its background icon and tooltip.

**Repair.** Control recruitment through draft lists and explicit event admission. Keep a normal visible background when players should see its identity. `IsNew=false` has a different job: preventing a transformed existing brother from running the native first-recruitment wage adjustment again. A conversion may also need an explicit biography builder; changing the icon flag must not blank the biography or replay hiring.

**Regression.** Check actual native `isHidden()`, displayed icon/tooltip, wage before/after refresh, biography rebuild and native reload. A nice art asset and a direct `getIcon()` call do not prove the skill appears in the character screen. Inspect `scripts/skills/backgrounds/character_background` and the actual actor UI.

## Conversions must preserve the intended person

Replacing a background with a class constructed from `character_background` loses the previous class defaults. If an earned transformation retains the man's social identity, save his original lowborn/noble/combat/violence-sensitivity/ethnicity values on that actor before removal, alongside wage inputs and former profession. Reconstruct native getters from that saved plain data immediately after load, before relying on the next world tick. Preserve actor identity, XP, native unspent roll queue and existing learned receipts according to the feature's declared contract.

Do not infer an original social class from an unrelated displayed profession name. Do not rerun an old background's `onAdded` to recover it: that can replay wages or other one-time work. Test both a lowborn and a noble vessel, plus read-before-tick and cold load.

## Draft filtering is only half of recruitment

Native origins can filter script-name draft lists in `onUpdateDraftList` and then reject finished actors through `onUpdateHiringRoster`. A custom script name inserted after filtering must not reintroduce a prohibited native baseline. Event recruits and special reward recruits need admission too.

Use the actual native baseline for draft eligibility and the finished native actor for the final origin filter. Reserve capacity, respect temporary-roster ownership, transfer the actual object once, then call native `onHired` once. Recheck captured campaign/epoch after callbacks. A failed history/provenance callback after a successful native hire must not repeat its charge or pretend the actor was never transferred. Keep the native result and report the missing optional fact.

## Exact profession IDs are not inherited capabilities

Many vanilla events compare `getBackground().getID()` to a literal such as `background.apprentice`, while class-based events use getters. A custom subclass retaining a unique ID therefore inherits the parent's XP and lowborn properties but does not automatically qualify for every parent-specific story.

Make each intended connection explicit. For example, an apprentice variant intended to retain native teaching needs the native martial, anatomist and oathtaker selection paths, including roster/level, DLC/origin, learned-flag and active-training gates. Extend the actor selection with the real custom actor; preserve native screens, effects, cooldowns and once-only flags. Differential-test the selection against the installed native selector under the same inputs. Test its actual native outcome and reload afterward.

Do not globally spoof `getID`, rewrite live background IDs, replace the shared roster with a fake, or copy native stories wholesale. Those approaches can corrupt ownership, serialization or other mods' predicates. Also do not blindly grant every narrative from an inherited statistical baseline: a ferry worker, wandering performer and transformed veteran may need different authored roles. Record intentionally unsupported profession-specific stories honestly. A class flag cannot establish compatibility with all literal-ID events.

## A story result needs a native consequence

An event's `List` row, painted reward icon, Chronicle text or outcome name is presentation. None of them changes money, inventory, mood, stats, traits or recruitment by itself. Native screen `start(event)` can apply effects when the screen opens; a choice's `getResult(event)` can apply them before selecting the next screen. Inspect the actual callbacks rather than assuming all effects happen on a click.

Register normal events with the native manager, keep unique IDs and delegate its lifecycle. Respect native score reset/cooldown checking, `onPrepare`, variable expansion and `onClear`. Clear prepared actor/item/world references on close/load. Use explicit once-only state for finite stories and spacing for repeatable ones. `IsSpecial` bypasses ordinary cooldown behavior on the inspected base event; it is not a harmless label to add to every mod event.

Before a paid or destructive outcome, revalidate the named participants, resources and campaign. Perform the actual native effect; only then record observed history. Terminal refusal/leave choices can intentionally have no material reward. Preview galleries must be separate from real outcome callbacks so browsing does not award anything. Check actual money/item/actor deltas, native flags and repeated/cold execution, not only generated prose or a visible event screen.

## Additional native traps already observed

- Native helpers can belong to the script root rather than an asset-manager member table. Native script syntax `this.buildTextFromTemplate` does not guarantee that an external manager, world-state or event facade exposes that member. A live read-only query found the function on `getroottable()` while asset/event facade lookups failed. Capture `local root=getroottable(), format=root.buildTextFromTemplate;` and invoke `format.call(root,text,vars)` in a trusted driver. A detached retirement probe had encountered the same ownership distinction. Never construct an asset manager for an isolated query: its constructor replaces global `Stash`. Native finish-data generation also has Ironman storage, achievement, music and RNG side effects; it is not a harmless preview getter. Inspected-source/VM checks and actual campaign-retirement acceptance are separate scopes.
- Event `setScreen` runs the screen's `start`, then formats the body and option labels. The native global formatter substitutes variables in their supplied order: a live query with `actor="Name %companyname%"` followed by `companyname="CHANGED"` returned `Name CHANGED`; reversing those variable rows preserved the literal token in the inserted name. A one-pass custom name renderer before `setScreen` therefore does not establish literal-name safety. Protect captured names across the final native formatting boundary and restore them without rescanning inserted values; preserve intended authored native tokens. Check prompt, option, result and repeated-result paths. The original diagnostic startup remains failed; this observation is not acceptance of a consumer repair.
- `getLocalCombatProperties` performs combat discovery and mutates party/troop ownership and callbacks. Do not call it as a read-only preflight and then call `fixtureBattle`, which discovers again. Use read-only nearby-entity inspection and a single native discovery. Native battle completion can run before `TacticalStep`; check `IsBattleEnded` before requesting flee/end, or casualty gathering and counters can run twice.
- Extreme calendar speed can skip a whole freshness window before a later Bridge job samples it. The native loop reapplies stored speed before world update; unpausing also applies it immediately. Use bounded real-time pulses, set the intended speed before unpausing, pause near the target, and reject actual overshoot without rewriting historical dates.
- Read actual `World.getTime().IsDaytime` for day/night eligibility, rather than inferring it from `Hours`. A 24 October 2026 native read returned `Hours==0` with `IsDaytime==true`; a private forward-daylight helper correctly refused its already-daylight precondition before installing a callback or changing native state. Later qualified day/night scenes passed using the actual flag. This establishes no universal hour-to-light mapping; use bounded native progression only when the required light is genuinely absent, without assigning calendar or daylight fields.
- On the inspected event manager, an ordinary selected event below score 500 is cleared when a non-allied entity is within the native 400-unit search radius. AI isolation does not remove existing parties. In the 21 October 2026 native batch, one nearby hostile became zero at a genuinely clear test site, and ordinary selection then succeeded alongside news/post-battle/special controls. Inspect actual nearby parties and final admission; do not promote an ordinary event to special priority to bypass this guard.
- AI/event isolation is transient session state, not part of a campaign checkpoint. A fresh process loading an isolated save admitted an unrelated ambition until the test plugin established isolation before deserialization. Preserve fresh origin-intro admission separately and repeat the independent cold run with identical runtime/plugins. These are explicit test-fixture settings, not production gameplay defaults.
- A noncombat removal is not automatically a native obituary. Ordinary deaths require a real killer/skill for the normal path; deliberate sacrifices need their actual obituary transport and truthful cause, without inventing a combat kill.
- A native event manager can retain a future `LastCheckTime` after loading an earlier timeline. Diagnose the clock against current virtual time before calling the content ineligible; repair only the demonstrated backward-clock condition and preserve ordinary event spacing.
- Include caching applies even when a file's conditional initialization did nothing. Setting a test flag later and including it again need not initialize its page. Configure before first include or explicitly initialize the narrow skipped module.
- A location constructor is not the full lifecycle. Run its actual `onSpawned`; discovery/reveal can refresh aged defenders and has separate statistics/retinue implications. Follow the native discovery callback when claiming those effects.
- Native script decompilers can fail on an individual valid game script. Retain that failure, continue independent research and label the missing source. A decompiler error is not evidence of a broken game event. Never silently substitute another version's source or call a partial extraction complete.

Keep versioned coverage with the owning consumer. This guide supplies reusable contracts; it does not assert that every consumer has implemented every listed connection.

## Event-shaped tables can omit required native metadata

A controlled appointment fixture supplied its starting credit, then passed a table with an empty `m` to a production preparation method. The method assigned an epoch member declared by the real derived event and refused because that member was absent. The retained native read showed that credit had already committed while no visit or purchase had occurred. This was a private fixture failure, with no production repair justified by the missing test field.

Construct the actual derived event when its native metadata is part of the preparation contract. A compiled event-shaped stand-in alone cannot qualify that boundary. Reconcile previously committed prerequisites from the original receipt and current state before a separately identified continuation; never repeat the credit, payment or preparation merely because a later callback failed.

The subsequent native continuation constructed two genuine derived broker events and completed one paid attachment transfer. The previously committed credit was not repeated, and the original armor and attachment identities were conserved. This qualifies the corrected constructor and transaction path. Natural earning, displayed event choices, other transactions and cold persistence retain their separate acceptance gates.
