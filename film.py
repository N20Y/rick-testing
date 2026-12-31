#!/usr/bin/env python3
"""./film.py <name>: cuts the visit to the moments Rick talks, with his words under the picture.

What you see is never a guess. The log says what Rick was handed, and the film shows the last thing he was
handed before he spoke: the page, his phone, his mail, or the small print he leaned in to read.
At an odd moment you get his last action again, slowly, and then the quick moments beside the finished page,
zoomed in on whatever changed.

Makes runs/<name>/rick.mp4, and one short clip of each odd moment in runs/<name>/odd/.
He speaks in his own voice if it is installed (`npm install --prefix voice`), and otherwise in the Mac's (`say`).
With neither, the film is silent and each line stays long enough to read.
It shows everything that was on the screen, so look before you share it.
"""
import html, json, os, re, shutil, subprocess, sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "runs", sys.argv[1])
WORK, ODD, FILM = (os.path.join(RUN, name) for name in ("cut", "odd", "film.mp4"))
W, PICTURE, WORDS = 1080, 676, 330     # width, height of the picture, height of the words under it
SCREEN_W, SCREEN_H = 1440, 900         # Rick's screen
SLOW = 2.5                             # how much slower his last action is played again
for folder in (WORK, ODD):
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)


def run(*cmd):
    p = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"{cmd[0]} failed: {p.stderr[-1500:]}")
    return p.stdout + p.stderr


def seconds(path):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path))


def browser(*cmd):
    return run("agent-browser", "--session", "rick-film", *cmd)


# ---- what to show -------------------------------------------------------------------------------

STYLE = f"""*{{box-sizing:border-box}}body{{margin:0;background:#15191c;width:{W}px;color:#1c2320;font:20px/1.4 -apple-system,Helvetica,Arial,sans-serif}}
.words{{height:{WORDS}px;padding:26px 40px;color:#fff;background:#101418;overflow:hidden;border-top:6px solid #2a323b;line-height:1.3}}
.words.odd{{border-top-color:#e5484d;background:#1d1214}}.who{{font-size:24px;color:#9aa7b4;margin-bottom:12px;font-weight:600}}.odd .who{{color:#ff8589}}.quiet{{color:#9aa7b4;font-style:italic}}
.page{{position:absolute;inset:0;height:{PICTURE}px;background-size:cover;filter:blur(7px) brightness(.45)}}.over{{position:relative;min-height:{PICTURE}px;padding:22px;display:flex;gap:20px;justify-content:center;align-items:flex-start}}
.phone{{width:322px;height:632px;border:9px solid #000;border-radius:38px;background:#fff;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 0 0 2px #59636b}}.phone img{{width:100%}}
.bar{{background:#eef1f3;padding:16px;text-align:center;font-weight:600;font-size:18px}}.texts{{flex:1;padding:14px;display:flex;flex-direction:column;gap:12px}}.text{{background:#e6e8eb;border-radius:18px;padding:10px 14px;font-size:17px;line-height:1.35;overflow-wrap:anywhere}}
.sheet{{background:#fff;border-radius:10px;overflow:hidden;flex:1;max-width:720px}}.sheet img{{display:block;width:100%}}.top{{background:#eef1f3;padding:12px 20px;font-size:17px;border-bottom:1px solid #d3d9de}}.row{{padding:16px 20px;border-bottom:1px solid #e3e7ea}}.plain{{padding:20px;white-space:pre-wrap}}
.moments{{height:{PICTURE}px;display:flex;flex-wrap:wrap;justify-content:center;align-content:center;gap:8px}}.moment{{width:536px;height:334px;position:relative;overflow:hidden;background-repeat:no-repeat}}.moment.differs{{outline:5px solid #e5484d;outline-offset:-5px}}.moment span{{position:absolute;left:0;top:0;background:#15191c;color:#fff;font-size:19px;padding:4px 14px 6px 8px}}"""


def picture_of(body, name, height=None):
    """Draws a bit of HTML. Taller than the film? Then the film moves down over it."""
    page, png = os.path.join(WORK, name + ".html"), os.path.join(WORK, name + ".png")
    open(page, "w").write(f"<!doctype html><meta charset=utf-8><style>{STYLE}</style>{body}")
    browser("open", "file://" + page)
    browser("set", "viewport", W, height or PICTURE)
    browser("screenshot", "--full", png)
    return png


def link(path):
    return html.escape("file://" + os.path.join(RUN, path))


def handed(row, behind, name):
    """A picture of what was in his hands: his phone, a mail, or a close look."""
    on, e = row["on"], html.escape
    sheets = [f'<div class=sheet><img src="{link(p)}"></div>' for p in row["pictures"]]
    if on == "phone":
        texts = "".join(f"<div class=text>{e(t)}</div>" for t in row["texts"]) or "<div style='margin:auto;color:#6b757d'>No new texts</div>"
        inside = f"<div class=phone><div class=bar>Messages</div><div class=texts>{texts}</div></div>"
    elif on == "link":
        inside = f'<div class=phone><img src="{link(row["pictures"][0])}"></div>'
    elif on == "inbox":
        mails = "".join(f"<div class=row>{e(m)}</div>" for m in row["mails"]) or "<div class=row>Nothing new</div>"
        inside = f"<div class=sheet><div class=top><b>Inbox</b></div>{mails}</div>"
    elif on == "mail":
        letter = "".join(f'<img src="{link(p)}">' for p in row["pictures"][:row["letter"]]) or f"<div class=plain>{e(row['text'])}</div>"
        attached = "".join(f'<img src="{link(p)}">' for p in row["pictures"][row["letter"]:])
        inside = f"<div class=sheet><div class=top>{e(row['sender'])}<br><b>{e(row['subject'])}</b></div>{letter}</div>"
        if attached:
            inside += f"<div class=sheet><div class=top>Attached<br><b>&nbsp;</b></div>{attached}</div>"
    else:                              # a close look, his snaps, a document
        inside = "".join(sheets) if len(sheets) > 1 else f'<div style="margin:auto"><img style="display:block;width:1000px;border-radius:10px" src="{link(row["pictures"][0])}"></div>' if sheets else "<div class=sheet><div class=row>No snaps yet</div></div>"
    return picture_of(f'<div class=page style="background-image:url({link(behind)})"></div><div class=over>{inside}</div>', name)


def changed(row):
    """For each quick moment: the box around everything that differs from the finished page, or None."""
    boxes = []
    for path, _ in row["moments"]:
        said = run("ffmpeg", "-v", "info", "-i", os.path.join(RUN, path), "-i", os.path.join(RUN, row["pictures"][0]), "-filter_complex",
                   "[0:v]scale=720:450,format=gray[a];[1:v]scale=720:450,format=gray[b];[a][b]blend=all_mode=difference,bbox=min_val=24", "-frames:v", 1, "-f", "null", "-")
        found = re.search(r"x1:(\d+) x2:(\d+) y1:(\d+) y2:(\d+)", said)
        box = [2 * int(v) for v in found.groups()] if found else None
        px, py = row["pointer"]
        if box and px - 48 < box[0] and box[1] < px + 48 and py - 48 < box[2] and box[3] < py + 48:
            box = None                 # only the ring the film draws around a click
        boxes.append(box)
    return boxes


def quick_moments(row, boxes, name):
    """The quick moments beside the finished page, all cut to the part that changed."""
    real = [b for b in boxes if b]
    x1, x2, y1, y2 = min(b[0] for b in real), max(b[1] for b in real), min(b[2] for b in real), max(b[3] for b in real)
    w = min(SCREEN_W, max(620, x2 - x1 + 120, (y2 - y1 + 80) * 1.6))
    h = w / 1.6
    x, y = max(0, min(SCREEN_W - w, (x1 + x2 - w) / 2)), max(0, min(SCREEN_H - h, (y1 + y2 - h) / 2))
    k = 536 / w
    cells = ""
    for (path, label), box in zip(row["moments"] + [[row["pictures"][0], "Now"]], boxes + [None]):
        cells += f'<div class="moment {"differs" if box else ""}" style="background-image:url({link(path)});background-size:{SCREEN_W * k:.1f}px auto;background-position:{-x * k:.1f}px {-y * k:.1f}px"><span>{html.escape(label)}</span></div>'
    return picture_of(f"<div class=moments>{cells}</div>", name)


# ---- the visit, in order ------------------------------------------------------------------------

rows = [json.loads(line) for line in open(os.path.join(RUN, "log.jsonl"))]
offset = json.load(open(os.path.join(RUN, "state.json")))["t0"] - float(open(os.path.join(RUN, "film-start.txt")).read())
end = seconds(FILM)
ACTIONS = ("click", "doubleclick", "hover", "pick", "type", "press", "clear", "scroll", "wait", "back", "reload", "home", "close tab", "phone", "inbox", "photos", "end")
QUIET = {"phone": "looks at his phone", "link": "opens the link on his phone", "document": "opens the document on his phone", "inbox": "looks in his inbox", "mail": "opens the mail"}

scenes, hands, page, opened = [], [], None, None
for i, r in enumerate(rows):
    if r["kind"] in ACTIONS:
        hands = []
        if r["kind"] in ("phone", "inbox"):
            opened = r
    if r["kind"] == "sees":
        hands.append(r)
        if r["on"] == "page":
            page = r["pictures"][0]
        later = [n["kind"] for n in rows[i + 1:]]
        stop = next((k for k, kind in enumerate(later) if kind in ACTIONS), len(later))
        if r["on"] in QUIET and not {"say", "weird", "stuck"} & set(later[:stop]):
            scenes.append({**opened, "words": f"({QUIET[r['on']]})", "quiet": True, "hands": [r], "page": page})
    elif r["kind"] in ("click", "doubleclick", "hover", "say", "weird", "stuck", "wait") and (r.get("words") or "").strip():
        scenes.append({**r, "quiet": False, "hands": list(hands), "page": page})
if not scenes:
    sys.exit("Rick has not said anything in this visit.")

SHEET = 10                             # the words are drawn ten at a time
for k in range(0, len(scenes), SHEET):
    body = ""
    for s in scenes[k:k + SHEET]:
        n = len(s["words"])
        size = 38 if n < 170 else 33 if n < 250 else 28 if n < 340 else 25
        who = {"weird": f"Odd moment {s.get('n')}", "stuck": "Gives up"}.get(s["kind"], "Rick")
        body += f'<div class="words {"odd" if s["kind"] in ("weird", "stuck") else ""}"><div class=who>{s["clock"]} &nbsp; {who}</div><div class="{"quiet" if s["quiet"] else ""}" style="font-size:{size}px">{html.escape(s["words"])}</div></div>'
    picture_of(body, f"words-{k}", WORDS * SHEET)

lines = [[os.path.join(WORK, f"{i:03d}.wav"), s["words"]] for i, s in enumerate(scenes) if not s["quiet"]]
if os.path.isdir(os.path.join(HERE, "voice", "node_modules")):
    print("Rick is reading his lines (the first time ever, this fetches his voice, 320 MB) ...", flush=True)
    script = os.path.join(WORK, "lines.json")
    json.dump(lines, open(script, "w"))
    run("node", os.path.join(HERE, "voice", "speak.mjs"), script)
elif shutil.which("say"):
    for out, words in lines:
        run("say", "-v", "Daniel", "-r", 205, "--data-format=LEI16@22050", "-o", out, "--", words)

# ---- the cut ------------------------------------------------------------------------------------

parts, odd = [], 0
for i, s in enumerate(scenes):
    at = min(max(s["t"] + offset, 0), end - 0.2)
    gap = max((scenes[i + 1]["t"] + offset if i + 1 < len(scenes) else end) - at, 0.12)
    voice, sound = os.path.join(WORK, f"{i:03d}.wav"), ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono"]
    talk = 2.6 if s["quiet"] else max(1.5, len(s["words"].split()) / 2.8)
    if os.path.exists(voice):
        talk, sound = seconds(voice), ["-i", voice]

    is_odd = s["kind"] in ("weird", "stuck")
    again, stills = None, []           # his last action once more, then what he was handed, in order
    if s["kind"] in ("say", "weird", "stuck") or s["quiet"]:
        for n, row in enumerate(s["hands"]):
            if row["on"] != "page":
                stills.append(handed(row, s["page"], f"{i:03d}-{n}"))
            elif is_odd and row["moments"] and any(boxes := changed(row)):
                again = row["acted"] + offset - 0.3
                stills.append(quick_moments(row, boxes, f"{i:03d}-{n}"))
        if s["kind"] == "say" and s["hands"] and s["hands"][-1]["on"] == "page":
            stills = []                # he looked up at the page again
    replay = 1.8 * SLOW if again is not None else 0
    length = max(talk + 0.35, replay + 3 * len(stills)) if stills else max(talk + 0.35, min(gap, 3.4))

    files, steps, shots = [], "", []
    if again is not None:
        files += ["-ss", f"{max(again, 0):.2f}", "-t", 1.8, "-i", FILM]
        steps += f"[0:v]setpts={SLOW}*(PTS-STARTPTS),fps=15,scale={W}:{PICTURE},setsar=1,tpad=stop_mode=clone:stop_duration=9,trim=duration={replay},setpts=PTS-STARTPTS[slow];"
        files += ["-i", os.path.join(HERE, "labels.png")]
        steps += "[1:v]crop=200:34:0:170[l];[slow][l]overlay=0:0[v0];"
        shots = ["[v0]"]
    each = (length - replay) / max(len(stills), 1)
    for still in stills:
        n = files.count("-i")
        files += ["-loop", 1, "-framerate", 15, "-t", f"{each:.2f}", "-i", still]
        steps += f"[{n}:v]crop={W}:{PICTURE}:0:'(ih-{PICTURE})*min(1,max(0,(t-1)/{max(each - 2, 0.5):.2f}))',setsar=1,format=yuv420p,setpts=PTS-STARTPTS[v{n}];"
        shots.append(f"[v{n}]")
    if not stills:
        files += ["-ss", f"{at:.2f}", "-t", f"{min(gap, length):.2f}", "-i", FILM]
        steps += f"[0:v]fps=15,scale={W}:{PICTURE},setsar=1,tpad=stop_mode=clone:stop_duration=60,trim=duration={length:.2f},setpts=PTS-STARTPTS[v0];"
        shots = ["[v0]"]
    n, k = files.count("-i"), i // SHEET * SHEET
    steps += f"{''.join(shots)}concat=n={len(shots)}[p];[{n}:v]crop={W}:{WORDS}:0:{(i - k) * WORDS},setsar=1[w];[p][w]vstack,format=yuv420p[v];[{n + 1}:a]aresample=44100,apad,atrim=duration={length:.2f}[a]"
    part = os.path.join(WORK, f"{i:03d}.mp4")
    run("ffmpeg", "-v", "error", "-y", *files, "-i", os.path.join(WORK, f"words-{k}.png"), *sound, "-filter_complex", steps, "-map", "[v]", "-map", "[a]",
        "-t", f"{length:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", 23, "-r", 15, "-c:a", "aac", "-ac", 1, "-b:a", "96k", part)
    parts.append(part)
    if is_odd:                         # its own clip: what he did and expected, then what bothered him
        odd += 1
        before = i > 0 and scenes[i - 1]["kind"] in ("click", "doubleclick", "hover")
        join = parts[-2:] if before else parts[-1:]
        shutil.copy(join[0], os.path.join(ODD, f"{odd:02d}.mp4")) if len(join) == 1 else None
        if len(join) == 2:
            open(os.path.join(WORK, "two.txt"), "w").write("".join(f"file '{p}'\n" for p in join))
            run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", os.path.join(WORK, "two.txt"), "-c", "copy", os.path.join(ODD, f"{odd:02d}.mp4"))
browser("close")
listing = os.path.join(WORK, "parts.txt")
open(listing, "w").write("".join(f"file '{p}'\n" for p in parts))
out = os.path.join(RUN, "rick.mp4")
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", listing, "-c", "copy", out)
shutil.rmtree(WORK)
print(f"{out}  ({seconds(out):.0f} seconds, {len(parts)} moments)")
if odd:
    print(f"{ODD}/  ({odd} odd moments, one short clip each)")
