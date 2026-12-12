"""Merge chapter .srt files using exact ffprobe video durations so timestamps stay sample-accurate."""
import os
import re
import subprocess
import sys


def ffprobe_dur(mp4_path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mp4_path],
        text=True,
    ).strip()
    return float(out)


def parse_ts(ts):
    h, m, s_ms = ts.split(":")
    s, ms = s_ms.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def fmt_ts(sec):
    ms_total = int(round(max(0.0, sec) * 1000))
    s_total, ms = divmod(ms_total, 1000)
    m_total, s = divmod(s_total, 60)
    h, m = divmod(m_total, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    if len(sys.argv) < 3:
        print("Usage: python merge_srt.py <episode-base-dir> <ch01> <ch02> [...]")
        sys.exit(1)
    base = sys.argv[1]
    chapters = sys.argv[2:]
    offset = 0.0
    cue_idx = 1
    out_lines = []
    chapter_starts = []

    for ch in chapters:
        mp4 = os.path.join(base, ch, f"{ch}.mp4")
        srt = os.path.join(base, ch, "subtitles_en.srt")
        dur = ffprobe_dur(mp4)
        chapter_starts.append((ch, offset, dur))
        raw = open(srt, encoding="utf-8").read().strip()
        for block in re.split(r"\n\s*\n", raw):
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if len(lines) < 3 or "-->" not in lines[1]:
                continue
            a, b = [x.strip() for x in lines[1].split("-->")]
            t0 = parse_ts(a) + offset
            t1 = parse_ts(b) + offset
            out_lines.append(f"{cue_idx}\n{fmt_ts(t0)} --> {fmt_ts(t1)}\n" + "\n".join(lines[2:]))
            cue_idx += 1
        offset += dur

    out_srt = os.path.join(base, "subtitles_en.srt")
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write("\n\n".join(out_lines) + "\n")
    print(f"Wrote {out_srt} ({cue_idx - 1} cues, total {offset:.2f}s)")
    for ch, st, d in chapter_starts:
        mm, ss = divmod(int(round(st)), 60)
        print(f"  CHAPTER {ch}: {mm}:{ss:02d} (dur {d:.2f}s)")


if __name__ == "__main__":
    main()
