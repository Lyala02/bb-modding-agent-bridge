# Native UI, text and asset repairs

Observed renderer/helper baseline: game 1.5.2.3, MSU 1.9.0, Modern Hooks 0.6.0. Use ES5 for native Coherent code and inspect the installed helper implementation. A development browser, current jQuery documentation or syntax-only check does not define this older UI's contract.

Native inspection on 22 October rejected `document.querySelectorAll(...).forEach`: its NodeList has no such method. An indexed loop completed successfully. Syntax validity and support in a current browser are insufficient.

Frontend acknowledgement and native painting are separate. In an actual asynchronous view change, the DOM exposed the new pane while a game-window capture still contained the preceding pane. Keep that image as a failed visual observation, wait for painting and recapture without repeating the game action. A retained priming capture followed by a second capture resolved the observed case. Validate actual pixels before a critic uses them; DOM state, fresh capture timestamps and a successful command do not establish that the requested UI is visible.

Valid UTF-8 storage is separate from glyph coverage. A synthetic mixed CJK/emoji name round-tripped through native archives but produced native glyph-error/complex-width log rows when displayed. Retain that font-negative evidence; use supported display names for an independent clean layout check. Do not report clean logs for the font-negative run or weaken byte validation to hide it.

Vanilla event result icons are gfx-relative. Resource types have separate `ui/icons/asset_*` images; `Const.MoodStateIcon[state]` already returns `skills/status_effect_*.png`. Prefixing that mood value with `ui/` creates a missing path. Check actual native state and archive paths rather than using the money icon for every effect.

`event.inspect.Text` projects `ActiveScreen.Text`, not the complete visible result: native `List` rows can append separate resource notices. On 24 October 2026, a body-only matcher timed out after a choice correctly paid 20 crowns because the DOM also displayed `-20 crowns`. Compare the story body, actual result-list notices and options against their distinct source-defined expectations. Strip only recognized BBCode; removing every bracketed substring also erased a literal `[20 crowns]` option cost. The corrected matchers verified that original prompt, the already-paid result and read-only rerender, then closed once without replaying payment. These are native text/bounds observations, not pixel or human-taste acceptance.

## Native controls require their actual positional arguments

Read the installed `createTextButton`, `createInput`, popup, tooltip and MSU connection functions before wrapping them. The inspected `ui/controls/button.js` signature is `createTextButton(_text, _callback, _classes, _size, _imagePath)`. The inspected `ui/controls/input.js` signature is `createInput(_text, _minLength, _maxLength, _tabIndex, _inputUpdatedCallback, _classes, _acceptCallback)`. Preserve positional arguments even when a slot is null. In particular, input argument four is a **tab index**, not a validation/filter flag. Its built-in filtering was designed for names; changing that number does not make it a paragraph editor. Verify these exact signatures locally when the game/UI bundle changes.

Native text buttons can be div elements. jQuery `:enabled` is a form-control selector and can reject a working visible button. Inspect visibility, the actual helper's enabled state and disabled attributes/classes/ARIA separately. Test real native buttons and negative disabled cases. Add deliberate keyboard/focus behavior; a click acknowledgement alone does not prove the native handler completed.

The inspected tab factory is `createTabTextButton(_text, _callback, _classes, _groupName, _size)`. Its fourth argument generates IDs such as `tab-button_1`; it does not add a `.tab-button` class. Actual Character Stash/Perks and MSU page controls had `.ui-control.button-7` under their native layout wrappers. Two private selectors safely refused before input because they mistook the group name for a class. Inspect the actual constructor arguments and unique current control; do not infer a class from an ID prefix or reuse another screen's selector.

MSU frontend constructors also need actual `registerScreen` registration before requesting their Squirrel connection. Constructor existence in a browser harness is insufficient. Modern Hooks frontend scripts run early enough for ordinary registration; a legacy late-load workaround can create a race instead of fixing it.

An entire character-screen datasource object is not a safe driver result. A read-only inspection left its command pending while heartbeats continued and no native script error appeared: Coherent's SQ marshaller is reached before Squirrel can validate that object. Return bounded primitive projections, not whole UI models, functions, cycles, undefined members or DOM objects. Bridge 0.1.4 validates/clones frontend results before SQ transport and caches an explicit failure for invalid matching replies. Its frontend tests require a bad-result refusal followed by a successful next request; native acceptance remains separately versioned. Never manufacture a host acknowledgement or replay an unknown UI effect to unblock the queue.

The error path needs the same care: a script can throw malformed UTF-16, or expose a message getter/string conversion that throws. Formatting that error outside a guarded validation step can stall the same callback. Use a bounded validated message and a fixed safe fallback. The final message guard has frontend regression coverage; its native follow-up is explicitly pending in the candidate receipt. Character datasources also contain null roster slots. Use their actual identifier constants, check nulls and project only defined primitives rather than assuming record field spellings.

### Read module state from its actual renderer owner

A passive native UI reader returned fields from the outer character screen and was refused with `Results must contain detached plain data`. Installed sources placed those fields on its nested right-panel renderer. The screen and renderer shared a datasource but did not own the same fields; the exact rejected leaf was not instrumented.

Trace the screen registry, module construction and patched prototype. Bind the actual renderer instance, shared datasource and exact visible panel node, then verify the native selected actor and campaign/epoch. Assert required scalar/plain field types before returning a bounded projection. Do not substitute null for a missing identity or weaken the result validator.

The source-correct continuation passed actual UI checks and complete defined saved-facts equality. It preserved the earlier UI-opening effects and later read-only refusal without replaying either setup or opening. That establishes this repair; the generic error alone does not identify a particular invalid field.

### In-world menus need their real return lifecycle

An actual in-world shop purchase delivered its two items once and saved a public purchased receipt, but the consuming story stayed reserved even after the actual menu closed and a town was entered and left. Its observer ran only on world `onShow`; those in-world transitions did not invoke that hook. A harness that manually called the observer had concealed the missing lifecycle route.

Exercise the registered ordinary world update after the native original, without manually calling the observer or synthesizing `onShow`. Reconcile only the producer's public persisted receipt, defer native loading/combat and serialization, and recheck the exact campaign/epoch, world state and public facade after the read. An unfinished busy delivery must remain uncollected. The corrected registered-hook regression covers real service delivery and these refusal boundaries.

A subsequent controlled native scene and actual Inspect/Confirm purchase delivered exactly two new bandages free, saved the public purchased status and reached the consumer's collected flags on ordinary world processing, without forced `onShow`, observer calls or another town visit. A known-completed stale UI callback left the producer's raw receipt and items exact. Claim receipt SHA256: `d520fad8732994eddf049d1033859754ed5b0214d8d46c0d1d7d043f0cf9ce7a`. Supplied daylight, capacity and meeting prerequisites remain explicit; this confirms the repaired callback route, not natural pacing, balance or completion of the surrounding integration lane.

### Synthetic checkbox clicks must reach the installed control

In a 23 October native dismissal fixture, a synthetic `ui.click` on the compensation label made the input's raw `checked` property true while its iCheck square remained unchecked and the native payment flag stayed false. Read-only event inspection found tooltip handlers on the label but no iCheck click handler. The installed content initializes iCheck while detached; iCheck discovers associated labels through the document at initialization. This establishes the synthetic fixture failure, not a physical mouse or vanilla label-click defect.

Continue only after verifying the same uncommitted popup/actor/epoch. The confirmed repair clicked the actual `.iCheck-helper` once to clear the raw-only toggle, observed native `ifUnchecked`, then clicked it once to check and observed native `ifChecked`, the painted square and payment flag together. No dismissal effect occurred until the single subsequent OK. Use the installed helper or its actual keyboard route; never assign the payment field or raw checkbox property to manufacture success. Preserve the failed attempt and confirm native cost/archive effects independently.

A later MSU Boolean-setting probe produced the converse mismatch: after synthetic label dispatch the square's wrapper was unchecked while the raw input remained checked and the saved native preference remained ON. Reopening the same page rebuilt an unchecked input; the installed `BooleanSetting.updateValue()` reads the pending setting data, supporting an unsaved-OFF interpretation. The actual Save then committed OFF. A separate click on the current input's sibling `.iCheck-helper` restored both raw checked state and painted wrapper together; actual Save committed ON and the consumer's fixed effect delta returned without changing career/progression data. Keep all intermediate states and failed predicates. A checked-property timeout alone does not prove the label had no frontend effect, and an unsaved preference is not yet a native setting change.

## Check the complete footer and container

**Observed failure.** Each button looked acceptable alone, but native note/dismissal popup buttons overlapped. Wide labels and fixed offsets consumed the same footer space. A separate large company panel had oversized controls competing with content.

**Repair.** Measure footer width, both controls, their parent slots, gap and native padding together. Use the established native button scale and stretch only where text requires it. On a 10px root, examples near 98×36px for ordinary actions and 76×28px for compact controls worked in inspected layouts; they are reference sizes, not an engine mandate. Scope CSS to the mod/popup so a local fix does not resize unrelated vanilla controls. Check text, hit area and focus outline at supported resolutions/scales.

Use actual scroll/client dimensions and element bounds to distinguish overflow from an intentionally off-screen scroll row. Do not shrink an entire card because the bottom row is outside the viewport. Test empty, short, maximum-length, multirow and archived/read-only states, both buttons together, and the real native screenshot. Keep human art/taste approval separate from geometry acceptance.

Retain Coherent text/rectangle fractions as strings when the JS-to-Squirrel numeric path would truncate them. Also record the logical viewport separately from the captured physical client frame: one native run exposed a 1600-wide logical UI in a 1067×600 capture. Its largest sampled text-box center offset was 2.5 logical pixels on unchanged native Stash/Perks controls. Calibrate against the actual native control/font before treating such offsets as physical-pixel regressions. jQuery `:visible` can include opacity-hidden module descendants; a projected-control count is not proof that every row was painted. Review actual captures and record that limitation when the collector lacks ancestor opacity/hit testing.

For tactical overlays, also measure the native camera coordinate space. A live 2 December check read camera points in 1920 × 1080 while the Coherent viewport was 1476 × 830. The interface used the raw camera numbers as CSS pixels. To verify the displacement, read each visible marker’s bounding rectangle center, convert that point back into native camera coordinates, and ask native pointer picking which hex it intersects. All three painted markers resolved to different hexes. The separate native replay still visited all three intended hexes. Preserve both observations and the physical capture so a placement bug cannot be mistaken for an effect targeting bug.

A repaired build divided the native positions by the active video mode dimensions and sent the ratios to the frontend for percentage positioning in its full-viewport layer. On the same native/CSS dimension mismatch, each of the three marker centers picked its intended hex and the next-turn replay hit the original occupied hex. A separate browser resize check confirmed the markers stayed positioned without a fresh camera payload.

### Calibrate text bounds against the actual stock control

A 6 November **browser-only** check rejected an unchanged event button when it required the text `Range` rectangle's center to lie within 2 CSS pixels of the button's geometric midpoint. The same installed helper, CSS and font put the stock `Leave.` label 2.5 pixels above that midpoint at a 10px root, with larger offsets at larger scales. Matching authored labels stayed within 1px of that stock baseline, and reviewed browser pixels showed no downward displacement. The first failure was an uncalibrated test oracle, not evidence for a production CSS change.

Measure a real stock control with the same font, scale, helper and layout, retain its geometry, and compare label placement against that baseline. Also check containment, wrapping, images, focus and actual screenshots. Exercise a deliberately displaced label to establish that the differential check detects the intended defect. A modern-browser control comparison does not certify native Coherent text metrics or replace native pixel review; retain both evidence scopes and the original failed oracle.

### Native padding is not automatically visible scrolling

A 23 October native Perks check failed before any perk click because its fixture required `scrollHeight <= clientHeight`. The actual hidden-overflow container reported 461/441px vertically and 684/674px horizontally, while all full-size buttons fitted inside it and the seven normal rows had no visible scrollbar. Selecting an unoffered brother and returning to the offered brother in the **same actual screen, Perks module, datasource and container** confirmed identical extents. Actual window pixels independently confirmed the layout. Eleven backing row arrays did not imply eleven visible rows.

Compare against that real unoffered baseline: require no added vertical or horizontal extent, unchanged native row/order and container geometry, centred full-size buttons wholly inside the viewport, and actual screenshot review. Wait for the selected actor's full module offers to settle after each selection. Preserve the original failed fixture; do not shrink production content or add scrolling merely to satisfy a zero-overflow assumption. These dimensions describe one observed scale, not required dimensions for other installations.

## Modal ownership survives beyond a click

On the inspected native character screen, `isAnimating()` returns `m.Animating || m.PopupDialogVisible`. A settled dismissal popup therefore legitimately keeps it true. An owned native check reached the correct, unchecked popup and then refused its follow-up because the driver required `!isAnimating()`; no payment or dismissal had occurred. For that exact popup route, distinguish raw transition state from popup ownership: require `m.Animating == false`, `m.PopupDialogVisible == true`, and the same actual screen, campaign/epoch, selected actor and uncommitted draft. Do not weaken the ordinary idle-world guard, close/reopen the popup or replay an accepted effect to satisfy it.

Native world Escape follows the world's contextual key handler and `MenuStack`; dispatching a DOM Escape event alone does not certify that route. Give a child popup its own exact stack entry and capture its module/runtime, campaign data/epoch/flags, world, parent screen, native/frontend handles and request identity. The inspected `MenuStack.pop()` validates the top entry, removes it, then invokes its callback: require the exact current child and top entry before removal, and the same owner with that entry already absent before notifying the frontend. Let native Escape own this single pop; suppress duplicate frontend Escape/keyup routing so it cannot also close the parent. After one explicitly recorded physical Escape, a native check retained the visible parent, reduced stack depth from two to one, removed only the child and restored focus to its originating current row, with zero Bridge errors (report SHA256 `ab7823a8444f1ec4275492878c53821933e50fa1ad461a6e5eb946aace857ab9`). This proves that source-bound route; synthetic keyboard checks, other modals and human taste remain separate evidence.

Native dismissal is not a reversible roster transfer. In the inspected native
`character_screen.onDismissCharacter([actorID, payCompensation])`, the handler
runs dismissal effects, applies compensation, transfers equipment to the stash
and removes the actor through the native player roster. An owned live check on
23 October retained a strong Squirrel reference after that normal callback, but
the removed actor reported `isAlive()==false` and was no longer a roster member.
The strong reference preserves a script handle, not a valid living recruit.
Do not add that dead object back, invoke `onHired` on it, resurrect it or treat a
refused artificial return as a production rejoining bug. Preserve completed
hire/dismissal effects and their receipts; a safe continuation can release only
the invalid private reference and hire another actual affordable native recruit.
That proves fresh recruitment and closed membership identities, not same-actor
rejoining. The inspected script establishes roster removal; exact internal engine
destruction details remain outside that source and should not be invented.

Calling a native dismissal method also does not establish that every optional
mod's separate custom dismissal/archive route ran. Trace the current delegated
callback and compare actual before/after archives independently. Do not use a
raw roster removal or a convenient UI refresh as evidence of an optional archive
commit.

Capture actor/UID, campaign epoch, revision and current popup identity when opening an editor. An asynchronous reply must verify that same owner before repainting or applying state. Switching brothers, loading, closing/reopening or a foreign menu should invalidate stale replies. Do not pop arbitrary menu entries to make a helper ready.

Native menu show/hide animations can outlive the requesting call. An immediate HUD restore can race a pending hide, leaving controls missing. Restore complete native components after animation, with a generation/owner check; a later legitimate native hide cancels the stale restore. Exercise repeated open/close and actor/load transitions, not only the first successful opening.

Open MSU Mod Options through the native menu handler so Save/Close listeners are bound to the actual owner. Calling the settings screen's bare `show()` can display it with stale listeners. Settings changes may require pressing the real Save button and returning to the settled world before queued work runs.

`ui.click` acknowledges dispatch; use bounded zero-element-safe inspection until the actual panel/data and animations settle. A world-scoped action checks the idle guard before calling even a read-only handler: use a permitted owned/UI inspection for the modal, close it through its actual handler and wait for fresh `Ready` before world-only checks. Never repeat an accepted commit because a later inspection was refused.

## Native identities have different types and lifetimes

Repeated native `World.getRoster(townID)` calls can return unequal Squirrel instances for the same live town roster, even after weak-reference unwrapping. An owned read-only diagnostic observed unequal wrappers with the exact same actor objects/order and unchanged town, module, campaign, calendar and resources. Do not use wrapper equality as roster identity. Bind the actual registered owner and module roster ID, then check exact actor membership and the campaign/epoch again after callbacks. Shared binding templates alone are also insufficient to identify a roster.

A later native read also found unequal `instance` results from consecutive `World.getPlayerRoster()` calls and consecutive `World.getTemporaryRoster()` calls. The current player roster still contained its three initial actors, the temporary roster was empty, and the refused hire helper had recorded zero intents. Its first wrapper-equality guard ran before intent registration or actor creation. The reconciliation receipt is SHA256 `8d6a04237bfbb95ce5e9f2ba81e994504cb22efc5f40d6b0e43ca1f548ba3f3a`. Keep that failed helper unchanged; a separate continuation must retain world/session/epoch anchors and actual actor membership rather than weaken identity to a name or assume host-instance equality. This observation establishes the guard defect, not successful recruitment by a replacement helper.

A later `World.getCamera()` result compared unequal to a captured camera after the helper's weak-reference normalization, while the registered entity, flags, lease generation, base/update function, fog state and preceding owner guards still matched. The visibility fixture stopped at its initial guard: player movement, camera movement and visibility-update attempts were all false, with zero Bridge errors. The readback is SHA256 `83fab1c0c9b0d6fe045565051ad9f186e3936ee33e7bee613846dd167750d34c`. Keep this getter-specific observation separate from entity identity; it does not establish an underlying camera replacement or make all getters unreliable. Bind the raw world, campaign data/epoch, player, exact party/lease and owned callback or fixture token independently. For a separately authorized presentation action, reacquire the current camera under those guards, validate its callable API and finite scalar position, and recheck ownership after reads and effects; the inspected native center-button listener itself reacquires `World.getCamera()`. Temporary restoration also needs the original scalar position and proof that this fixture moved the camera; refuse a changed or unproved presentation owner. These are source-based guard alternatives, not a passing repair or visibility result from this failed fixture.

Native inventory modules reuse IDs such as `slot-index_0`. In an owned diagnostic, a fully scoped jQuery `#slot-index_0` query returned zero nodes, while the equivalent `[id="slot-index_0"]` query and a bounded row filter by the exact string item handle both found the same visible stash item. Three nodes shared that ID; global `getElementById` returned a hidden one. An old ID lookup optimization is an inference, not a proven engine cause. Resolve the unique actual inventory row by its item handle, then verify owner, selected actor, slot and visibility before input. A presentation index or repeated DOM ID is insufficient identity.

On this baseline, normal stash equipping uses the existing item's right-button `mousedown` handler (`which:3`, `button:2`, no Ctrl/Alt/Shift/Meta). A left `ui.click` or double-click is a different event. Four source-bound native UI inputs transferred existing items to the actual selected actor and verified exact mainhand/offhand/body/head handles with `getItemAtSlot`, current/intrinsic slot types and `isInBag()==false`. `getAllItems()` alone includes bags and cannot prove a physical equipment slot. Keep per-item intents, resolve fresh ownership after each UI refresh and never replay an unknown input. This does not establish physical OS mouse routing or authorize direct backend equipment calls.

On the inspected native item implementation, `getInstanceID()` / `toHash()`
handles are strings, including when their entire printed value looks numeric.
An actual current native marketplace quote exposed that type before any trade;
an integer-only private driver contract consequently refused the quote safely.
Preserve the returned handle as an opaque bounded string in native and host
validation. Do not coerce it to an integer or invent a numeric identity.

These handles describe the current native object and change when that object
is reconstructed by deserialization. In a live transaction, bind the actual
item reference, exact returned handle, campaign/epoch, stash/shop owner, current
source index and quote. After a load, re-arm the owner and obtain a new native
quote; never reuse the old handle or silently equate an equal name/item ID with
the same object. Persisted consumer UIDs and native entity integer IDs are
separate contracts. Neither is interchangeable with an item instance handle.

Native events can also open between two acknowledged ordinary actions. A town
entry that refuses because a real ambition/event now owns the modal is an
admission refusal, not a settlement/mod defect. Inspect and choose the actual
event, wait for the settled world, then explicitly decide whether the original
travel/entry intention is still appropriate; do not suppress the event pool.

## Contracts share the event renderer but have a different owner

The inspected native town contract path is
`WorldTownScreen.onContractClicked(id)` → `Contracts.showContractByID(id)` →
the shared `WorldEventScreen` with `IsContract=true`. Its source-defined button
rows are `#button-ID`, and their actual frontend controls call native
`WorldEventScreen.onButtonPressed(ID)`, which routes to `Contracts.processInput`.
An ordinary event inspector can therefore see no `World.Events.m.ActiveEvent`
while real contract terms are open. Bind `Contracts.m.LastShown`, its exact
native contract object and current screen, plus the current physical town,
campaign/epoch and painted frontend option. Inspect both native buttons and the
actual complete terms before choosing. Never evaluate an option's result to
identify it, call a guessed ordinary-event choice path, or infer acceptance or
payment from the original open/click ACK.

## User text is literal; authored templates expand once

Insert names and player notes through `.text()` or an equivalent literal-text path. Never feed arbitrary names back through the engine's template expander: a name containing `%token%` must remain that name, without recursive expansion. Authored `%SPEECH_ON%`/`%SPEECH_OFF%` and image markup are different, deliberately interpreted inputs. Snapshot native dynamic titles when first accepted rather than repeatedly resolving them into a different result later.

The native input helper's keyup handler can blur on Enter before a custom validator accepts it. For a paragraph field, replace only that field's name-filter handlers, retain native styling, and implement validation/submission explicitly. IME Enter/Escape, key code 229 and compositionend ordering need guards: finishing composition is not Save or Cancel. Keep focus until a valid submission starts. Bound text in UTF-8 bytes when the save contract is byte-based; JavaScript string length alone is not that bound. Verify accented/multibyte text, paste, invalid input, duplicate clicks and stale revision replies.

## Painting and icon paths are renderer contracts

On the inspected native event renderer, the painting was included with inline image markup; setting a plausible generic `Image` field did not establish that it would be shown. Use the actual rendering path. Typical owned event paintings target 210×210px and background icons 56×56px; equipment sprites/atlas brushes have their own dimensions and layout. Validate the intended consumer rather than resizing everything to one template.

Validate 8-bit RGBA, dimensions, noninterlaced PNG structure and chunk CRCs. Atlas sprites also need correct brush metadata and owned namespaces. Preserve approved pixels and provenance when reusing a frame. A valid PNG or browser thumbnail does not certify in-game crop, placement or aesthetic approval. A missing value must not produce an image whose path is just a directory. Build an image element only after a valid resource exists, and distinguish a missing file from a canceled request during a UI rebuild.

Background artwork also has a visual convention: the inspected native 56px background PNGs include a dark circular field and thin gold rim in the asset itself. The character screen does not automatically supply that frame for a transparent cutout. Requesting "no frame" during illustration generation can therefore produce an otherwise valid but visibly inconsistent background. Preserve existing illustration masters; add an owned, consistently sized frame in the deterministic export path, keep transparent corners and enough inner padding, and bind the new composites to their manifests. Never copy extracted native pixels into a public art source. Recheck all custom backgrounds together; an already framed asset must not get a second border. Changed composites need their own visual review rather than inheriting an old approval.

## Match the native skin and fonts in browser previews

Verify resource paths against the installed archive index rather than deriving filenames from the other button states. On the inspected baseline, the short inactive button resource is literally `button_02_inactive.png.png`. A conventional-looking single-suffix path was missing. Assert every default/hover/pressed/inactive resource, and keep them as installed dependencies instead of copying pixels into the mod.

A functional custom MSU screen can still look foreign when its panel and controls use flat pale CSS colors. Resolve the installed game's popup and button textures through `coui://gfx/ui/skin/` instead of redistributing extracted artwork. Match the intended control size to its native plate: the inspected short plate is 98×36 CSS pixels at a 10px root, and the long plate is 175×36. Use the corresponding default, hovered, pressed and inactive states; a selected tab and an unavailable action need distinct states. Multi-line equipment selectors should be readable cards rather than action plates stretched to several text lines. Scope every rule to the owned screen.

Load the actual native `ui/fonts.css` in the private browser harness too. A fallback font can pass layout tests while the native font wraps a short Leave label. Inspect real label bounds, complete footer groups, maximum names and scaled roots, then review the native renderer. The same resource mapping that serves the mod's `coui://` images can serve fonts directly from read-only archives; extracted game fonts stay private. Browser and native captures remain different evidence.

Native global table styling can reset text to black even when the screen root declares a pale foreground. A dark custom account panel consequently passed a reduced browser harness but had unreadable native receipt cells. Scope explicit foreground/font rules to the owned table and its `th`/`td`, and model the native black table default in the harness. Assert actual computed cell colors, not only the panel's inherited foreground or screenshots of other tabs. The trigger and black computed cells were observed in a real native window; final corrected native acceptance must be recorded separately.

When changing from dark text on pale panels to pale text on dark panels, a contrast check must use `(max(luminanceA,luminanceB)+0.05)/(min(luminanceA,luminanceB)+0.05)`. A ratio assuming one fixed polarity rejects accessible dark themes. Retain opaque, readable disabled explanations. For geometry, document subpixel tolerance: integer scroll offsets inside transformed/scaled dialogs produced observed 0.20–0.43px edge differences. A one-CSS-pixel tolerance can cover rounding; it must not excuse clipped labels, overlapping buttons or unreachable actions.

Evidence: native resources read from the installed game, real-font browser regression matrix and captured layout bounds. This guidance does not grant visual approval to a different screen.

## Quiet windowed testing uses native preferences

On the inspected native options implementation, normal windowed mode has both `Settings.getVideoMode().Fullscreen=false` and `.Borderless=false`. Update the known video-mode fields, call `Settings.setVideoMode(mode)` and persist with `Settings.saveWithCustomVideoMode(mode)`. The returned video-mode object is native userdata on this baseline; `foreach` over it failed with `_nexti failed`. Project explicitly known scalar fields instead of assuming it is a plain table.

For muting, the native options code uses `Settings.setSoundVolume(Const.Sound.Channel.Master, 0.0)` and the corresponding Music, Effects and Ambience channels, followed by `Sound.update()` and `Settings.save()`. Verify all four with `Settings.getSoundVolume`. These are user preferences outside campaign state. Native saving can create a previously absent binary `config.cfg` in the actual profile. Preserve that intentional preference change explicitly and take a new baseline; do not weaken unknown-file restoration guards or silently restore an old configuration over the human's request.

Resolution/window style does not establish monitor placement. Check the actual game window, including its full bounds. Mixed monitor scaling, clipped captures and boundary coordinates can invalidate screenshot-derived mouse positions. A successful video-settings response is not proof that the window fits the requested display. Stop after a failed refreshed retry rather than clicking other applications, and report placement separately from verified mute/window mode.

## Screenshots need a meaningful scene

An oversized visual comparison belongs in native deployment, before the turn sequence starts. A failed fixture tried to add/reposition a large roster during an active turn and reached a native navigation exception in `updateCurrentEntity`; that whole attempt remains failed. The replacement supplied the explicit player list and combat capacity, then placed existing actors through a Modern Hooks wrapper around `tactical_entity_manager.placePlayersInFormation`. All 24 deployed before the first turn, with no subsequent teleports. Pause enemy AI for a display and use camera movement for inspection. This is a controlled visual fixture, not evidence of ordinary roster balance. An inherited getter's successful lookup also does not mean assignment with `=` will create a direct method slot; inspect the actual native capacity field rather than guessing an override.

An inactive native window can have null cursor coordinates and produce vanilla tooltip errors before a test's post-update guard executes. Activate the observed main menu before entering a world. Do not globally patch vanilla cursor behavior just to hide a dirty test.

## Quiet focus must cancel the native delayed tooltip

On the inspected native tooltip module, `bindToElement` registers a focus handler that schedules a show after 150ms. Hiding the old tooltip before calling `.focus()` does not cancel this later timer. A mod's quiet-focus handler must also trigger `hide-tooltip` after the native handler has queued it. Consume the flag, cancel the timer and return; ordinary keyboard focus and hover must retain help. Do not alter the global tooltip module for a local screen repair.

A 29 October native review reproduced a Close tooltip from focus alone, without a mouse event on that control. An owned instance preview cancelled it after the delay and retained deliberate hover. The matching browser regression waited 250ms with the pointer outside the controls, failed with the old branch and passed after cancellation. Immediate assertions had missed the timer; a pointer left over a newly replaced control can also produce genuine hover, so distinguish that from automatic focus. Use bounded relative timestamps for traces: this native developer-JSON path clipped absolute `Date.now()` values to a 32-bit result.

## Check computed styles and pixels for temporary previews

A style appended to the head can lose to an installed stylesheet later in the body. In a 29 October review, a preview declared a native filter icon but computed background remained `none`; no icon was visible. An owned inline preview applied the same candidate properties, changed appearance from `menulist-button` to `none` and visibly rendered the loaded 21×15 native asset. Restore the exact prior inline style during cleanup. A failed preview cascade does not establish a defect in a production stylesheet loaded alone.

Read computed dimensions, opacity, backgrounds and supported vendor properties, then inspect actual game pixels. On the observed older renderer, the standard `filter` readback remained `none` while `webkitFilter` reported and painted the colour adjustment. Filtered/unfiltered/restored captures, with repeated same-filter controls to exclude animation, established stable changed pixels inside the symbol bounds. Computed CSS strings alone do not establish native paint support.

For review saves, wait for the actual world `onShow`, restore any deliberately hidden fixture actor using the native visibility formula, reveal the starting area and let camera movement settle before saving. Place the player beside an encounter, not directly over its icon. Check the paused cold-loaded map and actual entrance/name. Valid actor flags and a syntactically valid save do not make a scene usable.

During ordinary travel, the camera can remain at the previous settlement after the company has moved away. Reconcile the viewport with the current native player position before judging nearby parties. The inspected native topbar exposes a normal center button (`.l-center-button`); an owned paused UI click centered the company while day, position, speed, crowns, food, roster and account stayed unchanged. Inspect the actual control before clicking and review the resulting native pixels. Centering the view neither establishes current entity visibility nor authorizes movement toward a threat.

Source/evidence: installed native UI helpers, MSU screen/settings listeners, consumer-owned popup/browser regressions, actual native visual acknowledgements and preserved clean/failed runs. These are reusable implementation repairs, not a claim of physical-keyboard routing or human artwork approval on every host.

## Plan world travel after tactical retreat

A successful retreat need not end pursuit. The inspected native completion path pauses the world after a short local stun; it does not clear nearby parties' orders or opponent memory. Plan an ordinary route while genuinely paused, then use short observations around visible hostiles. Keep the virtual-clock deadline separate from unmeasured wall-clock conversion, and do not assume consecutive encounters share one attacker. See [native post-retreat pursuit](../KNOWLEDGE.md#native-post-retreat-pursuit) for source and observation limits.

## Range estimates are not world visibility

Sample the actual post-placement vision radius and both `player.isAbleToSee(target)` and `!target.isHiddenToPlayer()`. Native radius includes the observer's terrain multiplier and, when enabled, global visibility; sight delegates to the target's native visibility predicate. A two-tile geometric admission still returned no sight. A separate controlled adjacent placement returned sight while hidden remained true; a normal native update then cleared hidden and produced observation proof without payment. This does not identify a specific night/terrain cause or guarantee a distance or wait duration.

For authorized fixtures, use an admissible near land tile and a bounded normal update, then restore pause and prior isolation. Do not write hidden, discovery or proof state, or invoke the consumer's observer to manufacture a pass. Ordinary play uses actual travel and observation. Camera centering alone remains presentation evidence.

Bridge's `IsolateAI` also skips the native world-thread processing and entity-manager update. In one retained isolated fixture, actual fog discovery, camera positioning and the inherited terrain-visibility computation still left an adjacent party hidden. A separately guarded normal world window cleared it after one observed native frame (about 0.08 seconds), and the public producer and consumer then agreed. The window restored pause, isolation, player AI protection and positions; it allowed an unrelated unleased NPC fight to progress normally. This is controlled cache-refresh evidence, not a guaranteed frame count. Preserve the failed observations and admit normal engine processing under a finite owned callback instead of weakening production visibility checks.

### Cleanup must yield to a new native encounter

A bounded world fixture can lose idle-scene admission before its cleanup runs. Checking the same campaign and callback alone is insufficient: a new combat preview, pending engagement or native action can already own the participants. Check mode/session/epochs before reading the world state, and reacquire native bodies only within the current command or callback. In a still-owned world with a newly reserved scene, pause, restore the fixture's Bridge isolation flags and clear only its own callback; do not restore player position, speed or auto-pause through that encounter/action. Retain the unrestored position and require explicit reconciliation. A changed campaign, tactical mode or foreign callback must refuse those cleanup writes. Before an otherwise safe position restoration, census the actual return surroundings again.

Source review caught that unsafe restoration path in a private draft before dispatch; eleven detached controls cover normal completion, timeouts, stale/foreign ownership, new combat and unsafe return surroundings. The later actual native read-only admission refused a nearby unsafe entity before movement or callback installation, and reconciliation observed pause/isolation retained with no probe or callback. This establishes a native pre-effect refusal plus source/control coverage, **not** a native cleanup, movement or contact pass. Admission-refusal receipt SHA256: `e2174f6a0d6ba91894e89e4302385fa9dc0d5b49e25ad7f8a5a82a5fe0ba7733`.

## Retain stale turn-bar query errors

The native turn bar asynchronously requests data when an entity enters its first slot. Its frontend logs an invalid-result error on a null reply; the inspected backend can return null for a missing or newly dead actor. A controlled simultaneous-death batch retained exactly such a row for an actor proven alive before and dead after the same timed cleanup. Later native result Leave, world return and warm comparison passed. The missing-versus-dead subbranch was not instrumented.

Bind the exact queried identity, native source path, cleanup interval and later scoped result before classifying a fixture race. Preserve the raw error count and failed evidence. This corroborates the existing controlled-death finding; it neither excuses unrelated errors nor proves an ordinary-play defect or a pacing fix. Never repeat the deaths to obtain a cleaner report.

## Whole-row fitting must not shrink expanded accounts

Fitting a collapsed list's opening viewport to the last complete row can avoid a chopped heading. Do not apply that fit while an account is expanded. A local native-control browser fixture placed a short row before a long account; expanding the second row reduced the reading viewport from about 449px to 60px. Preserve the full available viewport for expanded content and retain native scrolling. Fit only collapsed rows, using measured bounds and explicit subpixel tolerance.

Regress the second and later rows, not only the first expanded item. Include long accounts, resize/update cycles, bottom reachability and remembered scroll positions. An account identical to its title, or an empty account, must not manufacture an expansion action; genuine hidden text and participant details remain available. The reproduced failures and repaired controls were browser evidence with actual native widgets, not a new game run.

## Overflowing help must be readable without blocking actions

`max-height` plus `overflow:auto` does not make a tooltip usable when its paper ignores pointer input. At a large UI scale, real long terms exceeded the visible height and their lower rules were unreachable. Keep complete rule text and provide a working reading route. One bounded repair used Page Up/Down and Home/End while the owner had focus, plus wheel scrolling over that same owner. Reset the reading position whenever its content changes, and consume reading keys only for the visible, overflowing tooltip bound to the current focused element.

Bind wheel handling directly on the owner before an enclosing native list can consume the bubbling event. A delegated handler above the native list never received that wheel. Keep ordinary short-tip/background scrolling intact. An intermediate interactive-paper experiment blocked the underlying acceptance button; it was rejected. The repaired paper retained click-through and both keyboard/wheel reading, with a real click regression on the underlying action. Removing or rebuilding an owner must not leave a handler controlling a different tooltip. This repair was checked in the local browser at supported small-screen/large-scale geometry; it does not establish every native renderer/input configuration.

## CSS backgrounds need their own paint-readiness check

Waiting for HTML images and fonts does not wait for a tooltip's newly requested CSS background. A retained first capture showed dark text directly over the wooden panel before the paper image arrived. Match a readable fallback colour to the intended paper, then explicitly await that background image before taking browser evidence. Inspect the resulting pixels as well as computed styles. This is separate from the native asynchronous-pane painting observation documented in [game capture](../GAME_CAPTURE.md).

## Review fixtures must exercise actual reading and visibility

Repeated identical titles are useful for stress testing a page bound but poor evidence for whether a chronicle reads well. Add a small varied factual life history and keep it distinct from a saturation fixture. Dates, recorded service and departure/death must make sense together; label supplied display data as fixtures. Keep original account text and unknown provenance rather than inventing biography to improve a screenshot.

A control's presence in the DOM or its backend availability does not mean it is visible. An expanded native `details` conversation deliberately hid the job controls in a retained browser fixture. Close that conversation through its real control before inspecting the job; do not force-click hidden elements or call this a production admission failure. Asset readiness, visibility, action dispatch and final native outcomes are separate checks.


## Test committed state separately from a late UI reply

A delayed reply fixture needs two independent oracles: what the native operation committed and which frontend control/page still owns focus. In a 3 November 2026 native integration, one valid record operation advanced its revision before the original UI request was released. The old request returned the real backend conflict/refresh response; its replacement page control remained attached and focused. In a separate case, a wrapper held one actual successful backend reply while the operator changed tabs. Releasing that same reply retained the newer tab/focus and did not repeat the mutation.

Keep these fixtures narrow. Hold one actual request or reply, preserve the original callable and restore it after the case. Do not fabricate the reply, return a callback/native reference across Coherent, or replay the write to repair transport. A rejected stale acknowledgement does not imply that a preceding valid operation had no effect. Compare native state, the actual response, attached focus and current page separately. These checks used Bridge handler-level controls in the real Coherent client; they do not establish physical keyboard routing. The partial integration receipt records the completed scope and the still-open whole-session checks.

## Qualify reading at the game's actual UI scale

Use the native Video options and record the resulting logical viewport as well as physical capture dimensions. Changing a browser fixture's dimensions does not exercise the game's scaling path. In a retained native review, 140% scale still fitted the complete terms; supported 200% scale produced an actual 386px account inside a 293px viewport. End and Page Down settled at 47px, while the DOM's remaining range was 93px and the final rules were visibly clipped. Waiting for native animation did not repair this result. The scale-sensitive coordinate conversion is a hypothesis, not yet an established cause or repair.

Check final content bounds and actual pixels, rather than accepting a positive scroll offset as success. Preserve fitting controls, cancellation/read-purity checks and failed overflow evidence independently. Restore the original supported setting before persistence qualification. Keep runtime/host bytes frozen while collecting the failed consumer scope; documentation can be updated without silently changing the tested build.

## Dense identity fixtures still need legal native formation

A public participant bound does not imply that the native company can hold that many serving actors. Use current and genuinely retired identities to stress a history account without exceeding the origin's roster cap. In one retained native fixture, extra actors had been assigned slot 255 as a reserve sentinel. Native formation conversion indexes a real 27-slot array and refused 255 when the character screen opened. Assigning actual distinct supported slots repaired that fixture's conversion; it did not establish ordinary roster admission above the origin's cap. The failed action and the controlled overstaffing remain explicit fixture limitations.

Keep prerequisites distinct from production results. An actual travelling condition required a native navigator path, not only placement on the right terrain. A late conversation stage required a valid previous meeting and coherent broker quotes; a zero previous-meeting number and mismatched broker quotes were correctly refused. Compile adaptive script probes before dispatch, retain those refusals, and repair only the disclosed prerequisite. Never write the terminal choice, payment, observation proof or withdrawn state to make the test pass.

## A pre-connection exit can leave an unrelated clean log

A retained second-process attempt exited before publishing any Bridge status or command. The collected log had zero error rows but exactly matched the restored baseline log. It was not evidence of that attempted startup. The interruption and second-process failure consumed their planned launch scope; neither qualified a cold load.

The host collector now records log provenance and current-session connection separately. Hygiene requires changed log bytes with a modification time within the owned launch window, plus a matching session heartbeat received after launch. An unchanged baseline, a log predating launch, a missing launch receipt or an absent/foreign/older connection refuses the clean gate. The collector still preserves the raw log and failed receipt. Offline regressions cover these cases; this host repair has no new native launch acceptance. Preserve historical receipts and do not recollect a restored profile as though its baseline were the completed session's log.

One explicitly approved additional attempt also exited before connection, with actual process code 53 and zero commands. The repaired collector retained `unchanged_baseline` and no current-session connection; its clean gate refused the actual failed-start receipt. All originals were restored. This confirms that failure-path guard, not a successful startup or cold gameplay load. Capture each verified process handle's exit result before the controller ends; the number alone does not identify a platform, native engine or mod cause. No further launch was inferred from that failure.

After a human-cleared platform cloud conflict, a later exact-runtime continuation connected, loaded the retained checkpoint and matched its whole independent campaign projection. The fresh changed log/current-session heartbeat passed the repaired gate. Normal campaign exit reached a newer menu epoch, then the verified game child exited with code 0 while its launch parent retained code 53. Keep initial launcher and eventual game handles separate; the parent's number alone is not a failed native application exit. Two rejected driver probes remain separate from zero native script errors and passing persistence. An initial framework update popup required one human OK action under that earlier runtime's menu restrictions; do not claim the human click as automated input. The later [typed update-notice capability](../MSU_UPDATES.md) has its own opt-in and separately frozen native qualification; generic menu input remains restricted.

The high-scale reading defect also survived an isolated raw DOM scroll diagnostic. The requested maximum was visible in the immediate callback, but the next settled frame returned to the earlier clipped offset. Waiting and native pixels agreed. A synchronous setter readback is not a durable scroll or repair oracle; require settled final content bounds and inspect the last rules. No direct-scroll repair was accepted.

A source-bound style preview must verify the actual applied fragment, not only the enclosing file's hash. One consumer preview selected a shared base selector before the later repaired rule. It produced unchanged geometry and was retained as an invalid no-op preview. Before applying a future preview, assert its intended changed declarations are present, retain the fragment/hash and compare against the installed baseline. A successful unrelated browser test or unchanged screenshot cannot rescue a preview that omitted the repair.

## Preserve reading through temporary gutter measurement

An unchanged refresh can lose the end of an account without any keyboard or coordinate-conversion defect. A retained native failure was later reproduced in the native-widget browser fixture: layout first removed the content's right gutter to measure fitting text, which shortened its height and clamped the existing scroll offset. Restoring the gutter increased the range again but did not restore the reader's position. This also explains why a direct setter could briefly reach the full range before the next refresh moved it back.

Capture the confirmation's nonzero reading position before that measurement and restore it through the native list only after the final width/height update. The old implementation fails a repeated unchanged-refresh regression; the narrow confirmation repair passes reading/cancellation controls and the full refit/footer suite. An initial broader list guard regressed refit-footer behavior and was rejected. Keep the repair scoped and test resized, fitting, overflowing and nested-selector views.

The final packaged repair subsequently passed actual native Video scales 100%, 140% and 200%, and the overflowing check passed again in an independent cold process. At 200%, the 386px account in a 293px viewport reached and retained its full 93px range through three unchanged refreshes; the last rule remained inside the viewport in settled native pixels. Reading and cancellation preserved the independent account projection. The cold checkpoint initially had short native town names, so its terms correctly fitted: long actual town names were supplied after the successful unmodified cold comparison to exercise overflow. Keep that display prerequisite distinct from persistence and payment evidence.

## Settle scheduled work before an ordinary checkpoint rollback

The current fixture job queue binds a job to its company name, not automatically to its world epoch. A retained accelerated-calendar job encountered a native pre-battle prompt. Loading an earlier checkpoint of the same owned company did not cancel that pending job: the clock resumed advancing in the reconstructed world. A subsequent paused-idle guard refused another setup before effects, and the existing job later completed normally. This was a fixture continuation problem, not a consumer payment or save corruption result.

Before an ordinary rollback, inspect `jobs.status` and require `Index == Total`, or explicitly settle/cancel the particular owned job through an already supported path. Do not replay its mutation or infer cancellation from a newer epoch. An across-epoch verification job is intentional in the Bridge reload helper, so a future scheduler refinement must declare an explicit epoch policy rather than reject every older job indiscriminately. The runtime was kept frozen during the named consumer qualification; no new scheduler behavior is claimed.

### Resume an existing encounter before joining the original wait

Reaching the target day does not complete a calendar job while an ordinary attack dialog still blocks idle-world admission. The current [`waitDay`](../../mod/agent_bridge/helpers.nut) predicate pauses at the target and then requires [`ready()`](../../mod/agent_bridge/runtime.nut); the dialog and subsequent battle/result lifecycle must finish before that original job can advance. Preserve its request, company/epoch provenance and queue position. Do not enqueue another wait, edit the queue or roll back a save to remove the interruption.

For an already visible, unanimated ordinary encounter, continue that exact native dialog through its existing zero-argument `world_state.combat_dialog_module_onEngagePressed()` callback when the scenario authorizes engagement. Do not start a replacement battle or call native combat discovery again as a probe. Any controlled tactical continuation needs current state/registry ownership, living non-dying placed actors, matching scalar IDs and signed UIDs, and a registered active actor with quiet skill/render/navigation queues. After a native death, read no old actor, skill, tile or frame; inspect the actual result screen and follow its normal Continue/Leave lifecycle instead. See [actor lifetime admission](TACTICAL_COMBAT.md#a-retained-actor-reference-is-not-a-safe-native-snapshot).

A 13 November controlled observation followed that route through one real hostile death and the native enemy-destroyed result, then returned to the world with all nine players alive. The temporary hold was released and the same original calendar job finished at day100, `Index=1/Jobs=1`, `Stopped=false`, `Errors=0`, without replay (retained join receipt SHA256 `4f955ab3af4fdcc605831298d7b6826bf7e71e52725397fb98e76b1484c7bd85`). The hostile death was an explicitly forced native cleanup boundary, not a paid attack or natural combat/balance pass. These facts accept that interruption/continuation only; they do not make earlier timeouts or later consumer failures pass.

## A menu heartbeat is not visual transition readiness

A newer menu epoch proves the world exited; it does not prove that all native menu/loading animations have finished. One immediate menu-load callback acknowledged the owned filename but never produced a newer world epoch before an overnight interruption. Its retained capture showed a New Campaign panel. The exact cause was not instrumented, so animation timing remains an inference. A later same-process world reload passed, and a separately observed settled main menu supported the next transition.

Keep the acknowledged request and timeout; do not replay an unknown load. Inspect the actual client, wait for native transitions to settle and use the named start action's main-menu admission check. A bounded wait plus an inspected settled menu is evidence for that transition, not a universal delay guarantee. Bridge restricts general developer/frontend input to an owned campaign. A prepared explicit [MSU update-notice capability](../MSU_UPDATES.md) admits only its recognized normal popup handshake; it does not admit generic menu clicks or scripts.

If the controller and recorded process disappear and a different game starts later, do not adopt it by changing the capture PID. Preserve the checkpoint and existing captures, obtain normal closure of the later process, collect before restoring, and verify originals. A later process can overwrite the profile log; changed bytes and a historical matching heartbeat alone cannot attribute that replacement log to the earlier launch. Explicitly withhold earlier-run native-log/exit acceptance in that situation. The current lower-bound provenance gate does not establish an upper-bound process window.

## Separate popup meaning from hidden scrollbar layout

**Trigger and cause.** The native renderer exposed a constructible `MutationObserver` as a nonnull host object, so a function-only availability check refused a normal notice. Accepting that host constructor repaired recognition, but a mutation record still need not mean that an attribute value changed. Require construction, observation and a detached three-transition old-value self-test before relying on those records. Compare every attribute record's old value with its current value; genuine changed-and-restored attributes retain an intermediate old value and must still refuse. Keep child-list, text, identity, generation, one-use and clock checks strict. A modern delayed fixture did not reproduce the original stale pre-acknowledgement error, so its exact historical cause remains unresolved.

**A distinct post-hide failure.** The first automatic native acknowledgement succeeded and closed the Full popup, yet settlement later refused a changed style. The installed list's timer continued after hide and recomputed scrollbar geometry against hidden dimensions. An independent installed-source browser reproduction showed changed content-wrapper widths, bar positions/sizes, display values and `aciSb_gray` classes while the same update rows and original nodes remained. An immediate hidden-state check missed this later timer tick. Cross at least the relevant update interval in layout regressions, and retain a consumed observation rather than requesting another acknowledgement.

**Scoped repair.** Before acknowledgement, compare complete raw notice content and identities. After consumption, recognize and pin the entire fixed scrollbar parent/child graph: the list wrapper, content wrapper, resize node and thirteen nodes in each bar, 29 layout nodes in total. Build a detached comparison clone that removes only their own `style` attributes and normalizes only `aciSb_gray` on the two bars. Do not rewrite the live DOM or exempt a class prefix or whole subtree: semantic row/header/footer/button styles and contents, all node identities and every other attribute remain guarded. Unknown structure, text or node replacement, extra classes and Sizzle ID ABA changes still refuse. A forced skin update that generated transient IDs remained an explicit negative; the normal post-hide timer path needed no such exemption.

**Evidence and limits.** Owned structural tests and private installed-source browser checks covered delayed no-op writes, genuine attribute/text/identity ABA, natural post-hide resize with overflowing content and installed CSS, and post-consumption semantic negatives. A separately frozen native run on 6 November retained one Full snapshot across a deliberate 0.8-second delay, acknowledged once and reached typed `Settled:true`, with developer scripts disabled and no human click requested. Actual 1600 by 900 game-client pixels showed Full-to-Small behavior. The later duplicate acknowledgement and hidden inspection refused the visible-popup guard, while menu developer scripts and generic clicks remained refused. Read the git history and [capability contract](../MSU_UPDATES.md). This establishes the normal notice path on the recorded baseline, not arbitrary menu input, every framework notice or another renderer version; earlier manual clearance and failed runs keep their original scope.
