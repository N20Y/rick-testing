"""Rick's phone and inbox. Two ways to fill them.

Folder: your app, or a copy of it, writes each text and mail into a folder. Nothing is really sent.
Live:   real texts come from Twilio, real mail from Gmail through the `gog` command. Read only.

Both answer the same three questions:
  texts(since)          -> [(time, words)], oldest first
  mails(since)          -> [(id, "From | Subject | when")], newest first
  open_mail(id, docs)   -> {"from", "subject", "html" (path or None), "text", "files" (paths)}
"""
import base64, json, os, subprocess, time, urllib.parse, urllib.request
from email.utils import parsedate_to_datetime


class Folder:
    """outbox/<any name>/message.json, one folder per message.

    A text: {"kind": "text", "words": "Your quote is ready: https://..."}
    A mail: {"kind": "mail", "from": "The shop", "subject": "Your quote", "words": "plain text"}
            Put letter.html (the mail as it looks) and any attachments in the same folder.
    """

    def __init__(self, settings, here):
        self.box = os.path.join(here, settings.get("outbox", "outbox"))

    def _messages(self, kind, since):
        out = []
        for name in os.listdir(self.box) if os.path.isdir(self.box) else []:
            f = os.path.join(self.box, name, "message.json")
            if not os.path.exists(f):
                continue
            message, at = json.load(open(f)), os.path.getmtime(f)
            if message["kind"] == kind and at >= since - 5:
                out.append((at, message, name))
        return sorted(out, key=lambda row: row[0])

    def texts(self, since):
        return [(at, m.get("words", "")) for at, m, _ in self._messages("text", since)]

    def mails(self, since):
        rows = reversed(self._messages("mail", since))
        return [(name, f"{m.get('from', '?')} | {m.get('subject', '?')} | {int(time.time() - at) // 60} min ago") for at, m, name in rows]

    def open_mail(self, name, docs):
        folder = os.path.join(self.box, name)
        m = json.load(open(os.path.join(folder, "message.json")))
        letter = os.path.join(folder, "letter.html")
        files = [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f not in ("message.json", "letter.html")]
        return {"from": m.get("from", "?"), "subject": m.get("subject", "?"), "html": letter if os.path.exists(letter) else None, "text": m.get("words", ""), "files": files}


class Live:
    """Needs TWILIO_ACCOUNT_SID, TWILIO_API_KEY_SID and TWILIO_API_KEY_SECRET in the environment,
    and "gmail_account" and "mail_from" (a Gmail search, such as "from:shop.example") in settings.json."""

    def __init__(self, settings, here):
        self.phone = settings["shopper"]["phone"]
        self.account = settings["gmail_account"]
        self.mail_from = settings["mail_from"]

    def texts(self, since):
        sid = os.environ["TWILIO_ACCOUNT_SID"]
        key = f"{os.environ['TWILIO_API_KEY_SID']}:{os.environ['TWILIO_API_KEY_SECRET']}"
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json?PageSize=20&To={urllib.parse.quote('+1' + self.phone)}"
        req = urllib.request.Request(url, headers={"Authorization": "Basic " + base64.b64encode(key.encode()).decode()})
        rows = json.load(urllib.request.urlopen(req, timeout=20))["messages"]
        out = [(parsedate_to_datetime(r["date_created"]).timestamp(), r["body"]) for r in rows]
        return sorted(row for row in out if row[0] >= since - 5)

    def _gog(self, *args):
        p = subprocess.run(["gog", "-a", self.account, "--readonly", "--gmail-no-send", "gmail", *args, "--json"], capture_output=True, text=True, timeout=60)
        return json.loads(p.stdout or "{}")

    def mails(self, since):
        data = self._gog("search", f"in:anywhere after:{int(since)} ({self.mail_from})", "--max", "10")
        out = []
        for r in data.get("threads") or data.get("messages") or []:
            spam = " (this one is in your SPAM folder)" if "SPAM" in (r.get("labels") or r.get("labelIds") or []) else ""
            out.append((r["id"], f"{r.get('from', '?')} | {r.get('subject', '?')} | {r.get('date', '')}{spam}"))
        return out

    def open_mail(self, thread, docs):
        data = self._gog("thread", "get", thread, "--full")
        messages = (data.get("thread") or data).get("messages") or []
        if not messages:
            return None
        message = messages[-1]
        payload = message.get("payload", {})
        heads = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
        bodies, attached = {}, []

        def walk(part):
            body = part.get("body", {})
            if part.get("filename") and body.get("attachmentId"):
                attached.append((os.path.basename(part["filename"]), body["attachmentId"]))
            elif body.get("data"):
                bodies.setdefault(part.get("mimeType"), base64.urlsafe_b64decode(body["data"] + "===").decode("utf8", "replace"))
            for child in part.get("parts") or []:
                walk(child)

        walk(payload)
        letter = None
        if "text/html" in bodies:
            letter = os.path.join(docs, f"mail-{thread}.html")
            open(letter, "w").write(bodies["text/html"])
        files = []
        for name, attachment in attached:
            dest = os.path.join(docs, f"{thread}-{name}")
            subprocess.run(["gog", "-a", self.account, "--readonly", "--gmail-no-send", "gmail", "attachment", message["id"], attachment, "--out", dest], capture_output=True, timeout=60)
            files.append(dest)
        return {"from": heads.get("from", "?"), "subject": heads.get("subject", "?"), "html": letter, "text": bodies.get("text/plain", ""), "files": files}


def open_phone_and_mail(settings, here):
    return {"folder": Folder, "live": Live}[settings.get("phone_and_mail", "folder")](settings, here)
