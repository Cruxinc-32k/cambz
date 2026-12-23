"""The games, one folder each in games/ (and games-local/), for the other tools.

    python tools/games.py shell        the shell function each_game, for
                                       tools/make-discs.sh to eval
    python tools/games.py fetch        fetch each game's story and picture
                                       that is a URL into the build's cache,
                                       build/downloads/, if it is not there,
                                       for tools/fetch-stories.sh
    python tools/games.py read DISC NAME DIRPATH
                                       write a game's story and picture from
                                       its disc, as NAME-dat and NAME-pic (if
                                       it has one) in DIRPATH, for the games'
                                       zip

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

A game's story and picture are each a file in its folder or a URL. A URL's
file is fetched into the build's cache, build/downloads/ (or
$CAMBZ_DISC_CACHE), by "fetch", and cambz-disc, which make-discs.sh gives the
same cache, finds it there. A game whose story or picture is missing, a file
not there or a URL not fetched, is left out of each_game, with a warning. In a
strict build it is an error instead: with CAMBZ_STRICT=1, or CI=true, as on
GitHub Actions, so that a release has every game its README lists.
"""

import os

import re
import shlex
import sys
import tomllib
from pathlib import Path

from cambz_disc import cli, disc as discs, fetch as fetching

ROOT_DIRPATH = Path(__file__).resolve().parent.parent
# cambz-disc fetches a URL into the build's cache, unless it is given another
os.environ.setdefault(fetching.CACHE_VARIABLE, str(ROOT_DIRPATH / "build" / "downloads"))
GAMES_DIRPATH = ROOT_DIRPATH / "games"
LOCAL_GAMES_DIRPATH = ROOT_DIRPATH / "games-local"
GAME_FILENAME = "game.toml"

# The keys each_game passes on, for the zip's list of games
README_OPTIONS = ("disc-title", "author", "year", "about", "save-note")
CATALOGUE_KEYS = {"name"}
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
    if "double-sided" in catalogue:
        problems.append("[catalogue] has double-sided, which cambz-disc now works out: leave it out")
    elif unknown := set(catalogue) - CATALOGUE_KEYS:
        problems.append(f"[catalogue] has {', '.join(sorted(unknown))}: it may have "
                        f"{', '.join(sorted(CATALOGUE_KEYS))}")
    if problems:
        raise GameError(f"{game_filepath}: " + "; ".join(problems))
    return {
        "disc": game_dirpath.name,
        "dirpath": game_dirpath,
        "name": catalogue["name"],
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


def double_sided(game):
    """Whether the game's disc is double-sided, as cambz-disc works it out from
    its story, picture and the rest, fetching any URL into the build's cache."""
    if "double_sided" not in game:
        try:
            game["double_sided"] = cli.double_sided(game["dirpath"] / GAME_FILENAME)
        except discs.DiscError as error:
            raise GameError(str(error)) from error
    return game["double_sided"]


def disc_extension(game):
    return "dsd" if double_sided(game) else "ssd"


def relative(path):
    """A path from the project's folder, as make-discs.sh uses it."""
    try:
        return str(path.relative_to(ROOT_DIRPATH))
    except ValueError:
        return str(path)


def cache_dirpath():
    """The build's cache of files fetched from URLs."""
    return fetching.cache_dirpath()


def source_filepath(game, source):
    """A story or a picture: a file in the game's folder, or a URL's file in the cache."""
    if fetching.is_url(source):
        return fetching.cached_filepath(source, cache_dirpath())
    return game["dirpath"] / source


def urls(game):
    return [source for source in (game["options"]["story"], game["options"].get("art"))
            if fetching.is_url(source)]


def story_filepath(game):
    return source_filepath(game, game["options"]["story"])


def art_filepath(game):
    art = game["options"].get("art")
    return source_filepath(game, art) if art else None


def strict():
    """Whether a missing file stops the build, rather than leaving its game out."""
    return any(os.environ.get(name, "").lower() in ("1", "true", "yes")
               for name in ("CAMBZ_STRICT", "CI"))


def missing(game):
    """The game's story and picture that are not there: files, and URLs not fetched."""
    sources = [game["options"]["story"], game["options"].get("art")]
    return [source if fetching.is_url(source) else relative(source_filepath(game, source))
            for source in sources if source and not source_filepath(game, source).is_file()]


def available_games(warn=print):
    """The games with their files, warning of the others, or in a strict build
    stopping at the first game without."""
    available = []
    for game in games(local=True):
        if absent := missing(game):
            files = " and ".join(absent)
            if strict():
                raise GameError(f"{game['disc']} has no {files} (tools/fetch-stories.sh fetches "
                                f"URLs)")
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


def fetch(echo=print, warn=print):
    """Fetch each game's URLs not in the cache. False if any cannot be."""
    fetched_all = True
    for game in games(local=True):
        for url in urls(game):
            try:
                fetching.cached(url, cache_dirpath(), echo)
            except fetching.FetchError as error:
                warn(f"games: {game['disc']}: {error}")
                fetched_all = False
    return fetched_all


def read(disc_filepath, name, dirpath):
    """Write a game's story and picture, as its disc has them, into dirpath."""
    code, picture = discs.read_disc(disc_filepath, name)
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / f"{name}-dat").write_bytes(code)
    picture_filepath = dirpath / f"{name}-pic"
    picture_filepath.unlink(missing_ok=True)
    if picture:
        picture_filepath.write_bytes(picture)


def main(argv):
    try:
        if len(argv) == 4 and argv[0] == "read":
            read(Path(argv[1]), argv[2], Path(argv[3]))
            return 0
        if argv == ["shell"]:
            print(shell_function(lambda text: print(text, file=sys.stderr)))
            return 0
        if argv == ["fetch"]:
            if fetch(warn=lambda text: print(text, file=sys.stderr)):
                return 0
            if strict():
                return 1
            print("games: warning: the build leaves out the games without them", file=sys.stderr)
            return 0
    except (GameError, discs.DiscError) as error:
        print(f"games: {error}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
