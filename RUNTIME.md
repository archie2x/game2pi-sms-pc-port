# Runtime notes

Super Mario Sunshine on game2pi: installs, measurements and experiments.
Moved from archie2x/gamepi docs/runtime.md on 2026-12-04.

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

### Rocksmith custom songs on the Linux preview

The Pi port uses the Mac game's DLC format (`*_m.psarc`) in
`~/.local/share/gamepi/rs-rearmed/game/dlc/`. Convert PC archives with
rocksmithconvert; renaming `_p` to `_m` does not convert chart encryption.
Restart Rocksmith after adding a song. The current Linux build includes the
upstream song-loader signature rule through `shims/linux/rs_cdlc.c` in
the rs-rearmed source checkout, linked with `--wrap=F_10137683d`.
Other signature callers retain the original verifier; `RS_MODS_BYPASS=0`
disables the custom-song rule. Eat It v2 already includes DD in all three
instrument arrangements; its Mac conversion preserves it.

## Sunshine GPU load investigation, 2026-12-03

The game2pi native Sunshine port felt slow in The Sand Bird Is Born at 2x
internal resolution with a 60 fps target, UHD textures and Vulkan, presenting
to a 3440x1440 fullscreen swapchain. Eight consecutive samples showed 100%
WX 4100 GPU load at its highest listed clock states. Per-process DRM counters
attributed the active graphics work to Sunshine; Pegasus and labwc counters
were unchanged. Pi throttling was zero, memory was available, and VRAM use
was below capacity. A short CPU profile did not reproduce the previously
fixed mapped-depth conversion hotspot.

Reported 4x feels slow everywhere. This renders four times as many
internal pixels as 2x. At my subsequent Native/1x setting, the built-in
overlay measured about 40-41 FPS in Sand Bird, 24.4-24.9 ms average frames,
and roughly 15-16 ms in peeks/render-thread waits. The overlay was briefly
shown for capture and then hidden again.

A six-second syscall timing trace with frame-pointer stacks narrowed the
wait sites: about 3.985 s in prefetchWriteBacks -> clientWaitSync -> waitSerial,
plus 0.700 s in presentation's waitSerial. A fence also waits for earlier
GPU drawing: this locates synchronization stalls but does not yet identify
the costly GPU pass or prove the copy transfer itself costs that time.
The overlay's "peeks" category can include waiting on this queued work.

Upstream main still matches the installed base revision. Closed, unmerged
PR #217 (perf/gx-readback-waits) is a candidate for deferred copy write-backs;
Android PR #154 has related tiny-pixel probes for sun/Mario peeks, but needs
adaptation for desktop Vulkan. Open PR #403 fixes a different query-polling
CPU hotspot. Open PR #417's earlier CPU-conversion fix is already installed.
No candidate change has been built or tested here. See the dated investigation
in notes.md for measurements, source links and remaining tests. The running
game, executable, launch configuration and graphics preferences were preserved.

## Sunshine fork build validation, 2026-12-03

Build fixes are committed on archie2x-upstream/sms-pc-port's build/linux-arm64
branch, revision 395a11cd5be123f9cc7898a42107a99b05283be4. CMake still requires
3.20. The code tests pointer size before selecting multilib flags, uses
CMAKE_OBJCOPY consistently, provides complete alias bounds in the existing
C++03 declarations, and supports ELF LLD save-state maps.

A fresh GitHub clone and submodule checkout on the Pi at
/var/tmp/sunshine-native-build.Nz05bi/sms-pc-port built directly with CMake
3.31.6 and both distro GCC 14.2.0 and Clang 19.1.7. Both full builds include
Vulkan, use native GNU ld/objcopy, and use no Gamepi script, custom sysroot,
toolchain file, compiler wrapper or source modification. Both passed the
upstream invalid-disc startup check; parser tests passed and shared libraries
resolved. The source tree stayed clean. Clang was installed as a distro package
with seven new packages and no upgrades/removals.

The Mac cross-build also passed. Gamepi's builder now selects the committed
fork revision without applying patches; its --source/--build-dir options allow
the existing build worktree. See patches/sunshine/README.md and the dated notes
for reproduction commands and counts. This branch contains build fixes only;
the new binaries have not replaced the installed game or been gameplay-tested.

Local follow-up: restored SMS_OBJCOPY in the build-fixes worktree at my
request, preserving the macOS cache entry used by SMS Launcher's CI checker.
Linux assigns it from CMAKE_OBJCOPY. The Linux cross-build reconfigured and
passed; small macOS ARM64 and Linux AArch64 archive builds verified allocator
renaming, and the launcher's cache lookup finds the LLVM tool again. This
follow-up is uncommitted and unpushed; revision 395a11c and the Pi builds above
remain unchanged.

The follow-up is now folded into the first commit on the local branch
build/linux-arm64-sms-objcopy, checked out in build/sunshine/build-fixes-src.
Its four commits end at dc5336e; the first is 06f4285, "Honor the configured
objcopy on Linux". The final source tree matches the validated restoration,
and range-diff confirms the other three commits have unchanged patches.
The worktree is clean. Original branch build/linux-arm64, its remote branch,
the draft PR and the Pi builds remain at 395a11c. Nothing was pushed.

Plaza save-state test: Observed the boat/camera sometimes rewinding and
sometimes restarting differently. The active installed executable remains
/srv/GAMES/Super Mario Sunshine.game/sms (SHA-256 a21c30f193e0f4b637c35c1b9c209713a804f62745b661361169b635b588e48d),
with 264 embedded game-data ranges covering 4,339,769 bytes. The active
game2pi user's log shows one newly created exact state repeatedly loading
exactly or falling back with "the game's threads are not as they were".
This identifies a separate thread-signature compatibility issue, rather than
missing map ranges. The rewritten build branch has not been deployed or
gameplay-tested by this run. No running game or configuration was changed.

Sunshine save-state worker fix installed for my testing (2026-12-03):
local branch fix/savestate-thread-check in build/sunshine/build-fixes-src now
ends at bbd066844c7d50462e0bb14da2b191c93134f8a8. The offscreen plaza
reproduction identified the priority-20 THP decoder READY with no queue at a
failed restore, versus WAITING on FreeTextureSetQueue in the saved signature.
The busy check now gives runnable workers a bounded turn and settles further
host work; it retains the thread compatibility guard. Before: one fallback
among nine loads. After: all nine asynchronous restores exact, with HD movies
and private temporary saves/caches. A regression script is in the fork.

The runtime branch also retains the previously installed Vulkan CPU readback
optimization as its own commit, 7209fbb. Mac cross-build and the final binary's
Pi startup check passed; shared libraries resolve. Installed only sms and its
SOURCE.txt provenance in /srv/GAMES/Super Mario Sunshine.game. SHA-256:
72920f8434ff5cd4ad7fa9af8c772c6f9e4f3c0273d9e3ea70cc983bb4e07003.
The previous executable is sms.before-savestate-bbd0668; its source note is
SOURCE.before-savestate-bbd0668.txt. No game was running at replacement, and
Portal 2, session services, configurations, assets and saves were untouched.
Confirmed the F5/F6 gameplay test works in the installed build.
Old builds' states intentionally load portably. Nothing was pushed.

Native macOS ARM64 validation: bbd0668 also builds as a Mach-O arm64
executable at build/sunshine/build-fixes-src/build/macos-arm64/sms. Used
Homebrew Clang 22.1.4 and the installed Homebrew SDL2 2.32.10 through ordinary
CMake package discovery; Vulkan support is compiled in. The native address
rebasing plugin built successfully. Upstream's invalid-disc startup check
and codesign --verify --strict passed. No macOS gameplay test was performed.
The source worktree remains clean; no changes were pushed.

Upstream audit before replacing PR #424: fetched main a95d5a4 and inspected
all 15 currently open PR heads. Since our base 62c8355, main adds only #425's
speech-balloon fix. All four local build fixes remain absent. The current
runtime branch's two Vulkan conversion files exactly match latest open
PR #417 (0f35eff, which merged main into the original fix). Our worker-settling
fix has no matching open PR. Open #409 restores save-state clock time and #410
restores Eclipse's streamed music; neither settles ready decoder workers.
Both merge cleanly with our runtime branch in Git, but were not installed or
runtime-tested together. #403 is a separate Vulkan query-polling optimization;
#402 supplies the standalone graphics-test trap/link fix. #305's word-size and
objcopy adaptations apply to Android, not native Linux ARM64. #154 was merged
into feat/android-arm64, not desktop main. #424 is closed unmerged; remote
build/linux-arm64 still points at 395a11c. No replacement MR, branch deletion
or push was performed during this audit.

MR publication after my explicit scope correction (2026-12-04): three
independent submissions now exist. Existing #417 is unchanged. Force-updated
fork build/linux-arm64 from 395a11c to dc5336e with only the four build commits.
GitHub refused to reopen #424 because its head branch had been force-pushed,
so replacement #426 uses my exact supplied text. New #427 contains only
worker-settling commit bb9293f on upstream main a95d5a4, identical in patch to
the tested bbd0668; neither build fixes nor #417 are in that branch. #426 and
#427 are open, ready for review. Verified their published heads, commit counts
(four and one), file sets and the unchanged #417 head. #424 remains closed.
The existing combined runtime checkout and installed binary were preserved.

## Sand Bird readback-region experiment, 2026-12-04

Authorized an experiment and closed Sunshine for isolated GPU checks.
The Android #154 SSBO point-probe path is unsupported by the desktop Vulkan
adapter. Instead, local branch perf/peek-readback-regions crops each group's
peek snapshot around the previous frame's requested pixels, with a margin.
Requests outside the captured region retain the synchronous fallback.
Fractional scales retain full snapshots to preserve nearest-sampling phase.

Four interleaved offscreen Vulkan runs warped directly to Sand Bird (area 33,
episode 0), at 1x, widescreen, with UHD textures, deterministic input and private
saves/caches. Over each run's last five 120-frame timing windows, full snapshots
averaged 23.81 ms/frame (42.0 FPS equivalent); regions averaged 19.22 ms (52.0
FPS): 24% more throughput. Both captures in every run were byte-identical.
The existing 94 Vulkan checks and 147 new asynchronous color/depth checks pass.

Installed the trial from local commit 7d8a7e7, retaining the prior build as
/srv/GAMES/Super Mario Sunshine.game/sms.before-peek-regions-7d8a7e7 and backing
up SOURCE.txt. New SHA-256:
196ea2542ea1cee1d25f52371f717670fb38a7817218cec5f2dd50f4f3c4b3de.
The final startup check passed. Integer-scale regions are enabled by default
in this experimental build; SMS_GX_PEEK_REGIONS=0 selects full snapshots.
Settings, saves, assets and launcher are unchanged. Fullscreen gameplay testing
is pending. No experimental changes were pushed; #417/#426/#427 are unchanged.

I report the trial plays well in several stages, including
Noki Bay at 4x and Manta Storm; Sand Bird remains the only noticeably slow
stage reported. An accidental F7 speed setting explained a separate bout of
slow play and audio glitches. These are qualitative gameplay observations,
not frame-time measurements.

Prepared a further local diagnostic build and
build/sunshine/performance/diagnose-sand-bird.py for a controlled 2x comparison.
Opt-in counters separate color/depth snapshot bytes, hits, synchronous misses
and CPU elapsed time. Temporary switches can bypass either probe type or both;
they change visual results and are diagnostic only. Diagnostic commits
f9f48e6 and 17a8a62 remain on perf/peek-readback-regions and were not installed.
The existing Sand Bird logs also show roughly 900 render passes for 1,000 draws
per frame. CPU fence wait times do not attribute GPU execution cost, so the
wait location alone did not establish the remaining bottleneck.

## Sand Bird: unused Vulkan sampler slots, 2026-12-04

After I closed Sunshine, eight paired/reverse-order offscreen runs at 2x
isolated the probe costs. In the measured view the sun issues no depth peeks;
Mario issues one color peek per frame, about 4.4 KiB, entirely from the prior
snapshot (no synchronous fallback). Normal runs average 20.89 ms/frame, skipping
depth 20.87 ms, skipping color 19.97 ms, and skipping both 20.06 ms. A roughly
10 ms CPU wait inside the peek is mostly queued GPU work, not transfer cost.

Render-pass attribution finds about 913 sampling-image barriers per frame.
GX copy passes leave EFB attachments on texture units. The shared renderer
binds only units used by the current TEV/indirect stages, but glvk prepares the
whole sampler array, including unused units still holding those attachments.
They are consequently transitioned from attachment to sampling and back almost
every draw. Clearing unused texture/sampler units reduces about 922 render
passes/frame to 13 (sampling-related breaks about 913 to 4).

A four-run 2x comparison, unchanged/cleared/cleared/unchanged, averages
20.47 -> 10.08 ms/frame (48.85 -> 99.21 FPS equivalent). Both captured frames
are byte-identical in all four runs. The focused, diagnostic-free commit
8005d1c on perf/unused-texture-slots adds eight lines in gx_render.cpp on top
of installed trial 7d8a7e7. It leaves collision calculations unchanged. Its
own final runs measure 10.84 ms/frame at 2x (92.3 FPS) and 17.84 ms at 4x
(56.1 FPS), both offscreen and uncapped. Final 2x captures also match the
unchanged baseline byte-for-byte. Both graphics suites pass: 94 standard and
147 asynchronous-region checks. These numbers do not establish fullscreen FPS.

A separate six-second CPU profile of the fixed build captures 922 cpu-clock
samples, none lost. Collision routines are not leading self-time entries:
addCheckDataToGrid is about 0.76%, setGroundCollision about 0.33%. These are
individual sampled functions, not a complete accounting of collision cost;
game-thread stack switching also limits call-stack interpretation. The source
does create per-block collision objects, but this renderer fix removes most
of the observed delay without changing that design. Pi throttled=0x0, 55.4 C.

Installed 8005d1c as the next backed-up trial, SHA-256
a7254a692acd1a5e86c2c2fa12f29c800467cbc0a02675a913f1a1cf7b35d98c.
Previous executable: /srv/GAMES/Super Mario Sunshine.game/sms.before-unused-textures-8005d1c;
SOURCE.txt also backed up. Settings, saves, game assets and launcher unchanged.
No game left running. Await my normal-launcher gameplay test before any
push. The three published MRs remain unchanged. Local evidence is under
build/sunshine/performance/sand-bird-{peek-diagnostics,pass-diagnostics,fixed-validation}.tar
and sand-bird-pass-summary.json; remote tests use private /var/tmp directories.

At my explicit request, pushed these two renderer changes and opened
draft MR #428: https://github.com/chasem-dev/sms-pc-port/pull/428.
The review branch perf/efb-readback-and-samplers is based on upstream a95d5a4,
with only f5205c4 (peek regions) and f397913 (unused slots). Its renderer and
self-test files match installed/tested 8005d1c exactly. It excludes the local
diagnostics, #402 test-link support, and changes from #417/#426/#427. I will
edit the draft text. The existing worktree now has this review branch checked
out; the combined test branches and installed executable are retained.

Captured a 4x overlay screenshot and requested a temporary baseline for
a before comparison. Restored verified bbd0668 (SHA-256 72920f8434ff5cd4ad7fa9af8c772c6f9e4f3c0273d9e3ea70cc983bb4e07003)
from sms.before-peek-regions-7d8a7e7. It retains #417/build/save-state fixes but
has neither #428 renderer change. Preserved the fixed executable as
sms.with-efb-fixes-8005d1c and its SOURCE.txt as
SOURCE.with-efb-fixes-8005d1c.txt. Sunshine was running during the atomic disk
swap: the running process keeps the fixed binary until I quit/relaunches.
Settings, saves, launcher and current process were not changed. Restore the
fixed build after I finish the before screenshot.

Requested restoring the fixed version after the comparison. Restored
sms.with-efb-fixes-8005d1c and its source note; installed SHA-256 verified as
a7254a692acd1a5e86c2c2fa12f29c800467cbc0a02675a913f1a1cf7b35d98c.
No Sunshine process was running. Both #428 renderer changes are active on
the next normal launch; settings and saves unchanged, baseline retained.

## Sunshine checkout consolidation, 2026-12-04

At my request, consolidated source work into the single checkout
$HOME/src/personal/rpi/gamepi/sources/sunshine, now clean on
perf/efb-readback-and-samplers (f397913, draft #428). Removed the linked
build/sunshine/build-fixes-src and sources/sunshine-sun-readback worktrees.
All four MR branches now exactly match the current fork refs: build/linux-arm64,
fix/vulkan-depth-readback, fix/savestate-worker-settle, and
perf/efb-readback-and-samplers. Removed the redundant
build/linux-arm64-sms-objcopy branch after verifying its commit equals the
retained/published build/linux-arm64 branch.

Preserved the original six-file/two-untracked-file scratch state in the named
stash "Original Sunshine scratch checkout before consolidation 2026-12-04".
The only unique controller change is also a focused, unpushed local commit:
77cd08f on local/pad-none-bindings. Local branches still preserve diagnostic
commits f9f48e6/17a8a62 and upstream #402's cherry-picked test helper 46e6227.
Other commits unique by SHA to the combined runtime branches have identical
patches already published in the fork; they are not additional pending fixes.
No local-only work was pushed by this cleanup.

Preserved the native Mac output by moving the former worktree's build/
directory to build/sunshine/native-builds; executable is now
build/sunshine/native-builds/macos-arm64/sms (SHA-256
d2e16f457bb4cb80daed88b873d27fda92fa6d31ffc891add2a074906ff802ad).
Existing generated CMake outputs can contain historical source paths; future
builds should configure against sources/sunshine, not recreate an old worktree.
There are no Git checkouts left under build/sunshine.

Updated AGENTS.md and build documentation to require the one Mac checkout.
The build helper now rejects a source location under build/, and its pinned
build-only revision is the published dc5336e (#426), replacing obsolete
395a11c. Verified the source-location guard exits before creating a directory;
Python compilation and diff checks pass. No game build, Pi/runtime change, or
push was performed for this cleanup. The wider Gamepi working tree retains
the unrelated work from other tasks.

Requested conventional remote names: renamed origin to upstream
(chasem-dev/sms-pc-port), then fork to origin (archie2x-upstream/sms-pc-port).
Git updated remote refs and branch tracking. Main tracks upstream/main; the
four MR branches track origin. Verified URLs and clean source status. Earlier
entries using the name fork describe the former remote name.
