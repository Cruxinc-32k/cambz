"""The games, one folder each in games/ (and games-local/), for the other tools.

    python tools/games.py shell        the shell function each_game, for
                                       tools/make-discs.sh to eval
    python tools/games.py downloads    each story and picture with a url
                                       (story-url, art-url): the url and where
                                       the file goes, a tab between, for
                                       tools/fetch-stories.sh to fetch those
                                       not there

A game is a folder holding game.toml: cambz-disc's options for its disc (read
by cambz-disc --options), and a table [catalogue] for the build. The folder's
name is the disc's, before the version: games/adventure makes
adventure-2026_1.ssd. games/README.md says what goes in game.toml.

The games in games/ are published, in the release and in README.md. Those in
games-local/, which git ignores, are made into discs and zipped with the
others by tools/make-discs.sh, but are not in README.md: they are for games
that may not be given away.

"each_game FUNCTION" calls the function with each game's folder, its disc's
file name, its story file, its name on the disc, its title, its picture (or
""), and cambz-disc's options for its readme (--author and the others).

A game whose story or picture is missing, such as one whose url could not be
fetched, is left out of each_game, with a warning. In a strict build it is an
error instead: with CAMBZ_STRICT=1, or CI=true, as on GitHub Actions, so that
a release has every game its README lists.
"""

import os

import re
import shlex
import sys
import tomllib
from pathlib import Path

ROOT_DIRPATH = Path(__file__).resolve().parent.parent
GAMES_DIRPATH = ROOT_DIRPATH / "games"
LOCAL_GAMES_DIRPATH = ROOT_DIRPATH / "games-local"
GAME_FILENAME = "game.toml"

# The keys each_game passes on, for the zip's list of games
README_OPTIONS = ("disc-title", "author", "year", "about", "save-note")
CATALOGUE_KEYS = {"name", "double-sided", "story-url", "art-url"}
DISC_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")


class GameError(Exception):
    pass


def options_key(key):
    """A key of game.toml as cambz-disc's long option, without --: save-note."""
    return key.replace("_", "-")


def read_game(game_dirpath):
    """The game in a folder: a dict with its disc, folder, options and catalogue."""
    game_filepath = game_dirpath / GAME_FILENAME
    try:
        with game_filepath.open("rb") as game_file:
            data = tomllib.load(game_file)
    except tomllib.TOMLDecodeError as error:
        raise GameError(f"{game_filepath}: {error}")
    catalogue = {options_key(key): value for key, value in data.pop("catalogue", {}).items()}
    options = {options_key(key): value for key, value in data.items()}
    problems = []
    if not DISC_NAME.fullmatch(game_dirpath.name):
        problems.append("the folder's name, the disc's, should be lower-case letters, "
                        "digits, - and _")
    for key in ("story", "name", "title"):
        if key not in options:
            problems.append(f"it needs {key}")
    if "name" not in catalogue:
        problems.append("it needs name in [catalogue], the game's name in README.md")
    if "art-url" in catalogue and "art" not in options:
        problems.append("art-url needs art, the picture's file, for it to be fetched to")
    if unknown := set(catalogue) - CATALOGUE_KEYS:
        problems.append(f"[catalogue] has {', '.join(sorted(unknown))}: it may have "
                        f"{', '.join(sorted(CATALOGUE_KEYS))}")
    if problems:
        raise GameError(f"{game_filepath}: " + "; ".join(problems))
    return {
        "disc": game_dirpath.name,
        "dirpath": game_dirpath,
        "name": catalogue["name"],
        "double_sided": bool(catalogue.get("double-sided")),
        "story_url": catalogue.get("story-url"),
        "art_url": catalogue.get("art-url"),
        "options": options,
    }


def games(local=False):
    """The games, in the order of their folders' names: with local, games-local's after."""
    dirpaths = [GAMES_DIRPATH] + ([LOCAL_GAMES_DIRPATH] if local else [])
    found = {}
    for dirpath in dirpaths:
        for game_filepath in sorted(dirpath.glob(f"*/{GAME_FILENAME}")):
            game = read_game(game_filepath.parent)
            if game["disc"] in found:
                raise GameError(f"{game_filepath}: a game called {game['disc']} is in "
                                f"{found[game['disc']]['dirpath']} already")
            found[game["disc"]] = game
    return list(found.values())


def disc_extension(game):
    return "dsd" if game["double_sided"] else "ssd"


def relative(path):
    """A path from the project's folder, as make-discs.sh uses it."""
    try:
        return str(path.relative_to(ROOT_DIRPATH))
    except ValueError:
        return str(path)


def story_filepath(game):
    return game["dirpath"] / game["options"]["story"]


def art_filepath(game):
    art = game["options"].get("art")
    return game["dirpath"] / art if art else None


def strict():
    """Whether a missing file stops the build, rather than leaving its game out."""
    return any(os.environ.get(name, "").lower() in ("1", "true", "yes")
               for name in ("CAMBZ_STRICT", "CI"))


def missing_files(game):
    """The game's story and picture that are not there."""
    return [path for path in (story_filepath(game), art_filepath(game))
            if path is not None and not path.is_file()]


def available_games(warn=print):
    """The games with their files, warning of the others, or in a strict build
    stopping at the first game without."""
    available = []
    for game in games(local=True):
        if missing := missing_files(game):
            files = " and ".join(relative(path) for path in missing)
            if strict():
                raise GameError(f"{game['disc']} has no {files} (tools/fetch-stories.sh fetches "
                                f"files with a url)")
            warn(f"games: warning: leaving out {game['disc']}, which has no {files}")
            continue
        available.append(game)
    return available


def shell_function(warn=print):
    lines = ["each_game() {"]
    for game in available_games(warn):
        options = game["options"]
        art = art_filepath(game)
        words = ['"$1"', shlex.quote(relative(game["dirpath"])),
                 f'"{game["disc"]}-$disc_version.{disc_extension(game)}"',
                 shlex.quote(relative(story_filepath(game))),
                 shlex.quote(options["name"]), shlex.quote(options["title"]),
                 shlex.quote(relative(art) if art else "")]
        for key in README_OPTIONS:
            if key in options:
                words += [f"--{key}", shlex.quote(str(options[key]))]
        lines.append("    " + " ".join(words))
    lines.append("    :")
    lines.append("}")
    return "\n".join(lines)


def downloads():
    lines = []
    for game in games(local=True):
        if game["story_url"]:
            lines.append(f"{game['story_url']}\t{relative(story_filepath(game))}")
        if game["art_url"]:
            lines.append(f"{game['art_url']}\t{relative(art_filepath(game))}")
    return "\n".join(lines)


def main(argv):
    try:
        if argv == ["shell"]:
            print(shell_function(lambda text: print(text, file=sys.stderr)))
            return 0
        if argv == ["downloads"]:
            print(downloads())
            return 0
    except GameError as error:
        print(f"games: {error}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
