# Notes

History of Super Mario Sunshine (sms-pc-port) on game2pi, newest last. Moved
from archie2x/gamepi docs/notes.md on 2026-12-04.

## Native Sunshine installed (2026-11-26)

Cross-built chasem-dev/sms-pc-port at 62c83558b22fe6d131e34c421ee8961838a424ed
with native Homebrew Clang/LLD and the existing ARM64 sysroot. Sources are in
sources/sunshine; generated objects, stage and test screenshot are under
build/sunshine. Reproduce with scripts/build-sunshine.py and
scripts/install-sunshine.py; see patches/sunshine/README.md. The cross patch
limits x86 word-size flags to x86, uses native llvm-objcopy, supplies three
Clang ELF array-alias sizes and adds LLD save-state map parsing. Four parser
tests passed; the table contains 264 ranges / 4339769 writable game bytes.

User supplied ~/roms/GameCube/Super Mario Sunshine (2002)(Nintendo)(US).iso,
GMSE01 Rev 0. It is archived on the Pi as /srv/ROMs/orig/gc/Super Mario Sunshine
(USA).iso, SHA-256 67cec1634e641227a4cd51e6a0b277730cb9a1adaa867530c9e66de45373e51d
verified on both machines. Prepared all 21 HD movie overrides on the Pi with
the pinned upstream manifest, retaining original-disc audio. The native port
indexes 2376 textures using a link to the installed UHD base and verified
extras v1.1.1. Asset preparation executes Python on the Pi; no compiler does.

The native launcher is ~/.local/bin/gamepi-sunshine, configs are under
~/.config/gamepi/sunshine and assets/executable under ~/.local/share/gamepi/sunshine.
Initial settings: Vulkan, 2x internal resolution, fullscreen, 16:9, 60 fps target,
vsync. Face-button bindings use the Pro 2 printed labels. Star uses the existing
quit watcher, with the native quit prompt as confirmation; physical testing pending.

Tested AMD RADV Vulkan, SDL audio initialization, controller detection and
21 HD movie replacements on the 16 KB kernel. Timed HD run exited 0 at field
1199; build/sunshine/hd-smoke.png visually confirms the enhanced intro. The
first run timed out because the trace exit limit still waited for its default
retail-game synchronization; the successful timed test used SMS_TRACE_SYNC=+0.
No such test limits or private test card are set in the normal launcher.

The existing GameCube Sunshine entry selects Sunshine (Native), retaining
its European RVZ, media and metadata. Dolphin remains an alternate and its
European GCI save remains intact. Native saves use upstream ~/.local/share/sms-port/card-a;
no PAL-to-US/save-format conversion performed. No additional title or Ports entry.
ES-DE was reloaded after activation and returned successfully.

Sunshine shoulder mapping corrected (2026-11-26): read the live Dolphin
GCPadNew.ini and matched Z to L1, L2 to full L/stomp, R1 to soft R at 50%,
and R2 to full R/aimed spray. Disabled the upstream L1+R1 save-state combo
using a small PAD_NONE parser addition; F5/F6 remain available. User exited
the game, then the updated build and configs were installed. SHA-256 on Mac
and Pi: 23301d78e5395fd01aa567a83213995a59fcc9eaba09596b47ce415c311e8bef.
The build and existing parser tests passed; physical testing is pending.
User has a stutter reproduction to capture next; no game was restarted.

## Sunshine sun-stutter diagnosis and candidate fix (2026-11-26)

Reproduced recurring stutter whenever the camera faces the sun, including
the title scene. Captured two 8-second profiles while the original native build
was running: 97.02% and 95.37% of cycles in glvk::mapBufferRange, from
gx::prefetchPeeks. Annotation put 99.82% of that function at the scalar load
in the D32-float-to-u32 conversion loop. The readback implementation processes
a whole 854x528 depth image for the suns visibility probes. This is separate
from the earlier one-time shader/texture startup stalls.

An isolated Vulkan benchmark on the WX 4100 used memory type 5 (flags 0xe:
host visible, coherent, cached), GPU-filled a 854x528 image-sized buffer, and
measured 19.568 ms for mapped in-place conversion versus 2.399 ms for a CPU
scratch copy/convert/copy-back. Both produced the expected result.

Added patches/sunshine/readback-cpu-conversion.patch and made build-sunshine.py
apply it separately from the cross-build/input patch. A reusable CPU scratch
vector holds mapped contents for the exact same conversion math, then copies
back in bulk, flushing noncoherent memory. CPU-only temporary buffers retain
the direct path. The patched Vulkan renderer passed 94/94 existing headless
GX tests in a private cache. The 64-bit self-test needed a build-only trap
provider plus non-PIE link; those harness files are under build/sunshine.

Installed executable SHA-256 a21c30f193e0f4b637c35c1b9c209713a804f62745b661361169b635b588e48d
by atomic file replacement. Restarted into PID 6930, confirmed facing
the sun, and the process executable checksum matched. The follow-up 8-second
profile (874 samples) no longer sampled mapBufferRange/applyConversions; CPU
work was spread over normal rendering/game functions. This establishes that
the hot loop was removed, not a measured FPS result. Visual stutter feedback
is pending. Current game left running; no resolution/effect reduction made.

Confirmed the patched run no longer stutters when looking at the sun.
The sun-stutter fix is now validated by the reproduction, CPU profile and
94 passing renderer tests.

## Sunshine upstream duplicate/platform review (2026-11-26)

Before publishing, researched open and closed issues/PRs through GitHub Search
and read the relevant PR metadata, changed-file lists and issue comments.
Queries: sun, readback, depth, stutter, arm64, aarch64, Raspberry, mapped,
aarch64-linux, Pi 5, and Linux/ARM64 in sms-launcher. Raw read-only results
are saved under build/sunshine/upstream-*.json. No ticket, fork or PR created.

Relevant prior work:
- sms-pc-port#154 (merged into feat/android-arm64): Android sun slowdown;
  replaces full-buffer peeks with one-pixel shader/SSBO probes. Same visible
  symptom and related readback cost, but Android GLES rather than glvk CPU
  conversion. Must reference this history in our proposed sun report/PR.
- #305 (open against feat/android-arm64): fences Android pixel-metric counters;
  its only changed file is gx_android.cpp. Related waits, separate mechanism.
- #401 (open): exact LP64 gx_selftest missing-port_ptr32_trap link problem
  encountered locally, reported on ppc64le. Do not create a duplicate.
- #359 (open): Vulkan FPS loss when jumping onto Petey. No comments/diagnosis;
  different reproduction. No claim that our patch fixes this report.
- #234 merged native macOS ARM64 and Vulkan into main. Issue #138 has an M4 Pro
  user confirming the native build works. Android #98 is a closed, unmerged
  main-target PR with device reports and a separate Android development branch.

Current main is still 62c83558b22fe6d131e34c421ee8961838a424ed (our base).
The glvk_objects.cpp history has only #234, #262 and #285; no existing CPU
scratch-conversion fix found. Also checked the live perf/gx-readback-waits
branch at 23f1f04dc5f682f5d12f57513469b07ea77c0721: applyConversions still
converts in mapped memory. That branch reports Switch performance but does
not establish its OS/ABI in the material inspected. No explicit Pi 5/Linux
ARM64 run was confirmed in the searched issue/PR results. One Pi-5 query hit
#5, but its body/comments only discuss save import, so it is not a verified
Pi report. Search absence is not proof nobody runs that platform.

## Sunshine upstream sun-fix submission (2026-11-26)

Approved only the sun-stutter submission; ARM64/Clang and LLD require
review first, and PAD_NONE is excluded from upstream submission. Created
archie2x-upstream/sms-pc-port fork. The clean source worktree is
sources/sunshine-sun-readback, branch fix/vulkan-depth-readback; origin remains
upstream and fork is the organization remote. The working integration checkout
at sources/sunshine and its unrelated changes were retained.

Filed issue https://github.com/chasem-dev/sms-pc-port/issues/416 and opened
https://github.com/chasem-dev/sms-pc-port/pull/417. Commit
e7be1279a9a6995cc1a2d3c3e89993a4df2fd147 changes exactly glvk_impl.h and
glvk_objects.cpp (15 insertions, 1 deletion), identical to the tested files.
No co-author trailer. GitHub confirms closingIssuesReferences=[416].

The owner objected to third-person reporter phrasing. Public issue and PR now say
I confirmed the stutter was gone, in my voice; verified the issue contains
no the-reporter wording. PR validation records the benchmark, 94 renderer
checks, local portability/test-harness adaptations and related #154/#305.
GitHub CI is in progress; pin and changes checks passed at last inspection.
Other upstream submissions remain on hold.

2026-11-28: Converted the custom song Handy from PC (`_p.psarc`) to Mac
(`_m.psarc`) for the Mac-derived RS Re-ARMed build on gamepi. Used the
upstream glebb/rocksmithconvert native Swift CLI, checked out under
`sources/rocksmithconvert`; generated files stay under `build/rocksmithconvert`.
Its real-package round-trip test passed: every archive entry matches the
original after converting PC → Mac → PC. Installed
`Weird-Al-Yankovic_HandyDell_v1_m.psarc` into
`~/.local/share/gamepi/rs-rearmed/game/dlc/`; remote SHA-256 matches the
local converted file (4e1919ba8518d513924767d08f44c117b5f19194ae105d0683c43ce3695da111).
Original PC archive retained. Song discovery/playback awaits a restart or
ENUMERATE and an in-game check; no running game was stopped.

2026-11-28: Inspected the downloaded Eat It v2 PC CDLC. It already contains
Dynamic Difficulty: Lead MaxPhraseDifficulty 18, Rhythm 14, Bass 14, with
per-phrase difficulty limits. No DD regeneration needed. Converted it with
the native rocksmithconvert CLI to `Weird-Al-Yankovic_Eat-ItDell_v2_m.psarc`;
all arrangement and DD manifest metadata matches the source. Installed in
the RS Re-ARMed `game/dlc/` folder on gamepi; remote SHA-256 matches the
converted file. In-game playback remains to be checked after a restart.

2026-11-28: Eat It appeared in Rocksmith but stopped after tuning without a
fret highway. The Linux preview uses the plain translated game and did not link
the upstream native mods, including its custom-song SNG signature hook. Added
`shims/linux/rs_cdlc.c` in the rs-rearmed checkout: GNU ld/LLD
`--wrap=F_10137683d` applies the upstream rule only at the named
`sng_load_verify_ret` call site, preserving the real verifier for other calls
and the `RS_MODS_BYPASS=0` opt-out. Updated the local Linux link script to
compile and link it. Reused the existing translated archive/host objects for
the test build; no game files or saves changed. Native guard checks passed
(song-loader override, unrelated caller, disabled switch, return stack and
callee-saved register); disassembly confirms the SNG loader calls the wrapper.
Transferred the resulting binary, verified SHA-256, passed --bind-only on
the Pi, and atomically replaced its executable while Rocksmith was closed.
Confirmed Eat It plays after installing the custom-song loader hook.

Remote input: Restored the connection myself. Revisit/simplify that
setup later; this session did not change its configuration.

## Super Mario Sunshine (native port) in the game2pi layout (2026-12-02)

/srv/GAMES/Super Mario Sunshine.game: sms, assets/, tools/, LICENSE, SOURCE.txt
(chasem-dev/sms-pc-port 62c8355) copied from the owner's install; original/ = the
US disc (hard link to /srv/ROMs/orig/gc); mods/textures/GMS (UHD pack, 3.1 GB,
which the owner's native port only reached through a link into my RetroArch
Dolphin save folder) and mods/hd-cutscenes hard-linked with cp -al (no extra
space; the group/mode change on them also applies to the owner's copies);
mods/textures/extras copied; the owner's settings.txt/bindings.txt as defaults.
The launch file copies the defaults to $SAVES on first launch, sets
SMS_SETTINGS/SMS_BINDINGS there, SMS_HD_CUTSCENES, XDG_DATA_HOME=$SAVES (saves
in $SAVES/sms-port/card-a, seeded with the owner's), and runs
game2pi-quit-on-star 1 ./sms original/...iso. The port also has SMS_SAVE_DIR.
es-de-to-pegasus.py now also matches on the scraped name, which found
Sunshine's scrape under the owner's Europe .rvz entry (gc).
Sunshine quit on a single Star press: the port exits at once on SIGTERM, with
no prompt, so its launch file now uses game2pi-quit-on-star 2.
Games briefly showed a labwc title bar and border before going full screen
(Cage never draws frames). game2pi's labwc rc.xml now has a rule
identifier="*" serverDecoration="no"; GTK apps (Blueman) keep their own
client-side close button.

## Sunshine Sand Bird slowdown investigation (2026-12-03)

Reported slow gameplay in The Sand Bird Is Born in the native Sunshine
port, running as game2pi (PID 36054). Active settings were Vulkan, 2x internal
resolution, 60 fps target, VSync and UHD textures enabled. The log reports a
3440x1440 fullscreen swapchain and an 854x528 base widescreen EFB.

Initial AMD WX 4100 GPU load was 92%; all eight subsequent one-second samples
were 100%. GPU clocks were about 1196 MHz core / 1500 MHz memory (highest
listed performance states), with GPU temperature 79 C. Pi CPU temperature was
57.6 C, throttled=0x0, and about 6.4 GiB RAM was available. VRAM use was about
1.66 GiB of 4 GiB. Sunshine's DRM graphics-engine counter advanced by 5.145 s
between readings separated by roughly five seconds; Pegasus's graphics,
compute and decode counters and labwc's graphics counter did not advance.
This points to Sunshine's GPU workload rather than background frontend work.

A ten-second 99 Hz CPU profile captured 599 samples, with no lost samples:
/tmp/game2pi-sunshine-20261203.perf.data on the Pi. CPU work was distributed
across normal rendering/game functions; the earlier mapped-depth conversion
hotspot did not recur among the leading functions. This initial profile did
not measure FPS or individual GPU passes; the follow-up below measures FPS
and attributes driver waits.

Tried 4x internal resolution and reported it feels slow everywhere,
including the subsequent Delfino Plaza comparison. At 4x, internal pixel count
is four times that at 2x. "Crashed out" meant falling out of the Sand Bird
level, not an application crash. Selected Native/1x in
Sand Bird. Eight GPU samples remained at 100%, with no Pi throttling. I
was unsure whether the perceived bird speed differed from the original.

### Measured FPS and wait attribution

Briefly toggled the built-in overlay with backtick through X11, captured it,
and toggled it back off, without restarting the game. The first capture at
the user-reported 1x setting shows 40.2 FPS (40.2 shown), 24.9 ms average /
42.3 ms worst frame, 14.6 ms in peeks and 15.7 ms waiting for the render/GPU
thread. A later capture still shows Sand Bird, 41.0 FPS, 24.4 ms average,
15.6 ms in peeks and 16.0 ms waiting. The captures are ignored files under
build/sunshine/performance/. Running executable SHA-256 remains
a21c30f193e0f4b637c35c1b9c209713a804f62745b661361169b635b588e48d,
the previously tested sun-conversion build.

The kernel lacks CONFIG_UPROBE_EVENTS, so an attempted function-probe trace
installed no probes. Used existing syscall tracepoints instead. DWARF stacks
stopped within RADV; frame-pointer stacks recovered the application callers.
The final six-second trace (5.995 s between recorded events) attributes GPU
timeline-semaphore wait ioctls on render thread 36089 as follows:

| Caller | Calls | Total blocked time | Mean / p95 / maximum |
| --- | ---: | ---: | --- |
| prefetchWriteBacks -> clientWaitSync -> waitSerial | 476 | 3984.735 ms | 8.371 / 18.901 / 20.355 ms |
| presentFrame -> waitSerial | 243 | 699.691 ms | 2.879 / 5.267 / 6.795 ms |
| synchronous clientWaitSync proxy | 2 | 49.691 ms | 24.845 / 23.812 / 25.878 ms |

Other presentation/driver semaphore calls totalled about 2 ms. Data on the Pi:
/tmp/game2pi-sunshine-wait-durations-20261203.perf.data; parsed stacks and
summary under build/sunshine/performance/ locally. These are measured wait
sites, not GPU pass timings: a fence waits for earlier drawing as well as
the copy itself. In particular, the overlay's large "peeks" number is not
proof that the sun's depth conversion is responsible; the queued render
thread can already be blocked in framebuffer-copy prefetch. The remaining
question is whether avoiding those synchronization dependencies improves
throughput, or an earlier GPU pass itself dominates. A controlled diagnostic
comparison is still required before claiming a fix.

### Current upstream work checked through GitHub's API

As checked 2026-12-03, main remains 62c83558b22fe6d131e34c421ee8961838a424ed.

- PR #217, closed without merging, is the most direct candidate for the
  framebuffer-copy path: defers unfinished write-backs another frame, reduces
  destination hashing and ends completed goop-count query scopes. Its
  perf/gx-readback-waits branch is one commit ahead of its merge base and
  151 commits behind current main; do not replace the current build with
  the old branch wholesale. The GL prefetch fence wait itself remains in
  that patch, so it is not established that #217 removes this Pi bottleneck.
  https://github.com/chasem-dev/sms-pc-port/pull/217
- PR #154, merged into feat/android-arm64, replaces full-frame sun/Mario
  peek snapshots with tiny shader/SSBO probes. Related technique, but the
  implementation is Android GLES, not this desktop Vulkan adapter.
  https://github.com/chasem-dev/sms-pc-port/pull/154
- PR #403 is open and fixes excessive Vulkan query polling for issue #359.
  Its reported CPU-dominated polling signature differs from this run's
  blocking timeline waits; our first trace spent about 24.8 ms in query
  ioctls versus 4439 ms in timeline waits over six seconds.
  https://github.com/chasem-dev/sms-pc-port/pull/403
- PR #417 remains open/unmerged. Its CPU scratch-conversion fix is already
  present in the running local executable; it is not a new candidate update.
  https://github.com/chasem-dev/sms-pc-port/pull/417

No game executable, graphics preference, source checkout, or launch script
was changed in this investigation. The overlay was restored to its previous
hidden state; I made the resolution changes myself. Diagnostic output
is ignored, and nothing was staged, committed, pushed or posted upstream.

## Sunshine build fixes in the fork and native Pi validation (2026-12-03)

Requested committed fork changes instead of Gamepi applying external
patches to Sunshine, and approved keeping the existing build worktree.
The clean worktree is build/sunshine/build-fixes-src on build/linux-arm64;
the original sources/sunshine working files and their earlier modifications
are preserved. The branch was pushed to archie2x-upstream/sms-pc-port at
395a11cd5be123f9cc7898a42107a99b05283be4, with four focused build-only commits:

- 20c7c90: use CMAKE_OBJCOPY for game/Eclipse archives and honor the selected tool.
- 7580f02: retain the original 32-bit pointer-layout rationale; test
  sizeof(void*) before adding a multilib flag, fall back to the toolchain's
  default for auto, and reject unsupported explicit requests. No processor-name
  matching and no increase to the CMake 3.20 minimum.
- ff1320c: complete the array-alias bounds where the existing port patches
  introduce them, with sizeof expressions. The decompiled files are C++03,
  so the initial decltype proposal was rejected by the full build and replaced
  before committing. No extra late-applied Gamepi patch is needed.
- 395a11c: parse writable archive ranges in ELF LLD maps, including paths with
  spaces and dot-prefixed symbols that must not be mistaken for output sections.

The complete native-Homebrew Clang/LLD 22.1.4 cross-build passed with Vulkan,
recording 264 ranges covering 4,339,769 bytes. Archive rewrite checks also
passed for ELF AArch64, COFF i686/x86_64 and Mach-O arm64. GNU ld, ld64 and
ELF LLD parser tests passed.

Required independent native builds on the Pi from a fresh
GitHub clone, without any Gamepi build scripts, sysroot, copied source, patches
or wrappers. Cloned the branch and submodules directly from GitHub into
/var/tmp/sunshine-native-build.Nz05bi/sms-pc-port. Existing GCC is 14.2.0;
installed distro Clang 19.1.7 with --no-install-recommends (7 new packages,
no upgrades/removals). Pi CMake is 3.31.6. The direct commands were:

```sh
cmake -S . -B build/gcc -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER=/usr/bin/gcc -DCMAKE_CXX_COMPILER=/usr/bin/g++ \
  -DSMS_GX_BUILD_TESTS=OFF
cmake --build build/gcc --target sms --parallel 2
cmake -S . -B build/clang -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER=/usr/bin/clang -DCMAKE_CXX_COMPILER=/usr/bin/clang++ \
  -DSMS_GX_BUILD_TESTS=OFF
cmake --build build/clang --target sms --parallel 2
```

Both full builds passed with Vulkan enabled and native /usr/bin/objcopy and
GNU ld. There is no custom toolchain file, sysroot or compiler-cache launcher
in either cache. GCC's two merged game-data ranges cover 4,347,240 bytes;
Clang's cover 4,339,848 bytes. The range count differs from ELF LLD because
the GNU linker groups the writable archive sections differently.
Both executables are Linux AArch64 ELF binaries, all their shared libraries
resolve, and the fork's tools/tests/check_start.sh passed for each using its
own invalid-disc fixture. All four parser tests passed on the Pi. Git status
remained clean at the same GitHub revision after both builds and checks.
Logs are beside the fresh checkout as gcc-{configure,build}.log and
clang-{configure,build}.log. These new binaries were not gameplay-tested or
installed over the working game.

Gamepi's build-sunshine.py now pins the fork revision, accepts --source and
--build-dir, requires a clean matching checkout, and never applies external
patches. Its Mac cross-build/staging invocation passed using the worktree and
build/sunshine/build-fixes-cmake. Legacy patch files remain historical references.
The branch excludes PAD_NONE and the separate #417 performance change, which
remain outside this build-only work; the installed Pi executable is unchanged.

### Draft PR #424 CI investigation and build-testing workflow

Draft PR: https://github.com/chasem-dev/sms-pc-port/pull/424.
The owner clarified that requested builds must be available for me to run and
test before anything is pushed; compile/startup checks alone are insufficient.
No further push or MR update is authorized merely by successful automated tests.

The failing jobs in Launcher build run 47224866274 are compile-mac-port on
macos-15-intel and macos-15. Both logs show a successful x86_64 game build,
followed by `Error: Unexpected system LLVM tool: undefined` at
sms-launcher's scripts/smoke-mac-tools.js:123. The Apple Silicon job stops
during its first (Intel/Rosetta) pass, before trying its native arm64 pass.
The separate Native build macOS arm64 job passes. Linux, Windows and all
Eclipse jobs also pass. The Game build and Launcher build aggregate checks
fail because their macOS children fail, rather than separate build errors.

The consumer check reads `^SMS_OBJCOPY:[^=]*=(.+)$` from CMakeCache.txt even
though the fork now stores the selected tool as CMAKE_OBJCOPY. Reproduced
locally against the real cross-build cache: the old lookup is undefined,
while CMAKE_OBJCOPY gives /opt/homebrew/opt/llvm/bin/llvm-objcopy.
The proposed consumer fix should accept the new key and retain the old-key
lookup for released game versions. Prefer the legacy selection when it exists,
since those versions actually use it and may have a different CMAKE_OBJCOPY.
No launcher source change, push or MR edit was made during this investigation.

Eclipse here means the optional Super Mario Eclipse game-content mod, not the
IDE. Upstream's CI builds plain Sunshine and the Eclipse-enabled port; the Pi
validation above built plain Sunshine. Runnable binaries remain at
/var/tmp/sunshine-native-build.Nz05bi/sms-pc-port/build/{gcc,clang}/sms on the Pi.

### Portal 2: host.h refactor, rebase on upstream, Pi reinstall (2026-12-03)

linux-arm64 (not pushed): per-OS code moved behind runtime/host.h into
host_darwin.c / host_linux.c (63 added conditionals down to 28); rebased on
upstream main 107890d (#52 Mel, #62 synthetic focus clicks; #62's Cocoa code
needed RT_HOST_MACOS). Clone unshallowed. Checks: Mac make check (234 Python,
281 runtime), Linux VM abi-smoke (262), iOS simulator app builds and links
(no simulator runtime installed, so not run), game in the VM loads
sp_a1_intro2. Linux prep regenerated (upstream changed elfprep/gameprep).
Installed on the Pi: /srv/GAMES/Portal 2.game/portal2-native and prep/, the
previous ones kept as portal2-native.previous and prep.previous.
Build note: one platform at a time; the iOS and Linux builds together on the
16 GB Mac swapped (load ~190); alone, iOS full ~40 min, Linux full ~10 min.

## Sunshine: retain SMS_OBJCOPY for launcher compatibility (2026-12-03)

Chose to retain the upstream SMS_OBJCOPY interface rather than change
SMS Launcher's macOS checker. Restored upstream macOS discovery and Windows
selection in build/sunshine/build-fixes-src; Linux retains the build fix
`set(SMS_OBJCOPY "${CMAKE_OBJCOPY}")`. Game and Eclipse archive rewriting use
SMS_OBJCOPY again. The other three build fixes are unchanged.

The existing Linux cross-build reconfigured successfully and needed no
recompilation. Rebuilt the small macOS ARM64 and Linux AArch64 archive probes:
both renamed all four allocator symbols. The launcher's SMS_OBJCOPY cache
regex now returns /opt/homebrew/opt/llvm/bin/llvm-objcopy on macOS.
git diff --check passed. These edits are uncommitted and unpushed; the draft
PR and native Pi builds still contain published revision 395a11c. I must
have a runnable build to test before any further push.

At my request, folded the restoration into the first build-fix commit
on a new local branch, build/linux-arm64-sms-objcopy, in the existing worktree.
The resulting four commits are 06f4285 (Honor the configured objcopy on Linux),
4a145a4 (pointer-size probe), 2b41355 (array bounds), and dc5336e (LLD maps).
Verified that the final tree exactly matches the previously validated local
restoration and that range-diff reports identical patches for the last three
commits. git diff --check passed and the worktree is clean. Original local
and remote-tracking build/linux-arm64 remain at 395a11c. Nothing was pushed
or changed in the draft PR or native Pi builds.

## Sunshine plaza save-state restore alternates modes (2026-12-03)

Saved in Delfino Plaza with F5 and repeatedly restored with F6. The boat
and camera sometimes rewound and sometimes moved to different positions;
the overlay sometimes said "State loaded (position only)". Read-only inspection
found the active game2pi process at /srv/GAMES/Super Mario Sunshine.game/sms,
SHA-256 a21c30f193e0f4b637c35c1b9c209713a804f62745b661361169b635b588e48d.
It is the existing installation, not the rewritten branch's new binary.
Its embedded table contains 264 ranges and 4,339,769 bytes of game globals.

The current log is /home/game2pi/.local/state/game2pi/Super Mario Sunshine.log
(My older ~/.cache/gamepi/sunshine/game.log is not this session's log).
The state 2026-12-03 17-30-12 DELFINO PLAZA.smsstate was saved as exact. Loads
of that same file alternate between "loaded ... exactly" and "the game's
threads are not as they were; loading the position only", followed by a warp
to area 1 episode 8. The exact-load guard compares live thread signatures
against the saved THRD chunk; it is failing intermittently. Which signature
field differs has not been captured. This is distinct from absent LLD ranges.
No game, saves, runtime settings or installed binaries were modified.

## Sunshine: settle the movie worker before save/load (2026-12-03)

Continued in the existing build/sunshine/build-fixes-src worktree on local
branch fix/savestate-thread-check; the four build commits remain intact on
build/linux-arm64-sms-objcopy. Added mismatch diagnostics, then reproduced
the bug on the Pi with normal asynchronous timing, HD movies and offscreen
OpenGL. The saved priority-20 THP VideoDecodeThread was WAITING (state 4) on
FreeTextureSetQueue. On the rejected load it was READY (state 1), queue 0.
There were 12 threads both times. Host decode completion wakes the worker,
but port_irq_check cannot schedule it over the main game's priority 16.

The deterministic no-render baseline restored eight times exactly. Normally
timed no-render runs (with and without HD movies) also passed; offscreen
rendering reproduced one thread-signature fallback among nine restores.
Evidence: build/sunshine/savestate-thread-before.log; remote original at
/var/tmp/sunshine-savestate-repro/rendered-diagnostic.log.

The fix gives runnable game workers a bounded turn while settling host work,
then checks for remaining runnable workers as another busy condition. It does
not relax the signature guard or restore an incompatible snapshot. Mismatch
logs now include the saved/current thread records. Added the fork regression
tools/tests/check_savestate_threads.sh, with private temporary saves/caches,
real timing, HD-movie support and nine required exact restores. The candidate
passed all nine; evidence in build/sunshine/savestate-thread-after.log and
/var/tmp/sunshine-savestate-repro/fixed-test.log. Script syntax and diff checks
passed. Save-state fix commit: bbd066844c7d50462e0bb14da2b191c93134f8a8.

Retained the existing sun-readback optimization by cherry-picking its focused
commit onto the runtime branch (7209fbb). Reconfigured and cross-built the
committed final tree with native Mac Clang/LLD; 264 ranges, 4,339,769 bytes,
fingerprint 6ca67b29fcca835c. The final binary passed upstream's invalid-disc
startup check on the Pi and ldd resolved all libraries. Its SHA-256 is
72920f8434ff5cd4ad7fa9af8c772c6f9e4f3c0273d9e3ea70cc983bb4e07003.

At my request installed it atomically as
/srv/GAMES/Super Mario Sunshine.game/sms, preserving the original SHA a21c30f
binary as sms.before-savestate-bbd0668 and SOURCE.txt as
SOURCE.before-savestate-bbd0668.txt. Updated SOURCE.txt with the unpublished
local branch/commit and fork provenance. Permissions remain 0775; checksum
verified after replacement. No Sunshine process was running. Portal 2,
services, launch scripts, settings, assets and saves were not changed.
Confirmed the installed build's F5/F6 gameplay test works.
Old states have a different build fingerprint and intentionally load the
portable way. Nothing was pushed or changed in the draft PR.

## Sunshine native Apple Silicon build (2026-12-03)

At my request built the current bbd0668 tree natively on this Mac.
The wrapper wants a universal SDL2.framework for Rosetta; I preferred
the already installed Homebrew SDL2 2.32.10, so used direct CMake with
CMAKE_OSX_ARCHITECTURES=arm64, SMS_ARCH=64, native Homebrew Clang/Clang++
22.1.4, /usr/bin/ranlib and CMAKE_PREFIX_PATH=/opt/homebrew/opt/sdl2.
SMS_GX_BUILD_TESTS=OFF, SMS_GX_VULKAN=ON. Reused the existing extracted Vulkan
dependency source caches through links under the new build directory;
no cross-compiled objects were reused. No downloads, filesystem mounts or
source modifications were needed. Homebrew MoltenVK 1.4.1 is also installed.

The full native target completed, including the game-pointer LLVM pass,
Vulkan backend, allocator renaming, Apple map parsing and ad-hoc signing.
Executable: build/sunshine/build-fixes-src/build/macos-arm64/sms, verified
Mach-O arm64. Its SDL2 dependency points to Homebrew's dylib. Save-state
table: 317 ranges, 3,494,408 bytes; fingerprint a1dc5decd2366ea7.
The upstream invalid-disc startup check passed (expected exit 1 after disc
validation), as did codesign --verify --strict. Native memory allocations
were rebased above PAGEZERO. No full macOS gameplay test or app bundle build.
Logs: build/sunshine/native-macos-arm64-{configure,build,startup}.log.
The source worktree remains clean and nothing was pushed.

## Sunshine upstream and PR audit before resubmission (2026-12-03)

Asked to audit every local fix and related upstream work before replacing
the build PR. Fetched origin/main at a95d5a4. Its only changes after our base
62c8355 are c7f1427 and merge a95d5a4: PR #425, speech-balloon line wrapping.
Word-size selection, Linux objcopy selection, incomplete array aliases, LLD
map parsing, mapped-depth conversion and save-state worker settling therefore
remain unfixed in main. git cherry reports all six runtime-branch commits as
unmatched, and the relevant source diffs confirm that result.

Read all 340 PR records returned by the all-state API and refreshed the open
list (15 PRs), fetching every open PR head for file overlap checks. The latest
#417 head is 0f35eff825f6b57d18a1a4497e97abcb3e2fd330: original e7be127 plus
a merge from main. Both changed Vulkan files are byte-identical to the files
on our runtime branch. #417 remains open/unmerged, with no issue comments,
reviews or inline review comments returned by the API at the audit time.

Related open work:
- #409 saves/restores the game clock (TIME chunk), for timed Shines.
- #410 saves/restores Eclipse's streamed music (DTKS chunk).
- #403 reduces repeated Vulkan occlusion-query driver polling.
- #402 fixes standalone graphics self-test linking (port_ptr32_trap/non-PIE).
- #385 prevents the audio queue growing after stage loads.
- #422 changes screen/HUD layout; its CMake addition only registers a layout test.
- #305 is Android pixel-counter fencing on feat/android-arm64; its CMake
  objcopy/word-size adaptations are guarded by ANDROID and do not fix native
  Linux ARM64. No array-bounds or LLD-map fix is present there.

#409, #410, #403, #402, #385 and #422 each merge cleanly with our runtime branch
using git merge-tree, without modifying the checkout. This is source merge
compatibility, not build or gameplay validation of their combined changes.
None duplicates the worker-ready/signature fix or the four build fixes.
Earlier #331 (off-CPU audio/video) and #368 (busy-save retries) are already in
our base and still leave the priority-20 decoder ready after host completion.
Closed #217 remains unmerged (deferred EFB/goop readbacks). Correction to older
investigation notes: #154 is merged into feat/android-arm64; it is not a
desktop-main fix for the Vulkan conversion loop.

The original dirty sources/sunshine checkout is preserved. Its functional
changes are older versions of these build/readback fixes plus the uncommitted
PAD_NONE binding parser addition; the latter is outside the clean runtime
branch. The editor backup and old standalone array patch remain untracked.
No new source changes were made in this audit.

PR #424 is already closed/unmerged; its remote build/linux-arm64 branch still
exists at 395a11c. The replacement build-only branch remains local at dc5336e.
The runtime branch contains that build work, #417's conversion fix as 7209fbb,
and worker-settling fix bbd0668. No push, branch deletion or replacement PR was
performed. Cached API records are under build/sunshine/upstream*-pr-audit.json.

## Three independent Sunshine MRs published (2026-12-04)

Clarified the intended split: preserve #417, update/reopen #424 with the
build fixes if possible, otherwise replace it, and submit the worker fix on
its own. Created local fix/savestate-worker-settle from origin/main a95d5a4
and cherry-picked only bbd0668, producing bb9293fb2e77b23ba91692c5233720c07a5bd4b3.
Verified stable patch IDs match, the branch has one new commit, and only
platform/savestate/savestate.cpp, docs/SAVE-STATES.md and the regression script
change. Restored the existing combined runtime checkout afterwards.

Updated local build/linux-arm64 to dc5336e and atomically pushed both branch
updates, using an explicit force-with-lease against old 395a11c for the build
branch. Attempting to reopen #424 returned GitHub HTTP 422: "state cannot be
changed. The build/linux-arm64 branch was force-pushed or recreated." Used
My authorized fallback and created replacement build MR #426 with my
exact supplied body. Created worker-only MR #427 independently of #417/#426.

- #417: https://github.com/chasem-dev/sms-pc-port/pull/417 — unchanged existing
  Vulkan conversion fix, head 0f35eff.
- #426: https://github.com/chasem-dev/sms-pc-port/pull/426 — four build commits,
  head dc5336e, eight changed files; no worker or Vulkan-conversion changes.
- #427: https://github.com/chasem-dev/sms-pc-port/pull/427 — one worker-settling
  commit, head bb9293f, three changed files; no build or Vulkan changes.

Both new MRs are open and ready for review. Verified remote heads, commit
counts, precise file sets, #426's exact body, closed #424, and unchanged #417.
The two new MRs have disjoint changed-file sets. Combined runtime branch
fix/savestate-thread-check stays checked out and clean at bbd0668; its build
outputs and the Pi installation are unchanged. API verification records are
under build/sunshine/pr*-verified.json.

## Sand Bird: reduce peek readback regions (2026-12-04)

Follow-up: I report good gameplay in other stages, including Noki Bay at
4x and Manta Storm, while Sand Bird remains noticeably slower. A separate
audio/slow-play incident followed an accidental F7 speed change. Prepared
opt-in readback diagnostics and a private-save, 2x probe-bypass comparison.
The subsequent checks/comparisons are complete (details in runtime.md).
Diagnostic builds did not replace the installed trial. Original logs show about 900 Vulkan render
passes/frame for 1,000 draws, another lead to measure. Fence wait stacks alone
cannot distinguish slow preceding GPU draws from transfer or synchronization
cost.

Found the main remaining renderer defect: unused texture units retained EFB
attachments from copy passes, and glvk transitioned the whole sampler array,
including unused elements. Explicitly clearing unused GX texture/sampler slots
reduces about 922 render passes/frame to 13. A repeated/reverse-order 2x test
improves 20.47 -> 10.08 ms/frame, with both captured frames byte-identical in
all four runs. Probe-only bypass tests had improved only about 1 ms/frame.
The sampled Sand Bird view has no sun-depth peeks; the active peek is Mario's
color probe, one per frame, about 4.4 KiB, without synchronous misses.

Preserved the instrumentation on perf/peek-readback-regions (f9f48e6, 17a8a62).
Created perf/unused-texture-slots in the same existing worktree, based on
7d8a7e7, with focused commit 8005d1c (eight added lines, no diagnostics).
Final build passes 94 standard and 147 region graphics checks, matches baseline
2x captures exactly, and measures 92.3 FPS equivalent at 2x and 56.1 at 4x
offscreen. A separate CPU profile (922 samples) shows no leading collision
routine; per-block collision objects exist but were unchanged by the fix.
Installed the focused build for my next play-test, preserving the prior
one as sms.before-unused-textures-8005d1c and backing up SOURCE.txt. No settings,
saves, assets or launcher changes; no push or MR changes.

The owner then explicitly authorized pushing both renderer fixes and creating a
draft for me to edit. Created perf/efb-readback-and-samplers from upstream
main a95d5a4 in the same worktree and cherry-picked only the two production
commits as f5205c4 and f397913. Renderer/self-test contents match the tested
8005d1c combined build exactly. Pushed to archie2x-upstream and opened draft
https://github.com/chasem-dev/sms-pc-port/pull/428. Diagnostic instrumentation,
test linking support and other pending MRs are excluded. Existing MRs unchanged.

For the owner's 4x overlay screenshot comparison, temporarily restored the original
bbd0668 executable without both renderer changes. Verified baseline SHA-256
72920f8434ff5cd4ad7fa9af8c772c6f9e4f3c0273d9e3ea70cc983bb4e07003.
The fixed executable is preserved as sms.with-efb-fixes-8005d1c, with matching
SOURCE.with-efb-fixes-8005d1c.txt. Existing Sunshine process was left running;
the baseline applies on relaunch. Settings and saves unchanged. Await my
before screenshot, then restore the fixed build.

At my request, restored the fixed 8005d1c executable after the comparison,
verified SHA-256 a7254a692acd1a5e86c2c2fa12f29c800467cbc0a02675a913f1a1cf7b35d98c,
and restored its SOURCE.txt note. No Sunshine process running at restoration;
normal launch now uses both #428 renderer fixes. Settings/saves unchanged.

Investigated #427's red Launcher build (run 47308553111). The two cancelled
Apple Silicon launcher jobs have runner_id=0 and no steps. Annotations say
the hosted runner was not acquired after multiple attempts, with an explicit
macOS arm64 capacity notice. Summary jobs then fail on abandoned dependencies.
Native Linux/Windows/Apple Silicon and all launcher jobs that actually ran
passed. No source fix indicated; no branch edits or pushes. Our upstream
permissions are read-only, so rerunning needs an upstream maintainer.

Requested removing the source checkout/worktree under build/ and cleaning
the original Sunshine tree. Completed: sources/sunshine is now the sole Git
worktree, clean on perf/efb-readback-and-samplers at f397913. Both extra
worktrees removed. Native Mac build output preserved at
build/sunshine/native-builds/macos-arm64/sms. Source paths under build/ are now
rejected by the build helper; AGENTS.md/README/build guidance updated. Helper's
build-only pin corrected to published dc5336e. Guard, Python and diff checks pass.

All four MR branches match fork exactly. Original dirty state preserved in
the named consolidation stash. PAD_NONE is separately preserved in unpushed
77cd08f on local/pad-none-bindings. The remaining unique local work is
diagnostics f9f48e6/17a8a62 and the cherry-picked upstream #402 test helper
46e6227; combined runtime branches otherwise repeat published patches. Deleted
the redundant build/linux-arm64-sms-objcopy ref only after checking it equals
build/linux-arm64/fork. No pushes or Pi changes during cleanup.

Renamed Sunshine remotes at my request: upstream = chasem-dev/sms-pc-port;
origin = archie2x-upstream/sms-pc-port. Branch tracking updated automatically
and verified. Updated README/AGENTS; source checkout remains clean.

Asked to try the small-readback idea rather than collect more samples.
Inspected #154's Android implementation: it writes individual probes to an
SSBO. Desktop glvk only handles uniform-buffer bindings, so a direct cherry-pick
would not work. Implemented a smaller experiment using the existing Vulkan
framebuffer/readPixels operations: track each group's actual probe bounds and
capture the previous frame's bounds plus the first current probe, expanded by
16 pixels. A request outside the previous snapshot takes the existing exact
synchronous fallback. Snapshots track their own origin, width and height for
mapping/indexing. Fractional internal scales retain full snapshots because
rounding cropped source edges could change nearest sampling alignment.

Local branch perf/peek-readback-regions uses the existing worktree. Preserved
the installed baseline binary locally at
build/sunshine/performance/sms-baseline-bbd0668. Cherry-picked upstream #402's
standalone-test support as separate local commit 46e6227, then committed the
renderer experiment and its asynchronous tests as 7d8a7e737c2c130c598ea1260d3c1f5130a2cce5.
The three published MR branches were not modified. SMS_GX_PEEK_REGIONS=0 keeps
full snapshots for A/B comparisons; experimental default is regions enabled.

Closed Sunshine before GPU testing. The original Vulkan self-test passed
94/94 checks. The new --peek-regions checks exercise color and depth, stationary
and moving clusters, out-of-region fallback, the EFB edge, and 1x/2x/1.5x resize;
147/147 passed. Confirmed the stage ID from the disc's stageArc.bin: area 33,
episode 0 loads mam_ex1, whose archive contains SandBird; area 32 is mam_ex0.

Four sequential runs used the same staged binary with region mode 0,1,1,0,
offscreen Vulkan, native 1x, 16:9, UHD textures and no MSAA, deterministic VI,
audio output off, fresh private memory cards and a shared private shader cache.
The scripted input warped directly to 33,0,12 and ran through field 5200.
Analyzed the last five 120-frame timing windows per run:

| Run | Mode | Mean ms/frame | Equivalent FPS |
| --- | --- | ---: | ---: |
| 00 | Full | 23.76 | 42.09 |
| 01 | Regions | 19.20 | 52.08 |
| 02 | Regions | 19.24 | 51.98 |
| 03 | Full | 23.86 | 41.91 |

Aggregate: 23.81 -> 19.22 ms/frame, 42.00 -> 52.03 FPS equivalent, 19.28% less
frame time and 23.88% more throughput. GPU-wait timing drops from about 17.25
to 12.93 ms/frame; peek timing from about 12.33 to 9.68 ms. Timers overlap,
so these categories must not be added. Matching intervals have identical draw
and vertex counts. All eight PPM captures (fields 4800/5100 in four runs) are
byte-identical. Viewed the baseline capture to confirm Mario is on Sand Bird.
These are controlled offscreen renderer results, not a fullscreen gameplay
claim or proof every camera angle gains equally.

Logs, captures, PNG previews, benchmark script and peek-regions-summary.json
are in build/sunshine/performance/. Remote files are under
/var/tmp/sunshine-readback-20261204/. No user saves or graphics preferences
were used or changed by the automated tests.

Rebuilt the committed tree and reran both graphics suites and upstream's
invalid-disc startup check successfully. Installed the backed-up trial as
/srv/GAMES/Super Mario Sunshine.game/sms, SHA-256
196ea2542ea1cee1d25f52371f717670fb38a7817218cec5f2dd50f4f3c4b3de,
range fingerprint d29833c49663e932 (264 ranges, 4,339,769 bytes).
Previous executable: sms.before-peek-regions-7d8a7e7 (SHA 72920f8...). Previous
source note: SOURCE.before-peek-regions-7d8a7e7.txt. Updated provenance only;
launcher, settings, assets and saves are preserved. No game was running at
replacement. My normal-launch fullscreen Sand Bird test is next. Nothing
was pushed and no new MR was created for this experiment.
