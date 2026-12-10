"""Generate a labeled 3x3 storyboard contact sheet from out/mix_meta.json + stills."""
import json
import os
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get("LIB", os.environ.get("LEMO_OPUSCAR_HOME", os.path.expanduser("~/lemo-opuscar")))


def main():
    meta_path = os.path.join(HERE, "out", "mix_meta.json")
    if not os.path.exists(meta_path):
        sys.exit("Run build.sh or export out/mix_meta.json first.")
    meta = json.load(open(meta_path, encoding="utf-8"))
    dur = float(meta["dur"])
    cues = meta.get("cues", [])

    # Pick up to 9 evenly distributed timestamps across the episode
    n = min(9, max(6, len(cues)))
    times = [round((dur * (i + 0.5)) / n, 2) for i in range(n)]
    out_dir = os.path.join(HERE, "stills", "storyboard")
    os.makedirs(out_dir, exist_ok=True)

    cmd = ["node", os.path.join(LIB, "core", "render", "still.mjs"), HERE] + [str(t) for t in times] + ["--out", out_dir]
    subprocess.run(cmd, cwd=LIB, check=True)

    cols, w, pad_b = 3, 640, 54
    first = Image.open(os.path.join(out_dir, f"t_{times[0]}.jpg"))
    h = w * first.height // first.width
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + pad_b)), (24, 24, 26))
    draw = ImageDraw.Draw(sheet)

    for k, ts in enumerate(times):
        im = Image.open(os.path.join(out_dir, f"t_{ts}.jpg")).convert("RGB").resize((w, h))
        x, y = (k % cols) * w, (k // cols) * (h + pad_b)
        sheet.paste(im, (x, y))
        cue = next((c for c in cues if c["t0"] <= ts <= c["holdEnd"]), None)
        hdr = f"SHOT {k + 1:02d} | t = {ts:.1f}s"
        line = cue["sub"][:72] if cue else ""
        draw.text((x + 12, y + h + 8), hdr, fill=(255, 110, 40))
        draw.text((x + 12, y + h + 28), line, fill=(235, 235, 235))

    out_path = os.path.join(HERE, "storyboard_sheet.jpg")
    sheet.save(out_path, quality=90)
    print("Saved", out_path, sheet.size)


if __name__ == "__main__":
    main()
