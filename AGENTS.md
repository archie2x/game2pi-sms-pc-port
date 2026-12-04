# game2pi-sms-pc-port

Builds Super Mario Sunshine for game2pi, a Raspberry Pi 5 (8 GB, Raspberry Pi
OS, arm64, 4 KB pages, AMD RX 460 over PCIe, RADV Vulkan) running Pegasus.
The game is chasem-dev/sms-pc-port, a native PC port that reads the original
disc. Nothing is emulated.

## State (2026-12-04)

- Installed on the Pi and played. The installed build is the 8005d1c trial
  (renderer fixes from PR #428 included). game2pi has the same files plus 2
  upstream commits and the PAD_NONE fix. It hasn't been built or installed yet.
- `source/` is a submodule pointing to archie2x-upstream/sms-pc-port, branch
  game2pi. Upstream is chasem-dev/sms-pc-port.
- Our open PRs upstream, one topic branch each:
  - #426 build/linux-arm64 (replaces closed #424)
  - #417 fix/vulkan-depth-readback (issue #416, sun stutter)
  - #427 fix/savestate-worker-settle
  - #428 perf/efb-readback-and-samplers (Sand Bird slowdown)
- game2pi also merges upstream PR #402 (runlevel5, standalone GX tests on
  64-bit hosts) and the PAD_NONE binding fix (77cd08f, not proposed upstream).
- perf/peek-readback-regions is a local-only branch with the opt-in EFB peek
  diagnostics (f9f48e6, 17a8a62). Not in game2pi.

## Next

- `make build` and `make install`, then a play test (Sand Bird).
- Watch the four PRs. Never force-push or recreate a PR branch: GitHub then
  refuses to reopen the PR (that's how #424 was lost).

## Build and install

- `make build` cross-builds whatever source/ has checked out (it must be clean)
  with Homebrew Clang/LLD, into build/cmake, and stages it in build/stage.
  Needs GAME2PI_TOOLCHAIN in ~/.config/game2pi/local.mk: the CMake toolchain
  file in the gamepi repo (toolchain/cmake/aarch64-linux-gnu.cmake).
- `make install` copies build/stage and titles/super-mario-sunshine into
  `/srv/GAMES/Super Mario Sunshine.game` on PI_HOST. The previous sms and
  SOURCE.txt are kept as *.previous. The disc (original/), texture packs and HD
  cutscenes (mods/) and saves are not touched.
- The launcher is titles/super-mario-sunshine/launch.sh. It's installed as
  `Super Mario Sunshine.game`, and game2pi-launcher (gamepi repo) runs it.
- Native Pi checks of a PR branch use a fresh GitHub clone and plain CMake with
  the Pi's GCC and Clang. Don't use this repo's scripts for that (see NOTES.md,
  "build fixes in the fork and native Pi validation").
- build/old-gamepi/ has the old gamepi helper scripts, patches and build
  output (logs, benchmarks, baselines). Reference only.

## Rules

- No patches. Source changes are commits on a topic branch of the fork, merged
  into game2pi.
- I test a build before fixes for it are pushed.
- No private information in the repo.
- Commit messages: plain English, short, no Co-Authored-By lines.
- History goes in NOTES.md (newest last). Measurements and installs are in RUNTIME.md.
