#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# A stand-in for an extension, for automation/tests/extensions_run.dl: it
# speaks the folder protocol of the automation API with the shell alone.
# Its last argument is the command: draw (two walls in one edit group, a
# message, commit), crash (a wall in an open group, then an error) or hang
# (a wall in an open group, then no end).
api="$OPEN_BIM_STUDIO_API_FOLDER"
ask() {
    id=$1
    shift
    {
        echo "$id"
        for argument in "$@"; do echo "$argument"; done
    } > "$api/request.tmp"
    mv "$api/request.tmp" "$api/request"
    waited=0
    while [ ! -f "$api/response" ]; do
        sleep 0.01
        waited=$((waited + 1))
        if [ "$waited" -gt 3000 ]; then exit 9; fi
    done
    rm -f "$api/response"
}
for last in "$@"; do :; done
case "$last" in
    draw)
        ask 1 begin "Fake walls"
        ask 2 wall 0 0 5 0
        ask 3 wall 0 0 0 4
        ask 4 message "Fake: 2 walls"
        ask 5 commit
        ;;
    crash)
        ask 1 begin "Half done"
        ask 2 wall 0 0 7 0
        echo "boom: something broke" >&2
        exit 3
        ;;
    hang)
        ask 1 begin "Stuck"
        ask 2 wall 0 0 9 0
        sleep 30
        ;;
    *)
        echo "unknown command $last" >&2
        exit 2
        ;;
esac
