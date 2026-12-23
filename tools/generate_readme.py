"""Make README.md from README.md.j2, with the games in games/*/game.toml (not
games-local/) and the version in src/version.h, so that the README's list of
discs is the list the discs are made from.

    uv run python tools/generate_readme.py            remake README.md
    uv run python tools/generate_readme.py --check    fail if it is out of date

The pre-commit hook (.pre-commit-config.yaml) runs it before each commit, and
the build runs it with --check.
"""

import re
import sys
from pathlib import Path

import jinja2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import games  # noqa: E402

ROOT_DIRPATH = Path(__file__).resolve().parent.parent
TEMPLATE_FILEPATH = ROOT_DIRPATH / "README.md.j2"
README_FILEPATH = ROOT_DIRPATH / "README.md"
VERSION_FILEPATH = ROOT_DIRPATH / "src" / "version.h"


def version():
    match = re.search(r'^#define\s+CAMBZ_VERSION\s+"(.+)"', VERSION_FILEPATH.read_text(), re.MULTILINE)
    if not match:
        raise SystemExit(f"generate_readme: no version in {VERSION_FILEPATH}")
    return match.group(1)


def readme():
    environment = jinja2.Environment(
        loader=jinja2.FileSystemLoader(TEMPLATE_FILEPATH.parent),
        undefined=jinja2.StrictUndefined,
        keep_trailing_newline=True,
        autoescape=False,
    )
    template = environment.get_template(TEMPLATE_FILEPATH.name)
    # Whether each is double-sided, which cambz-disc works out from the story
    found = [{**game, "double_sided": games.double_sided(game)} for game in games.games()]
    return template.render(games=found, version=version(), disc_version=version().replace(".", "_"))


def main(argv):
    text = readme()
    if argv == ["--check"]:
        if README_FILEPATH.read_text() != text:
            print("README.md is out of date: run uv run python tools/generate_readme.py", file=sys.stderr)
            return 1
        return 0
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if not README_FILEPATH.exists() or README_FILEPATH.read_text() != text:
        README_FILEPATH.write_text(text)
        print("made README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
