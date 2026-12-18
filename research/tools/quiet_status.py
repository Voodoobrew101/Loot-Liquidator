#!/usr/bin/env python3
"""Keep the research agents' quiet-status notes small.

Each research agent reads its own file in research/coordination/quiet-status/ at the start of every
run. By December 2026 those files had grown to 0.2-2 MB each because every run copied all earlier
entries forward, so each hourly run spent most of its budget re-reading old notes.

  python3 research/tools/quiet_status.py check      fail if any role file is over the size limit
  python3 research/tools/quiet_status.py compact    shrink every role file (owner-run, not routine)

compact keeps the current-state fields of each role file and moves everything else out:
  - one short line per searched source or dropped note goes to quiet-status/searched/<role>.jsonl,
    which agents search (for example with grep) before opening a source, instead of reading it whole;
  - the full pre-compaction file stays in git history, and the role file records the commit, path
    and URL. Routine runs should not read that history.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOTES = os.path.join(ROOT, "research", "coordination", "quiet-status")
SEARCHED = os.path.join(NOTES, "searched")
REPO_URL = "https://github.com/Voodoobrew101/Loot-Liquidator"
LIMIT_BYTES = 20 * 1024

# Current-state fields kept in the role file. Everything else is history.
CORE = [
    "role", "agent", "branch", "updated_at", "status", "task_ids", "exact_gaps_targeted",
    "next_concrete_step", "next", "latest_run", "numeric_summary", "current_search_delta",
    "verified_commit_sha", "verified_parent_sha",
]
# List fields kept, newest entries only.
RECENT = {"blockers": 8, "source_links": 8, "source_urls": 8, "evidence_files": 8}
MAX_TEXT = 700          # characters per kept text field
MAX_NOTE = 180          # characters per line in the searched index
URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")
DATE_RE = re.compile(r"(20\d\d-\d\d-\d\d)")


def role_files():
    return sorted(f for f in os.listdir(NOTES) if f.endswith(".json"))


def short(value, limit):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "\u2026"


def keep(value, depth=0):
    """A kept field, cut down so one field can't grow the file again."""
    if isinstance(value, str):
        return short(value, MAX_TEXT if depth == 0 else 240)
    if len(json.dumps(value, ensure_ascii=False)) <= MAX_TEXT:
        return value
    if isinstance(value, dict) and depth == 0:
        return {k: keep(v, 1) for k, v in list(value.items())[:8]}
    if isinstance(value, list) and depth == 0:
        return [keep(v, 1) for v in value[-3:]]
    return short(value, 240)


def urls_in(value):
    found = URL_RE.findall(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))
    out = []
    for u in found:
        u = u.rstrip(".,;")
        if u not in out:
            out.append(u)
    return out


def first(d, *names):
    for n in names:
        if isinstance(d, dict) and d.get(n) not in (None, "", []):
            return d[n]
    return None


def index_line(kind, item):
    """One short, searchable line for a searched source or a dropped note."""
    urls = urls_in(item)
    date = first(item, "screened_on", "date", "checked_at", "updated_at", "checked_on")
    if not isinstance(date, str):
        m = DATE_RE.search(item if isinstance(item, str) else json.dumps(item, ensure_ascii=False))
        date = m.group(1) if m else None
    task = first(item, "task", "task_ids", "task_id")
    note = first(item, "disposition", "decision", "status", "category", "result", "scope", "reason", "summary")
    if note is None:
        note = item
    line = {"kind": kind}
    if urls:
        line["source"] = urls[0]
    if len(urls) > 1:
        line["also"] = urls[1:3]
    if date:
        line["date"] = date[:10]
    if task:
        line["task"] = short(task, 60)
    # A line with no link keeps more text, since the text is all there is to search.
    line["note"] = short(note, MAX_NOTE if urls else 2 * MAX_NOTE)
    return line


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, capture_output=True, text=True).stdout.strip()


def compact():
    head = git("rev-parse", "HEAD")
    os.makedirs(SEARCHED, exist_ok=True)
    for name in role_files():
        path = os.path.join(NOTES, name)
        rel = os.path.relpath(path, ROOT)
        role = name[:-5]
        before = os.path.getsize(path)
        data = json.load(open(path, encoding="utf-8"))

        lines = []
        for key, value in data.items():
            if key in CORE:
                continue
            # Bookkeeping (old commit IDs, counts, flags) stays in git history only.
            if not isinstance(value, (list, dict)) and not urls_in(value) and len(str(value)) < 80:
                continue
            if key in RECENT and isinstance(value, list):
                lines += [index_line(key, v) for v in value[: -RECENT[key]]]
                continue
            if key in ("exhausted_sources",) or isinstance(value, list):
                kind = "searched" if key == "exhausted_sources" else key
                lines += [index_line(kind, v) for v in (value if isinstance(value, list) else [value])]
            else:
                lines.append(index_line(key, value))

        index_rel = os.path.relpath(os.path.join(SEARCHED, role + ".jsonl"), ROOT)
        index_path = os.path.join(ROOT, index_rel)
        existing = []
        if os.path.exists(index_path):
            existing = [l for l in open(index_path, encoding="utf-8").read().splitlines() if l.strip()]
        with open(index_path, "w", encoding="utf-8") as fh:
            for l in existing:
                fh.write(l + "\n")
            for l in lines:
                fh.write(json.dumps(l, ensure_ascii=False, separators=(",", ":")) + "\n")

        out = {k: keep(data[k]) for k in CORE if k in data}
        for key, n in RECENT.items():
            if isinstance(data.get(key), list):
                out[key] = [keep(v) for v in data[key][-n:]]
        out["searched_sources"] = {
            "file": index_rel,
            "lines": len(existing) + len(lines),
            "how_to_use": ("Before opening a source, search this file for its URL or name (for example "
                           "grep -i). Do not read the whole file. When a source turns out to be exhausted, "
                           "append one short line in the same format."),
        }
        out["history"] = {
            "note": ("Owner compaction on 2026-12-17 (see research/v3/README.md). The full earlier notes are "
                     "preserved in git at the commit below. Do not read them in routine runs, and do not "
                     "restore removed entries into this file."),
            "commit": head,
            "path": rel,
            "url": f"{REPO_URL}/blob/{head}/{rel}",
            "bytes_before": before,
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(f"{role:13s} {before // 1024:6d} KB -> {os.path.getsize(path) // 1024:3d} KB, "
              f"{len(lines)} lines moved to {index_rel}")


def check():
    if not os.path.isdir(NOTES):
        print("No research/coordination/quiet-status folder on this branch; nothing to check.")
        return 0
    bad = []
    for name in role_files():
        size = os.path.getsize(os.path.join(NOTES, name))
        flag = "OK " if size <= LIMIT_BYTES else "TOO BIG"
        print(f"{flag} {size // 1024:6d} KB  research/coordination/quiet-status/{name}")
        if size > LIMIT_BYTES:
            bad.append(name)
    if bad:
        print(f"\nOver the {LIMIT_BYTES // 1024} KB limit: {', '.join(bad)}.\n"
              "Each run should replace its current-state fields, not copy earlier entries forward. Put one short "
              "line per searched source in quiet-status/searched/<role>.jsonl instead. See research/v3/README.md.")
        return 1
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "compact":
        compact()
        sys.exit(check())
    if cmd == "check":
        sys.exit(check())
    sys.exit(__doc__)
