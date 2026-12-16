# Native equipment and consumables

## Damage amounts and armor penetration use different units

In native hit information, `DamageRegular` and `DamageArmor` are damage amounts. `DamageDirect` is the fraction that bypasses armor. Scaling both regular damage and that fraction for one damage bonus changes penetration too, multiplies the piercing portion twice and can cross the full-bypass boundary. Scale only the supported damage amounts for an ordinary damage multiplier, leaving the direct fraction unchanged. Exercise armored and unarmored targets, fractions near one, nested callbacks and other modifiers. Installed `actor.onDamageReceived` source inspection and production-wrapper regressions establish this contract; new candidate native combat confirmation remains pending.

These findings combine installed-source inspection, offline execution with explicit engine stand-ins and the identified native observations below. Each retains its own evidence scope; a local or named native pass does not certify an entire gameplay lane. Recheck local source on a different game/framework version.

## Membership can omit readable inherited item fields

A 12 November native purchase observation found all nine inspected weapon statistics readable through `item.m[key]` while `key in item.m` returned false for each. A recorder using membership omitted damage, range and value; its strict item oracle correctly stopped. Direct native reads confirmed the expected values on the same already purchased physical item. This establishes a projection omission on that source-bound item, not a missing product statistic or a reason to repeat the purchase.

For an explicit bounded field list, probe normal member access with a guarded read (or `AgentBridge.has`) and then validate the resulting scalar type. Keep absent, unreadable and malformed values distinct. Do not infer a field value from a tooltip, expected constant or membership result. Preserve the original incomplete receipt. A richer observation may supplement only the exact newly observed instances after proving current campaign/epochs, unchanged account and unchanged physical inventory; it cannot reconstruct unsampled past state. The git history binds the retained native read. Frozen runtime/helper bytes remain unchanged.

## Stash getters have different return shapes

On the inspected 1.5.2.3 native `stash_container`, `add(item)` stores the item and returns its integer slot (including zero), or null when insertion fails. `getItemAtIndex(slot)` returns a plain `{item,index}` record. `getItems()` returns the direct item array. A 25 October native fixture inserted an original equipped item successfully, then stopped because it compared the whole record with the item. Readback confirmed the record shape; an exact item multiset comparison across an explicit same-build rollback verified preservation.

Validate the nonnegative integer slot, record index and normalized `.item` identity after callbacks; alternatively use the direct array entry. Model that exact record in offline stand-ins. Do not unwrap the record itself as though it were a weak item reference, or replay an insertion after a failed assertion. Keep callback exceptions and actual inserted contents separate: an exception can follow an effect. This finding concerns the stash getter contract, not every inventory container or an unobserved cold-load path.

The inspected native `remove`, `removeByIndex` and `removeByID` clear the slot before invoking `onRemovedFromStash`. An owned removal callback can therefore check exact absence after that operation. A failed stash read is uncertainty, not absence; duplicate bindings cannot authorize choosing an arbitrary item. Persist a nonpaying cleanup intent before further removal, recheck the current stash/campaign owner after callbacks and quarantine unknown effects without replay. Installed-source and production-controller regressions establish these boundaries; native case delivery and cold persistence remain separate checks.

### Native function lookup can differ from an external screen member

In a 17 November native Character-screen observation, external `screen.Stash` lookup threw before any item use, while the actual bound `helper_queryStashItemData` returned the original actor, physical bottle and the same stash as both native global `Stash` and `World.Assets.getStash()`. The inspected `general_onEquipStashItem` calls that helper, whose body uses `this.Stash`; there was no separately identified world helper branch. Do not replace the native callback or infer its lookup environment from an external member probe. Installed Character-screen source SHA256 is `b218ca6452aa8d5cacd05f600985786e1d390bea7112a6431beaecc70536c520`; the read-only native query receipt is `45b942b2cec9975681dca10453a836d0e2794043350f9bac80c374753b832e52`.

A separately recorded private guard correction captured the actual company stash and fenced its identity against the native global, preserving the existing owner, kit, attempts and Character backstep. The continuation then used the original native stash callback for five distinct world drinks: exactly five physical bottles disappeared, each native potion counter increased once and each intended effect appeared. A separate duplicate refused with inventory, counter and effect unchanged (oracle receipt SHA256 `ce221d552f121740ab529d79c9abaf6630837af091a7aebbee31ce2d79b3f63a`). The scoped completion receipt `654bada62edd2a052f8f54cc3ac4c94816511bd27a8033b9794ae44ccefb7a0b` also records native tool equipment, a prepared save and subsequent deployment; it grants no later paid-tool, kill or cleanup credit. The original external-lookup failure remains retained, with no hire, supply, opening or item-use replay. This private consumer correction adds no SDK API and leaves default world-readiness guards unchanged.

### Native stash use passes an actor wrapper

`general_onEquipStashItem` passes `item_container.getActor()` to `onUse`. On the 1.5.2.3 baseline this is a native `WeakTableRef`. A roster or Chronicle resolver can return the underlying actor table. Comparing the wrapper directly with that table returns false even when both refer to the same brother.

A 2 December live check with Modern Hooks 0.7.0 reproduced the distinction. The native use path refused four eligible preparations, preserving their bottles and leaving every recipient unchanged. A read of the same Chronicle guard returned false for the inventory wrapper and true for its underlying actor. The guard trace also confirmed that the extension recognized the actor handle and allowed its outcome. Receipts SHA256 `2c7a07ff4d50bb072535daacc93fd63c3ae64d20c6d73c08837ca896816cc55a` and `45d66c487160f7fd9e415787ddca8fcc4ef5e043abcb4342e3eaf25339b9e960` retain those observations.

For Bridge observers, record the original callback argument type, raw equality and unwrapped equality separately. Compare the actual gameplay guard as called by the native handler. A direct test that supplies the underlying actor table can miss a refusal that blocks use from the inventory.

The repaired consumer normalized the native recipient when entering the treatment code. The same native stash callback then took each of four eligible bottles and wrote its outcome exactly once. A redundant-use control kept the bottle, and saving and reloading preserved the resulting actor effects and consumed-bottle state. The original refusal and the successful repaired run used the same saved starting inventory.

## An empty offhand can still be blocked

A null offhand getter does not establish that an offhand item can be equipped. A native two-handed mainhand can reserve that slot: the inspected pitchfork reported blocked slot 1 while the offhand getter was null and `hasEmptySlot(Offhand)` was false. The existing net remained in its bag when the driver correctly refused equipment before removal or registering its attempt.

Check native vacancy for both an item's intended and blocked slots before removing it from a bag. If the disclosed fixture requires a different loadout, preserve the exact blocking item in verified bag space through native inventory operations, recheck vacancy, then equip the original item under a new intent. Do not replace a two-handed weapon silently or treat the refusal as an equip that needs replaying. The unchanged-inventory readback has SHA256 `147b695da5a594fef8d3fc195c23965f4b6cb21fc76bb82737c7783727cea892`. A subsequent native paid net use consumed the original net without leaking artifact paid scope (`028664a9a921aab44cff39539bad18ef89b2379bcbc778e1ccad26f36f1a8eaa`), then native inventory callbacks restored the exact original pitchfork with its condition unchanged (`924d561a457fb8b8f92a654681a35376bbb05cfd83dbad013fa88e0131be89b8`). The bag/equip steps are declared inventory boundaries; they do not establish inventory AP costs or general campaign balance.

## Read native slot constants at the boundary

Semantic slot names do not authorize numbers copied from detached stand-ins. A 17 November private caller used slot five for an accessory; its unchanged equipped-item guard refused before opening Character or moving the item. A fresh native read established `Const.ItemSlot.Accessory == 4`, the same original physical item in that slot, and true changeable/droppable predicates (receipt SHA256 `fddc118e9e5587545ad292e46e1067cc74cd69130228a749630a1c0522413de1`). A new private job used the actual constant and completed the native drop. Preserve the pre-effect refusal and original item; do not change its slot, flags or the default guard to match a test number.

## Corpse collection has its own cleanup and condition rules

The inspected native `tactical_state.gatherLoot()` invokes `item.onCombatFinished()` for ground items, on-map corpse inventories and unplaced corpse inventories before assembling result loot. For ordinary non-arena campaign battles, a looting-prohibited packet returns before collection. A no-loot scripted packet cannot establish ordinary corpse-loot cleanup. Native armor recovery can also reduce high condition during collection; compare the observed result rather than assuming the pre-death condition must survive unchanged.

A 17 November native scope dropped one original accessory through the actual Ground paperdoll handler for 4 AP, created one separately declared disposable-player corpse through native death, then observed both original items cleaned in result loot. One ordinary Loot All transferred both; actual result/world return and native re-equipment retained their exact instances without repair or replacement, with no observed out-of-combat attack/Resolve residue (completion SHA256 `f831ddf29887ad5fab40b92d5cc2c53a498d09d17de0a72d6d4f957eb36a5f89`). The body armor remained at 250 condition in this trial; the source-supported reduction branch received no positive native credit. The forced casualty, gear and entitlement were disclosed fixtures, not natural acquisition or combat balance.

Use the same item projection schema on both sides of a transfer. The private ground reader observed an optional loaded-state capability while the corpse reader omitted that field; comparing those different envelopes caused an observer assertion. The complete matching ground-result/stash projections were equal. Preserve both raw schemas rather than generally equating absence with null. Loot All transfers the whole result container: inspect each relevant original before the single action, then verify all of them in stash. Do not call it again once the original has already moved.

## Optional active-skill getters need their own capability check

The inspected base native skill does not define `getAmmo()`. Some ammunition-consuming attacks define it; ordinary melee and utility actives may not. A general skill census or target projection must check the inherited callable before invoking it and report an unavailable ammunition observation as null. Preserve the actual ammo item's independent count where relevant; null is neither zero ammo nor proof that an attack is free. Likewise, the native item slot contract is `getBlockedSlotType()`, rather than an assumed `isBlockingOffhand()` helper.

These assumptions were caught during a 17 November prelaunch source review. Detached controls run the actual consumer row with an ordinary melee skill that lacks an ammo getter; they also keep world and tactical observation boundaries separate. This establishes source/observer compatibility, not a newly accepted native paid action or a gameplay defect.

## A weapon tooltip is not its attack

**Trigger:** a sidegrade's tooltip showed changed armor penetration while its attacks retained vanilla penetration. **Cause:** the inspected weapon `m.DirectDamageMult` supplies tooltip data; the attack path uses the active skill's direct multiplier plus current-property direct additions. **Repair:** adjust the relevant active on the owned item instance when it is bound. Leave utility/zero-direct attacks unchanged. A negative global `DirectDamageAdd` can make a zero-direct utility attack negative. Test each actual active, including mastery updates. Native Riposte chooses the current attack of opportunity; inspect that binding rather than modifying the Riposte stance's zero-direct field.

Native Aimed Shot's `onAfterUpdate` resets additional accuracy. A one-time constructor edit disappears after skill updates. An owned instance wrapper must call the native update first and apply the intended delta afterward, once per update. Repeated updates and specialization need positive controls.

## Bow range is rebuilt by the native attacks

On the inspected native baseline, Quick Shot rebuilds its maximum range from the weapon's range minus one, plus one with Bow Mastery. Aimed Shot uses the weapon's range, plus one with mastery. Both assignments happen during `onAfterUpdate`. A weapon range change therefore affects both shots; adding the same delta again in each skill would double the intended extension. An additional Aimed-only extension belongs after its native update, on that weapon's owned skill instance. Repeated updates must rebuild the same result rather than accumulate range.

For a range-eight bow with one further Aimed-only tile, even-ground Quick/Aimed ranges are 7/9 without mastery and 8/10 with mastery. These range extensions do not grant vision or bypass visible-target admission, cover, engagement restrictions, height rules, scatter or ammunition. Native Bow Mastery separately adds one Vision; a 17 November native before/after observation recorded 7 to 8 (receipt SHA256 `848aeed9cab4c19d83616c76eb07d57ab549660d7336384ecc73f201617e7aba`). Keep native attack IDs when deriving owned attacks unless AI integration is deliberately extended: native ranged behavior enumerates specific IDs.

Evidence is inspection and source-execution of the exact installed War Bow constructor and Quick/Aimed update/use methods, with repeated mastery/update, ordinary costs and ammunition controls. It is not native tactical targeting, allied spotting or natural balance acceptance. Read the actual installed constructor for durability and other inherited values; a research summary can contain an incorrect baseline.

A separate 17 November controlled native build admitted a real paid Quick Shot at distance seven for 4 AP, 15 fatigue and one arrow (receipt SHA256 `7e4dfcac723259432ab1e8b2680b8155266fb7fa8f4383cd1358b01586916c82`). With ordinary Bow Mastery plus Eagle Eyes, actual Vision nine and an existing level-one firing tile, a real paid Aimed Shot at distance ten cost 7 AP, 15 fatigue and one arrow (`041e1b3766ce067ed536d54bdfe980969a354b0c220beac5bbb5a39993459f24`). Each incremented the native skill counter once. These are named paid-action observations with disclosed equipment/perk/geometry prerequisites; the sight samples and their limits are recorded in [tactical knowledge](TACTICAL_COMBAT.md#range-ballistic-cover-and-current-actor-visibility-are-separate).

## A loaded crossbow bolt and its quiver are separate state

The inspected native `shoot_bolt.onUse` resolves the attack, sets the weapon unloaded and adds its bound reload skill. It does not debit the physical bolt quiver there. Native `reload_bolt.onUse` consumes one quiver bolt, marks that weapon loaded and removes the reload skill. The respective native source SHA256s are `1b9e07b8e3e3438d594f02e4a8df12e6904b4241e42d331346c391e8ff69bcbc` and `5a2f983d772ba193b9269bfdd6fe7e1c936f9d94975a4ad7408b6f5b8f996497`. Observe weapon loaded state, actual quiver count and current skill/item binding independently; an unchanged quiver immediately after firing does not establish a free shot.

A 17 November paid native shot changed loaded true to false while the quiver stayed at ten (before/after receipt SHA256s `6ec09736d5bade1686f0739398e0e27f8dab71c540ff6310bbcab9862fdfc668` and `3639e380b37306c999062044560ee902b56875f9b5e3413dec2fff5dad9c7a86`). A subsequent genuine reload cost 4 AP and 20 fatigue, incremented the skill counter once, restored loaded true and reduced the quiver to nine (`f2f17f8aa9227b00be5b50ac38c481bc0aa23d136f60bd5b0fcc0f09f3d5087b`; reloaded readback `db1db6c9c6033a5037d40d325816f04783b36a896becc05329a7e32b1ba793d7`). The original failed quiver-on-shot assertion remains preserved; the continuation did not repeat that shot. These observations qualify this native loaded/reload boundary, not every ranged weapon's ammunition timing.

## Visible skill lists do not prove effect absence

The inspected native `skill_container.getAllSkillsOfType(_filter)` excludes every skill whose `isHidden()` returns true. It accepts one argument. An attached item effect that deliberately hides outside battle therefore has count zero in this visible-only list. That observation does not establish a missing effect.

Use the actual `query(_filter, true, false)` contract for an inventory of non-garbage skills including hidden ones. Keep native bodies command-local, verify the original actor/container and current mainhand after getters, then count the exact effect ID and its current-item binding. Do not make the effect visible or replay equipment to satisfy the observer. Preserve the original visible census and capture this as a separate fresh read.

A 13 November native world read observed one hidden item effect with the expected key, bound to the original equipped weapon, while the unchanged visible-only census remained zero (supplement SHA256 `51339bcaa04c566ace2c9c8789168b643f6ccfa525270597b02a598201d2aaa8`). The item was outside battle, and its two attack skills remained uniquely bound with the expected ranges/costs through five updates. This qualifies effect presence and observation semantics; it does not establish tactical activation, paid attacks or every artifact state.

## Named weapon bounds describe attainable combinations

The inspected named-weapon randomizer chooses two distinct stat categories; durability is rolled independently. A weapon can combine maximum damage and penetration with maximum durability, but cannot simultaneously maximize every other named affix. Calculate minimum and maximum damage separately using the native rounding rules. A single shared additive damage bonus can overshoot the legal minimum endpoint even when the maximum looks right.

For owner-bound bonuses, verify the original actor, original item receipt and actual mainhand identity. Native weapon tooltips display item fields, while combat may add owner bonuses through properties. Project the final owned damage and penetration into the returned tooltip rows without temporarily modifying the item's persistent fields. Check dormant, bagged, transferred and repeated-render cases as well as the awakened result.

## One authored configuration needs one enable snapshot

Removing a player tuning page also requires stopping reads of its stored values. Copy primitive code defaults into a detached battle configuration and ignore orphaned stored tuning. If the item and its associated trait both depend on that feature being enabled, use the same battle snapshot for both: mixing a captured item gate with a live menu gate can produce inconsistent bonuses after a midbattle setting change. Exercise the actual item and trait callbacks against rebuilt native properties; never add permanent bonuses during rendering.

## Parent classes carry hidden behavior

**Trigger:** a new armor attachment unexpectedly reduced direct damage. **Cause:** it inherited a visually convenient specialized upgrade, including its damage callback. **Repair:** inherit the plain armor-upgrade base and reference installed overlay brush names separately. Inspect all inherited callbacks, not just `create`. Verify unrelated multipliers remain unchanged.

For body-only injury resistance, inspect the actor's actual injury calculation. The inspected path uses hit injury-threshold data and current properties; writing a plausible field on a temporary property object did nothing. Test head and body separately and confirm the multiplier's direction.

Native upgrade removal stores/restores original armor/fatigue bookkeeping. An attachment that recovers weight must clamp against the host armor and reconstruct its dynamic modifier from the native serialized previous weight. Test light armor, removal, transfer to a different armor, save/reload and no double application.

## MSU expects an inherited skill parent

**Trigger and cause.** A private observer constructed directly from `scripts/skills/skill` failed with a missing `skill` index during native insertion. On the inspected MSU 1.9.0 baseline, `setContainer` calls `saveBaseValues`, which starts from `this.skill.m` and walks the derived class's parent chain. The direct base instance lacks that inherited parent slot. Native `skill_container.add` calls `setContainer` before placing the object in either its attached or deferred array, so this particular failure occurred before attachment.

**Repair.** Construct a genuine derived skill with deliberately inert inherited callbacks, then configure the private observer before insertion. Verify its parent chain, actual MSU base-value capture and native actor properties after attachment. Preserve the failed intent and inspect both attached and queued skills before a distinct replacement attempt; other callback failures can happen after insertion.

**Evidence.** Isolated execution of the exact installed MSU methods and native add reproduced the direct-base failure and checked the derived path; the source-control receipt is SHA256 `7600c2da684298fac07f7249ce67d1185238cd02ab237266c0edace1eb269705`. A 25 October 2026 native readback confirmed zero attached/queued observers, paid actions or movement after the original failure (SHA256 `18f660d578f27bc97a5f8e8e1825d55b4a00c2dd04a7e30f4ba1a66ced24cf89`). A separately labeled insertion then admitted twelve derived observers, with genuine MSU base capture, empty effect data and unchanged base/current properties, HP, AP, fatigue, armor, kill credit and paid-use counter (SHA256 `9c0f5c6aa19112ee6323efe8da863e65f96416ff1dfcab20452fd244567c01ae`). These observations establish that observer's attachment boundary, not completion of its later combat checks or a whole native lane.

## Transient fields need ownership on the actual instance

An inherited `m` table can expose an ancestor's custom field through a normal getter while the field remains absent from the child's own membership test. In the inspected Squirrel runtime, assigning an existing inherited field with `=` updated the ancestor; `"field" in child.m` still returned false. A paid-use guard that required that own membership therefore rejected a genuine paid attack even though a direct read could appear correct. Sibling instances can also share the ancestor's transient value.

Use `<-` to create an owned slot for custom instance state at entry, nested restoration and exception restoration, including explicit owned writes for depth increments/decrements. Apply this narrowly to the consumer's custom fields; do not replace the native `m` table or copy the combat engine. Check both direct reads and own membership, two derived siblings, nested/free calls, exception cleanup and current-round actor markers.

Evidence: focused interpreter controls reproduced the old paid-scope and round-marker failures and passed with owned slots, including sibling/nested/exception controls (receipt SHA256 `0b7a57c12fae285286c277922fbed80bc809043aadcddf8fdc9dfe24b6cdb6db`). A fresh-process controlled native paid kill subsequently observed the paid scope during actual property/kill/hit callbacks, one native skill-counter increment, one positive-XP kill credit and the intended three-fatigue refund. Its exact reconciled receipt is SHA256 `f8eedbbd31e46da3dcaf3e1913edcfb934830ab02917018839800bfb8f8c09b3`. The original later settled-AP assertion remains failed separately: the native turn ended and zeroed its one remaining AP after the immediate payment sample. This confirms the repaired paid-kill boundary only; other mechanics and the whole native lane remain separate acceptance gates.

## Newly equipped NPC weapons can start worn

On the inspected native baseline, `weapon.onEquip` randomizes a weapon that starts at full condition when its owner is not a player-class actor: `rand(1,max(1,ConditionMax-2))`. Check exact item/class, slot, maximum condition and that native current-condition range; retain the observed wear. Bag-only weapons need their own expectation because they do not follow the equipped-weapon callback path.

A corrected diagnostic predicate passed six actual native role/tier actors and paced kills with player HP and injuries unchanged. Its original full-condition fixture failure remains preserved separately; the raw warm pipeline remained failed. This validates the corrected named checks, not natural progression or every item category.

## Native setters can overwrite a custom identity

**Trigger:** a custom throwing weapon reverted to its parent's name/icon after ammunition changed. **Cause:** native `setAmmo` assigned hard-coded parent art/name. **Repair:** retain its native empty/full behavior and reapply the owned identity in the subclass setter. Test partial ammo, empty state, refill, capacity, equipped appearance and reload, rather than only constructor fields.

An equipped passive also needs an explicit equipped check if the native item container invokes property updates for bag items. Test absent, bag and actual mainhand states independently.

## Preparations need actual participation and native consumption

Use native DrugEffect classification and the native drug check so potion usage, addiction/overindulgence and counters are integrated. A group duplicate or invalid/dead target must refuse before consuming or changing those counters. The native character-screen handler removes a stash consumable when `onUse` returns true; calling `onUse` alone does not prove bottle consumption.

Opening a screen, running reserve cleanup and entering an actual battle are different lifecycle events. Serialize the dose and explicit participation state. Mark battle use only when the actor actually deploys, including a dose taken during combat; a reserve actor must keep a preparation for its next participating battle. Exercise world use through the real inventory handler, save before combat, deployed victory/retreat/death cleanup and reserve behavior. State exactly which outcomes were controlled fixtures.

## Dodge can read the previous property publication

**Trigger:** after a modifier changes Initiative, the first defence clone can retain Dodge calculated from the previous value. **Cause:** the inspected native `skill_container.update` runs `onAfterUpdate(current)` before `setCurrentProperties(current)`. Dodge's callback reads `actor.getInitiative()`, which still uses the actor's preceding publication. A changed maximum Fatigue can also change an Initiative condition on the following update.

**Repair:** inspect the actual dependency chain and settle the consumer's requested refresh before cloning/caching defence. Bound any extra updates and keep normal cache hits quiet; there is no universal pass count or convergence guarantee for arbitrary foreign modifiers. Preserve native update/reentry guards, pin campaign/actor/container ownership before callbacks, and recheck loading and ownership after every publication, including the final pass. Never refresh during serialization.

Evidence: installed 1.5.2.3 actor, skill-container and Dodge methods exercised in the Squirrel interpreter with declared actor/tile fixtures and actual native attack/defence clone builders. Direct Initiative and maximum-Fatigue threshold regressions reproduce the stale value and check the bounded repair. Clean combined and standalone native runs also passed 24 temporary-property checks each and restored their actor state. These are controlled adjacency/reward fixtures, not actual battle balance acceptance; callback-order evidence does not certify another consumer's solution.

## Payment and attachment can precede a callback failure

On the inspected 1.5.2.3 baseline, native `player.unlockPerk` spends the perk point, increments its spent counter, adds/updates the skill, then invokes `World.Assets.getOrigin().onUnlockPerk`. An exception from that final callback can leave payment and attachment committed even though the call never returns true. Native `skill_container.add` similarly inserts the skill before its `onAdded` and update callbacks; an exception does not prove that no skill was attached.

Consumers should preserve the original exception and inspect exact actor, campaign/epoch and container ownership before reconciling their own receipt. Require the expected payment delta and exact attached skill postconditions; an ambiguous result must not replay or refund native payment. Track the actual constructed skill object so cleanup cannot remove an unrelated instance with the same ID. A receipt or an `Attached` flag written only after a normal return can strand a paid inactive perk or an untracked skill.

Evidence: standalone Squirrel execution of the installed native methods with explicit world/roster/container edges, healthy controls and injected origin/attachment callback failures. These are native-source interpreter regressions, not a new game session or a guarantee about arbitrary origins. Each consumer's repair needs its own source-bound acceptance.

## Calendar expiry differs from payroll callbacks

On the inspected 1.5.2.3 baseline, the native asset manager calls roster skill `onNewDay` inside the payroll branch: the day must advance, the hour must be past 08:00 and asset consumption must be enabled. It is not a midnight callback.

A temporary stat modifier guarded by the calendar in `onUpdate` can still leave the actor's cached properties showing yesterday's bonus until a later skill refresh. A native controlled calendar test observed this at the next midnight; the whole attempt remains failed. For an effect promised to expire at the calendar boundary, explicitly retire/refresh it when the settled world's day changes. Recheck after a load even on the same day; a transient sweep cache must include the campaign epoch. Do not mutate roster skills during native serialization.

Evidence: actual asset-manager/skill-container source, a retained native next-day failure, and focused day/epoch/loading/saving regressions. Actual native verification of a consumer's repair belongs to its source-bound receipt; accelerated calendars do not prove natural pacing.

## Asset geometry is part of the item contract

Inventory thumbnails and tactical armament brushes are different exports. Native brush metadata can use a common logical frame while the PNG crop differs by weapon. Measure the actual parent silhouette, grip and tip/ground anchors, preserve aspect ratio and transparent margins, and create owned pixels with matching metadata. A readable 70px icon does not prove tactical placement. Check equipped native sprites at normal zoom and multiple weapon lengths; do not redistribute extracted reference images.

Matching native crop dimensions and `sprite.Scale=1.0` still allowed visibly undersized weapons in a normal-scale comparison. Some exports covered only about half their parent's opaque area, and one axe was only 74% of its parent's principal-axis length. Measure the visible alpha silhouette as well as the frame: length, breadth, contrast, hand anchor and body occlusion. A long thin line can pass a height-only check. Calibration should be per weapon, with both crop pixels and brush bounds updated together; widening a silhouette must not clip the head or move its grip. Account for genuine design differences, such as a parent bow icon that also contains an arrow. Numeric thresholds are regressions, not human taste approval.

Use a same-actor control when placement or pose is uncertain: briefly apply the known parent brush, capture at the same scale, then restore the brush from the actual equipped item and assert that identity. Retain the diagnostic receipt. A bundle should read as one graspable cluster, with touching/occluded shafts and a tight binding, rather than a spaced rack. Reducing a geometrically straight high-resolution painting can still produce the wrong small silhouette. The corrected native comparison, actual same-build save/reload, partial/empty/refilled throwing-weapon states and final restored brushes passed on the observed 1.5.2.3 baseline. Original rejected art and failed attempts remain evidence.

## Nested armor upgrades need a separate persistence observation

A physical-item projection that reads only its host armor's fields does not observe the attached upgrade object. During a later refit test, source inspection found that the retained host-item reader covered durability and equipment Fatigue but omitted `getUpgrade()`. Keep that previously qualified reader intact, then add a separately qualified current-owner projection for each nested upgrade: constructor, flags, original-stat bookkeeping and semantic armor ownership. Compare meaningful equipped and stash hosts across save/load, with strict values and locations. Native VM instance equality cannot establish cross-process ownership.

Actual native installation and paid transfer are separate from cold persistence. A controlled run completed two original native attachment installations and one paid transfer, preserving the donor, recipient and original attachment. It also completed six paid weapon actions with real costs, ammunition, property and damage observations. Those observations retain the accuracy defect described below.

An attachment's visible armor/Fatigue effect alone cannot prove that its nested identity, flags or removal bookkeeping survived serialization. The additive reader and native cold result must retain their own source-bound evidence; discovering this projection gap grants no persistence acceptance.

For replacement tests, count loose and fitted copies separately before the first action. A test armoury supplied a loose set of a unique upgrade and a second set already fitted to an identical armor. Its observer used the wrong host item ID, so the fitted copy was absent from the receipt. On the inspected build, `"getUpgrade" in item` also omitted every stashed body armor. Use the native item type predicate for body armor, then call `getUpgrade()` directly. Check equipped and stashed copies before export and after reload. During a replacement test, track the two host instances and the exact consumed stash item. An offline run of the stock replacement callbacks reproduced the apparent transfer with two copies and found the second host unchanged through replacement and serialization. With one loose copy, no copy remained after replacement.

A corrected projection in a native run on 4 December observed one fitted and one loose copy in the original checkpoint, then exactly one loose copy after removing the fitted duplicate and reloading the corrected copy. Separate native character-screen replacements with a stock attachment and a mod attachment consumed the exact source each time. The snapshot of every other body armor kept the same attachment, overlay, condition and Fatigue.

## MSU base resets can erase an after-update accuracy bonus

A later actual paid Aimed Shot showed the extra five points in the updated skill field, yet its real attack builder used 120 Ranged Skill from a 110 base instead of 125. Costs, arrow consumption and delayed damage callbacks completed before the retained assertion stopped; all observers were detached. Required MSU 1.9.0 resets the caller's `AdditionalAccuracy` to its captured base before building use properties. An increase applied only during `onAfterUpdate` can therefore describe the UI while disappearing from the paid consumer.

Initialize the intended owned skill value before parent registration captures it. Include MSU's weapon wrapper too: it adds the item's own accuracy, so seeding that item contribution again would double count it. The isolated repair passed exact installed native/MSU source controls for the original discrepancy, minimal seed, ordinary siblings, Quick Shot, nonzero item accuracy, repeated updates and reconstruction.

A fresh repaired native run then observed 125 from a 110 base during the actual paid attack. Quick Shot used 110 and an ordinary bow's Aimed Shot used 120. Native costs, original quivers, delayed damage callbacks and observer restoration passed independently; the scoped warm audit is SHA256 `ade3e417f99d4fb315cfca8554d3b6fb09c81b810e4a4d0bb204787ec3a7529d`.

An independent same-source process then matched three own-company full-state and strict nested-armor checkpoints before any player change. It read the reconstructed MSU bases before private fixture binding, then completed actual paid Aimed Shot at +15 and Quick Shot at +0 without resupply, re-equipping or stat/perk/base repair. Costs, original arrows and delayed callbacks passed again. The gameplay audit is SHA256 `018107177c008fc772243079e3f62c0ce5b59b36334e27cc66077b3d77cf794c`; process close and file restoration retain separate receipts. These are controlled source-bound results, not general balance or arbitrary framework compatibility. Preserve the original acknowledged shot and its failed expectation; a new successful shot does not change that history.
