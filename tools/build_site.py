#!/usr/bin/env python3
"""Builds the site GitHub Pages serves: one zip per mod, index.toml for the launcher and
index.html for people.

    python3 tools/build_site.py <out folder>

A mod is a folder at the top of the repository with a mod.toml. Each mod's zip holds its
folder (mod.toml with it), so the launcher names the mod after the folder; the zip's name
carries the start of its SHA-256, so that a changed mod is a new file and no cache serves
an old zip under a new index.

mod.toml is read twice: by tomllib, and line by line as the launcher reads it
(launcher/src/catalogue.rs in mw2-recompiled): `key = "basic string"` lines, comments and
blank lines, nothing else. A file the two read differently is refused, so that what the
launcher shows of an installed mod is what the index says.
"""

import hashlib
import html
import json
import re
import sys
import tomllib
import zipfile
from pathlib import Path

KEYS = {"title", "description", "author", "version", "game"}
REQUIRED = {"description", "version", "game"}
GAMES = {"campaign", "multiplayer", "both"}
# The names MW2_MODS can carry and the launcher keeps (launcher/src/mods.rs, clean_name).
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
LINE = re.compile(r'([A-Za-z0-9_-]+)[ \t]*=[ \t]*"((?:[^"\\]|\\.)*)"[ \t]*(#.*)?')
ESCAPES = {"b": "\b", "t": "\t", "n": "\n", "f": "\f", "r": "\r", '"': '"', "\\": "\\"}
# A zip's entries all dated so: the same files make the same zip.
DATE = (1980, 1, 1, 0, 0, 0)


def fail(text):
    sys.exit(f"build_site: {text}")


def unescape(text, where):
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        e = text[i + 1]
        if e in ESCAPES:
            out.append(ESCAPES[e])
            i += 2
        elif e in "uU":
            n = 4 if e == "u" else 8
            out.append(chr(int(text[i + 2 : i + 2 + n], 16)))
            i += 2 + n
        else:
            fail(f"{where}: escape \\{e} is not TOML's")
    return "".join(out)


def as_launcher_reads(path):
    found = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE.fullmatch(line)
        if not m:
            fail(f"{path}:{number}: only key = \"text\" lines, on one line each")
        found[m.group(1)] = unescape(m.group(2), f"{path}:{number}")
    return found


def read_mod(folder):
    path = folder / "mod.toml"
    with path.open("rb") as f:
        about = tomllib.load(f)
    if about != as_launcher_reads(path):
        fail(f"{path}: the launcher would read it otherwise than TOML does")
    unknown = set(about) - KEYS
    if unknown:
        fail(f"{path}: unknown keys {sorted(unknown)}; known: {sorted(KEYS)}")
    missing = REQUIRED - set(about)
    if missing:
        fail(f"{path}: missing {sorted(missing)}")
    if about["game"] not in GAMES:
        fail(f"{path}: game is one of {sorted(GAMES)}")
    for key, value in about.items():
        if any(ord(c) < 0x20 and c != "\n" or ord(c) == 0x7F for c in value):
            fail(f"{path}: {key} has a control character")
    return about


def zip_mod(folder, out):
    files = sorted(p for p in folder.rglob("*") if p.is_file())
    target = out / f"{folder.name}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for file in files:
            info = zipfile.ZipInfo(f"{folder.name}/{file.relative_to(folder).as_posix()}", DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, file.read_bytes())
    sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    named = out / f"{folder.name}-{sha256[:12]}.zip"
    target.rename(named)
    return named.name, sha256, named.stat().st_size


def toml_string(text):
    # JSON's escapes are a subset of TOML's basic string's.
    return json.dumps(text, ensure_ascii=False)


GAME_TEXT = {"campaign": "Campaign and Special Ops", "multiplayer": "Multiplayer", "both": "Campaign, Special Ops and multiplayer"}


def main():
    if len(sys.argv) != 2:
        fail("usage: build_site.py <out folder>")
    root = Path(__file__).resolve().parent.parent
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    mods = []
    for folder in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not folder.is_dir() or not (folder / "mod.toml").is_file():
            continue
        if not NAME.fullmatch(folder.name):
            fail(f"{folder.name}: a mod's folder name is letters, digits, '.', '-' and '_', 64 at most")
        about = read_mod(folder)
        zip_name, sha256, size = zip_mod(folder, out)
        mods.append({"name": folder.name, **about, "zip": zip_name, "sha256": sha256, "size": str(size)})
    if not mods:
        fail("no mod: a mod is a folder with a mod.toml")

    lines = [
        "# The mods MW2 Recompiled's launcher lists under MODS, BROWSE.",
        "# Made by tools/build_site.py from https://github.com/PaulCombal/mw2-recompiled-mods; zip is",
        "# relative to this file.",
    ]
    order = ["name", "title", "description", "author", "version", "game", "zip", "sha256", "size"]
    for m in mods:
        lines += ["", "[[mod]]"] + [f"{key} = {toml_string(m[key])}" for key in order if key in m]
    (out / "index.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    rows = []
    for m in mods:
        e = {k: html.escape(v) for k, v in m.items()}
        rows.append(
            f'<article><h2>{e.get("title", e["name"])}</h2>'
            f'<p>{e["description"]}</p>'
            f'<p class="meta">{html.escape(GAME_TEXT[m["game"]])} &middot; version {e["version"]}'
            + (f' &middot; by {e["author"]}' if "author" in m else "")
            + f'</p><p><a href="{e["zip"]}">{e["zip"]}</a> <code>{e["sha256"]}</code></p></article>'
        )
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MW2 Recompiled mods</title>
<style>
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 46rem; margin: 2rem auto; padding: 0 1rem; color: #222; background: #fafafa; }}
article {{ border-top: 1px solid #ccc; padding: .5rem 0; }}
h2 {{ margin: .5rem 0 0; font-size: 1.2rem; }}
.meta {{ color: #666; margin: 0; }}
code {{ font-size: .75rem; color: #888; word-break: break-all; }}
@media (prefers-color-scheme: dark) {{ body {{ color: #ddd; background: #161616; }} .meta {{ color: #999; }} a {{ color: #8ab4f8; }} }}
</style></head><body>
<h1>MW2 Recompiled mods</h1>
<p>Mods for <a href="https://github.com/PaulCombal/mw2-recompiled">MW2 Recompiled</a>. The launcher lists them
under MODS, BROWSE, and installs one from there; a zip below can also be added with ADD FROM FILE.
To propose a mod, open a pull request on <a href="https://github.com/PaulCombal/mw2-recompiled-mods">the repository</a>.</p>
{chr(10).join(rows)}
</body></html>
"""
    (out / "index.html").write_text(page, encoding="utf-8")
    for m in mods:
        print(f"{m['name']}: {m['zip']} ({m['size']} bytes)")


main()
