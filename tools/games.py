"""The games, from games.toml, for the other tools.

    python tools/games.py shell     the shell function each_game, for
                                    tools/make-discs.sh to eval

"each_game FUNCTION" calls the function with each game's disc file name, its
story file, its name on the disc, its title, and cambz-disc's options for its
readme, as make-discs.sh's own list did.
"""

import shlex
import sys
import tomllib
from pathlib import Path

ROOT_DIRPATH = Path(__file__).resolve().parent.parent
GAMES_FILEPATH = ROOT_DIRPATH / "games.toml"

OPTIONS = (("disc_title", "--disc-title"), ("author", "--author"), ("year", "--year"),
           ("about", "--about"), ("save_note", "--save-note"))


def games():
    with GAMES_FILEPATH.open("rb") as games_file:
        return tomllib.load(games_file)["game"]


def disc_extension(game):
    return "dsd" if game.get("double_sided") else "ssd"


def shell_function():
    lines = ["each_game() {"]
    for game in games():
        words = ['"$1"', f'"{game["disc"]}-$disc_version.{disc_extension(game)}"',
                 shlex.quote(f'external/stories/{game["story"]}'),
                 shlex.quote(game["story_name"]), shlex.quote(game["title"])]
        for key, option in OPTIONS:
            if key in game:
                words += [option, shlex.quote(str(game[key]))]
        lines.append("    " + " ".join(words))
    lines.append("}")
    return "\n".join(lines)


def main(argv):
    if argv == ["shell"]:
        print(shell_function())
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
