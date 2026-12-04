# Super Mario Sunshine: sms, a native ARM64 PC port (chasem-dev/sms-pc-port,
# see SOURCE.txt), not emulated. It reads the game from the disc in original/.
# Run by game2pi-launcher from inside this folder.
#
#   sms, assets/, tools/    the port
#   original/               Super Mario Sunshine (USA) disc, read every launch
#   mods/textures/GMS/      UHD Texture Pack v2.1.1 (qashto, razius)
#   mods/textures/extras/   HD texture extras (texture-extras.json)
#   mods/hd-cutscenes/      HD cutscenes
#   settings.txt, bindings.txt   default game settings and controls
#
# The user's own settings and controls live in $SAVES (copied from the defaults
# here on first launch); saves go to $SAVES/sms-port, the cache to ~/.cache.
# Star twice quits: the port exits at once on the quit request (no prompt).
for file in settings.txt bindings.txt; do
    [ -f "$SAVES/$file" ] || cp "$file" "$SAVES/$file"
done
export SMS_SETTINGS="$SAVES/settings.txt" SMS_BINDINGS="$SAVES/bindings.txt"
export SMS_HD_CUTSCENES="$PWD/mods/hd-cutscenes"
export XDG_DATA_HOME="$SAVES"
exec game2pi-quit-on-star 2 ./sms "original/Super Mario Sunshine (USA).iso"
