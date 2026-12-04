# Super Mario Sunshine (native port)

- [ ] Confirm it starts from Pegasus as game2pi, the UHD textures and HD
      cutscenes show, Star quits, and the existing save is there.
- [ ] Check the save landed in ~/.local/share/game2pi/Super Mario Sunshine/sms-port/
      (the port honours XDG_DATA_HOME; it also has SMS_SAVE_DIR).
- [ ] mods/ is hard-linked to copies in another account (the UHD pack in its
      RetroArch Dolphin save folder); once that setup is retired those copies can go
      and nothing here changes.
- [ ] Rebuild and install (not yet run): `make build install`.
