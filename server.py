#!/usr/bin/env python3
"""Rick's eyes and hands. One request, one action, one glance.

Rick never sees this file, the cards that are still to come, or the page's code. He gets a picture
of the screen (sharp at his mouse, softer the further away), and one action at a time. Everything he
does, says and is shown goes into log.jsonl with the time.

start.sh starts this. By hand: RICK_BROWSER=<browser> server.py <run folder> <picture folder> <port>
"""
import json, os, re, shutil, subprocess, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from phone_and_mail import open_phone_and_mail

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.abspath(sys.argv[1])     # your folder: log, film, sharp pictures
SEEN = os.path.abspath(sys.argv[2])    # Rick's folder: the pictures he gets
PORT = int(sys.argv[3])
SESSION = os.environ["RICK_BROWSER"]   # the browser he looks at
READER = SESSION + "-reader"           # a second browser, for mails and links on his phone
SETTINGS = json.load(open(os.path.join(HERE, "settings.json")))
HOME = SETTINGS["site"]
SHOPPER = SETTINGS["shopper"]
LETTERS = open_phone_and_mail(SETTINGS, HERE)
LOCAL = ["--ignore-https-errors"] if SETTINGS.get("ignore_https_errors") else []
W, H = 1440, 900
os.makedirs(RUN, exist_ok=True)
os.makedirs(SEEN, exist_ok=True)
os.makedirs(os.path.join(RUN, "docs"), exist_ok=True)
open(os.path.join(RUN, "log.jsonl"), "a").close()

CARDS = json.load(open(os.path.join(RUN, "cards.json")))
STATE_FILE = os.path.join(RUN, "state.json")
state = {"card": -1, "n": 0, "reads": 0, "pointer": [W // 2, H // 2], "t0": time.time(), "photos": [], "since": time.time()}
if os.path.exists(STATE_FILE):
    state.update(json.load(open(STATE_FILE)))


def save():
    json.dump(state, open(STATE_FILE, "w"))


def mine(name):
    """What "my email" and so on turn into when he types them."""
    return {**SHOPPER, "name": f"{SHOPPER['first name']} {SHOPPER['last name']}"}[name]


def ab(*args, timeout=40):
    p = subprocess.run(["agent-browser", "--session", SESSION, *map(str, args)], capture_output=True, text=True, timeout=timeout)
    return (p.stdout + p.stderr).strip()


def now():
    return round(time.time() - state["t0"], 1)


def clock(t=None):
    t = int(now() if t is None else t)
    return f"{t // 60}:{t % 60:02d}"


def log(kind, **kw):
    row = {"t": now(), "clock": clock(), "kind": kind, **kw}
    with open(os.path.join(RUN, "log.jsonl"), "a") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def hide(text):
    text = re.sub(r"\(?\b\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b", "(•••) •••-••••", text)
    return re.sub(r"\b\d{4,8}\b(?=\D{0,40}(code|PIN|pin))|(?<=code is )\d{4,8}|(?<=code: )\d{4,8}|(?<=PIN is )\d{4,8}", "••••", text)


def sees(on, pictures=(), words="", **kw):
    """Writes down exactly what Rick was handed. The film shows this while he talks about it, so nobody has to guess."""
    kept = []
    for path in pictures:
        if not path.startswith(RUN + os.sep):      # his folder is temporary, this one stays
            os.makedirs(os.path.join(RUN, "saw"), exist_ok=True)
            path = shutil.copy(path, os.path.join(RUN, "saw"))
        kept.append(os.path.relpath(path, RUN))
    log("sees", on=on, pictures=kept, words=words, **kw)


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def raw_shot(name):
    path = os.path.join(RUN, "raw", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ab("screenshot", path)
    return path


def eyes(source, tag, w, h):
    """The ffmpeg steps from a sharp screen to what Rick sees: sharp at the mouse, softer the further away."""
    k = w / W
    x, y = (v * k for v in state["pointer"])
    steps = f"{source}scale={w}:{h},format=gbrp,split=4[{tag}0][{tag}1][{tag}2][{tag}3];"
    seen = f"[{tag}0]"
    for i, (soft, starts, grows) in enumerate(((2.5, 130, 70), (5, 230, 110), (9, 400, 180)), 1):   # screen pixels
        far = f"clip((hypot((X-{x:.1f})/1.45,Y-{y:.1f})-{starts * k:.1f})/{grows * k:.1f},0,1)*255"  # wider than tall, like a look
        steps += f"[{tag}{i}]gblur=sigma={soft * k:.2f}[{tag}soft{i}];"
        steps += f"color=black:s={w}x{h},format=gray,geq=lum='{far}',format=gbrp[{tag}far{i}];"
        steps += f"{seen}[{tag}soft{i}][{tag}far{i}]maskedmerge[{tag}seen{i}];"
        seen = f"[{tag}seen{i}]"
    return steps, seen


LABELS = os.path.join(HERE, "labels.png")          # one line of 464x34 for each of these, and one for film.py
LATER = ["Right after", "A second later", "Two seconds later", "Three seconds later", "Five seconds later"]


def label(seconds):
    return LATER[0] if seconds < 0.8 else LATER[min(range(1, 5), key=lambda i: abs((1, 2, 3, 5)[i - 1] - seconds))]


def glance(moments=(), acted=None):
    """What a person takes in. Under it, set apart and labelled, the moments right after his action."""
    state["n"] += 1
    n = state["n"]
    raw = raw_shot(f"{n:04d}.png")
    out = os.path.join(SEEN, f"screen-{n:04d}.png")
    steps, seen = eyes("[0:v]", "big", W, H)
    files = ["-i", raw]
    if moments:
        files += ["-i", LABELS]
        steps += f"{seen}pad={W}:{H + 346}:0:0:0x15191c[p0];"
        seen = "[p0]"
        for i, (path, words) in enumerate(moments):
            files += ["-i", path]
            small, got = eyes(f"[{i + 2}:v]", f"m{i}", 464, 290)
            left = 12 + i * 476
            steps += small + f"[1:v]crop=464:34:0:{LATER.index(words) * 34}[l{i}];{seen}[l{i}]overlay={left}:{H + 6}[q{i}];[q{i}]{got}overlay={left}:{H + 44}[p{i + 1}];"
            seen = f"[p{i + 1}]"
    ff(*files, "-filter_complex", steps + f"{seen}null", "-frames:v", 1, out)
    sees("page", [raw], moments=[[os.path.relpath(p, RUN), words] for p, words in moments], acted=acted, pointer=state["pointer"])
    state["reads"] = 0
    save()
    return out


def deep(js_body):
    """Runs a small question at the pointer's element, through shadow roots."""
    x, y = state["pointer"]
    js = f"""(()=>{{let e=document.elementFromPoint({x},{y});while(e&&e.shadowRoot){{const i=e.shadowRoot.elementFromPoint({x},{y});if(!i||i===e)break;e=i}}{js_body}}})()"""
    return ab("eval", js)


def follow_tab(before):
    after = ab("tab", "list")
    ids = re.findall(r"\[(t\d+)\]", after)
    old = re.findall(r"\[(t\d+)\]", before)
    new = [i for i in ids if i not in old]
    if new:
        ab("tab", new[-1])
        return " A new tab opened and you are looking at it now. (`close tab` closes it.)"
    return ""


def act(do, waits=(0.25, 0.65, 1.7)):
    """Do one thing and look three times: about 0.25, 0.9 and 2.6 seconds later. That is how he sees a flash."""
    before = ab("tab", "list")
    do()
    acted = now()
    frames = []
    for i, w in enumerate(waits):
        time.sleep(w)
        after = now() - acted
        frames.append((raw_shot(f"{state['n'] + 1:04d}-m{i}.png"), label(after)))
    extra = follow_tab(before)
    return glance(frames, acted), extra


def picture(path, words=""):
    return f"{words}\nPicture: {path}\n(The big picture is now. The small ones under it are the moments right after what you did.)"


def code_box():
    """Is there a box for a texted code on the screen?"""
    js = """(()=>{const f=(r)=>{for(const e of r.querySelectorAll('*')){if(e.tagName==='INPUT'&&e.autocomplete==='one-time-code'&&e.getClientRects().length)return true;if(e.shadowRoot&&f(e.shadowRoot))return true}return false};return f(document)?'yes':'no'})()"""
    return "yes" in ab("eval", js)


def code_from_phone():
    if SETTINGS.get("code"):           # a copy of the site where one code always works
        return SETTINGS["code"]
    for _ in range(8):                 # the real thing: wait for the text, use each code once
        for ts, body in reversed(LETTERS.texts(state["since"])):
            m = re.search(r"\b(\d{4,8})\b", body)
            if m and re.search(r"code|pin|verif", body, re.I) and ts > state.get("code_used", 0):
                state["code_used"] = ts
                save()
                return m[1]
        time.sleep(4)
    return None


def render_pdf(data, stem):
    pdf = os.path.join(RUN, "docs", stem + ".pdf")
    open(pdf, "wb").write(data)
    out = os.path.join(SEEN, stem)
    subprocess.run(["pdftoppm", "-png", "-r", "80", pdf, out], check=True)
    return sorted(os.path.join(SEEN, f) for f in os.listdir(SEEN) if f.startswith(stem) and f.endswith(".png"))


def reader_shot(url, png, size, *how):
    subprocess.run(["agent-browser", "--session", READER, *LOCAL, "open", url], capture_output=True, timeout=60)
    subprocess.run(["agent-browser", "--session", READER, "set", "viewport", *map(str, size)], capture_output=True, timeout=40)
    time.sleep(2)
    subprocess.run(["agent-browser", "--session", READER, "screenshot", *how, png], capture_output=True, timeout=40)


def cmd_inbox():
    rows = LETTERS.mails(state["since"])[:6]
    if not rows:
        sees("inbox", words="Your inbox has nothing new yet.", mails=[])
        return "Your inbox has nothing new yet."
    state["mail"] = [i for i, _ in rows]
    save()
    lines = [f"{n}. From: {line}" for n, (_, line) in enumerate(rows, 1)]
    sees("inbox", words=" / ".join(lines), mails=[line for _, line in rows])
    return "Your inbox, newest first:\n" + "\n".join(lines) + "\n`inbox 1` opens the first one."


def cmd_mail(i):
    ids = state.get("mail") or []
    if not 1 <= i <= len(ids):
        return "There is no mail with that number."
    mail = LETTERS.open_mail(ids[i - 1], os.path.join(RUN, "docs"))
    if not mail:
        return "The mail does not open."
    out = [f"From: {mail['from']}\nSubject: {mail['subject']}"]
    stem = f"mail-{state['n']:04d}-{i}"
    letter, attached = [], []
    if mail["html"]:
        png = os.path.join(SEEN, stem + ".png")
        reader_shot("file://" + urllib.parse.quote(mail["html"]), png, (720, 900), "--full")
        letter = [png]
        out.append(f"Picture of the mail: {png}")
    else:
        out.append(hide(mail["text"])[:1500])
    for f in mail["files"]:
        name = os.path.basename(f)
        if name.lower().endswith(".pdf") and os.path.exists(f):
            pages = render_pdf(open(f, "rb").read(), f"{stem}-file{len(attached) + 1}")
            attached += pages
            out.append(f"Attached: {name}. Pages: " + ", ".join(pages))
        else:
            out.append(f"Attached: {name}")
    sees("mail", letter + attached, "\n".join(out), sender=mail["from"], subject=mail["subject"], letter=len(letter), text=hide(mail["text"])[:1500])
    return "\n".join(out)


def cmd_phone(arg):
    msgs = LETTERS.texts(state["since"])
    if arg == "open":
        urls = re.findall(r"https?://\S+", msgs[-1][1]) if msgs else []
        if not urls:
            return "There is no link in the newest text."
        url = urls[0].rstrip(".,)")
        phone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
        data = subprocess.run(["curl", "-skL" if LOCAL else "-sL", "-A", phone, url], capture_output=True, timeout=60).stdout
        if data[:4] == b"%PDF":
            pages = render_pdf(data, f"text-{state['n']:04d}-pdf")
            sees("document", pages, "The link opens a document on your phone.")
            return "The link opens a document on your phone. Pages: " + ", ".join(pages)
        png = os.path.join(SEEN, f"text-{state['n']:04d}.png")
        reader_shot(url, png, (390, 844))
        sees("link", [png], "The link opens a page on your phone.")
        return f"The link opens a page on your phone. Picture: {png}"
    if SETTINGS.get("code") and code_box():
        msgs = msgs + [(time.time() - 20, "Your code is ••••")]
    if not msgs:
        sees("phone", words="Your phone: no new texts.", texts=[])
        return "Your phone: no new texts."
    lines = []
    for ts, body in msgs[-4:]:
        ago = int(time.time() - ts)
        lines.append(f"- {ago // 60} min {ago % 60} s ago: {hide(body)}")
    sees("phone", words=" / ".join(lines), texts=[hide(body) for _, body in msgs[-4:]])
    code = "\n(You can read the code just fine. To put it in, type: the code)" if "••••" in " ".join(lines) else ""   # hidden from the log and the film, not a fault of the site
    return "Your phone, oldest to newest:\n" + "\n".join(lines) + code + "\n(`phone open` opens the link in the newest one.)"


HELP = """What you can do, one thing at a time:
  me look                          look at the screen again
  me read X Y                      lean in and read the small print around that spot (twice per look at most)
  me click X Y "what I'm doing and what I expect"
  me doubleclick X Y "..."
  me hover X Y "..."               just move the mouse there
  me type "text" ["what I expect"] types where the cursor is. For your own details type exactly: my first name, my last name, my name, my email, my phone, the code
  me press Enter                   (or Tab, Escape, Backspace)
  me clear                         empties the box the cursor is in
  me pick "choice"                 chooses from a drop-down list you just clicked
  me scroll X Y down|up            scrolls whatever is under that spot
  me wait "..."                    give it a few seconds
  me back | me reload | me home | me close tab
  me say "..."                     think out loud
  me weird "..."                   something glitched or confused you: keeps the film and a picture of it
  me stuck "..."                   you tried twice and give up on this
  me photo X Y "note"              snap a picture of part of the screen with your phone, to compare later
  me photos                        look at your snaps
  me phone | me phone open         your text messages
  me inbox | me inbox 1            your mail
  me next                          what you feel like doing next"""


def need_words(words):
    if len((words or "").strip()) < 12:
        return 'Say out loud first what you are doing and what you expect, for example: me click 700 400 "I\'d open this one, I expect the car\'s page".'


def handle(a):
    if not a:
        return HELP
    c, rest = a[0], a[1:]
    if c in ("help", "-h", "--help"):
        return HELP
    if c == "look":
        log("look")
        return f"Picture: {glance()}"
    if c == "read":
        if state["reads"] >= 2:
            return "You have read enough for one look. Do something, or look again."
        x, y = int(rest[0]), int(rest[1])
        state["reads"] += 1
        raw = os.path.join(RUN, "raw", f"{state['n']:04d}.png")
        rw, rh = 460, 260
        fx, fy = max(0, min(W - rw, x - rw // 2)), max(0, min(H - rh, y - rh // 2))
        out = os.path.join(SEEN, f"read-{state['n']:04d}-{state['reads']}.png")
        ff("-i", raw, "-vf", f"scale={W}:{H},crop={rw}:{rh}:{fx}:{fy},scale={rw * 2}:{rh * 2}", "-frames:v", 1, out)
        log("read", x=x, y=y)
        sees("close", [out])
        save()
        return f"Picture: {out}"
    if c in ("click", "doubleclick", "hover"):
        x, y = int(rest[0]), int(rest[1])
        words = " ".join(rest[2:])
        bad = need_words(words)
        if bad:
            return bad
        log(c, x=x, y=y, words=words)
        state["pointer"] = [x, y]
        select = ""
        if c != "hover":
            select = deep("if(e&&e.tagName==='SELECT')return JSON.stringify([...e.options].map(o=>o.text.trim()).slice(0,60));return ''")
        if select and select not in ('""', "''") and "[" in select:
            try:
                opts = json.loads(json.loads(select))
            except Exception:
                opts = []
            if opts:
                state["select"] = [x, y]
                save()
                return "A list drops down: " + " | ".join(opts) + '\nChoose with: me pick "..."'

        def do():
            ab("mouse", "move", x, y, "--human", "--duration", 350)
            if c != "hover":
                for _ in range(2 if c == "doubleclick" else 1):
                    ab("mouse", "down")
                    ab("mouse", "up")
        p, extra = act(do)
        return picture(p, extra.strip())
    if c == "pick":
        want = " ".join(rest)
        x, y = state.get("select") or state["pointer"]
        state["pointer"] = [x, y]
        log("pick", words=want)
        js = "if(!e||e.tagName!=='SELECT')return 'no list';const o=[...e.options].find(o=>o.text.trim().toLowerCase()===%s.toLowerCase());if(!o)return 'not in the list';const d=Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set;d.call(e,o.value);e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));return 'ok'" % json.dumps(want)
        r = {}

        def do():
            r["v"] = deep(js)
        p, extra = act(do)
        if "ok" not in r["v"]:
            return "That choice did not work: " + r["v"]
        return picture(p, extra.strip())
    if c == "type":
        text = rest[0]
        words = " ".join(rest[1:])
        shown = text
        key = text.strip().lower()
        if key in ("my first name", "my last name", "my name", "my email", "my phone"):
            text = mine(key[3:])
        elif key == "the code":
            code = code_from_phone()
            if not code:
                log("type", words="the code", note="no code on the phone")
                return "You look at your phone. No code has come."
            text = code
        spot = ab("eval", "(()=>{let e=document.activeElement;while(e&&e.shadowRoot&&e.shadowRoot.activeElement)e=e.shadowRoot.activeElement;return e&&(e.isContentEditable||/^(TEXTAREA)$/.test(e.tagName)||(e.tagName==='INPUT'&&!/^(checkbox|radio|button|submit|range)$/.test(e.type)))?'box':'none'})()")
        if "box" not in spot:
            log("type", words=shown, expect=words, note="cursor not in a box")
            return "You type, but nothing shows up anywhere. The cursor isn't in a box."
        log("type", words=shown, expect=words)
        p, extra = act(lambda: ab("keyboard", "type", text), waits=(0.3, 0.7))
        return picture(p, extra.strip())
    if c == "press":
        log("press", words=rest[0])
        p, extra = act(lambda: ab("press", rest[0]))
        return picture(p, extra.strip())
    if c == "clear":
        log("clear")

        def do():
            ab("eval", "(()=>{let e=document.activeElement;while(e&&e.shadowRoot&&e.shadowRoot.activeElement)e=e.shadowRoot.activeElement;if(e&&e.select)e.select()})()")
            ab("press", "Backspace")
        p, extra = act(do, waits=(0.3,))
        return picture(p)
    if c == "scroll":
        x, y, d = int(rest[0]), int(rest[1]), (rest[2] if len(rest) > 2 else "down")
        state["pointer"] = [x, y]
        log("scroll", x=x, y=y, words=d)

        def do():
            ab("mouse", "move", x, y)
            url = ab("get", "cdp-url").split()[-1]
            here = ab("get", "url").split()[-1]
            subprocess.run(["node", os.path.join(HERE, "wheel.mjs"), url, str(x), str(y), "110" if d == "down" else "-110", "4"], env={**os.environ, "PAGE_URL": here}, timeout=20)
        p, extra = act(do, waits=(0.6,))
        return f"Picture: {p}"
    if c == "wait":
        log("wait", words=" ".join(rest))
        time.sleep(4)
        return f"Picture: {glance()}"
    if c in ("back", "reload", "home"):
        log(c, words=" ".join(rest))
        go = {"back": lambda: ab("back"), "reload": lambda: ab("reload"), "home": lambda: ab("open", HOME)}[c]
        p, extra = act(go, waits=(0.5, 1.5, 3))
        return picture(p, extra.strip())
    if c == "close":
        log("close tab")
        ab("tab", "close")
        return f"Picture: {glance()}"
    if c == "say":
        log("say", words=" ".join(rest))
        return "ok"
    if c == "weird":
        words = " ".join(rest)
        n = len([1 for l in open(os.path.join(RUN, "log.jsonl")) if '"weird"' in l]) + 1
        src = os.path.join(RUN, "raw", f"{state['n']:04d}.png")
        os.makedirs(os.path.join(RUN, "weird"), exist_ok=True)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(RUN, "weird", f"{n:02d}.png"))
        log("weird", n=n, words=words)
        return f"Kept as number {n} (the last half minute of film and a picture)."
    if c == "stuck":
        log("stuck", words=" ".join(rest))
        return "Fine, leave it. `me next` when you are ready."
    if c == "photo":
        x, y = int(rest[0]), int(rest[1])
        note = " ".join(rest[2:])
        raw = raw_shot(f"photo-{len(state['photos']) + 1}.png")
        pw, ph = 760, 480
        fx, fy = max(0, min(W - pw, x - pw // 2)), max(0, min(H - ph, y - ph // 2))
        out = os.path.join(SEEN, f"photo-{len(state['photos']) + 1}.png")
        ff("-i", raw, "-vf", f"scale={W}:{H},crop={pw}:{ph}:{fx}:{fy}", "-frames:v", 1, out)
        state["photos"].append([out, note])
        log("photo", words=note)
        sees("photos", [out])
        save()
        return f"Snapped. Picture: {out}"
    if c == "photos":
        log("photos")
        sees("photos", [p for p, _ in state["photos"]])
        return "\n".join(f"{p}  ({n})" for p, n in state["photos"]) or "No snaps yet."
    if c == "phone":
        log("phone", words=" ".join(rest))
        return cmd_phone(rest[0] if rest else "")
    if c == "inbox":
        log("inbox", words=" ".join(rest))
        return cmd_mail(int(rest[0])) if rest else cmd_inbox()
    if c == "next":
        state["card"] += 1
        save()
        if state["card"] >= len(CARDS):
            log("end")
            return "That's it. You're done for today. Stop recording: say goodbye to your team in two or three sentences, what you liked and what bugged you most."
        log("card", n=state["card"] + 1, words=CARDS[state["card"]])
        return CARDS[state["card"]]
    return "You can't do that. " + HELP


lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        args = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or "[]")
        with lock:
            try:
                out = handle(args)
            except Exception as e:
                log("tool error", words=repr(e), args=args)
                out = "Your hand slipped. Look again and try once more."
            save()
        data = (out + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


save()
print("ready", PORT, flush=True)
HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
