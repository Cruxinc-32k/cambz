"""Tests of the games' folders, games/*/game.toml, and tools/games.py: uv run pytest tests"""
import pathlib
import sys

import pytest

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dirpath / "tools"))
import games  # noqa: E402

from cambz_disc import cli, disc  # noqa: E402

# A version 3 story, enough to pass for one
STORY = bytes([3]) + bytes(0x11) + b"261221" + bytes(4096 - 0x18)


@pytest.mark.parametrize("game", games.games(), ids=lambda game: game["disc"])
def test_each_game_toml_is_good(game):
    """Each game's options are cambz-disc's, its picture is there, and its names fit."""
    names = {parameter.name for parameter in cli.make.params}
    cli.read_options(game["dirpath"] / games.GAME_FILENAME, names)
    options = game["options"]
    assert not disc.name_problem(options["name"])
    assert not disc.disc_title_problem(options.get("disc-title") or disc.default_disc_title(options["title"]))
    if art := games.art_filepath(game):
        assert art.is_file(), "tools/fetch-stories.sh fetches a picture with an art-url"
    assert games.story_filepath(game).is_file(), "tools/fetch-stories.sh fetches a story with a url"


def test_names_on_the_disc_are_all_different():
    names = [game["options"]["name"] for game in games.games()]
    assert len(names) == len(set(names))


def write_game(dirpath, text):
    dirpath.mkdir(parents=True)
    (dirpath / games.GAME_FILENAME).write_text(text)
    return dirpath


@pytest.mark.parametrize("text, message", [
    ('name = "zork"\ntitle = "ZORK"\n[catalogue]\nname = "Zork"\n', "it needs story"),
    ('story = "z.z3"\nname = "zork"\ntitle = "ZORK"\n', "it needs name in [catalogue]"),
    ('story = "z.z3"\nname = "zork"\ntitle = "ZORK"\n[catalogue]\nname = "Zork"\nsides = 2\n',
     "[catalogue] has sides"),
    ('story = "z.z3"\nname = "zork"\ntitle = "ZORK"\n[catalogue]\nname = "Zork"\n'
     'story-url = "https://example.org/z.z3"\n', "[catalogue] has story-url"),
    ('story = "z.z3"\nname = "zork"\ntitle = "ZORK"\n[catalogue]\nname = "Zork"\ndouble-sided = true\n',
     "cambz-disc now works out"),
    ('story = "z.z3\n', "game.toml"),
])
def test_a_bad_game(tmp_path, text, message):
    with pytest.raises(games.GameError, match=message.replace("[", r"\[")):
        games.read_game(write_game(tmp_path / "zork", text))


def test_a_url_is_fetched_into_the_cache(tmp_path, monkeypatch):
    (tmp_path / "f.z5").write_bytes(b"\5")
    (tmp_path / "f.png").write_bytes(b"png")
    story_url, art_url = (tmp_path / "f.z5").as_uri(), (tmp_path / "f.png").as_uri()
    game_dirpath = write_game(tmp_path / "games" / "fetched", f'story = "{story_url}"\nart = "{art_url}"\n'
                              'name = "fetched"\ntitle = "FETCHED"\n[catalogue]\nname = "Fetched"\n')
    monkeypatch.setattr(games, "GAMES_DIRPATH", tmp_path / "games")
    monkeypatch.setattr(games, "LOCAL_GAMES_DIRPATH", tmp_path / "games-local")
    monkeypatch.setenv("CAMBZ_DISC_CACHE", str(tmp_path / "cache"))
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("CAMBZ_STRICT", raising=False)
    game = games.read_game(game_dirpath)
    assert games.missing(game) == [story_url, art_url]
    assert games.fetch(echo=lambda text: None, warn=pytest.fail)
    assert games.missing(game) == []
    assert games.story_filepath(game) == tmp_path / "cache" / games.story_filepath(game).parent.name / "f.z5"
    assert games.story_filepath(game).read_bytes() == b"\5"
    # One that cannot be fetched
    write_game(tmp_path / "games" / "gone", f'story = "{(tmp_path / "gone.z5").as_uri()}"\nname = "gone"\n'
               'title = "GONE"\n[catalogue]\nname = "Gone"\n')
    warnings = []
    assert not games.fetch(echo=lambda text: None, warn=warnings.append)
    assert len(warnings) == 1 and "gone: cannot fetch" in warnings[0]


def test_local_games_join_the_others(tmp_path, monkeypatch):
    good = 'story = "z.z3"\nname = "zork"\ntitle = "ZORK"\n[catalogue]\nname = "Zork"\n'
    write_game(tmp_path / "games" / "zork", good)
    write_game(tmp_path / "games-local" / "hhgttg", good.replace("Zork", "HHGTTG"))
    monkeypatch.setattr(games, "GAMES_DIRPATH", tmp_path / "games")
    monkeypatch.setattr(games, "LOCAL_GAMES_DIRPATH", tmp_path / "games-local")
    assert [game["disc"] for game in games.games()] == ["zork"]
    assert [game["disc"] for game in games.games(local=True)] == ["zork", "hhgttg"]
    write_game(tmp_path / "games-local" / "zork", good)
    with pytest.raises(games.GameError, match="a game called zork"):
        games.games(local=True)


def test_a_game_without_its_files_is_left_out(tmp_path, monkeypatch):
    kept = write_game(tmp_path / "games" / "kept", 'story = "k.z3"\nname = "kept"\ntitle = "KEPT"\n'
                      '[catalogue]\nname = "Kept"\n')
    (kept / "k.z3").write_bytes(STORY)
    nopic = write_game(tmp_path / "games" / "nopic", 'story = "n.z3"\nart = "downloads/n.png"\n'
                       'name = "nopic"\ntitle = "NOPIC"\n[catalogue]\nname = "No picture"\n')
    (nopic / "n.z3").write_bytes(STORY)
    write_game(tmp_path / "games" / "gone", 'story = "downloads/g.z5"\nname = "gone"\ntitle = "GONE"\n'
               '[catalogue]\nname = "Gone"\n')
    monkeypatch.setattr(games, "GAMES_DIRPATH", tmp_path / "games")
    monkeypatch.setattr(games, "LOCAL_GAMES_DIRPATH", tmp_path / "games-local")
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("CAMBZ_STRICT", raising=False)
    warnings = []
    assert [game["disc"] for game in games.available_games(warnings.append)] == ["kept"]
    assert warnings == [f"games: warning: leaving out gone, which has no {tmp_path}/games/gone/downloads/g.z5",
                        f"games: warning: leaving out nopic, which has no {tmp_path}/games/nopic/downloads/n.png"]
    assert "games/kept" in games.shell_function(warnings.append)
    # All games are in the README, which a strict build sees are all made
    assert len(games.games()) == 3
    for name, value in [("CI", "true"), ("CAMBZ_STRICT", "1")]:
        monkeypatch.setenv(name, value)
        with pytest.raises(games.GameError, match="gone has no"):
            games.available_games(warnings.append)
        monkeypatch.delenv(name)
