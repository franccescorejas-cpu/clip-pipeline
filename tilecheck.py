"""Find GPU 'black tile' glitches in a RAW render (before motion blur): a block region that is near-black in one
frame while both neighbouring frames are bright there. Glow pulses and flicker effects never go to pure black,
so unlike the darker-than-neighbours check this does not trip on intentional effects.
usage: python tilecheck.py <raw.mp4> [fps]     (exit code 1 if any glitch frame is found)"""
import sys, subprocess, numpy as np
def black_tiles(vid, fps=30, W=120, H=216, B=12, black=8, bright=24, min_blocks=12):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", f"scale={W}:{H}", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32); b = f.reshape(len(f), H // B, B, W // B, B).mean((2, 4))
    hit = (b[1:-1] < black) & (b[:-2] > bright) & (b[2:] > bright)
    return [round((i + 1) / fps, 3) for i in range(len(hit)) if hit[i].sum() >= min_blocks]
if __name__ == "__main__":
    h = black_tiles(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 30)
    print(("FAIL" if h else "PASS") + f" black-tile glitch frames: {len(h)}" + (f" at {h[:12]} s" if h else "")); sys.exit(1 if h else 0)
