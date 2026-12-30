#!/usr/bin/env python3
"""./show.py <name> [from line] [--odd]: what Rick did and said, with the time. --odd: only what was weird or got him stuck."""
import json, os, sys

args = [a for a in sys.argv[1:] if a != "--odd"]
if not args:
    sys.exit(__doc__)
start = int(args[1]) if len(args) > 1 else 0
log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", args[0], "log.jsonl")
for i, line in enumerate(open(log)):
    row = json.loads(line)
    if i < start or ("--odd" in sys.argv and row["kind"] not in ("weird", "stuck")):
        continue
    if row["kind"] == "sees" and not row["words"]:
        continue                       # a picture of the page: nothing to read here
    where = f"@{row['x']},{row['y']}" if "x" in row else ""
    print(i, row["clock"], row["kind"], row.get("on", row.get("n", "")), "|", (row.get("words") or "")[:420].replace("\n", " / "), where)
