# The games

Each folder here is one of the games CambZ is published with. The build
(`tools/make-discs.sh games`) makes each folder into a disc, `FOLDER-VERSION.ssd`,
or `.dsd` for a game too big for one side, which `cambz-disc` works out. The
games' zip for an Econet file server (`tools/make-discs.sh archives`) holds them
all, and the README lists them (`tools/generate_readme.py`).

To add a game, make a folder named for its disc, in lower-case letters, digits,
`-` and `_`, holding `game.toml`, which says how to make the disc. The story and
the picture to show while it loads, if it is to have one, are each a file in the
folder or a URL.

`cambz-disc template` writes a `game.toml` to start from, given the story, a
file or a URL, and if you like `--art` and the picture, a file or a URL. It
fills in what it can from the story, and from the picture beside a story file,
and lists the other options, commented out, each with what it does. Edit it:
check the title and the `[catalogue]` name, and give the author and the year if
the story did not.

With files, the folder might be:

```
games/lighthouse/
    game.toml
    lighthouse.z5
    keeper.jpg
```

```toml
story = "lighthouse.z5"
art = "keeper.jpg"
name = "lightho"
title = "THE LIGHTHOUSE"
author = "A. N. Author"
year = 2026
about = "It may be given away, but not sold."

[catalogue]
name = "The Lighthouse"
```

With URLs, the folder holds only `game.toml`, made in it with
`cambz-disc template https://example.org/games/lighthouse.z5 --art
https://example.org/games/keeper.jpg`:

```toml
story = "https://example.org/games/lighthouse.z5"
art = "https://example.org/games/keeper.jpg"
name = "lightho"
title = "THE LIGHTHOUSE"
author = "A. N. Author"
year = 2026

[catalogue]
name = "The Lighthouse"
```

Then `tools/make-discs.sh games` makes `dist/lighthouse-VERSION.ssd`. To try the
disc first, run `cambz-disc --options games/lighthouse/game.toml`. It asks for
nothing `game.toml` gives, so add `--preview` to see the picture, and
`--no-input` to ask nothing at all.

## game.toml

Apart from `[catalogue]`, `game.toml` holds options for `cambz-disc`. Each key
is a long option without its `--`, such as `author` for `--author` or
`save-note` for `--save-note`, and `story` is the story. Files are named from
the game's folder. A flag is `true` or `false`: `invert = true`, or for
`--saves`/`--no-saves`, `saves = false`. `cambz-disc make --help` lists the
options.

| key | |
|---|---|
| `story` | the story, a file or a URL (required) |
| `name` | its name on the disc, `NAME-dat`: at most 7 lower-case letters and digits (required) |
| `title` | its title, for the readme and the installer (required) |
| `disc-title` | the disc's title, if not the title: at most 12 characters |
| `author`, `year` | for the readme |
| `about` | a sentence or two for the readme, such as the terms on which the game may be copied |
| `saves`, `save-note` | `saves = false` for a game that cannot be saved; `save-note`, the readme's words about saving, in place of the usual ones |
| `art` | the picture, a file or a URL, in any common format; without it a Blorb's cover is used, or CambZ's own picture |
| `dither`, `fit`, `align`, `crop`, `invert` | how the picture is made black and white and fitted to the screen |

`[catalogue]` is for the build, and `cambz-disc` ignores it:

| key | |
|---|---|
| `name` | the game's name in the README, such as `Déjà Vu` (required) |

## Stories and pictures from URLs

`tools/fetch-stories.sh` fetches each story and picture given as a URL into the
build's cache, `build/downloads/`, where `cambz-disc` finds them; it fetches a
file only once. If a file cannot be fetched, `fetch-stories.sh` warns, and the
build leaves the game out, with a warning, rather than stopping. A game whose
picture is missing is left out too, rather than shown with CambZ's own. A strict
build stops instead, so that a release has every game the README lists. GitHub
Actions' build is strict, because it sets `CI=true`, and `CAMBZ_STRICT=1` makes
any build strict.

The games here keep their stories and pictures in their folders, and each
`game.toml` says in a comment where its story came from, on the IF Archive.

Every story and picture, file or URL, goes into the release, so every game here
must be one its author allows to be given away, with a picture that may be given
away with it.

## Games of your own

A game you may play but not give away, such as one of Infocom's, goes in
`games-local/`, beside `games/`, in a folder like those here. git ignores
`games-local/`. The build makes its disc and puts it in the games' zip, but it
is not in the README, and it is never in a release, because the release is
built from the repository.
