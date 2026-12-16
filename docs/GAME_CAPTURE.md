# Game-window screenshots

`Client.capture()` and the `capture` CLI save a fresh PNG of the current game client. The host binds the image to the prepared session, its installation lock, exact executable, recorded process creation time and one visible game window. There is no monitor/desktop capture, arbitrary HWND/PID option, mouse/keyboard input, clipboard access, DLL injection or engine hook.

This uses Windows Graphics Capture's [CreateForWindow](https://learn.microsoft.com/en-us/windows/win32/api/windows.graphics.capture.interop/nf-windows-graphics-capture-interop-igraphicscaptureiteminterop-createforwindow) API and a local Direct3D11 frame pool. It is a game-window render capture, not a verified Battle Brothers engine framebuffer export. No supported frame-export function was found in the inspected native scripts/API names. Capture can work when another window covers the game; minimized, hidden, cloaked, protected, blank and ambiguous windows are refused. The helper never brings the game to the foreground or moves it.

If capture finds no visible exact-owned game window, retain that refusal. Separately authorized computer use may restore the already identified game window; if unavailable or denied, ask the operator to restore that same window, then recapture through the unchanged session binding. Do not substitute an arbitrary HWND/PID, another process or desktop capture. One retained native case refused with zero visible owned windows, computer use was denied without input, and operator-confirmed restoration was followed by a successful Bridge recapture (receipt SHA256 `b377070cd63fe1d98b039362af858663301c6e143424a8566701d42a0db02fdd`). Operator confirmation alone is not pixel evidence.

## Setup

Windows 10 version 2004 or later, Visual C++ Build Tools with C++20 support, and the Windows SDK are required to build the small native helper. Preparation discovers an installed compiler through `vswhere`; it downloads nothing. Build products and compiler receipts stay under ignored `artifacts/`. The Python host retains its standard-library-only dependency.

Prepare explicitly with `--allow-capture` (independent of `--allow-scripts`), then install, serve and launch normally. Preparation compiles the helper into that private session and pins its source/compiler/binary hashes. Default sessions cannot capture. Do not update host/helper sources while calling them the same prepared capture build.

```powershell
python -B -m bb_agent_bridge prepare --config bridge.local.json --company "AB Visual" --allow-scripts --allow-capture
python -B -m bb_agent_bridge capture --session artifacts/sessions/SESSION --label Record
```

```python
image = game.capture('Record')
print(image['path'])
```

The returned local PNG and `capture.json` live in a unique `session/captures/ID/` directory. The receipt includes its SHA256, physical pixel dimensions, backend, PID/window/process-creation binding, UTC bounds and native context before/after capture. It crops to the game client in physical pixels and checks window/capture geometry rather than guessing across monitor DPI scales. A frame must arrive during this call; prior image files are never reused. PNG structure/checksums, blank output and a changing process/window/epoch are refused. Failed attempts retain their own diagnostic directory.

Wait for the requested UI and assets to settle through native/Coherent controls before capturing. Image freshness does not mean the UI finished animating. Inspect actual image content before sending it to a critic or calling it visual evidence. Native pixel/backend acceptance is separate from unit tests with fake frames, compiler success, DOM geometry, and human art/taste approval.

The 0.1.6 window backend has been exercised successfully in one running native game across the main menu, world, character, events, tooltips and connected mod screens. An asynchronous frontend acknowledgement is not a paint barrier: one retained capture showed the preceding pane even though the current DOM already described the new pane. The review runner then waited for painting, retained a priming capture and captured again without replaying the action. Inspect both the requested UI state and the actual pixels; a fresh window frame alone cannot certify that a particular frontend update has reached the renderer. This observation does not establish every display/DPI configuration or human visual approval.

Capture is host-only: it adds no UI, gameplay state, save schema, network action or mod dependency to consumer mods. A timeout ends the capture helper only; it does not replay a driver action or close the game. A failed capture needs inspection/new capture, never a new game launch by default.
