# Obsidian Brain - Claude Code Instructions

## Obsidian CLI

This vault is managed via the Obsidian CLI (`obsidian`). Always prefer CLI commands over direct file manipulation for vault operations, as the CLI respects Obsidian's indexing and metadata.

### Common Commands

```bash
# Reading & Writing
obsidian read file="Note Name"              # Read by name (wikilink-style)
obsidian read path="folder/note.md"          # Read by exact path
obsidian append file="Note" content="text"   # Append to a note
obsidian prepend file="Note" content="text"  # Prepend to a note
obsidian create name="New Note" content="x"  # Create a new note

# Daily Notes
obsidian daily:read                          # Read today's daily note
obsidian daily:append content="- entry"      # Append to today's daily
obsidian daily:prepend content="top line"    # Prepend to today's daily

# Search
obsidian search query="keyword"              # Search vault
obsidian search query="keyword" format=json  # Structured search output
obsidian search:context query="keyword"      # Search with matching line context

# Tasks
obsidian tasks                               # List all open tasks
obsidian tasks daily                         # Tasks from today's daily note
obsidian tasks done                          # Completed tasks
obsidian task daily line=N toggle            # Toggle a task in daily note

# Tags
obsidian tags counts sort=count              # All tags with counts
obsidian tags file="Note Name"               # Tags for a specific note

# Backlinks & Links
obsidian backlinks file="Note Name"          # What links to this note
obsidian links file="Note Name"              # Outgoing links from a note
obsidian orphans                             # Notes with no incoming links
obsidian deadends                            # Notes with no outgoing links

# Properties (Frontmatter)
obsidian properties file="Note Name"         # Read all properties
obsidian property:read name="status" file="Note"  # Read specific property
obsidian property:set name="status" value="done" file="Note"  # Set property

# Structure
obsidian files folder="20_Projects"          # List files in folder
obsidian folders                             # List all folders
obsidian outline file="Note Name"            # Show heading structure
obsidian templates                           # List available templates

# History
obsidian history file="Note Name"            # Version history
obsidian diff file="Note" from=1 to=2       # Diff between versions
```

### Notes
- `file=` resolves by name (like wikilinks); `path=` uses exact path
- Quote values with spaces: `file="My Note Name"`
- Use `\n` for newlines in content values
- Most commands support `format=json` for structured output
- Direct file access (Read/Edit/Write tools) works as fallback for complex edits

## Vault Structure

| Folder | Purpose |
|--------|---------|
| `00_Inbox` | Unsorted notes |
| `10_Journal` | Daily notes (via Daily_Template) |
| `20_Projects` | Active projects, talks, articles, research |
| `30_Areas` | MOCs and client-specific hubs |
| `40_Resources` | Reference material, guides |
| `50_Meetings` | Client and internal meeting notes |
| `60_Events` | Conferences, meetups, travel |
| `90_Archive` | Archived/inactive content |
| `98_Attachments` | PDFs, images, office docs |
| `99_System` | Templates, system MOCs, orga notes |

## Tag Conventions

All tags use namespaced prefixes. Never use flat tags.

| Prefix | Purpose | Examples |
|--------|---------|---------|
| `type/` | Note type | `type/meeting`, `type/event`, `type/moc`, `type/talk`, `type/research` |
| `topic/` | Subject matter | `topic/agents`, `topic/claude-code`, `topic/llm`, `topic/software-engineering` |
| `client/` | Client name | `client/acme`, `client/initech` |
| `source/` | Origin of content | `source/onenote`, `source/academic` |
| `area/` | Area of responsibility | `area/engineering`, `area/community`, `area/career` |
| `project/` | Project identifier | `project/chatbot`, `project/personal` |

## MOC Structure

Key Maps of Content — do not create duplicates. Adapt these to your needs:

| MOC | Location | Purpose |
|-----|----------|---------|
| Clients MOC | `30_Areas/` | All client work (ongoing + one-off) |
| Personal Research MOC | `20_Projects/` | Research topics and side projects |
| Events & Conferences MOC | `99_System/` | Meetups, conferences, talks |
| Resources MOC | `99_System/` | Reference material, guides, tooling setup |
| Orga MOC | `99_System/` | Admin: tasks, time tracking, expenses, reviews |
| Templates MOC | `99_System/` | Vault templates |

## Note Conventions

- **Frontmatter**: Always include `date`, `type`, `tags` (namespaced). Use `related` for key wikilinks.
- **Related section**: Add `## Related` with wikilinks at the bottom of content notes.
- **Wikilinks**: Use `[[Note Name]]` or `[[Note Name|Display Text]]` for aliased links.
- **New notes**: Check existing MOCs before creating — link new notes into the relevant MOC.
- **Journal entries**: Link project/client mentions as wikilinks (e.g., `[[Clients MOC|ClientName]]`).
