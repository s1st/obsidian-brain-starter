# Obsidian Brain Starter

A template vault for managing work with [Obsidian](https://obsidian.md) and [Claude Code](https://docs.anthropic.com/en/docs/claude-code). Includes an automated daily briefing system that pulls from your calendar, task trackers, and bookmarks.

## What's included

- **Vault structure** with PARA-inspired folders (Inbox, Journal, Projects, Areas, Resources, Meetings, Events, Archive)
- **CLAUDE.md** instructions so Claude Code understands your vault conventions, CLI commands, tag system, and MOC structure
- **Daily Briefing script** that generates a morning overview in your daily note:
  - Calendar events (ICS feed)
  - YouTrack issues assigned to you
  - Jira issues assigned to you
  - Open tasks from vault notes (grouped by project/client)
  - Raindrop.io reading list (with auto-archive on checkbox tick)
  - macOS notification with click-to-open

## Vault Structure

```
00_Inbox/          Unsorted notes
10_Journal/        Daily notes (via Daily_Template)
20_Projects/       Active projects, talks, articles, research
30_Areas/          MOCs and client-specific hubs
40_Resources/      Reference material, guides
50_Meetings/       Client and internal meeting notes
60_Events/         Conferences, meetups, travel
90_Archive/        Archived/inactive content
98_Attachments/    PDFs, images, office docs
99_System/         Templates, system MOCs, orga notes
```

## Setup

### 1. Clone and open in Obsidian

```bash
git clone https://github.com/simonstieber/obsidian-brain-starter.git my-brain
cd my-brain
```

Open the folder as a vault in Obsidian.

### 2. Configure the Daily Briefing

Copy the example environment file and fill in your credentials:

```bash
cp 99_System/scripts/.env.example 99_System/scripts/.env
```

Edit `.env` with your:
- **ICS_URL** — Published Outlook/Google calendar ICS link
- **RAINDROP_TOKEN** — [Raindrop.io](https://raindrop.io) API token
- **YOUTRACK_URL** / **YOUTRACK_TOKEN** — YouTrack instance and permanent token
- **JIRA_URL** / **JIRA_EMAIL** / **JIRA_API_TOKEN** — Jira Cloud credentials ([generate token](https://id.atlassian.com/manage-profile/security/api-tokens))

All sources are optional — the script gracefully skips any that aren't configured.

### 3. Install Python dependencies

```bash
pip install icalendar recurring-ical-events
```

### 4. Install terminal-notifier (macOS)

```bash
brew install terminal-notifier
```

### 5. Run the briefing

```bash
python3 99_System/scripts/daily_briefing.py
```

### 6. Automate (optional)

Set up a cron job or launchd agent to run the briefing every morning:

```bash
crontab -e
# Add:
0 7 * * * cd /path/to/your-vault && /usr/bin/python3 99_System/scripts/daily_briefing.py
```

## Claude Code Integration

The `CLAUDE.md` file teaches Claude Code how to work with this vault. It covers:

- **Obsidian CLI** commands for reading, writing, searching, and managing notes
- **Folder conventions** so Claude puts things in the right place
- **Tag namespaces** (`type/`, `topic/`, `client/`, `project/`, etc.)
- **MOC structure** so Claude links new notes into existing maps
- **Note conventions** (frontmatter, wikilinks, related sections)

Just run `claude` in the vault directory and it will follow these instructions.

## Customization

- **Task classification**: Edit `_classify_task()` in the briefing script to match your projects/clients
- **Jira filters**: Adjust the JQL query in `fetch_jira_issues()` to exclude specific projects
- **YouTrack filters**: Adjust the query in `fetch_youtrack_issues()` for your workflow states
- **Templates**: Modify or add templates in `99_System/`
- **Tags**: Adapt the namespace prefixes in `CLAUDE.md` to your domain

## License

MIT
