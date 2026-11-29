# Inside Science: studio guide for Claude

YouTube Shorts + TikTok channel "Inside Science": pharma-grade 3D science/medical animation (pharmacology,
neuroscience, physiology), "what if" videos, techy scary stories. Goal: growth and monetization.
Claude builds the videos. The user posts them and does account actions. Be terse (caveman style) in chat.

## Rules (do not break)
- Never paste API keys or passwords in chat or files. The YouTube Data API key the user pasted is used only as
  env var `YT_API_KEY` in commands, never written to disk or the repo. Do not call `request_credential` again for it.
- Joining campaigns is free; paying means scam. No private affiliate links from DMs. Skip gambling, adult, cannabis.
- No real person's likeness for the mascot. User's email is private. Don't copy other channels' content (learn format only).
- Do not run unknown binaries. Do not work around denied network actions.
- Medical content is educational only: no treatment advice, cite sources (PDB id, papers), add the disclaimer.
- Never claim something works without testing it. Look at frames before saying a video is ready.
- Pexels/pixabay return 403 from the cloud: the user downloads those.

## Two machines
- **Cloud (this container):** writing, scripts, engine code, previews. Renders on SwiftShader (CPU), ~0.7 fps. Slow: preview only.
- **User's PC (GTX 1650 SUPER 4 GB, `C:\InsideScience`):** real renders (~12 fps), voice (Chatterbox), final cut.
  A Claude Code session runs there. The cloud session cannot reach it, so give the user a paste block:
  "Pull latest from origin claude/initial-setup in the studio repo. Then in studio\epNNN: ..." and ask for the report back.
- The user drags finished mp4s into the chat. Check them at `/root/.claude/uploads/...`.

## Repo layout (branch `claude/initial-setup`)
- `studio_config.py`: paths (`REPO ROOT WORK OUT SAMPLES DEVICE`) and helpers `ep() out_path() sh() render() use_clipper() use_orchestra()`.
  On the PC: ROOT=C:\InsideScience, WORK=ROOT/work/epNNN, OUT=ROOT/renders.
- `epNNN/build.py`: per-episode pipeline. Steps: `pick` (choose TTS takes), `plan` (timing + word cues), `render`, `final`.
  `epNNN/lines.json` = script lines. `epNNN/music.py` = score. `epNNN/work/` = small prepared assets (vo.wav, music.wav, words.json, plan.json).
  Use `ep009/` as the template for a new episode.
- `sim-studio/`: Three.js r169 scenes rendered frame by frame in headless Chromium (Playwright) via `render.js`, piped to ffmpeg.
  - `engine/core.js`: `createStage` (bokeh, bloom, grade passes, NaN scrub passes).
  - `engine/bio.js`: `bioStage` (GTAO + AgX), `pharmaMat`, `proteinSurface`, `ballStick`, `chainMolecule`, `cell`, `nerve`,
    `dust`, `lights`, `xrayWindow`, `cues()` for word-synced animation.
  - `sims/epNNN.html`: scenes, one `S.<name>` per shot, chosen by `?seg=<name>&dur=<s>&cues=<json>`.
  - `assets/pdb/`: real proteins. `cif2json.py` (RCSB mmCIF to atoms JSON), `surface.py` (Gaussian surface via marching cubes).
    Committed: COX2A (4PH9). Other verified ids: 6X3T (propofol + GABA-A), 5KXI (a4b2 nAChR), 7KI0 (semaglutide + GLP-1R), 3KIN (kinesin), 1TQN (CYP3A4), 6HUP (GABA-A), 1A3N (hemoglobin).
  - `audio/orchestra.py`: orchestral music from VSCO-2 CE CC0 samples (samples are not in git).
- `clipper/`: voice (Chatterbox TTS), Parakeet transcription, ASS captions (`write_ass` yellow word-by-word, `clean_ass` white phrases).
- `qc.py <video> [lines.json]`: black/frozen frames, loudness (target -14 LUFS), flash jumps, narration vs script.
  The "darker-than-neighbours" line is only a WARN (glow pulses trip it).
- `tilecheck.py <raw.mp4> [fps]`: strict check for black-tile GPU glitches on RAW (pre-blur) renders. `build.py render` runs it per segment.
- `trends/scan.py`: YouTube trend radar (needs `YT_API_KEY` env var).
- `LEARNINGS.md`: notes from reference reels.

## Making an episode (standard flow)
1. Research the science (real mechanism, real PDB id). Write `lines.json`: 8-10 short lines, hook in line 1, loop-back ending. ~30-40 s total.
2. Storyboard: one shot per line or two. Map each line to a visual. Mark cue words (`CUEWORDS` in build.py) that trigger animation beats.
3. Build scenes in `sims/epNNN.html`. Preview a few frames locally: `RENDER_GL=swiftshader node render.js 'sims/epNNN.html?seg=NAME&dur=4&cues={}' out --preview=1,3`.
4. Send the user the script before building scenes.
5. PC: `python build.py pick`, `plan`, then `set MB=4` and `python build.py render` (motion blur, ~7-9 min), `python build.py final full yellow`, `python ..\qc.py <mp4> lines.json`.
6. Claude checks the mp4: 2 fps contact sheet of all frames, then zoom on anything odd. Check label/caption overlap, glitches, sync.
7. Only then give title, description (sources + disclaimer), hashtags, pinned comment.

## Hard-won rules
- Captions sit at y 1330-1480 (1080x1920). Keep scene labels at y < 600 or > 1600.
- Spell "minute" as "min-it" / "minnit" in lines (Chatterbox says "my-noot" otherwise). A line-initial "Minnit" fails; "Min-it" works.
- VO trim pre-roll is 5760 samples. Do not shrink it (clips soft first words).
- Motion blur: render at FPS*MB then `tmix=frames=MB,select=not(mod(n\,MB)),setpts=N/30/TB`. Needs MB=4 env var.
- GLSL: never `pow(x, k)` with x possibly negative (NaN on D3D11, becomes black rectangles after bloom). Use `max(x,0.)`. SwiftShader hides this bug, so test on the PC.
- GTAO pass: sprites, points, additive and transparent objects are hidden from it in `bioStage`. Keep that.
- `*.wav` is gitignored: use `git add -f` for episode `vo.wav`/`music.wav` that must travel to the PC.
- `ffmpeg ass=` filter on Windows: run with cwd=the work dir (a `C:` drive path breaks it).
- Sound design: NO whoosh on every cut or beat (user dislikes it). Let the music carry transitions (chord changes, harp, soft piano). Allowed: one riser into the single biggest beat, a hit or glock on a key story moment. Never the same effect twice in a row. Mix: music under voice, no repeated SFX pattern.
- Words for pgrep: use PIDs, not `\|` patterns.

## Git
Commit with `git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit`, with the Co-Authored-By and Claude-Session trailers.
`git pull -q --rebase origin claude/initial-setup` before pushing (the PC session pushes too), then `git -c push.negotiate=true push`.
Do not open a PR unless the user asks.

## Status
Finished: EP004 caffeine, EP005 alcohol, EP006 deep sea, EP007 sun vanished, EP008 tickle, EP009 painkiller (posted; whooshes removed in the re-mix).
Strategy pivot (after studying thebrainmaze): procedures/devices ("how doctors fix X"), warm maroon glass-body look, 60-75 s Shorts, logo bar on every frame,
yellow tags with dotted pointer lines, hook = number + visual in the first second, -14 LUFS. One topic -> Short + TikTok + later a 2-min long-form. Daily volume.
EP010 "How a Pacemaker Keeps Your Heart Beating" (~63 s): scenes built in `sims/ep010.html` on `engine/med.js` (pinkBody, heart + conduction, leadTube, device, ecg).
PC flow: `python gen.py` (voice) then `python build.py all clean` with `set MB=4`, then `python build.py final full yellow`, then qc.py. `build.py all` = pick, plan (writes words.json), music, render, final.
Next: EP011 anesthesia (propofol on GABA-A, 6X3T), then more procedures (stent, cataract, dialysis catheter...). Then reusable templates/batch mode (med.js is the start).
Pending: user regenerates the YouTube API key and stores it as a network secret (host `www.googleapis.com`, header `X-Goog-Api-Key`) so the daily trend scan can run; A/B caption test (yellow vs clean).

## Saving credits
Long sessions cost more per message. Start a new session per video. Use Sonnet for routine episode work, Opus only for hard bugs.
Do all rendering on the PC. Use one low-res contact sheet per check, zoom only where needed. Batch questions into one message.
