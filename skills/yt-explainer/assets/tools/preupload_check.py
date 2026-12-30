#!/usr/bin/env python3
"""Export checks before upload: ffmpeg-skill measures the finished MP4, this decides whether it may go up.

  preupload_check.py VIDEO.mp4 [--film FILM_DIR] [--captions FILE.srt] [--max-duration 180] [--json]

9:16 files are judged as Shorts, everything else as a normal YouTube video. The file is only read.
Stops the upload: loudness outside -14 +/- 2 LUFS or a peak over -1 dBTP, no audio track or a silent one, a wrong length,
a wrong frame size, captions that run past the end, and with --film a Short whose captions sit too low (safe_area_check.mjs).
ffmpeg-skill itself only warns about a missing audio track, a small frame and a long Short; here those stop the upload too.
Exit: 0 may be uploaded, 1 fix first, 2 could not be checked (not a pass).
"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path

TOOLS = Path(os.environ.get("YT_EXPLAINER_TOOLS", Path.home() / ".local/share/yt-explainer-tools"))
SIZES = {"shorts": {(1080, 1920), (2160, 3840)}, "youtube": {(1920, 1080), (2560, 1440), (3840, 2160)}}
MUST_PASS = {"audio", "loudness", "true_peak", "silence"}  # anything but PASS stops the upload


class NotChecked(RuntimeError):
    pass


def last_cue(srt: Path) -> float:
    ends = re.findall(r"--> *(\d+):(\d+):(\d+)[,.](\d+)", srt.read_text(encoding="utf-8-sig"))
    return max((int(h) * 3600 + int(m) * 60 + int(s) + int(f) / 10 ** len(f) for h, m, s, f in ends), default=0.0)


def check(video: Path, film: Path | None = None, captions: Path | None = None, max_duration: float = 180.0) -> dict:
    tool = TOOLS / "node/node_modules/.bin/ffmpeg-skill"
    if not tool.exists():
        raise NotChecked(f"ffmpeg-skill is not installed: sh {Path(__file__).with_name('setup_tools.sh')}")
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", video], capture_output=True, text=True)
    streams = json.loads(probe.stdout or "{}").get("streams")
    if not streams:
        raise NotChecked(f"no video stream in {video}: {probe.stderr.strip()[-200:]}")
    size = streams[0]["width"], streams[0]["height"]
    kind = "shorts" if size[1] > size[0] else "youtube"
    run = subprocess.run([tool, "check", video, "--platform", kind, "--content", "--json"], capture_output=True, text=True,
                         env={**os.environ, "FFMPEG_SKILL_CACHE": "off"})
    try:
        measured = json.loads(run.stdout)["checks"]
    except (ValueError, KeyError):
        raise NotChecked(f"ffmpeg-skill gave no result: {(run.stderr or run.stdout).strip()[-300:]}") from None
    rows, length = [], None
    for c in measured:
        status = c["status"]
        if c["id"] == "duration":
            length = c["measured"]
            if kind == "shorts":
                status = "PASS" if 0 < length <= max_duration else "FAIL"
                c = {**c, "expected": f"<= {max_duration:g}s"}
        elif c["id"] == "resolution":
            status = "PASS" if size in SIZES[kind] else "FAIL"
            c = {**c, "expected": " or ".join(f"{w}x{h}" for w, h in sorted(SIZES[kind]))}
        elif c["id"] in MUST_PASS and status != "PASS":
            status = "FAIL"
        rows.append({"id": c["id"], "status": status, "value": c["value"], "expected": c["expected"], "fix": c["fix"] if status != "PASS" else ""})
    missing = ({"duration", "resolution", "audio"} | (MUST_PASS if any(r["id"] == "audio" and r["status"] == "PASS" for r in rows) else set())) - {r["id"] for r in rows}
    if missing:
        raise NotChecked(f"ffmpeg-skill did not measure: {', '.join(sorted(missing))}")
    if captions:
        end = last_cue(captions)
        rows.append({"id": "captions_end", "status": "PASS" if 0 < end <= length + 0.1 else "FAIL", "value": f"{end:.2f}s", "expected": f"within the video ({length:.2f}s)", "fix": "the file is cut short, or the .srt belongs to another version"})
    if film and kind == "shorts":
        r = subprocess.run(["node", Path(__file__).with_name("safe_area_check.mjs"), film, "--json"], capture_output=True, text=True)
        if r.returncode == 2 or not r.stdout.strip():
            raise NotChecked(r.stderr.strip()[-500:])
        s = json.loads(r.stdout)
        rows.append({"id": "caption_safe_area", "status": s["status"], "value": f"captions at y {s['box']['y0']}-{s['box']['y1']}, {s['tooLow']} of {s['captionLines']} lines too low",
                     "expected": "inside HyperFrames' Shorts area", "fix": "move the captions up; details: safe_area_check.mjs"})
    return {"video": str(video), "kind": kind, "ok": not any(r["status"] == "FAIL" for r in rows), "rows": rows, "caption_position_checked": bool(film) or kind != "shorts"}


def show(report: dict) -> None:
    print(f"{Path(report['video']).name} - export checks ({report['kind']})")
    for r in report["rows"]:
        if r["status"] != "INFO":
            print(f"  {r['status']:4} {r['id']:18} {r['value']}  (expected {r['expected']})" + (f"\n         fix: {r['fix']}" if r["status"] == "FAIL" and r["fix"] else ""))
    if not report["caption_position_checked"]:
        print("  ---- caption position   not checked: pass --film <folder with the Short's index.html>")
    print("  OK to upload" if report["ok"] else "  STOP: fix the FAIL rows before uploading")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video", type=Path); p.add_argument("--film", type=Path); p.add_argument("--captions", type=Path)
    p.add_argument("--max-duration", type=float, default=180.0, help="longest allowed Short in seconds"); p.add_argument("--json", action="store_true")
    a = p.parse_args()
    try:
        rep = check(a.video, a.film, a.captions, a.max_duration)
    except NotChecked as e:
        print(f"NOT CHECKED: {e}\nThis is not a pass.", file=sys.stderr); sys.exit(2)
    print(json.dumps(rep, indent=1)) if a.json else show(rep)
    sys.exit(not rep["ok"])
