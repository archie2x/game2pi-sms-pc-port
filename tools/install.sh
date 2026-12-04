#!/bin/sh
# install.sh: copy build/stage and the title files into the title folder on the
# Pi. Game data (original/, mods/) and the user's saves are not touched.
# Settings from ~/.config/game2pi/local.mk (or $GAME2PI_CONFIG): PI_HOST.
set -eu
cd "$(dirname "$0")/.."
cfg=${GAME2PI_CONFIG:-$HOME/.config/game2pi/local.mk}
[ -f "$cfg" ] && . "$cfg"
host=${PI_HOST:-game2pi}
dest="/srv/GAMES/Super Mario Sunshine.game"
title=titles/super-mario-sunshine
[ -f build/stage/sms ] || { echo "install.sh: nothing staged; run make build first" >&2; exit 1; }
if ssh "$host" pgrep -x sms >/dev/null; then
    echo "install.sh: sms is running on $host; quit it first" >&2; exit 1
fi
ssh "$host" "cd '$dest' && cp -p sms sms.previous && cp -p SOURCE.txt SOURCE.previous.txt"
# rsync renames each file into place, so sms is never half-written.
# -s keeps the spaces in the remote path.
rsync -s -rlt --chmod=Dg+s,ug+rwx,o+rx,Fug+rw,o+r build/stage/ "$host:$dest/"
rsync -s -lt --chmod=ug+rw,o+r "$title/launch.sh" "$host:$dest/Super Mario Sunshine.game"
rsync -s -lt --chmod=ug+rw,o+r "$title/TODO.md" "$title/settings.txt" "$title/bindings.txt" "$host:$dest/"
ssh "$host" "cd '$dest' && sha256sum sms | cut -c1-8 && tail -1 SOURCE.txt"
