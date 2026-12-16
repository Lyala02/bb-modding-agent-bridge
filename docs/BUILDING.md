# Build and test

Run these commands from the extracted source directory or a clean checkout. Use Python 3.11 or newer, Node for frontend tests, and a BBBuilder game-compatible compiler for Squirrel checks. The host runs from the source tree, which supplies the native files used by the build and capture tools. [Toolchain and dependency paths](TOOLCHAIN.md)

```powershell
python -B -m unittest discover -s tests -v
node tests/frontend.cjs
python -B tools/check.py
$Sq = 'C:/Local Tools/BBBuilder/tools/sq.exe'
python -B tools/check.py --sq "$Sq"
python -B -m bb_agent_bridge build --sq "$Sq" --output 'artifacts/build/review'
```

The first invocation of `check.py` checks Python syntax and source hygiene. Supplying `--sq` also compiles the owned Squirrel files and runs the two interpreter fixtures. Use a fresh output directory for each build. The disabled ZIP has fixed entry dates and contains the Bridge runtime. Its manifest records the runtime, host sources, and resulting package hash. Retain the Python, zlib, and compiler versions when comparing ZIP bytes across machines.

An owned consumer source tree can use the same local compiler gate:

```powershell
$Consumer = 'C:/Local Projects/Sample Mod'
python -B tools/package_mod.py --mod "$Consumer/mod" --sq "$Sq" --output "$Consumer/artifacts/build/review" --name mod_sample.zip
```

The consumer packager checks owned scripts, writes the source ZIP, and records the input hashes. Add consumer-specific tests for resources, gameplay, and serialization. Store editable assets and provenance outside `mod/`. Keep compiler outputs, extracted native files, and logs under ignored local paths.

A prepared native session compiles its generated config and supplied plugins before installation. If legitimate play or a game update changes the originals, use a fresh `baseline_name` in the local config after verifying the installation. Keep earlier baselines for their matching sessions. See [Native testing](TESTING.md) for the explicit local pipeline, including preparation, ownership, failure recovery, and restoration.

## Assemble the modder cookbook

Use the five matching release source ZIPs in one directory. Keep each project's examples under its lowercase `modder/` directory, with a `README.md`. Link files included with the examples and show source-checkout paths as inline code.

```powershell
python -B tools/build_modder_cookbook.py --source-dir '<folder with the five source ZIPs>' --output artifacts/modder-cookbook.zip
```

Use a fresh output ZIP path. The cookbook includes the five `modder/` trees, their licenses and notices, and a local index. Extract it and open `index.html`.
