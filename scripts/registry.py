#!/usr/bin/env python3
"""Hackathon registry upkeep. Stdlib only.

Usage:
  echo '<json or jsonl>' | registry.py upsert
  registry.py expire
  registry.py list [--zone Z1] [--active]
  registry.py get <id>
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.environ.get("HACKATHON_ROOT") or os.path.join(
    os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")), "hackathon-team")
REG = os.path.join(ROOT, "data", "registry.jsonl")
ARCHIVE = os.path.join(ROOT, "data", "archive.jsonl")
ACTIVE_STAGES = {"JOINED", "IDEATING", "IDEA_APPROVED", "BUILDING", "TESTING",
                 "RECORDING", "WRITING", "FINAL_REVIEW", "READY_TO_SUBMIT", "SUBMITTED"}
FACT_KEYS = ("deadline", "prize_usd_total", "prize_count", "registrants",
             "judging_criteria", "requirements", "tracks", "eligibility_ok")


def now():
    return datetime.now(timezone.utc)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def norm_url(u):
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.split("?")[0].split("#")[0].rstrip("/")


def parse_dt(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def load(path=REG):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def save(rows, path=REG):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def find(rows, item):
    u = norm_url(item.get("url"))
    key = item.get("id")
    name_key = slug(f"{item.get('platform', '')}-{item.get('name', '')}")
    for i, r in enumerate(rows):
        if key and r.get("id") == key:
            return i
        if u and norm_url(r.get("url")) == u:
            return i
        if name_key and slug(f"{r.get('platform', '')}-{r.get('name', '')}") == name_key:
            return i
    return -1


def upsert(items):
    rows = load()
    today = now().date().isoformat()
    new = upd = 0
    for it in items:
        i = find(rows, it)
        if i < 0:
            if not it.get("id"):
                it["id"] = slug(f"{it.get('platform', '')}-{it.get('name', '')}")
            if not it["id"] or not it.get("url"):
                print(f"skipped item without name/platform/url: {it}", file=sys.stderr)
                continue
            it.setdefault("first_seen", today)
            it["last_checked"] = today
            it.setdefault("stage", "DISCOVERED")
            rows.append(it)
            new += 1
        else:
            old = rows[i]
            facts_changed = any(k in it and it[k] != old.get(k) for k in FACT_KEYS)
            locked = {"id", "first_seen"} | ({"url"} if old.get("url") else set())
            merged = {**old, **{k: v for k, v in it.items() if v is not None and k not in locked}}
            merged["first_seen"] = old.get("first_seen", today)
            merged["last_checked"] = today
            if facts_changed:
                merged["facts_changed"] = True
            rows[i] = merged
            upd += 1
    save(rows)
    print(json.dumps({"new": new, "updated": upd, "total": len(rows)}))


def expire():
    rows = load()
    keep, gone = [], []
    t = now()
    for r in rows:
        d = parse_dt(r.get("deadline"))
        if d and d < t and r.get("stage") not in ACTIVE_STAGES:
            gone.append(r)
        else:
            keep.append(r)
    if gone:
        arch = load(ARCHIVE) + gone
        save(arch, ARCHIVE)
    save(keep)
    print(json.dumps({"expired": len(gone), "remaining": len(keep)}))


def read_stdin_items():
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        return [json.loads(l) for l in raw.splitlines() if l.strip()]


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd == "upsert":
        upsert(read_stdin_items())
    elif cmd == "expire":
        expire()
    elif cmd == "list":
        rows = load()
        if "--zone" in argv:
            z = argv[argv.index("--zone") + 1]
            rows = [r for r in rows if r.get("zone") == z]
        if "--active" in argv:
            rows = [r for r in rows if r.get("stage") in ACTIVE_STAGES]
        rows.sort(key=lambda r: -(r.get("priority") or 0))
        for r in rows:
            print(f"{r.get('zone', '-'):4} {r.get('win_score', '-'):>5} {r.get('priority', '-'):>6}  "
                  f"{r.get('stage', '-'):15} {r['id']}  {r.get('deadline', '')}")
    elif cmd == "get":
        rows = load()
        hit = [r for r in rows if r.get("id") == argv[1]]
        print(json.dumps(hit[0] if hit else None, indent=2, ensure_ascii=False))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
