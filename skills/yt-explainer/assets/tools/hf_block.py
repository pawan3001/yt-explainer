#!/usr/bin/env python3
"""Optional HyperFrames map and caption blocks as inserts for a Lemo-Opuscar film (Lemo stays the renderer of the film).

  hf_block.py list [maps|captions]
  hf_block.py add NAME [NAME ...] --dir WORK              copy blocks from the public registry into WORK/compositions/
  hf_block.py captions NAME --dir WORK --film FILM        fill a caption block with FILM's narration and timing (9:16: moved into the safe area)
  hf_block.py check NAME --dir WORK [--zone shorts]       HyperFrames' own check on the block
  hf_block.py frames NAME --dir WORK [--fps 24]           local render to WORK/frames/NAME/frame_000001.png (transparent where the block is)
  hf_block.py overlay VIDEO FRAMES --out NEW.mp4 [--at SECONDS] [--fps 24]   lay the frames over a Lemo render (never over the input file)

Everything runs on this machine: no HeyGen sign-in, no cloud render, telemetry off. The registry, GSAP and web fonts are downloaded.
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

TOOLS = Path(os.environ.get("YT_EXPLAINER_TOOLS", Path.home() / ".local/share/yt-explainer-tools"))
HF = TOOLS / "node/node_modules/.bin/hyperframes"
ENV = {**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1",
       "HYPERFRAMES_SKIP_SKILLS": "1", "HYPERFRAMES_NO_AUTO_INSTALL": "1"}
MAPS = ["world-map", "us-map", "us-map-bubble", "us-map-flow", "us-map-hex", "spain-map", "nyc-paris-flight", "north-korea-locked-down"]
# YouTube Shorts band in HyperFrames 0.10.82 (1080x1920): y 288-1248, x 48-888. `check` is what decides; these only place the block.
SAFE = dict(left=48, right=1080 - 888, bottom=1920 - 1248 + 16, width=888 - 48 - 24)


def hf(*args, **kw):
    if not HF.exists():
        sys.exit(f"HyperFrames is not installed: sh {Path(__file__).with_name('setup_tools.sh')}")
    return subprocess.run([str(HF), *map(str, args)], env=ENV, **kw)


def block_file(work, name):
    for p in (work / "compositions/components" / f"{name}.html", work / "compositions" / f"{name}.html"):
        if p.exists():
            return p
    sys.exit(f"{name} is not in {work}: run `hf_block.py add {name} --dir {work}` first")


def film_words(film):
    """[{text,start,end}] in film time: the subtitle's own spelling, timed by the narration's word timestamps."""
    meta = json.loads((film / "out/mix_meta.json").read_text())
    spoken = json.loads((film / "out/voices/words.json").read_text()) if (film / "out/voices/words.json").exists() else {}
    out = []
    for c in meta["cues"]:
        text, heard = c["sub"].split(), spoken.get(c["id"], [])
        if len(heard) == len(text):
            spans = [(max(0, a), b) for _, a, b in heard]
        else:  # the recogniser split words differently: share the line's time out by word length
            total, at, spans = sum(len(w) + 1 for w in text), 0.0, []
            for w in text:
                d = c["dur"] * (len(w) + 1) / total
                spans.append((at, at + d)); at += d
        for w, (a, b) in zip(text, spans):
            a = max(a + c["t0"], out[-1]["end"] if out else 0)
            out.append({"text": w, "start": round(a, 3), "end": round(max(b + c["t0"], a + 0.06), 3)})
    return out, float(meta["dur"])


def captions(a):
    f, (words, dur) = block_file(a.dir, a.name), film_words(a.film)
    s = f.read_text()
    m = re.search(r"var (WORDS|TRANSCRIPT) = \[.*?\n\s*\];", s, re.S)
    if not m or not re.search(r"\btext:.*\bstart:.*\bend:", m[0]):
        sys.exit(f"{a.name} is laid out by hand and cannot be filled automatically: edit {f} yourself")
    s = s[:m.start()] + f"var {m[1]} = {json.dumps(words, ensure_ascii=False)};" + s[m.end():]
    s = re.sub(r'data-duration="[\d.]+"', f'data-duration="{dur:g}"', s)
    if a.portrait:
        s = s.replace('data-width="1920"', 'data-width="1080"').replace('data-height="1080"', 'data-height="1920"')
        s = re.sub(r"width=1920, height=1080", "width=1080, height=1920", s)
        s = re.sub(r"(\bwidth: )1920px", r"\g<1>1080px", s); s = re.sub(r"(\bheight: )1080px", r"\g<1>1920px", s)
        s = re.sub(r"bottom: \d+px;(\s*)left: 0;(\s*)width: 100%;", rf"bottom: {SAFE['bottom']}px;\1left: {SAFE['left']}px;\2width: {SAFE['width'] + 24}px;", s)
        s = re.sub(r"bottom: \d+px;(\s*)left: 50%;(\s*)transform: translateX\(-50%\);(\s*)width: 1\d{3}px;", rf"bottom: {SAFE['bottom']}px;\1left: {(48 + 888) // 2}px;\2transform: translateX(-50%);\3width: {SAFE['width']}px;", s)
        s = re.sub(r"\bwidth: 1[46]00px", f"width: {SAFE['width']}px", s)
        s = re.sub(r"\b(SAFE_ZONE_WIDTH|PILL_MAX_WIDTH) = \d+", rf"\1 = {SAFE['width']}", s)
        s = re.sub(r"padding: 0 \d{2,3}px;", "padding: 0 12px;", s)
        s = re.sub(r"\b1[5-8]\d0\b(?=\s*[,)])", str(SAFE["width"]), s)  # the block's own fit-to-width limit
    f.write_text(s)
    print(f"{f}: {len(words)} words, {dur:g} s{', 1080x1920 inside the Shorts area' if a.portrait else ''}. Next: hf_block.py check {a.name} --dir {a.dir}")


def check(a):
    f = block_file(a.dir, a.name)
    r = hf("check", f, "--json", "--safe-zone", a.zone, "--no-craft", "--no-faces", "--no-cache", "--samples", a.samples, "--max-issues", 500, capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        sys.exit((r.stderr or r.stdout)[-600:])
    if d.get("browserSkipped"):
        sys.exit("NOT CHECKED: HyperFrames did not open its browser. This is not a pass.")
    rows = [x for k in ("runtime", "layout", "contrast") for x in d.get(k, {}).get("findings", [])]
    zone = [x for x in rows if x["code"] == "outside_safe_zone"]
    for x in zone[:8] + [x for x in rows if x["severity"] == "error" and x not in zone][:8]:
        print(f"  {x['severity']:7} {x.get('time', 0):6.2f}s  {x['message'][:170]}")
    errors = sum(x["severity"] == "error" for x in rows)
    print(f"{'PASS' if not zone and not errors else 'FAIL'} {a.name}: {len(zone)} outside the {a.zone} area, {errors} errors")
    sys.exit(bool(zone or errors))


def frames(a):
    f, out = block_file(a.dir, a.name), a.dir / "frames" / a.name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("frame_*.png"):
        old.unlink()
    r = hf("render", a.dir, "--composition", f.relative_to(a.dir), "--format", "png-sequence", "--fps", a.fps, "--output", out, stdout=subprocess.DEVNULL)
    n = len(list(out.glob("frame_*.png")))
    if r.returncode or not n:
        sys.exit("local render failed")
    print(f"{n} frames at {a.fps} fps -> {out}")


def overlay(a):
    if a.out.exists() or a.out.resolve() == a.video.resolve():
        sys.exit(f"{a.out} already exists: choose a new file name")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-n", "-i", a.video, "-framerate", str(a.fps), "-i", a.frames / "frame_%06d.png", "-filter_complex",
                    f"[1:v]setpts=PTS+{a.at}/TB[o];[0:v][o]overlay=eof_action=pass,format=yuv420p[v]", "-map", "[v]", "-map", "0:a?", "-c:a", "copy", "-c:v", "libx264", "-crf", "12", "-preset", "medium", a.out], check=True)
    print(a.out)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="cmd", required=True)
q = sub.add_parser("list"); q.add_argument("what", nargs="?", choices=["maps", "captions"])
q = sub.add_parser("add"); q.add_argument("names", nargs="+"); q.add_argument("--dir", type=Path, required=True)
for c in ("captions", "check", "frames"):
    q = sub.add_parser(c); q.add_argument("name"); q.add_argument("--dir", type=Path, required=True)
    if c == "captions":
        q.add_argument("--film", type=Path, required=True); q.add_argument("--landscape", dest="portrait", action="store_false")
    if c == "check":
        q.add_argument("--zone", default="shorts", choices=["shorts", "reels", "tiktok", "standard", "off"]); q.add_argument("--samples", type=int, default=40)
    if c == "frames":
        q.add_argument("--fps", type=int, default=24)
q = sub.add_parser("overlay"); q.add_argument("video", type=Path); q.add_argument("frames", type=Path); q.add_argument("--out", type=Path, required=True)
q.add_argument("--at", type=float, default=0); q.add_argument("--fps", type=int, default=24)
a = p.parse_args()
if getattr(a, "dir", None):
    a.dir = a.dir.resolve()
if a.cmd == "list":
    items = {i["name"]: i for i in json.loads(hf("catalog", "--json", capture_output=True, text=True).stdout)}
    for n in ([] if a.what == "captions" else MAPS) + ([] if a.what == "maps" else sorted(n for n in items if n.startswith("caption-"))):
        if n in items:
            print(f"{n:28} {items[n].get('description', '')}")
elif a.cmd == "add":
    a.dir.mkdir(parents=True, exist_ok=True)
    sys.exit(hf("add", *a.names, "--dir", a.dir, "--no-clipboard").returncode)
else:
    globals()[a.cmd](a)
