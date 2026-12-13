#!/usr/bin/env python3
"""tasks_tool.py — read and update tasks.json for task-prompt-manager.html.

Author: Joseph Jiang · © 2026 ActuaViz Co., Ltd. All rights reserved.

Usage (run from the repo root, or pass --file):
  python tasks_tool.py list [--status pending,awaiting]
  python tasks_tool.py show <id|no>
  python tasks_tool.py start <id|no>
  python tasks_tool.py complete <id|no> --result-file result.md [--output path ...]
  python tasks_tool.py fail <id|no> --note "why it failed"
  python tasks_tool.py validate

<id|no> accepts the task id (e.g. t1abc23) or its number (e.g. 3 or #03).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("pending", "awaiting", "completed")
STATUS_LABEL = {"pending": "⚪ 未執行", "awaiting": "🟠 待回傳", "completed": "🟢 已完成"}


def now_iso() -> str:
    """UTC ISO-8601 with milliseconds and Z — same format the HTML page writes."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def load(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"ERROR: {path} not found")
    text = path.read_text(encoding="utf-8-sig").strip()
    data = json.loads(text) if text else {"version": 1, "tasks": []}
    if isinstance(data, list):  # tolerate a bare array
        data = {"version": 1, "tasks": data}
    if not isinstance(data.get("tasks"), list):
        sys.exit("ERROR: tasks.json has no 'tasks' array")
    return data


def save(path: Path, data: dict) -> None:
    data["version"] = data.get("version", 1)
    data["updatedAt"] = now_iso()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def find(data: dict, key: str) -> dict:
    key = key.strip().lstrip("#")
    for t in data["tasks"]:
        if t.get("id") == key:
            return t
    if key.isdigit():
        for t in data["tasks"]:
            if int(t.get("no", -1)) == int(key):
                return t
    sys.exit(f"ERROR: task '{key}' not found")


def label(t: dict) -> str:
    return f"#{int(t.get('no', 0)):02d}"


def cmd_list(data: dict, args) -> None:
    wanted = set(args.status.split(",")) if args.status else set(STATUSES)
    rows = [t for t in data["tasks"] if t.get("status", "pending") in wanted]
    rows.sort(key=lambda t: int(t.get("no", 0)))
    for t in rows:
        st = t.get("status", "pending")
        print(f"{label(t)}\t{t.get('id')}\t{STATUS_LABEL.get(st, st)}\t{t.get('name', '')}")
    total = len(data["tasks"])
    done = sum(1 for t in data["tasks"] if t.get("status") == "completed")
    print(f"-- {len(rows)} shown · total {total} · completed {done} · open {total - done}")


def cmd_show(data: dict, args) -> None:
    t = find(data, args.task)
    print(f"{label(t)} {t.get('name', '')}  [{t.get('status', 'pending')}]  id={t.get('id')}")
    print(f"\n## 任務說明 Description\n{t.get('desc', '')}")
    print(f"\n## 提示詞 Prompt\n{t.get('prompt', '')}")
    print("\n## 預期回傳 Expected Output")
    print(f"- 必要資訊 Required Info: {t.get('info', '')}")
    print(f"- 資料欄位 Data Fields: {t.get('fields', '')}")
    print(f"- 輸出格式 Output Format: {t.get('format', '')}")
    if t.get("result"):
        print(f"\n## 既有結果 Existing Result\n{t['result']}")
    if t.get("outputs"):
        print("\n## 既有產出 Existing Outputs\n" + "\n".join(f"- {p}" for p in t["outputs"]))


def cmd_start(data: dict, args, path: Path) -> None:
    t = find(data, args.task)
    if t.get("status") == "completed":
        sys.exit(f"ERROR: {label(t)} is already completed")
    t["status"] = "awaiting"
    t["copiedAt"] = t.get("copiedAt") or now_iso()
    t["updatedAt"] = now_iso()
    save(path, data)
    print(f"{label(t)} -> awaiting")


def cmd_complete(data: dict, args, path: Path) -> None:
    t = find(data, args.task)
    result = Path(args.result_file).read_text(encoding="utf-8-sig") if args.result_file else (args.result or "")
    if not result.strip():
        sys.exit("ERROR: result is empty (use --result-file or --result)")
    repo_root = path.parent
    outputs = []
    for p in args.output or []:
        rel = Path(p).as_posix()
        while rel.startswith("./"):
            rel = rel[2:]
        if not (repo_root / rel).exists():
            sys.exit(f"ERROR: output file not found: {rel}")
        outputs.append(rel)
    ts = now_iso()
    t.update(result=result.rstrip() + "\n", outputs=outputs, status="completed",
             completedAt=ts, updatedAt=ts)
    t["copiedAt"] = t.get("copiedAt") or ts
    save(path, data)
    print(f"{label(t)} -> completed ({len(outputs)} output files)")


def cmd_fail(data: dict, args, path: Path) -> None:
    t = find(data, args.task)
    ts = now_iso()
    note = f"[執行失敗 {ts}] {args.note}".strip()
    t["result"] = (t.get("result", "").rstrip() + "\n\n" + note).strip() + "\n"
    t["status"] = "awaiting"
    t["copiedAt"] = t.get("copiedAt") or ts
    t["completedAt"] = None
    t["updatedAt"] = ts
    save(path, data)
    print(f"{label(t)} -> awaiting (failure noted)")


def cmd_validate(data: dict, path: Path) -> None:
    problems = []
    ids, nos = set(), set()
    for i, t in enumerate(data["tasks"]):
        tag = f"tasks[{i}]"
        for f in ("id", "name", "prompt", "status"):
            if not t.get(f):
                problems.append(f"{tag}: missing '{f}'")
        if t.get("status") not in STATUSES:
            problems.append(f"{tag}: invalid status {t.get('status')!r}")
        if t.get("status") == "completed" and not (t.get("result") or "").strip():
            problems.append(f"{tag}: completed but result is empty")
        if t.get("id") in ids:
            problems.append(f"{tag}: duplicate id {t.get('id')}")
        if t.get("no") in nos:
            problems.append(f"{tag}: duplicate no {t.get('no')}")
        ids.add(t.get("id")); nos.add(t.get("no"))
        for p in t.get("outputs") or []:
            if not (path.parent / p).exists():
                problems.append(f"{tag}: output not found {p}")
    if problems:
        print("\n".join(problems)); sys.exit(1)
    print(f"OK: {len(data['tasks'])} tasks valid")


def main() -> None:
    ap = argparse.ArgumentParser(description="Manage tasks.json for task-prompt-manager.html")
    ap.add_argument("--file", default="tasks.json", help="path to tasks.json (default: ./tasks.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("--status")
    p = sub.add_parser("show"); p.add_argument("task")
    p = sub.add_parser("start"); p.add_argument("task")
    p = sub.add_parser("complete"); p.add_argument("task")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--result-file"); g.add_argument("--result")
    p.add_argument("--output", action="append", help="repo-relative output file; repeatable")
    p = sub.add_parser("fail"); p.add_argument("task"); p.add_argument("--note", required=True)
    sub.add_parser("validate")
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    path = Path(args.file).resolve()
    data = load(path)
    {
        "list": lambda: cmd_list(data, args),
        "show": lambda: cmd_show(data, args),
        "start": lambda: cmd_start(data, args, path),
        "complete": lambda: cmd_complete(data, args, path),
        "fail": lambda: cmd_fail(data, args, path),
        "validate": lambda: cmd_validate(data, path),
    }[args.cmd]()


if __name__ == "__main__":
    main()
