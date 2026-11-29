"""Overnight batch: run several episodes end to end, one after another. A failing episode is logged and skipped; the rest continue.
Everything resumes: run it again and finished steps are skipped.

  python batch.py ep011 ep012 ep013          # on the PC: set MB=4 first for motion blur
  python batch.py --all                      # every epNNN folder that has an episode.json and no finished video yet

Writes OUT/batch_report.md (QC result, video and contact sheet per episode) and OUT/batch.log.
"""
import sys, os, glob, time, traceback, datetime
REPO = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, REPO)
import pipeline
from studio_config import out_path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if "--all" in sys.argv:
    args = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{REPO}/ep*/episode.json"))
    args = [n for n in args if not all(os.path.exists(o) for o in pipeline.Episode(n).outs())]
logf = open(out_path("batch.log"), "a", encoding="utf-8")
def log(*m):
    s = f"{datetime.datetime.now():%H:%M:%S} " + " ".join(str(x) for x in m); print(s, flush=True); logf.write(s + "\n"); logf.flush()

log("BATCH", args, "MB=" + os.environ.get("MB", "1"))
rows = []
for n in args:
    t0 = time.time()
    try:
        e, done = pipeline.run(n, force=False, log=log)
        qc = open(f"{e.D}/qc.txt").read().strip().split("\n")
        rows.append((n, "OK", time.time() - t0, e.outs(), qc, None))
    except Exception as ex:
        log(f"[{n}] FAILED: {ex}"); logf.write(traceback.format_exc())
        rows.append((n, "FAILED", time.time() - t0, [], [], str(ex)))
    log(f"[{n}] {rows[-1][1]} in {rows[-1][2] / 60:.1f} min")

rep = [f"# Batch report {datetime.datetime.now():%Y-%m-%d %H:%M}", ""]
for n, status, dt, outs, qc, err in rows:
    rep += [f"## {n}: {status} ({dt / 60:.1f} min)"]
    rep += [f"- video: `{o}`" for o in outs] + ([f"- contact sheet: `{outs[0].replace('.mp4', '_sheet.jpg')}`"] if outs else [])
    rep += [f"- {l}" for l in qc if l.startswith(("PASS", "WARN", "FAIL"))] + ([f"- error: {err}"] if err else []) + [""]
open(out_path("batch_report.md"), "w", encoding="utf-8").write("\n".join(rep)); log("REPORT", out_path("batch_report.md"))
sys.exit(1 if any(r[1] != "OK" for r in rows) else 0)
