"""Make CambZ's title screen: a compressed stream of VDU codes that draws it.

    uv run python -I tools/make-title.py [PICTURE] [--out FILE] [--preview FILE.png]

The picture (default docs/images/CambZ Punting Beneath King's College.png)
should be about 1.25 times as wide as it is high. It is made black and white
by threshold, for pictures drawn in black and white, as CambZ's are. How, and
the file's form, are in tools/cambz_disc/picture.py, which cambz-disc uses
for a game's picture. It is written to build/title/title-dat, or with --out to
another file, such as a story's own picture; with --preview the picture is
also written as the screen shows it, each row doubled, to look at.
"""
import pathlib, sys
from PIL import Image
from cambz_disc import picture

root_dirpath = pathlib.Path(__file__).resolve().parent.parent


def main(argv):
    preview_filepath = None
    out_filepath = root_dirpath / "build/title/title-dat"
    if "--out" in argv:
        i = argv.index("--out")
        out_filepath = pathlib.Path(argv[i + 1]).resolve()
        del argv[i:i + 2]
    if "--preview" in argv:
        i = argv.index("--preview")
        preview_filepath = argv[i + 1]
        del argv[i:i + 2]
    picture_filepath = argv[0] if argv else root_dirpath / "docs/images/CambZ Punting Beneath King's College.png"
    image, _ = picture.screen_image(Image.open(picture_filepath), "threshold", "stretch")
    data, codes, packed = picture.title_file(image)
    out_filepath.parent.mkdir(parents=True, exist_ok=True)
    out_filepath.write_bytes(data)
    if preview_filepath:
        picture.preview(image).save(preview_filepath)
    print(f"made {out_filepath}: {codes} bytes of VDU codes in {packed}")


if __name__ == "__main__":
    main(sys.argv[1:])
