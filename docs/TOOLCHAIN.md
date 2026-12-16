# Toolchain and primary sources

Checked 19 October 2026. Tested framework baseline targets Battle Brothers 1.5.2.3, Modern Hooks 0.6.0 and MSU 1.9.0. A minimum dependency declaration is not certification of every future version. Record the exact installed bytes for each session.

| Tool | Source / agent instruction |
| --- | --- |
| Battle Brothers | Use the user's licensed Steam/GOG installation. Inspect installed game and DLC; do not download game archives from source mirrors. Keep Steam running when the installed executable needs it. |
| Modern Hooks | Use the [Modern Hooks documentation](https://bbmodding.enduriel.com/docs/modern-hooks/introduction/) to find the project and obtain the official release mod ZIP, version 0.6.0 or newer. Put the installable ZIP directly in game `data/`. |
| MSU | Obtain the official Battle Brothers Modding Standards & Utilities installable ZIP, version 1.9.0 or newer. Record the version and hash. Inspect the installed package's UI connection and serialization code when debugging either. |
| BBBuilder | Obtain an official BBBuilder release and extract it into a local tools directory. Use its bundled game-compatible compiler, bbsq, NutCracker and bbrusher for individual build or research steps. Run offline checks independently of any deploy or restart workflow. |
| Original mod kit | The Battle Brothers mod kit by Adam Milazzo remains a fallback for older native tools. Follow the tool's distribution terms and use Modern Hooks for new preloads. |
| Python | [Official downloads](https://www.python.org/downloads/); 3.11+ for host/tools. Use `python -B` to avoid cache noise. |
| Node.js | [Official downloads](https://nodejs.org/en/download); current supported LTS for host-side checks. Game frontend must remain ES5, independent of Node's modern syntax support. |
| Git | [Official downloads](https://git-scm.com/downloads). Keep one checkout per project, preserve immutable release tags and use new branches for later repairs. |
| Optional browser testing | [Playwright installation](https://playwright.dev/docs/intro). Install browsers once outside release payloads, record their versions and reuse caches. Browser geometry is a separate lane from native Coherent evidence. |

The modding documentation covers [environment setup](https://bbmodding.enduriel.com/docs/environment-setup/), [native classes](https://bbmodding.enduriel.com/docs/concepts/battle-brothers-class/), [mod dependencies and load order](https://bbmodding.enduriel.com/docs/modern-hooks/mod-object/), and [UI registration](https://bbmodding.enduriel.com/docs/modern-hooks/ui-modding/). In the official MSU wiki, see the Serialization and Persistent Data articles for the two different storage surfaces.

Discover release assets through the upstream release page/API, select the installable asset, record its URL/version/SHA-256 and inspect its ZIP entries before copying. Do not blindly execute a downloaded shell command or use `latest` as a permanent reproducibility pin. Framework/framework-version changes need fresh verification. No download or installation is performed by the public build command.

Typical local research commands, with fresh output under ignored artifacts. Replace `C:/path/to` with this machine's game and tools:

```powershell
python -B tools/extract_reference.py --game-data "C:/path/to/Battle Brothers/data" --tools "C:/path/to/BBBuilder/tools" --scripts examples/research-scripts.txt --output artifacts/reference/local
python -B tools/check.py --sq "C:/path/to/BBBuilder/tools/sq.exe"
python -B -m bb_agent_bridge build --sq "C:/path/to/BBBuilder/tools/sq.exe" --output artifacts/build/review
```

The extractor indexes native archive resources and records original compiled hashes before decrypting private copies. Read only the methods relevant to the current question. Never modify installed native archives, commit extracted files or assume decompiled output is byte-equivalent to the original. `sq -c` checks syntax; it does not prove native callbacks or engine state.

## Pin image-export dependencies

Exact approved exports depend on the renderer and encoder versions as well as the source paintings. In a retained consumer qualification, Python 3.12 with Pillow 13 changed pixels in 57 of 164 existing exports. Pillow 12.0 matched those pixels but differed in eight encoded PNG files. The project’s validated Pillow 12.3.0 environment reproduced all 164 files byte-for-byte and passed the other strict asset checks. Production art was preserved throughout.

Record the project’s tested Python, Pillow and codec environment. Use an isolated workspace dependency directory or virtual environment; do not silently regenerate approved assets to accommodate an updated global library. Compare decoded pixels and encoded bytes separately when diagnosing drift. A pixel-only comparison does not replace an exact-byte contract, and the particular version above is evidence for that project rather than a universal pin for every exporter.

## Keep native compiler evidence paths short

Some bundled native tools still use Windows legacy path limits even when Python can read the same file. A valid source can fail with a misleading `cannot open the file` message when a deeply nested output or generated test path exceeds that limit. In a retained run, shortening the evidence root brought the affected paths to 244 and 241 characters and the unchanged compiler/tests passed.

Check both source and destination lengths, including temporary/generated filenames. Prefer a short owned output such as `artifacts/validation/f9`; retain the failed long-path evidence. Do not weaken syntax/art checks, overwrite earlier outputs or alter proprietary input files to repair a host path constraint.
