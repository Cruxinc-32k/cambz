#!/bin/sh
# Make the discs in dist/ with oaknut's disc tool, which uv installs.
#
#   tools/make-discs.sh source    cambz-source.dsd: the source, on both sides,
#                                 and the title screen
#   tools/make-discs.sh test      cambz-test.dsd: build/panos/cambz-rif, the title
#                                 screen, and the test stories and their commands
#   tools/make-discs.sh games     cambz-GAME.ssd for each game, single-sided: the
#                                 program, the story, its picture as the title
#                                 (or CambZ's, if it has none), "install",
#                                 which copies it to a hard disc or file server,
#                                 and readme-txt (see "play")
#
# The title screen, build/title/title-dat, is made by tools/make-title.py, and so
# is each story's own picture, build/title/STORY-pic, from
# docs/images/stories/STORY.png if there is one. Panos's type -pic is the
# directory k on DFS, which Panos must be told: set var file$dfs:-pic "k.-".
#
# The discs are Acorn DFS, 80 tracks. The source does not fit on one side, so its
# disc is double-sided: Panos reads the sides as dfs::0 and dfs::2.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
mkdir -p dist
disc() { tools/disc.sh "$@"; }
uv run --quiet --locked python -I tools/make-title.py >/dev/null
for picture_filepath in docs/images/stories/*.png; do
    [ -e "$picture_filepath" ] || continue
    story_name=$(basename "$picture_filepath" .png)
    uv run --quiet --locked python -I tools/make-title.py "$picture_filepath" \
        --out "build/title/$story_name-pic" >/dev/null
done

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
    for name in advent catseye dejavu; do
        [ -e "build/title/$name-pic" ] && add "2.k.$name" "build/title/$name-pic"
    done
    for cmds_filepath in tests/*.cmds; do
        add "0.t.$(basename "$cmds_filepath" .cmds)" "$cmds_filepath"
    done
    ;;
games)
    # The games, as disc name, story, Panos name (at most 7 characters on DFS)
    # and disc title. With one game on a disc, its picture is the title beside
    # the program, title-dat, which needs no type of its own (CambZ's, if the
    # game has none). After *Panos:
    #     set dir dfs::0
    #     cambz advent-dat
    # There is no command file of the game's name to play it: after a game
    # run from a command file with the story's name (e.advent and d.advent),
    # Panos fails each command file with "Channel" (PORTING.md).
    play() {
        disc_name=$1 story_filepath=$2 name=$3 title=$4 save_note=$5
        image_filepath=dist/cambz-$disc_name.ssd
        picture_filepath=build/title/$(basename "$story_filepath" .z3)-pic
        [ -e "$picture_filepath" ] || picture_filepath=build/title/title-dat
        rm -f "$image_filepath"
        disc create "$image_filepath" --title "$title"
        # The installer copies the game to a hard disc or a file server. There
        # the picture goes beside the story as $name-pic, so that games can
        # share a directory; ADFS and NFS need no mapping for the type -pic.
        install_filepath=build/title/$name-install-cmd
        if [ "$picture_filepath" = build/title/title-dat ]; then
            picture_copy="$ copy dfs::0.title-dat -to <Dir> -force"
        else
            picture_copy="$ copy dfs::0.title-dat -to <Dir>.$name-pic -force"
        fi
        printf '%s\n' \
            "$ .key Dir[adfs::0.\$.games]" \
            "$ . Install $title, played with CAMBZ, from the floppy in drive 0" \
            "$ . to a hard disc or a file server:" \
            "$ .    install                         to adfs::0.\$.games" \
            "$ .    install -dir nfs::\$.games      or to another directory" \
            "$ create -dir <Dir> -force" \
            "$ copy dfs::0.cambz-rif,dfs::0.$name-dat -to <Dir> -force" \
            "$picture_copy" \
            "$ copy dfs::0.readme-txt -to <Dir>.$name-txt -force" \
            "$ .echo $title is in <Dir>. To play it: set dir <Dir>, then: cambz $name-dat" \
            > "$install_filepath"
        # The readme, readme-txt, says how to play, install and save
        readme_filepath=build/title/$name-readme-txt
        {
            printf '%s\n' \
                "$title, played with CAMBZ, on Panos and the Acorn 32016 Second Processor" \
                "" \
                "To play from this disc, in drive 0, type at the Panos prompt:" \
                "   set dir dfs::0" \
                "   cambz $name-dat" \
                "Type commands at the > prompt and press RETURN. Type quit to leave." \
                "" \
                "To install on a hard disc or a file server, and play it there:" \
                "   set dir dfs::0" \
                "   install                     to adfs::0.\$.games, or" \
                "   install -dir nfs::\$.games   to another directory" \
                "   set dir adfs::0.\$.games" \
                "   cambz $name-dat" \
                ""
            printf '%s\n' "$save_note"
            printf '%s\n' \
                "" \
                "CAMBZ is ITF 4.02, the InfoTaskForce Z-machine interpreter, ported to" \
                "Panos by Dr Robert Smallshire and Claude Opus, 2026. The game is unchanged."
        } > "$readme_filepath"
        for entry in "r.cambz build/panos/cambz-rif" "d.$name $story_filepath" \
                "d.title $picture_filepath" "e.install $install_filepath" \
                "t.readme $readme_filepath"; do
            set -- $entry
            [ -s "$2" ] || { echo "make-discs: $2 is missing or empty" >&2; exit 1; }
            disc put --meta-format none "$image_filepath::0.$1" "$2"
        done
        disc ls "$image_filepath::0" >/dev/null
        echo "made $image_filepath"
    }
    saves="To save, type save and a name ending in -dat, such as game1-dat;
restore asks for it again. Games are saved in the current directory."
    play adventure external/stories/advent.z3 advent ADVENTURE "$saves
This floppy has no room for saved games: install the game first,
or save on another disc, with a name such as dfs::1.game1-dat."
    play catseye external/stories/catseye.z3 catseye "CATS EYE" \
        "Cat's Eye is a short game, with no save or restore."
    play dejavu external/stories/dejavu.z3 dejavu "DEJA VU" "$saves"
    play moonglow external/stories/moonglow.z3 moonglo MOONGLOW "$saves"
    exit 0
    ;;
*)
    echo "make-discs: unknown disc $1" >&2; exit 1 ;;
esac
disc ls "$image_filepath::0" >/dev/null
echo "made $image_filepath"
