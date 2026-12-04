#!/usr/bin/env python3
"""Cross-build source/ (the checked-out commit, normally game2pi) for the Pi
on the Mac with Homebrew Clang/LLD, and stage it in build/stage.

Needs GAME2PI_TOOLCHAIN: the CMake toolchain file for the Pi's sysroot (gamepi
repo, toolchain/cmake/aarch64-linux-gnu.cmake). Read from the environment or
~/.config/game2pi/local.mk."""
import argparse, os, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source"
BUILD = ROOT / "build"
STAGE = BUILD / "stage"
LLVM = Path("/opt/homebrew/opt/llvm/bin")

def local_setting(name):
    if os.environ.get(name):
        return os.environ[name]
    config = Path(os.environ.get("GAME2PI_CONFIG", Path.home() / ".config/game2pi/local.mk"))
    if config.exists():
        for line in config.read_text().splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name:
                return value.strip()
    return None

def run(*command):
    print("Running:", " ".join(map(str, command)), flush=True)
    subprocess.run(list(map(str, command)), check=True)

def git(*args):
    return subprocess.check_output(["git", "-C", str(SOURCE), *args], text=True).strip()

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--jobs", type=int, default=6)
args = parser.parse_args()
toolchain = local_setting("GAME2PI_TOOLCHAIN")
if not toolchain or not Path(toolchain).is_file():
    parser.error("set GAME2PI_TOOLCHAIN to the Pi's CMake toolchain file (see --help)")
if git("status", "--porcelain", "--untracked-files=no"):
    parser.error("source/ has uncommitted changes; commit them on a branch first")
head, branch = git("rev-parse", "HEAD"), git("rev-parse", "--abbrev-ref", "HEAD")

run("git", "-C", SOURCE, "submodule", "update", "--init", "--recursive", "--depth", "1")
run("python3", SOURCE / "tools/tests/test_savestate_ranges.py")
run("cmake", "-S", SOURCE, "-B", BUILD / "cmake", "-G", "Ninja",
    f"-DCMAKE_TOOLCHAIN_FILE={toolchain}", f"-DCMAKE_OBJCOPY={LLVM}/llvm-objcopy",
    "-DCMAKE_BUILD_TYPE=Release", "-DSMS_ARCH=64", "-DSMS_GX_BUILD_TESTS=OFF")
run("cmake", "--build", BUILD / "cmake", "--target", "sms", "--parallel", args.jobs)
# CMake's post-link step only runs when sms is relinked, so run it every time.
run("python3", SOURCE / "tools/savestate_ranges.py", "--map", BUILD / "cmake/sms.map",
    "--exe", BUILD / "cmake/sms", "--archive", "libsms_game.a", "--archive", "libsms_eclipse.a")

shutil.rmtree(STAGE, ignore_errors=True)
STAGE.mkdir(parents=True)
shutil.copy2(BUILD / "cmake/sms", STAGE / "sms")
shutil.copytree(SOURCE / "assets", STAGE / "assets")
shutil.copytree(SOURCE / "tools/media", STAGE / "tools/media", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copyfile(SOURCE / "tools/bundle_disc.py", STAGE / "tools/bundle_disc.py")
shutil.copyfile(SOURCE / "tools/mods/texture-extras.json", STAGE / "texture-extras.json")
shutil.copyfile(SOURCE / "LICENSE", STAGE / "LICENSE")
(STAGE / "SOURCE.txt").write_text(
    f"https://github.com/archie2x-upstream/sms-pc-port\n{branch} {head}\n")
print("Staged:", STAGE)
