"""Tests of cambz-disc, which makes a game's disc: uv run pytest tests"""
import io
import pathlib
import tomllib

import pytest
from click.testing import CliRunner
from oaknut.dfs import DFS
from oaknut.disc.mount import resolve_mount
from PIL import Image

from cambz_disc import cli, disc, picture, story as stories

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
advent_filepath = root_dirpath / "games/adventure/advent.z3"
# Stippled black and white art, which no game's picture is relied on to stay
stippled_art_filepath = root_dirpath / "docs/images/CambZ Punting Beneath King's College.png"
needs_stories = pytest.mark.skipif(not advent_filepath.exists(),
                                   reason="no stories: tools/fetch-stories.sh fetches them")


def z_code(version=3, length=4096):
    """A story's bytes, enough to pass for one."""
    code = bytearray(length)
    code[0] = version
    code[2:4] = (7).to_bytes(2, "big")
    code[0x12:0x18] = b"261221"
    return bytes(code)


def chunk(kind, data):
    data = bytes(data)
    return kind.encode("latin-1") + len(data).to_bytes(4, "big") + data + (b"\0" if len(data) & 1 else b"")


def make_blorb(code, cover=None, ifiction=None, exec_kind="ZCOD"):
    """A Blorb: the resource index, the story, its cover, Fspc and IFmd."""
    resources = [("Exec", 0, chunk(exec_kind, code))]
    if cover is not None:
        resources.append(("Pict", 1, chunk("PNG ", cover)))
    index_length = 8 + 4 + 12 * len(resources)
    at = 12 + index_length
    entries, body = b"", b""
    for usage, number, data in resources:
        entries += usage.encode() + number.to_bytes(4, "big") + at.to_bytes(4, "big")
        body += data
        at += len(data)
    rest = body
    if cover is not None:
        rest += chunk("Fspc", (1).to_bytes(4, "big"))
    if ifiction is not None:
        rest += chunk("IFmd", ifiction.encode("utf-8"))
    form = b"IFRS" + chunk("RIdx", len(resources).to_bytes(4, "big") + entries) + rest
    return b"FORM" + len(form).to_bytes(4, "big") + form


IFICTION = """<?xml version="1.0" encoding="UTF-8"?>
<ifindex version="1.0" xmlns="http://babel.ifarchive.org/protocol/iFiction/">
 <story><bibliographic>
  <title>D\u00e9j\u00e0 Vu</title>
  <author>Ann Onymous</author>
  <firstpublished>1999-04-01</firstpublished>
  <headline>An Interactive Repetition</headline>
  <description>The first paragraph.<br/>The second.</description>
 </bibliographic></story>
</ifindex>"""


def png(size=(200, 160), colour=128):
    out = io.BytesIO()
    Image.new("L", size, colour).save(out, "PNG")
    return out.getvalue()


# The story

def test_z_code_header():
    story = stories.Story(code=z_code(5))
    assert (story.version, story.release, story.serial) == (5, 7, "261221")


@pytest.mark.parametrize("version", [6, 7, 8])
def test_later_versions_refused(tmp_path, version):
    filepath = tmp_path / "big.z8"
    filepath.write_bytes(z_code(version))
    with pytest.raises(stories.StoryError, match="versions 1 to 5"):
        stories.read_story(filepath)


def test_not_a_story_refused(tmp_path):
    filepath = tmp_path / "notes.txt"
    filepath.write_bytes(b"Hello" * 100)
    with pytest.raises(stories.StoryError, match="not a Z-machine story"):
        stories.read_story(filepath)


def test_checksum():
    code = bytearray(z_code(3, 256))
    code[0x1A:0x1C] = (128).to_bytes(2, "big")            # 256 bytes, in words
    code[0x40] = 5
    code[0x1C:0x1E] = (5).to_bytes(2, "big")
    assert stories.Story(code=bytes(code)).checksum_ok()
    code[0x1C:0x1E] = (6).to_bytes(2, "big")
    assert not stories.Story(code=bytes(code)).checksum_ok()


def test_blorb(tmp_path):
    code, cover = z_code(5), png()
    filepath = tmp_path / "dejavu.zblorb"
    filepath.write_bytes(make_blorb(code, cover, IFICTION))
    story = stories.read_story(filepath)
    assert story.code == code and story.cover == cover
    assert (story.title, story.author, story.year) == ("D\u00e9j\u00e0 Vu", "Ann Onymous", "1999")
    assert story.headline == "An Interactive Repetition"
    assert story.description == "The first paragraph. The second."


def test_glulx_blorb_refused(tmp_path):
    filepath = tmp_path / "glulx.gblorb"
    filepath.write_bytes(make_blorb(b"Glul" + bytes(100), exec_kind="GLUL"))
    with pytest.raises(stories.StoryError, match="Glulx"):
        stories.read_story(filepath)


# Names and the readme

@pytest.mark.parametrize("stem, name", [("advent", "advent"), ("moonglow", "moonglo"),
                                        ("Cat's-Eye", "catseye"), ("2112", "story"), ("title", "story")])
def test_default_name(stem, name):
    assert disc.default_name(stem) == name
    assert disc.name_problem(name) is None


@pytest.mark.parametrize("name", ["Advent", "toolong1", "9lives", "title", "a-b"])
def test_bad_names(name):
    assert disc.name_problem(name)


@pytest.mark.parametrize("title, disc_title", [("Cat's Eye", "CATS EYE"), ("D\u00e9j\u00e0 Vu", "DEJA VU"),
                                               ("The Lurking Horror", "THE LURKING")])
def test_default_disc_title(title, disc_title):
    assert disc.default_disc_title(title) == disc_title


def test_readme_as_the_discs_had_it():
    lines = disc.readme("advent", "ADVENTURE", disc.SAVE_NOTE)
    assert lines[0] == "ADVENTURE. Play on a Z-machine interpreter, such as CAMBZ."
    assert "   dfs::0.cambz advent-dat" in lines
    assert lines[-1] == "restore asks for it again. Games are saved in the current directory."
    assert len(lines) == 17 and not disc.readme_problems(lines)


def test_readme_too_long():
    lines = disc.readme("advent", "Adventure", disc.SAVE_NOTE, "Will Crowther and Don Woods", "1977",
                        "A cave. " * 40)
    assert "one screen shows 21" in disc.readme_too_long(lines)
    assert not disc.readme_problems(lines)


def test_readme_wraps_a_long_save_note():
    note = "ZSnake is played with single keys. S saves its settings and scores to a file you name."
    lines = disc.readme("zsnake", "ZSNAKE", note)
    assert lines[-2:] == ["ZSnake is played with single keys. S saves its settings and scores to a",
                          "file you name."]
    assert not disc.readme_problems(lines)


def test_readme_in_ascii():
    lines = disc.readme("dejavu", "D\u00e9j\u00e0 Vu", "Save \u2018often\u2019.")
    assert lines[0].startswith("Deja Vu.") and lines[-1] == "Save 'often'."


def test_installer_copies_the_picture_only_if_there_is_one():
    assert "$ copy title-dat -to <Dir>.advent-pic -force" in disc.installer("advent", "ADVENTURE", True)
    assert not any("title-dat" in line for line in disc.installer("advent", "ADVENTURE", False))


# The picture

def test_lzss_round_trip():
    data = bytes(range(256)) * 3 + b"abcabcabcabc" + bytes(5000)
    assert picture.unlzss(picture.lzss(data)) == data


@pytest.mark.parametrize("size", [(1000, 800), (500, 500), (2000, 400), (100, 300)])
@pytest.mark.parametrize("fit", picture.FITS)
@pytest.mark.parametrize("dither", ["threshold", "floyd", "ordered"])
def test_any_shape_fits_the_screen(size, fit, dither):
    image, used = picture.screen_image(Image.new("RGB", size, (200, 30, 90)), dither, fit)
    assert image.size == (picture.WIDTH, picture.HEIGHT) and image.mode == "1" and used == dither


def test_pad_is_black():
    image, _ = picture.screen_image(Image.new("L", (500, 500), 255), "threshold", "pad")
    assert image.getpixel((0, 0)) == 0 and image.getpixel((320, 128)) == 255


def test_transparency_is_black():
    image, _ = picture.screen_image(Image.new("RGBA", (640, 512), (255, 255, 255, 0)), "threshold")
    assert image.getbbox() is None


def test_auto_chooses_floyd_for_a_smooth_picture():
    gradient = Image.linear_gradient("L").resize((800, 640))
    assert picture.choose_dither(gradient) == "floyd"


def test_auto_chooses_threshold_for_stippled_art():
    assert picture.choose_dither(Image.open(stippled_art_filepath)) == "threshold"


# The command

@pytest.fixture(autouse=True)
def cache(tmp_path, monkeypatch):
    """A cache of its own for each test, for the files of URLs."""
    monkeypatch.setenv("CAMBZ_DISC_CACHE", str(tmp_path / "cache"))
    return tmp_path / "cache"


def run(args, interactive=False, answers="", monkeypatch=None, cwd=None):
    monkeypatch.setattr(cli, "terminal", lambda: interactive)
    if cwd:
        monkeypatch.chdir(cwd)
    return CliRunner().invoke(cli.main, [str(arg) for arg in args], input=answers)


def test_disc_from_a_blorb(tmp_path, monkeypatch):
    code = z_code(5)
    blorb_filepath = tmp_path / "dejavu.zblorb"
    blorb_filepath.write_bytes(make_blorb(code, png((300, 300), 200), IFICTION))
    output_filepath = tmp_path / "out.ssd"
    result = run([blorb_filepath, "-o", output_filepath, "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    with DFS.from_file(output_filepath) as dfs:
        assert dfs.title == "DEJA VU"
        files = {f"{entry.directory}.{entry.filename}": entry for entry in dfs.files}
        assert set(files) == {"d.dejavu", "e.install", "t.readme", "d.title"}
        assert dfs.path("d.dejavu").read_bytes() == code
        readme_text = dfs.path("t.readme").read_bytes().decode("ascii")
    assert readme_text.startswith("Deja Vu. Play on a Z-machine interpreter, such as CAMBZ.\n"
                                  "By Ann Onymous, 1999.\nAn Interactive Repetition\n\n")


def test_questions(tmp_path, monkeypatch):
    story_filepath = tmp_path / "zork1.z3"
    story_filepath.write_bytes(z_code(3))
    output_filepath = tmp_path / "out.ssd"
    # name (a bad one, then a good one), title, disc title, author, year, about, saves
    answers = "Zork\nzork\nZork I\n\nInfocom\n1980\n\nn\n"
    result = run([story_filepath, "-o", output_filepath], True, answers, monkeypatch)
    assert result.exit_code == 0, result.output
    assert "a name is a lower-case letter" in result.output
    with DFS.from_file(output_filepath) as dfs:
        assert dfs.title == "ZORK I"
        assert dfs.path("d.zork").read_bytes() == z_code(3)
        readme_lines = dfs.path("t.readme").read_bytes().decode().splitlines()
        assert not dfs.path("d.title").exists()
    assert readme_lines[:2] == ["Zork I. Play on a Z-machine interpreter, such as CAMBZ.", "By Infocom, 1980."]
    assert readme_lines[-1] == "Zork I has no save or restore."


def test_will_not_replace_a_disc_unasked(tmp_path, monkeypatch):
    story_filepath = tmp_path / "zork1.z3"
    story_filepath.write_bytes(z_code(3))
    output_filepath = tmp_path / "out.ssd"
    output_filepath.write_bytes(b"precious")
    result = run([story_filepath, "-o", output_filepath, "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code != 0 and "--force" in result.output
    assert output_filepath.read_bytes() == b"precious"


def test_a_big_story_is_split_across_two_sides(tmp_path, monkeypatch):
    code = bytes(z_code(5, 64)) + bytes(range(256)) * 976          # 249,920 bytes
    story_filepath = tmp_path / "curses.z5"
    story_filepath.write_bytes(code)
    result = run([story_filepath, "--no-input"], monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0, result.output
    output_filepath = tmp_path / "curses.dsd"
    with DFS.from_file(output_filepath, side=0) as dfs:
        names = {f"{entry.directory}.{entry.filename}" for entry in dfs.files}
        part1 = dfs.path("d.part1").read_bytes()
        installer_text = dfs.path("e.install").read_bytes().decode()
        readme_lines = dfs.path("t.readme").read_bytes().decode().splitlines()
    with DFS.from_file(output_filepath, side=1) as dfs:
        assert dfs.title == "CURSES"
        part2 = dfs.path("d.part2").read_bytes()
    assert names == {"d.part1", "e.install", "t.readme"}
    assert part1 + part2 == code
    assert "$ copy part1-dat,<Other>.part2-dat -to <Dir>.curses-dat -force\n" in installer_text
    assert installer_text.startswith("$ .key Dir[adfs::0.$.games],Other[dfs::3]\n")
    assert "   cambz curses-dat" in readme_lines and not any("dfs::0.cambz" in line for line in readme_lines)
    assert not disc.readme_problems(readme_lines)


TREES = [".zip", ".adl"]                # the zip and the ADFS L floppy


def tree_files(filepath):
    """The files of a zip or an ADFS floppy, read by oaknut as RISC OS would:
    {path from CambZ, such as CambZ._dat.advent: (data, filetype, access)}."""
    files = {}
    with resolve_mount(f"{filepath}:") as resolved:
        mount = resolved.mount
        root = mount.default_directory()

        def walk(path):
            for entry in mount.iter_entries(path):
                if entry.is_dir:
                    walk(entry.path)
                else:
                    meta = mount.acorn_meta(entry.path)
                    key = entry.path.removeprefix(f"{root}.") if root else entry.path
                    files[key] = (mount.read_bytes(entry.path), (meta.load_address >> 8) & 0xFFF,
                                  meta.access)
        walk(root)
    return files


@pytest.mark.parametrize("suffix", TREES)
def test_a_zip_and_an_adfs_floppy_beside_the_disc(tmp_path, monkeypatch, suffix):
    code = z_code(5)
    blorb_filepath = tmp_path / "dejavu.zblorb"
    blorb_filepath.write_bytes(make_blorb(code, png((300, 300), 200), IFICTION))
    result = run([blorb_filepath, "-o", tmp_path / "out", "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    with DFS.from_file(tmp_path / "out.ssd") as dfs:
        picture_data = dfs.path("d.title").read_bytes()
    files = tree_files(tmp_path / f"out{suffix}")
    assert set(files) == {"CambZ._dat.dejavu", "CambZ._pic.dejavu", "CambZ._txt.dejavu"}
    assert files["CambZ._dat.dejavu"][0] == code
    assert files["CambZ._pic.dejavu"][0] == picture_data
    # Type Text and WR/R, as the release's zips have them
    assert {(filetype, access) for _, filetype, access in files.values()} == {(0xFFF, 0x13)}
    readme_lines = files["CambZ._txt.dejavu"][0].decode("ascii").splitlines()
    assert readme_lines[:3] == ["Deja Vu. Play on a Z-machine interpreter, such as CAMBZ.",
                                "By Ann Onymous, 1999.", "An Interactive Repetition"]
    assert ("Copy the directory CambZ" if suffix == ".adl" else "Unpack the zip") in readme_lines[4]
    assert "   cambz dejavu-dat" in readme_lines
    assert readme_lines[-1].endswith("save to your own, such as nfs:&.game1-dat.")
    assert not disc.readme_problems(readme_lines) and not disc.readme_too_long(readme_lines)


def test_the_adfs_floppy_is_adfs_l_with_the_disc_title(tmp_path, monkeypatch):
    story_filepath = tmp_path / "zork1.z3"
    story_filepath.write_bytes(z_code(3))
    result = run([story_filepath, "-o", tmp_path / "out.ssd", "--no-input", "--disc-title", "ZORK ONE"],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    adfs_filepath = tmp_path / "out.adl"
    assert adfs_filepath.stat().st_size == 640 * 1024
    with resolve_mount(f"{adfs_filepath}:") as resolved:
        assert resolved.filesystem == "adfs"
        assert resolved.mount.title == "ZORK ONE"


@pytest.mark.parametrize("suffix", TREES)
def test_a_split_story_is_whole_in_the_zip_and_on_the_adfs_floppy(tmp_path, monkeypatch, suffix):
    code = bytes(z_code(5, 64)) + bytes(range(256)) * 976          # 249,920 bytes
    story_filepath = tmp_path / "curses.z5"
    story_filepath.write_bytes(code)
    result = run([story_filepath, "--no-input"], monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0, result.output
    assert (tmp_path / "curses.dsd").is_file()
    files = tree_files(tmp_path / f"curses{suffix}")
    assert set(files) == {"CambZ._dat.curses", "CambZ._txt.curses"}
    assert files["CambZ._dat.curses"][0] == code


@pytest.mark.parametrize("options, left", [
    (["--no-zip"], ["out.adl", "out.ssd"]),
    (["--no-adfs"], ["out.ssd", "out.zip"]),
    (["--no-zip", "--no-adfs"], ["out.ssd"]),
])
def test_no_zip_or_no_adfs(tmp_path, monkeypatch, options, left):
    story_filepath = tmp_path / "zork1.z3"
    story_filepath.write_bytes(z_code(3))
    result = run([story_filepath, "-o", tmp_path / "out.ssd", "--no-input", *options],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert sorted(path.name for path in tmp_path.iterdir()) == left + ["zork1.z3"]


def test_no_zip_or_adfs_from_an_options_file(tmp_path, monkeypatch):
    (tmp_path / "zork1.z3").write_bytes(z_code(3))
    options_filepath = tmp_path / "game.toml"
    options_filepath.write_text('story = "zork1.z3"\nzip = false\nadfs = false\n')
    result = run(["--options", options_filepath, "-o", tmp_path / "out.ssd", "--no-input"],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert sorted(path.name for path in tmp_path.iterdir()) == ["game.toml", "out.ssd", "zork1.z3"]


@pytest.mark.parametrize("suffix", TREES)
def test_will_not_replace_a_zip_or_an_adfs_floppy_unasked(tmp_path, monkeypatch, suffix):
    story_filepath = tmp_path / "zork1.z3"
    story_filepath.write_bytes(z_code(3))
    tree_filepath = tmp_path / f"out{suffix}"
    tree_filepath.write_bytes(b"precious")
    result = run([story_filepath, "-o", tmp_path / "out.ssd", "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code != 0 and f"out{suffix} is there already: --force replaces it" in result.output
    assert tree_filepath.read_bytes() == b"precious"
    assert sorted(path.name for path in tmp_path.iterdir()) == [f"out{suffix}", "zork1.z3"]
    result = run([story_filepath, "-o", tmp_path / "out.ssd", "--no-input", "--force"],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert tree_files(tree_filepath)["CambZ._dat.zork1"][0] == z_code(3)


def test_a_big_story_is_not_put_on_a_single_sided_image(tmp_path, monkeypatch):
    story_filepath = tmp_path / "huge.z5"
    story_filepath.write_bytes(z_code(5, 250_000))
    result = run([story_filepath, "-o", tmp_path / "huge.ssd", "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code != 0 and "ends .dsd, not .ssd" in result.output
    assert list(tmp_path.iterdir()) == [story_filepath]


def test_too_big_for_both_sides_leaves_nothing(tmp_path, monkeypatch):
    story_filepath = tmp_path / "huge.z5"
    story_filepath.write_bytes(z_code(5, 420_000))
    output_filepath = tmp_path / "huge.dsd"
    result = run([story_filepath, "-o", output_filepath, "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code != 0 and "the two sides hold 798" in result.output
    assert list(tmp_path.iterdir()) == [story_filepath]


@needs_stories
def test_adventure_as_make_discs_makes_it(tmp_path, monkeypatch):
    options_filepath = root_dirpath / "games/adventure/game.toml"
    dither = tomllib.loads(options_filepath.read_text()).get("dither", "auto")
    output_filepath = tmp_path / "adventure.ssd"
    result = run(["--options", options_filepath, "-o", output_filepath,
                  "--no-input"], monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0, result.output
    assert "made 1-bit by" in result.output
    if dither != "auto":
        assert f"made 1-bit by {dither}" in result.output
    with DFS.from_file(output_filepath) as dfs:
        assert dfs.path("d.advent").read_bytes() == advent_filepath.read_bytes()
        installer_text = dfs.path("e.install").read_bytes().decode()
    assert "$ copy title-dat -to <Dir>.advent-pic -force\n" in installer_text


def test_a_blorb_headline_too_long_is_left_out(tmp_path, monkeypatch):
    blorb_filepath = tmp_path / "long.zblorb"
    blorb_filepath.write_bytes(make_blorb(z_code(5), None, IFICTION.replace(
        "An Interactive Repetition", "Again and again. " * 20)))
    output_filepath = tmp_path / "out.ssd"
    result = run([blorb_filepath, "-o", output_filepath, "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert "leaves out the Blorb's headline" in result.output
    with DFS.from_file(output_filepath) as dfs:
        assert "Again" not in dfs.path("t.readme").read_bytes().decode()


# Cropping

def test_crop_box():
    assert picture.crop_box("0,10%,100%,90%", 1000, 500) == (0, 50, 1000, 450)
    assert picture.crop_box("10, 20, 110, 220", 1000, 500) == (10, 20, 110, 220)
    for bad in ["1,2,3", "0,0,2000,10", "50,0,10,10", "a,0,10,10"]:
        with pytest.raises(ValueError):
            picture.crop_box(bad, 1000, 500)


def halves(size, split):
    """White in the first half, black in the second, split across or down."""
    image = Image.new("L", size, 0)
    image.paste(255, (0, 0, size[0] // 2, size[1]) if split == "across" else (0, 0, size[0], size[1] // 2))
    return image


@pytest.mark.parametrize("align, white", [("top", True), ("centre", True), ("bottom", False)])
def test_crop_align_tall(align, white):
    # 500 by 1000, white above: cropping to 500 by 400 keeps the top, middle or bottom
    image, _ = picture.screen_image(halves((500, 1000), "down"), "threshold", "crop", align=align)
    assert (image.getpixel((320, 2)) == 255) == white
    if align == "centre":
        assert image.getpixel((320, 250)) == 0


@pytest.mark.parametrize("align, x", [("left", 160), ("centre", 320), ("right", 480)])
def test_pad_align_wide(align, x):
    # A square picture, padded to 5 by 4, sits left, centred or right
    image, _ = picture.screen_image(Image.new("L", (400, 400), 255), "threshold", "pad", align=align)
    left, _, right, _ = image.getbbox()
    assert left <= x <= right and (right - left) == 512


def test_crop_option(tmp_path, monkeypatch):
    story_filepath, art_filepath = tmp_path / "zork1.z3", tmp_path / "art.png"
    story_filepath.write_bytes(z_code(3))
    halves((1000, 800), "down").save(art_filepath)
    output_filepath = tmp_path / "out.ssd"
    result = run([story_filepath, "--art", art_filepath, "--crop", "0,50%,100%,100%", "--preview",
                  tmp_path / "p.png", "-o", output_filepath, "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert Image.open(tmp_path / "p.png").convert("L").getbbox() is None      # only the black half
    result = run([story_filepath, "--art", art_filepath, "--crop", "0,0,5000,10", "-o", tmp_path / "x.ssd",
                  "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code != 0 and "not within the picture" in result.output


def test_preview_that_cannot_be_written(tmp_path, monkeypatch):
    blorb_filepath = tmp_path / "dejavu.zblorb"
    blorb_filepath.write_bytes(make_blorb(z_code(5), png((300, 300), 200), IFICTION))
    preview_filepath = tmp_path / "no-such-dirname" / "cover.png"
    result = run([blorb_filepath, "-o", tmp_path / "out.ssd", "--no-input", "--preview", preview_filepath],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 1
    assert "cannot write the preview" in result.output
    assert result.exception is None or isinstance(result.exception, SystemExit)


def test_save_sectors():
    # Glass: 19,642 bytes of dynamic memory, in 39 blocks of 512, and the stack
    code = bytearray(z_code(5))
    code[14:16] = (19642).to_bytes(2, "big")
    assert disc.save_sectors(bytes(code)) == -(-(39 * 512 + (0x400 + 4) * 2) // 256) == 87


def test_readme_says_to_save_elsewhere_when_the_disc_is_too_full(tmp_path, monkeypatch):
    # A story that fills most of the disc, with dynamic memory too big to save beside it
    code = bytearray(z_code(5, 180 * 1024))
    code[14:16] = (30000).to_bytes(2, "big")
    story_filepath = tmp_path / "big.z5"
    story_filepath.write_bytes(bytes(code))
    output_filepath = tmp_path / "big.ssd"
    result = run([story_filepath, "-o", output_filepath, "--no-input", "--no-art"], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert "a saved game takes" in result.output
    with DFS.from_file(output_filepath) as dfs:
        readme_text = dfs.path("t.readme").read_bytes().decode("ascii")
    assert "save on\nanother disc, such as dfs::0.big1-dat, or install the game." in readme_text


def test_preview_without_a_file_name(tmp_path, monkeypatch):
    blorb_filepath = tmp_path / "dejavu.zblorb"
    blorb_filepath.write_bytes(make_blorb(z_code(5), png((300, 300), 200), IFICTION))
    # --preview followed by another option, then the story
    result = run(["--preview", "-o", tmp_path / "out.ssd", "--no-input", blorb_filepath],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert (tmp_path / "dejavu-preview.png").exists()


def test_readme_wraps_a_long_title():
    lines = disc.readme("hhgttg", "Hitchhiker Invclues R31 S871119", disc.SAVE_NOTE)
    assert lines[:2] == ["Hitchhiker Invclues R31 S871119. Play on a Z-machine interpreter, such",
                         "as CAMBZ."]
    assert not disc.readme_problems(lines)


def test_a_readme_too_long_is_a_warning(tmp_path, monkeypatch):
    story_filepath = tmp_path / "hhgttg.z5"
    story_filepath.write_bytes(z_code(5))
    output_filepath = tmp_path / "out.ssd"
    long_about = "A gloriously absurd adventure. " * 8
    # name, title, disc title, author, year, about (too long), saves, then RETURN: keep it
    answers = (f"hhgttg\nThe Hitchhiker's Guide to the Galaxy\nHHGTTG\n"
               f"Douglas Adams and Steve Meretzky\n1987\n{long_about}\n\n\n")
    result = run([story_filepath, "-o", output_filepath], True, answers, monkeypatch)
    assert result.exit_code == 0, result.output
    assert result.output.count("About the game, shorter") == 1
    assert "will scroll off the top" in result.output
    with DFS.from_file(output_filepath) as dfs:
        readme_lines = dfs.path("t.readme").read_bytes().decode().splitlines()
    assert readme_lines[3].startswith("A gloriously absurd adventure.")
    assert len(readme_lines) > 21


def test_a_readme_too_long_is_a_warning_without_questions(tmp_path, monkeypatch):
    story_filepath = tmp_path / "hhgttg.z5"
    story_filepath.write_bytes(z_code(5))
    output_filepath = tmp_path / "out.ssd"
    result = run([story_filepath, "-o", output_filepath, "--no-input", "--about",
                  "A gloriously absurd adventure. " * 16], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert "will scroll off the top" in result.output


# --options

def write_options(dirpath, text):
    options_filepath = dirpath / "game.toml"
    options_filepath.write_text(text)
    return options_filepath


def test_options_from_a_file(tmp_path, monkeypatch):
    game_dirpath = tmp_path / "zork"
    game_dirpath.mkdir()
    (game_dirpath / "zork1.z3").write_bytes(z_code(3))
    Image.new("L", (320, 256), 255).save(game_dirpath / "zork.png")
    options_filepath = write_options(game_dirpath, """
story = "zork1.z3"
art = "zork.png"
name = "zork"
title = "ZORK I"
disc-title = "ZORK ONE"
author = "Infocom"
year = 1980
saves = false
dither = "threshold"

[catalogue]
name = "Zork I"
""")
    # From elsewhere: the files are found from the options file's folder
    result = run(["--options", options_filepath, "-o", tmp_path / "out.ssd"],
                 monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0, result.output
    assert "made 1-bit by threshold" in result.output
    with DFS.from_file(tmp_path / "out.ssd") as dfs:
        assert dfs.title == "ZORK ONE"
        assert dfs.path("d.zork").read_bytes() == z_code(3)
        assert dfs.path("d.title").exists()
        readme_lines = dfs.path("t.readme").read_bytes().decode().splitlines()
    assert readme_lines[:2] == ["ZORK I. Play on a Z-machine interpreter, such as CAMBZ.", "By Infocom, 1980."]
    assert readme_lines[-1] == "ZORK I has no save or restore."


def test_the_command_line_wins_over_the_options_file(tmp_path, monkeypatch):
    (tmp_path / "zork1.z3").write_bytes(z_code(3))
    other_filepath = tmp_path / "other.z3"
    other_filepath.write_bytes(z_code(5))
    options_filepath = write_options(tmp_path, 'story = "zork1.z3"\nname = "zork"\ntitle = "ZORK I"\n')
    result = run([other_filepath, "--options", options_filepath, "--title", "OTHER",
                  "-o", tmp_path / "out.ssd", "--no-input"], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    with DFS.from_file(tmp_path / "out.ssd") as dfs:
        assert dfs.title == "OTHER"
        assert dfs.path("d.zork").read_bytes() == z_code(5)


@pytest.mark.parametrize("text, message", [
    ('story = "zork1.z3"\nauthr = "Infocom"\n', "has authr, which is not one of the options"),
    ('story = "zork1.z3"\nno-input = true\n', "has no-input, which is not one of the options"),
    ('story = "zork1.z3\n', "cannot read"),
    ('story = "missing.z3"\n', "is not a file or a URL"),
])
def test_a_bad_options_file(tmp_path, monkeypatch, text, message):
    (tmp_path / "zork1.z3").write_bytes(z_code(3))
    options_filepath = write_options(tmp_path, text)
    result = run(["--options", options_filepath, "--no-input"], monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code != 0 and message in result.output, result.output
    assert not list(tmp_path.glob("*.ssd"))


# cambz-disc template

def test_template_beside_a_story_with_a_picture(tmp_path, monkeypatch):
    story_filepath = tmp_path / "Moonglow.z3"
    story_filepath.write_bytes(z_code(3))
    (tmp_path / "moon.jpg").write_bytes(b"not looked at")
    result = run(["template", story_filepath], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    options_filepath = tmp_path / "game.toml"
    text = options_filepath.read_text()
    data = tomllib.loads(text)
    assert data["story"] == "Moonglow.z3" and data["art"] == "moon.jpg"
    assert data["name"] == "moonglo" and data["title"] == "Moonglow" and data["saves"] is True
    assert data["catalogue"] == {"name": "Moonglow"}
    assert "author" not in data and '# author = ""' in text and '# dither = "auto"' in text
    # Again, it is not replaced unasked
    result = run(["template", story_filepath], monkeypatch=monkeypatch)
    assert result.exit_code != 0 and "--force" in result.output


def test_template_from_a_blorb_makes_a_disc(tmp_path, monkeypatch):
    game_dirpath = tmp_path / "dejavu"
    game_dirpath.mkdir()
    blorb_filepath = game_dirpath / "dejavu.zblorb"
    blorb_filepath.write_bytes(make_blorb(z_code(5), png((300, 300), 200), IFICTION))
    options_filepath = tmp_path / "options" / "dejavu.toml"
    options_filepath.parent.mkdir()
    result = run(["template", blorb_filepath, "-o", options_filepath], monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    text = options_filepath.read_text()
    data = tomllib.loads(text)
    assert data["story"] == "../dejavu/dejavu.zblorb"
    assert (data["title"], data["author"], data["year"], data["about"]) == \
        ("D\u00e9j\u00e0 Vu", "Ann Onymous", 1999, "An Interactive Repetition")
    assert "art" not in data and "the Blorb's cover is used" in text
    result = run(["--options", options_filepath, "--no-input", "-o", tmp_path / "out.ssd"],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    with DFS.from_file(tmp_path / "out.ssd") as dfs:
        assert dfs.title == "DEJA VU" and dfs.path("d.title").exists()


def test_make_works_out_a_double_sided_disc(tmp_path, monkeypatch):
    big_filepath = tmp_path / "curses.z5"
    big_filepath.write_bytes(z_code(5, 250_000))
    small_filepath = tmp_path / "zork1.z3"
    small_filepath.write_bytes(z_code(3))
    for story_filepath, double in ((big_filepath, True), (small_filepath, False)):
        options_filepath = tmp_path / f"{story_filepath.stem}.toml"
        options_filepath.write_text(f'story = "{story_filepath.name}"\n')
        assert cli.double_sided(options_filepath) is double
        # -o without .ssd or .dsd: the right one is added
        result = run(["--options", options_filepath, "--no-input", "-o", tmp_path / f"{story_filepath.stem}-1"],
                     monkeypatch=monkeypatch)
        assert result.exit_code == 0, result.output
        assert (tmp_path / f"{story_filepath.stem}-1.{'dsd' if double else 'ssd'}").is_file()
    # The template no longer asks for it
    result = run(["template", big_filepath, "-o", "-"], monkeypatch=monkeypatch)
    assert result.exit_code == 0 and "double-sided" not in result.output, result.output


def test_template_suits_the_build(tmp_path, monkeypatch):
    import sys
    sys.path.insert(0, str(root_dirpath / "tools"))
    import games
    game_dirpath = tmp_path / "zork"
    game_dirpath.mkdir()
    (game_dirpath / "zork1.z3").write_bytes(z_code(3))
    assert run(["template", game_dirpath / "zork1.z3"], monkeypatch=monkeypatch).exit_code == 0
    game = games.read_game(game_dirpath)
    assert game["name"] == "Zork1" and game["options"]["name"] == "zork1"


def test_help_names_the_commands(monkeypatch):
    result = run(["--help"], monkeypatch=monkeypatch)
    assert result.exit_code == 0 and "template" in result.output and "make" in result.output


def test_template_from_urls(tmp_path, monkeypatch):
    source_dirpath = tmp_path / "archive"
    source_dirpath.mkdir()
    (source_dirpath / "zork1.z3").write_bytes(z_code(3))
    (source_dirpath / "zork.png").write_bytes(png())
    story_url = (source_dirpath / "zork1.z3").as_uri()
    art_url = (source_dirpath / "zork.png").as_uri()
    game_dirpath = tmp_path / "zork"
    game_dirpath.mkdir()
    result = run(["template", story_url, "--art", art_url], monkeypatch=monkeypatch, cwd=game_dirpath)
    assert result.exit_code == 0, result.output
    # game.toml gives the URLs, and nothing is fetched beside it
    data = tomllib.loads((game_dirpath / "game.toml").read_text())
    assert (data["story"], data["art"], data["name"]) == (story_url, art_url, "zork1")
    assert data["catalogue"] == {"name": "Zork1"}
    assert [path.name for path in game_dirpath.iterdir()] == ["game.toml"]
    # make fetches them, from wherever it is run
    result = run(["--options", game_dirpath / "game.toml", "--no-input", "-o", tmp_path / "out.ssd"],
                 monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0, result.output
    with DFS.from_file(tmp_path / "out.ssd") as dfs:
        assert dfs.path("d.zork1").read_bytes() == z_code(3) and dfs.path("d.title").exists()


def test_make_fetches_a_url_once(tmp_path, monkeypatch):
    (tmp_path / "zork1.z3").write_bytes(z_code(3))
    story_url = (tmp_path / "zork1.z3").as_uri()
    result = run([story_url, "--no-input", "-o", tmp_path / "a.ssd", "--preview"],
                 monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0, result.output
    assert f"fetched {story_url}" in result.output
    assert (tmp_path / "zork1-preview.png").exists() is False      # no picture, no preview
    (tmp_path / "zork1.z3").unlink()
    result = run([story_url, "--no-input", "-o", tmp_path / "b.ssd"], monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code == 0 and "fetched" not in result.output, result.output
    assert (tmp_path / "a.ssd").read_bytes() == (tmp_path / "b.ssd").read_bytes()


def test_make_cannot_fetch(tmp_path, monkeypatch):
    result = run([(tmp_path / "missing.z3").as_uri(), "--no-input", "-o", tmp_path / "a.ssd"],
                 monkeypatch=monkeypatch, cwd=tmp_path)
    assert result.exit_code != 0 and "cannot fetch" in result.output, result.output
    assert not (tmp_path / "a.ssd").exists()


@pytest.mark.parametrize("make_args, message", [
    (lambda tmp_path: [(tmp_path / "missing.z3").as_uri()], "cannot fetch"),
    (lambda tmp_path: [tmp_path / "missing.z3"], "is not a file or a URL"),
    (lambda tmp_path: [tmp_path / "zork1.z3", "--art", (tmp_path / "zork1.z3").as_uri()],
     "cannot read the picture"),
])
def test_template_without_a_story_or_a_picture(tmp_path, monkeypatch, make_args, message):
    (tmp_path / "zork1.z3").write_bytes(z_code(3))
    game_dirpath = tmp_path / "zork"
    game_dirpath.mkdir()
    result = run(["template", *make_args(tmp_path)], monkeypatch=monkeypatch, cwd=game_dirpath)
    assert result.exit_code != 0 and message in result.output, result.output
    assert not (game_dirpath / "game.toml").exists() and not (tmp_path / "game.toml").exists()
    assert not list(game_dirpath.glob("downloads/*.partial"))


def test_with_options_what_is_made_goes_beside_the_options_file(tmp_path, monkeypatch):
    game_dirpath = tmp_path / "zork"
    game_dirpath.mkdir()
    (game_dirpath / "zork1.z3").write_bytes(z_code(3))
    (game_dirpath / "zork.png").write_bytes(png((50, 40), 0))
    (game_dirpath / "game.toml").write_text('story = "zork1.z3"\nart = "zork.png"\n')
    elsewhere_dirpath = tmp_path / "elsewhere"
    elsewhere_dirpath.mkdir()
    result = run(["--options", "../zork/game.toml", "--no-input", "--preview"],
                 monkeypatch=monkeypatch, cwd=elsewhere_dirpath)
    assert result.exit_code == 0, result.output
    assert sorted(path.name for path in game_dirpath.iterdir()) == [
        "game.toml", "zork.png", "zork1-preview.png", "zork1.adl", "zork1.ssd", "zork1.z3", "zork1.zip"]
    assert not any(elsewhere_dirpath.iterdir())


def test_with_options_o_still_says_where(tmp_path, monkeypatch):
    (tmp_path / "zork1.z3").write_bytes(z_code(3))
    (tmp_path / "game.toml").write_text('story = "zork1.z3"\n')
    output_dirpath = tmp_path / "out"
    output_dirpath.mkdir()
    result = run(["--options", tmp_path / "game.toml", "--no-input", "-o", output_dirpath / "zork"],
                 monkeypatch=monkeypatch)
    assert result.exit_code == 0, result.output
    assert sorted(path.name for path in output_dirpath.iterdir()) == ["zork.adl", "zork.ssd", "zork.zip"]
