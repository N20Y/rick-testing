#!/usr/bin/env python3
"""./film.py <name>: cuts the film to the moments Rick talks, with his words under the picture.

On a Mac he also speaks them (`say`). Elsewhere the film is silent and each line stays long enough to read.
The result is runs/<name>/rick.mp4. It shows everything that was on the screen, so look before you share it.
"""
import html, json, os, shutil, subprocess, sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
RUN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", sys.argv[1])
WORK = os.path.join(RUN, "cut")
os.makedirs(WORK, exist_ok=True)
FILM, SHEET = os.path.join(RUN, "film.mp4"), 10
W, PICTURE, WORDS = 1080, 676, 330     # width, height of the picture, height of the words under it


def run(*cmd):
    return subprocess.run(list(map(str, cmd)), check=True, capture_output=True, text=True).stdout


def seconds(path):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path))


rows = [json.loads(line) for line in open(os.path.join(RUN, "log.jsonl"))]
said = [r for r in rows if r["kind"] in ("click", "doubleclick", "hover", "say", "weird", "stuck", "wait") and (r.get("words") or "").strip()]
if not said:
    sys.exit("Rick has not said anything in this visit.")
t0 = json.load(open(os.path.join(RUN, "state.json")))["t0"]
offset = t0 - float(open(os.path.join(RUN, "film-start.txt")).read())
end = seconds(FILM)

STYLE = f"*{{box-sizing:border-box}}body{{margin:0;background:#101418;width:{W}px;font-family:-apple-system,Helvetica,Arial,sans-serif}}.c{{height:{WORDS}px;padding:26px 40px;color:#fff;overflow:hidden;border-top:6px solid #2a323b;line-height:1.3}}.odd{{border-top-color:#e5484d;background:#1d1214}}.h{{font-size:24px;color:#9aa7b4;margin-bottom:12px;font-weight:600}}.odd .h{{color:#ff8589}}"
for k in range(0, len(said), SHEET):
    page = f"<!doctype html><meta charset=utf-8><style>{STYLE}</style>"
    for r in said[k:k + SHEET]:
        words = r["words"]
        size = 38 if len(words) < 170 else 33 if len(words) < 250 else 28 if len(words) < 340 else 25
        label = {"weird": f"Odd moment {r.get('n')}", "stuck": "Gives up"}.get(r["kind"], "Rick")
        page += f'<div class="c {"odd" if r["kind"] in ("weird", "stuck") else ""}"><div class=h>{r["clock"]} &nbsp; {label}</div><div style="font-size:{size}px">{html.escape(words)}</div></div>'
    sheet = os.path.join(WORK, f"words-{k}")
    open(sheet + ".html", "w").write(page)
    run("agent-browser", "--session", "rick-film", "open", "file://" + sheet + ".html")
    run("agent-browser", "--session", "rick-film", "set", "viewport", W, WORDS * SHEET)
    run("agent-browser", "--session", "rick-film", "screenshot", sheet + ".png")
run("agent-browser", "--session", "rick-film", "close")

parts = []
for i, r in enumerate(said):
    at = min(max(r["t"] + offset, 0), end - 0.2)
    gap = max((said[i + 1]["t"] + offset if i + 1 < len(said) else end) - at, 0.12)
    voice, sound = os.path.join(WORK, f"{i:03d}.aiff"), ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    talk = max(1.5, len(r["words"].split()) / 2.8)
    if shutil.which("say"):
        run("say", "-v", "Daniel", "-r", 205, "-o", voice, "--", r["words"])
        talk, sound = seconds(voice), ["-i", voice]
    length = max(talk + 0.35, min(gap, 3.4))
    k = i // SHEET * SHEET
    part = os.path.join(WORK, f"{i:03d}.mp4")
    picture = f"[0:v]fps=15,scale={W}:{PICTURE},tpad=stop_mode=clone:stop_duration=60,trim=duration={length:.2f},setpts=PTS-STARTPTS[p]"
    words = f"[1:v]scale={W}:{WORDS * SHEET},crop={W}:{WORDS}:0:{(i - k) * WORDS}[w]"
    run("ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-t", f"{min(gap, length):.2f}", "-i", FILM, "-i", os.path.join(WORK, f"words-{k}.png"), *sound,
        "-filter_complex", f"{picture};{words};[p][w]vstack,format=yuv420p[v];[2:a]aresample=44100,apad,atrim=duration={length:.2f}[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{length:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", 23, "-r", 15, "-c:a", "aac", "-ac", 1, "-b:a", "96k", part)
    parts.append(part)
listing = os.path.join(WORK, "parts.txt")
open(listing, "w").write("".join(f"file '{p}'\n" for p in parts))
out = os.path.join(RUN, "rick.mp4")
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", listing, "-c", "copy", out)
shutil.rmtree(WORK)
print(f"{out}  ({seconds(out):.0f} seconds, {len(parts)} moments)")
