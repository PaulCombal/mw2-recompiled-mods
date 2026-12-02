# MW2 Recompiled mods

Mods for [MW2 Recompiled](https://github.com/PaulCombal/mw2-recompiled), a folder each. The launcher
lists them under MODS, BROWSE, and installs one from there; they are also on
<https://paulcombal.github.io/mw2-recompiled-mods/>, where a zip can be downloaded and added with
ADD FROM FILE. A change applies from the next start of the game.

## The mods

- **splitscreen_fill**: Special Ops in split screen: each player's view fills its half of the screen,
  side to side, instead of a smaller picture with black bars around it
  ([issue #30](https://github.com/PaulCombal/mw2-recompiled/issues/30)).
- **subtitles_centred**: dialogue subtitles in the campaign sit in the middle of the
  screen instead of a little to the left, where the game's own menu puts them on the console too
  ([issue #51](https://github.com/PaulCombal/mw2-recompiled/issues/51)). Its `patch.ff` holds the
  game's two subtitle menus with that one number changed, made with `map-port patch`.

## Making one

A mod is a folder named as the game's `MW2_MODS` names it (letters, digits, `.`, `-` and `_`), holding
`sp.cfg` (console commands for the campaign and Special Ops), `mp.cfg` (for the multiplayer), files
that stand in for the game's, and a `mod.toml`:

    title = "Split-screen fill"
    description = "What it does, in a sentence or two."
    author = "Your name"
    version = "1"
    game = "campaign"

`game` is `campaign`, `multiplayer` or `both`; `title` and `author` may go. Each value is a string on one
line. What a mod can hold and how the game loads it: [docs/mods.md](https://github.com/PaulCombal/mw2-recompiled/blob/master/docs/mods.md).

Raise `version` with every change: the launcher offers UPDATE when the installed mod's version differs
from the list's.

To propose a mod, open a pull request that adds its folder. Its check builds the site and refuses a
`mod.toml` the launcher could not read.

## The site

Every push to `main` runs `tools/build_site.py` (`.github/workflows/pages.yml`) and publishes on GitHub
Pages, whose source must be "GitHub Actions" in the repository's settings:

- `<mod>-<sha256>.zip`, a zip a mod, holding its folder;
- `index.toml`, the list the launcher reads: a `[[mod]]` table a mod, its `mod.toml`'s keys with `name`,
  `zip` and `sha256`; the launcher refuses a zip whose SHA-256 is not the list's;
- `index.html`, the same for people.

`python3 tools/build_site.py <folder>` builds it locally.
