#!/bin/sh
# Make the discs in dist/ with oaknut's disc tool, which uv installs.
#
#   tools/make-discs.sh source    cambz-source.dsd: the source, on both sides,
#                                 and the title screen
#   tools/make-discs.sh test      cambz-test.dsd: build/panos/cambz-rif, the title
#                                 screen, and the test stories and their commands
#
# The title screen, build/title/title-dat, is made by tools/make-title.py.
#
# The discs are Acorn DFS, 80 tracks. The source does not fit on one side, so its
# disc is double-sided: Panos reads the sides as dfs::0 and dfs::2.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
mkdir -p dist
disc() { tools/disc.sh "$@"; }
uv run --quiet --locked python -I tools/make-title.py >/dev/null

# Modules on each side of the source disc, about half the source on each
side0_modules="cambz plusfns czio input czfile options"
side2_modules="message object globals init jump prop interp page print enhance vars support fns status"

case $1 in
source)
    image_filepath=dist/cambz-source.dsd
    rm -f "$image_filepath"
    disc create "$image_filepath" --title "CAMBZ SRC"
    # The Panos file name-type is t.name on a DFS disc, t standing for the type.
    add() { disc put --meta-format none "$image_filepath::$1" "$2"; }
    for module in $side0_modules; do add "0.c.$module" "src/$module.c"; done
    for module in $side2_modules; do add "2.c.$module" "src/$module.c"; done
    add 0.h.infocom src/infocom.h
    add 0.h.machine src/machine.h
    add 0.e.install panos/install.cmd
    add 0.e.build panos/build.cmd
    add 2.d.title build/title/title-dat
    ;;
test)
    # The program and the commands on side 0, the stories on side 2
    image_filepath=dist/cambz-test.dsd
    rm -f "$image_filepath"
    disc create "$image_filepath" --title "CAMBZ TEST"
    # No empty files: oaknut catalogues one in an order that leads Acorn DFS
    # to put the next file saved on top of others (PORTING.md)
    add() {
        [ -s "$2" ] || { echo "make-discs: $2 is empty" >&2; exit 1; }
        disc put --meta-format none "$image_filepath::$1" "$2"; }
    add 0.r.cambz build/panos/cambz-rif
    add 0.d.title build/title/title-dat
    stories_dirpath=external/stories
    add 2.d.advent "$stories_dirpath/advent.z3"
    add 2.d.catseye "$stories_dirpath/catseye.z3"
    add 2.d.dejavu "$stories_dirpath/dejavu.z3"
    add 2.d.czech "$stories_dirpath/czech/czech.z5"
    add 2.d.praxix "$stories_dirpath/praxix/praxix.z5"
    for cmds_filepath in tests/*.cmds; do
        add "0.t.$(basename "$cmds_filepath" .cmds)" "$cmds_filepath"
    done
    ;;
*)
    echo "make-discs: unknown disc $1" >&2; exit 1 ;;
esac
disc ls "$image_filepath::0" >/dev/null
echo "made $image_filepath"
