"""Build the offline modder cookbook from the five release source archives."""

import argparse
from html import escape
from pathlib import Path
import posixpath
import re
import stat
import sys
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_STORED, BadZipFile, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bb_agent_bridge.files import safe_checkpoint_part


COMPONENTS = (
    ("dcd", "bb-modding-dynamic-character-dossier", "Dynamic Character Dossier"),
    ("dcp", "bb-modding-dynamic-company-profile", "Dynamic Company Profile"),
    ("tallies", "bb-modding-ancient-measures", "Tallies and Measures"),
    ("ne", "bb-modding-narrative-expansion", "Narrative Expansion"),
    ("bridge", "bb-modding-agent-bridge", "Agent Bridge"),
)
REQUIRED = {"modder/README.md", "LICENSE", "NOTICE"}
PRIVATE_PARTS = {".git", "__pycache__", "artifacts", "node_modules"}
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
LINK_TARGET = r"(?:<([^>\n]+)>|([^\s)]+))"
LINK = re.compile(r"\[[^\]\n]+\]\(\s*" + LINK_TARGET)
REFERENCE = re.compile(r"^\s*\[[^\]\n]+\]:\s*" + LINK_TARGET, re.M)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", re.M | re.S)


def sources(directory):
    files = sorted(directory.glob("*.zip"))
    for component, stem, _ in COMPONENTS:
        pattern = re.compile(re.escape(stem) + r"-\d+\.\d+\.\d+-source\.zip$")
        matches = [path for path in files if pattern.fullmatch(path.name)]
        if len(matches) != 1:
            raise ValueError(f"{component}: expected one {stem}-<version>-source.zip, found {len(matches)}")
        yield component, matches[0]


def cookbook_members(archive_path):
    selected, files, directories, declared = {}, set(), {}, set()
    with ZipFile(archive_path) as archive:
        for info in archive.infolist():
            member = info.orig_filename.removesuffix("/")
            parts = member.split("/")
            if (any(not safe_checkpoint_part(part, maximum=255) for part in parts)
                    or stat.S_ISLNK(info.external_attr >> 16)):
                raise ValueError(f"{archive_path.name}: unsafe member {member!r}")
            folded = member.casefold()
            if folded in declared:
                raise ValueError(f"{archive_path.name}: duplicate member {member}")
            declared.add(folded)
            if not info.is_dir():
                if folded in directories:
                    raise ValueError(f"{archive_path.name}: path collision at {member}")
                files.add(folded)
            for index in range(1, len(parts) + int(info.is_dir())):
                parent = "/".join(parts[:index])
                key = parent.casefold()
                if key in files or directories.setdefault(key, parent) != parent:
                    raise ValueError(f"{archive_path.name}: path collision at {parent}")
            if parts[0].casefold() == "modder" and (
                    parts[0] != "modder" or any(part.casefold() in PRIVATE_PARTS or part.startswith(".") for part in parts[1:])):
                raise ValueError(f"{archive_path.name}: unexpected cookbook member {member}")
            if not info.is_dir() and (member in REQUIRED or member.startswith("modder/")):
                selected[member] = archive.read(info)
    if missing := REQUIRED.difference(selected):
        raise ValueError(f"{archive_path.name}: missing {', '.join(sorted(missing))}")
    check_links(selected, archive_path.name)
    return selected


def check_links(files, label):
    for source, raw in files.items():
        if not source.endswith(".md"):
            continue
        markdown = FENCE.sub("", raw.decode("utf-8-sig"))
        for expression in (LINK, REFERENCE):
            for match in expression.finditer(markdown):
                target = match.group(1) or match.group(2)
                url = urlsplit(target)
                if url.scheme in {"http", "https"} and url.netloc:
                    continue
                relative = unquote(url.path)
                if url.scheme or url.netloc or relative.startswith("/") or "\\" in relative:
                    raise ValueError(f"{label}:{source}: use a relative cookbook link instead of {target}")
                if relative and posixpath.normpath(posixpath.join(posixpath.dirname(source), relative)) not in files:
                    raise ValueError(f"{label}:{source}: {target} does not resolve in the cookbook")


def landing():
    title = "Battle Brothers Modder Cookbook"
    intro = "Extract the archive and open a modder guide. Each guide identifies the matching source tools for its examples."
    markdown = [f"# {title}", "", intro, ""]
    html = []
    for component, _, name in COMPONENTS:
        guide = f"{component}/modder/README.md"
        markdown.append(f"- [{name}]({guide}) · [License]({component}/LICENSE) · [Notice]({component}/NOTICE)")
        html.append(f'<li><a href="{guide}">{escape(name)}</a> · '
                    f'<a href="{component}/LICENSE">License</a> · <a href="{component}/NOTICE">Notice</a></li>')
    return {
        "README.md": ("\n".join(markdown) + "\n").encode(),
        "index.html": (f'<!doctype html>\n<html lang="en"><meta charset="utf-8">'
                       f'<meta name="viewport" content="width=device-width, initial-scale=1">'
                       f'<title>{title}</title><main><h1>{title}</h1><p>{intro}</p><ul>\n'
                       + "\n".join(html) + "\n</ul></main></html>\n").encode(),
    }


def build(directory, output):
    contents = landing()
    for component, archive in sources(directory):
        contents.update({f"{component}/{name}": raw for name, raw in cookbook_members(archive).items()})
    with ZipFile(output, "x", compression=ZIP_STORED) as archive:
        for name, raw in sorted(contents.items()):
            info = ZipInfo(name, ZIP_DATE)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, raw)
    return len(contents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True, help="Directory holding the five release source ZIPs")
    parser.add_argument("--output", type=Path, required=True, help="Fresh cookbook ZIP path")
    args = parser.parse_args()
    try:
        count = build(args.source_dir, args.output)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print(f"Wrote {count} files to {args.output}")


if __name__ == "__main__":
    main()
