"""Machine paths for the studio, in one place.

Defaults are relative to the folder that holds this repo (C:\\InsideScience on the Windows box):
  ROOT/studio      this repo (sim-studio, clipper, epNNN scripts)
  ROOT/work/epNNN  per-episode working data: vo/*.wav, seg/, plan.json, words.json, clips/
  ROOT/renders     finished uploads
  ROOT/samples     VSCO-2 CE orchestra samples (see sim-studio/audio/README.md)
Override with env vars STUDIO_ROOT, STUDIO_WORK, STUDIO_OUT, STUDIO_DEVICE, SAMPLES.
"""
import os, subprocess, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("STUDIO_ROOT", REPO.parent))
SIM_STUDIO = REPO / "sim-studio"
CLIPPER = REPO / "clipper"
WORK = Path(os.environ.get("STUDIO_WORK", ROOT / "work"))
OUT = Path(os.environ.get("STUDIO_OUT", ROOT / "renders"))
SAMPLES = Path(os.environ.get("SAMPLES", ROOT / "samples"))
TMP = Path(tempfile.gettempdir())
DEVICE = os.environ.get("STUDIO_DEVICE", "cuda")   # Chatterbox device: "cuda" or "cpu"


def ep(name):
    """Working dir for an episode as a forward-slash string (safe inside ffmpeg command lines)."""
    d = WORK / name; d.mkdir(parents=True, exist_ok=True); return d.as_posix()


def out_path(filename):
    OUT.mkdir(parents=True, exist_ok=True); return (OUT / filename).as_posix()


def sh(cmd, cwd=None):
    subprocess.run(cmd, shell=True, check=True, cwd=cwd)


def render(page, out, fps=30):
    """node render.js <page> <out> <fps>, run inside sim-studio, stdout discarded (works on Windows and Linux)."""
    subprocess.run(["node", "render.js", page, str(out), str(fps)], cwd=SIM_STUDIO, check=True, stdout=subprocess.DEVNULL)


def _use(d):
    import sys
    if str(d) not in sys.path: sys.path.insert(0, str(d))


def use_clipper(): _use(CLIPPER)


def use_orchestra(): _use(SIM_STUDIO / "audio")
