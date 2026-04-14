#!/usr/bin/env python3
"""
Daily Briefing Generator for Obsidian Brain.

Generates a morning briefing section and prepends it to today's daily note.
Sources: ICS calendar, YouTrack issues, Jira issues, vault open tasks,
Raindrop.io bookmarks.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import urllib.parse
from datetime import datetime, date, timedelta
from pathlib import Path

from icalendar import Calendar
import recurring_ical_events
from dotenv import load_dotenv

# --- Configuration (from .env) ---
_script_dir = Path(__file__).resolve().parent
load_dotenv(_script_dir / ".env")

VAULT_PATH = Path(os.environ.get("VAULT_PATH", str(_script_dir.parent.parent)))
JOURNAL_PATH = VAULT_PATH / "10_Journal"
VAULT_NAME = os.environ.get("VAULT_NAME", VAULT_PATH.name)

ICS_URL = os.environ.get("ICS_URL", "")

RAINDROP_TOKEN = os.environ.get("RAINDROP_TOKEN", "")
RAINDROP_API = "https://api.raindrop.io/rest/v1/raindrops/0"

YOUTRACK_URL = os.environ.get("YOUTRACK_URL", "")
YOUTRACK_TOKEN = os.environ.get("YOUTRACK_TOKEN", "")

JIRA_URL = os.environ.get("JIRA_URL", "")
JIRA_EMAIL = os.environ.get("JIRA_EMAIL", "")
JIRA_API_TOKEN = os.environ.get("JIRA_API_TOKEN", "")
JIRA_EXCLUDED_PROJECTS = os.environ.get("JIRA_EXCLUDED_PROJECTS", "")

DAILY_TEMPLATE = """
## 🎯 Fokus heute
- [ ]

## 📝 Logbuch & Gedanken
- {time} -

## ✅ Aufgaben (Inbox)
- [ ]

---
## 🧠 Gelernt / Notiert
-"""


def fetch_ics_events(target: date) -> list[dict]:
    """Fetch and parse today's events from the ICS calendar feed, including recurring events."""
    if not ICS_URL:
        return []
    try:
        result = subprocess.run(
            ["/usr/bin/curl", "-s", "--max-time", "15", ICS_URL],
            capture_output=True, text=True, timeout=20
        )
        ics_text = result.stdout
        if not ics_text or "BEGIN:VCALENDAR" not in ics_text:
            return []
    except (subprocess.TimeoutExpired, Exception):
        return []

    cal = Calendar.from_ical(ics_text)
    start = datetime.combine(target, datetime.min.time())
    end = datetime.combine(target + timedelta(days=1), datetime.min.time())
    occurrences = recurring_ical_events.of(cal).between(start, end)

    parsed = []
    for ev in occurrences:
        dtstart = ev.get("DTSTART").dt
        dtend = ev.get("DTEND")
        dtend = dtend.dt if dtend else None
        summary = str(ev.get("SUMMARY", "?"))
        location = str(ev.get("LOCATION", "")) if ev.get("LOCATION") else ""

        if isinstance(dtstart, datetime):
            time_start = dtstart.strftime("%H:%M")
            time_end = dtend.strftime("%H:%M") if dtend and isinstance(dtend, datetime) else None
        else:
            time_start = None
            time_end = None

        parsed.append({
            "start": time_start,
            "end": time_end,
            "summary": summary,
            "location": location,
        })

    parsed.sort(key=lambda x: (x["start"] or "99:99"))
    return parsed


def fetch_open_tasks() -> list[dict]:
    """Grep the vault for unchecked tasks, excluding Archive, System, and templates."""
    tasks = []
    exclude_dirs = {"90_Archive", "99_System", ".obsidian", ".git", ".playwright-mcp"}
    exclude_files = {"Daily_Template.md", "Event_Template.md"}

    for md_file in VAULT_PATH.rglob("*.md"):
        if any(part in exclude_dirs for part in md_file.parts):
            continue
        if md_file.name in exclude_files:
            continue

        try:
            content = md_file.read_text(encoding="utf-8")
        except Exception:
            continue

        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("- [ ]") and len(stripped) > 6:
                task_text = stripped[6:].strip()
                if task_text:
                    rel_path = md_file.relative_to(VAULT_PATH)
                    source = md_file.stem
                    tasks.append({
                        "text": task_text,
                        "source": source,
                        "path": str(rel_path),
                        "mtime": md_file.stat().st_mtime,
                    })

    tasks.sort(key=lambda x: -x["mtime"])
    seen = set()
    unique = []
    for t in tasks:
        if t["text"] not in seen:
            seen.add(t["text"])
            unique.append(t)
    return unique


def fetch_raindrop_bookmarks(limit: int = 5) -> list[dict]:
    """Fetch recent bookmarks from Raindrop.io."""
    if not RAINDROP_TOKEN:
        return []
    try:
        result = subprocess.run(
            ["/usr/bin/curl", "-s", "--max-time", "10",
             f"{RAINDROP_API}?sort=-created&perpage={limit}",
             "-H", f"Authorization: Bearer {RAINDROP_TOKEN}"],
            capture_output=True, text=True, timeout=15
        )
        data = json.loads(result.stdout)
        if not data.get("result"):
            return []
        results = []
        generic_patterns = ["linkedin", "aktivität", "instagram", "reddit.com"]
        for item in data.get("items", []):
            title = item.get("title", "?")
            excerpt = item.get("excerpt", "")
            if excerpt and any(p in title.lower() for p in generic_patterns):
                title = excerpt[:120].rsplit(" ", 1)[0] + "…" if len(excerpt) > 120 else excerpt
            results.append({
                "id": item.get("_id"),
                "title": title,
                "link": item.get("link", ""),
                "domain": item.get("domain", ""),
                "tags": item.get("tags", []),
            })
        return results
    except Exception:
        return []


_RD_ID_PATTERN = re.compile(r"- \[x\] .+%%rd:(\d+)%%")


def archive_ticked_raindrop_items():
    """Scan recent daily notes for ticked Raindrop items and archive them."""
    if not RAINDROP_TOKEN:
        return []
    archived = []
    for md_file in sorted(JOURNAL_PATH.glob("*.md"), reverse=True)[:7]:
        try:
            content = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        for match in _RD_ID_PATTERN.finditer(content):
            rd_id = match.group(1)
            try:
                result = subprocess.run(
                    ["/usr/bin/curl", "-s", "--max-time", "10",
                     "-X", "PUT",
                     f"https://api.raindrop.io/rest/v1/raindrop/{rd_id}",
                     "-H", f"Authorization: Bearer {RAINDROP_TOKEN}",
                     "-H", "Content-Type: application/json",
                     "-d", json.dumps({"collection": {"$id": -99}})],
                    capture_output=True, text=True, timeout=15
                )
                data = json.loads(result.stdout)
                if data.get("result"):
                    archived.append(rd_id)
                    print(f"  Archived Raindrop item {rd_id}")
            except Exception:
                pass
    return archived


def fetch_youtrack_issues() -> list[dict]:
    """Fetch open issues assigned to me from YouTrack."""
    if not YOUTRACK_URL or not YOUTRACK_TOKEN:
        return []
    try:
        query = urllib.parse.quote("Assignee: me State: -Resolved State: -Done")
        url = f"{YOUTRACK_URL}/api/issues?query={query}&fields=idReadable,summary,customFields(name,value(name))&$top=20"
        result = subprocess.run(
            ["/usr/bin/curl", "-s", "--max-time", "10", url,
             "-H", f"Authorization: Bearer {YOUTRACK_TOKEN}",
             "-H", "Accept: application/json"],
            capture_output=True, text=True, timeout=15
        )
        issues = json.loads(result.stdout)
        parsed = []
        for issue in issues:
            fields = {}
            for cf in issue.get("customFields", []):
                val = cf.get("value")
                if isinstance(val, dict):
                    fields[cf["name"]] = val.get("name", "")
                elif val is not None:
                    fields[cf["name"]] = str(val)
            parsed.append({
                "id": issue["idReadable"],
                "summary": issue.get("summary", ""),
                "state": fields.get("State", ""),
                "priority": fields.get("Priority", ""),
                "type": fields.get("Type", ""),
                "url": f"{YOUTRACK_URL}/issue/{issue['idReadable']}",
            })
        return parsed
    except Exception:
        return []


def fetch_jira_issues() -> list[dict]:
    """Fetch open issues assigned to me from Jira."""
    if not JIRA_EMAIL or not JIRA_API_TOKEN:
        return []
    try:
        excluded = ""
        if JIRA_EXCLUDED_PROJECTS:
            projects = ", ".join(p.strip() for p in JIRA_EXCLUDED_PROJECTS.split(","))
            excluded = f" AND project NOT IN ({projects})"
        jql = f"assignee = currentUser() AND statusCategory != Done{excluded} ORDER BY updated DESC"
        url = f"{JIRA_URL}/rest/api/3/search/jql"
        auth = base64.b64encode(f"{JIRA_EMAIL}:{JIRA_API_TOKEN}".encode()).decode()
        payload = json.dumps({"jql": jql, "fields": ["summary", "status", "issuetype", "priority", "project"], "maxResults": 20})
        result = subprocess.run(
            ["/usr/bin/curl", "-s", "--max-time", "10", url,
             "-H", f"Authorization: Basic {auth}",
             "-H", "Accept: application/json",
             "-H", "Content-Type: application/json",
             "-d", payload],
            capture_output=True, text=True, timeout=15
        )
        data = json.loads(result.stdout)
        parsed = []
        for issue in data.get("issues", []):
            f = issue.get("fields", {})
            parsed.append({
                "key": issue["key"],
                "summary": f.get("summary", ""),
                "status": f.get("status", {}).get("name", ""),
                "type": f.get("issuetype", {}).get("name", ""),
                "priority": f.get("priority", {}).get("name", ""),
                "project": f.get("project", {}).get("name", ""),
                "url": f"{JIRA_URL}/browse/{issue['key']}",
            })
        return parsed
    except Exception:
        return []


# --- Task Classification ---
# Customize these rules to match your projects and clients.
# Return None to exclude a task (e.g., if it comes from an external tracker).

def _classify_task(task: dict) -> str | None:
    """Classify a task into a project/client group based on text and source."""
    text = task["text"].lower()
    source = task["source"].lower()
    path = task["path"].lower()

    # Example: skip tasks that come from YouTrack (handled separately)
    # if "dai-" in text:
    #     return None

    # Example classification rules — adapt to your projects:
    # if "clientname" in text or "clientname" in source:
    #     return "Client Name"

    if "20_projects" in path:
        return "Projects"
    if "60_events" in path:
        return "Events"
    return "Other"


def _group_tasks(tasks: list[dict]) -> dict[str, list]:
    """Group tasks by project/client, preserving order within groups."""
    grouped: dict[str, list] = {}
    for t in tasks:
        group = _classify_task(t)
        if group is not None:
            grouped.setdefault(group, []).append(t)
    return grouped


def build_briefing(today: datetime) -> str:
    """Assemble the briefing markdown section."""
    date_display = today.strftime("%A, %d. %B %Y")
    lines = [f"## 📋 Briefing — {date_display}", ""]

    # --- Calendar ---
    events = fetch_ics_events(today.date() if isinstance(today, datetime) else today)
    lines.append("### Calendar")
    if events:
        for ev in events:
            if ev["start"]:
                time_str = f"{ev['start']}–{ev['end']}" if ev["end"] else ev["start"]
            else:
                time_str = "all day"
            loc = f" — {ev['location']}" if ev["location"] and "Teams" not in ev["location"] else ""
            teams = " 📎 Teams" if ev.get("location") and "Teams" in ev["location"] else ""
            lines.append(f"- **{time_str}** {ev['summary']}{loc}{teams}")
    else:
        lines.append("- No events today")
    lines.append("")

    # --- YouTrack Issues ---
    yt_issues = fetch_youtrack_issues()
    if yt_issues:
        lines.append("### YouTrack")
        for iss in yt_issues:
            state_tag = f"*({iss['state']}, {iss['priority']})*" if iss["state"] else ""
            lines.append(f"- [ ] [{iss['id']}]({iss['url']}) — {iss['summary']} {state_tag}")
        lines.append("")

    # --- Jira Issues ---
    jira_issues = fetch_jira_issues()
    if jira_issues:
        lines.append("### Jira")
        for iss in jira_issues:
            status_tag = f"*({iss['status']}, {iss['project']})*" if iss["status"] else ""
            lines.append(f"- [ ] [{iss['key']}]({iss['url']}) — {iss['summary']} {status_tag}")
        lines.append("")

    # --- Open Tasks (from vault notes) ---
    tasks = fetch_open_tasks()
    lines.append("### Open Tasks (Vault)")
    if tasks:
        grouped = _group_tasks(tasks)
        count = 0
        for group_name, group_tasks in grouped.items():
            if count >= 15:
                break
            lines.append(f"**{group_name}**:")
            for t in group_tasks:
                if count >= 15:
                    break
                lines.append(f"- [ ] {t['text']}")
                count += 1
        remaining = len(tasks) - count
        if remaining > 0:
            lines.append(f"- *…and {remaining} more*")
    else:
        lines.append("- No open tasks")
    lines.append("")

    # --- Raindrop Reading List ---
    bookmarks = fetch_raindrop_bookmarks(5)
    if bookmarks:
        lines.append("### Reading List (Raindrop)")
        for bm in bookmarks:
            domain_tag = f"`{bm['domain']}`" if bm["domain"] else ""
            rd_tag = f" %%rd:{bm['id']}%%" if bm.get("id") else ""
            lines.append(f"- [ ] [{bm['title']}]({bm['link']}) {domain_tag}{rd_tag}")
        lines.append("")

    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def ensure_daily_note(today: datetime) -> Path:
    """Create today's daily note from template if it doesn't exist."""
    filename = today.strftime("%Y-%m-%d") + ".md"
    filepath = JOURNAL_PATH / filename
    if not filepath.exists():
        now = today.strftime("%H:%M")
        content = DAILY_TEMPLATE.replace("{time}", now)
        filepath.write_text(content, encoding="utf-8")
    return filepath


def prepend_briefing(filepath: Path, briefing: str):
    """Prepend the briefing section to the daily note."""
    existing = filepath.read_text(encoding="utf-8")

    if "## 📋 Briefing" in existing:
        print("Briefing already exists in today's note, skipping.")
        return False

    new_content = briefing + existing
    filepath.write_text(new_content, encoding="utf-8")
    return True


def main():
    today = datetime.now()
    print(f"Generating daily briefing for {today.strftime('%Y-%m-%d')}...")

    print("Checking for ticked Raindrop items to archive...")
    archive_ticked_raindrop_items()

    filepath = ensure_daily_note(today)
    briefing = build_briefing(today)
    added = prepend_briefing(filepath, briefing)

    if added:
        print(f"Briefing added to {filepath}")
        note_name = today.strftime("%Y-%m-%d")
        obsidian_uri = f"obsidian://open?vault={VAULT_NAME}&file=10_Journal%2F{note_name}"
        subprocess.run([
            "terminal-notifier",
            "-title", "Obsidian Daily Briefing",
            "-subtitle", today.strftime("%A, %d. %B %Y"),
            "-message", "Your daily briefing is ready ☕",
            "-open", obsidian_uri,
            "-sound", "default",
        ])
    else:
        print("No briefing added (already exists).")
    print("\nPreview:\n")
    print(briefing)


if __name__ == "__main__":
    main()
