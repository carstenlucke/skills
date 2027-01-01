# Obsidian CLI Reference

Binary: `/Applications/Obsidian.app/Contents/MacOS/obsidian` (macOS default)

All commands (except `vaults`) require `vault="<vault>"`.

## Commands

| Command | Description | Example |
|---------|-------------|---------|
| `vaults` | List available vaults | `obsidian vaults` |
| `files folder=<path>` | List files in a folder | `obsidian files vault="<vault>" folder="Diary"` |
| `folders` | List all folders in the vault | `obsidian folders vault="<vault>"` |
| `read path=<path>` | Read a file | `obsidian read vault="<vault>" path="Diary/20260313 Diary.md"` |
| `create path=<path> content=<text>` | Create a new file | `obsidian create vault="<vault>" path="Incoming/Test.md" content="# Test"` |
| `append path=<path> content=<text>` | Append content to a file | `obsidian append vault="<vault>" path="Diary/20260316 Diary.md" content="\n## New Section"` |
| `prepend path=<path> content=<text>` | Prepend content to a file | `obsidian prepend vault="<vault>" path="Incoming/Test.md" content="---\ntags:\n  - test\n---"` |
| `delete path=<path>` | Delete a file | `obsidian delete vault="<vault>" path="Incoming/Test.md"` |
| `move path=<path> to=<path>` | Move a file | `obsidian move vault="<vault>" path="Incoming/Test.md" to="Archive/Test.md"` |
| `rename path=<path> name=<name>` | Rename a file | `obsidian rename vault="<vault>" path="Incoming/Test.md" name="Renamed.md"` |
| `search query=<text>` | Full-text search | `obsidian search vault="<vault>" query="Glasfaser"` |
| `search:context query=<text>` | Search with context | `obsidian search:context vault="<vault>" query="Glasfaser"` |
| `tags` | List all tags | `obsidian tags vault="<vault>"` |
| `tasks` | List all tasks | `obsidian tasks vault="<vault>"` |
| `daily:read` | Read today's daily note | `obsidian daily:read vault="<vault>"` |
| `daily:append content=<text>` | Append to daily note | `obsidian daily:append vault="<vault>" content="\n- Did something"` |
| `properties path=<path>` | Show file properties | `obsidian properties vault="<vault>" path="Diary/20260316 Diary.md"` |
| `property:set path=<path> name=<n> value=<v>` | Set a property | `obsidian property:set vault="<vault>" path="Incoming/Test.md" name="status" value="done"` |
| `backlinks path=<path>` | Show backlinks | `obsidian backlinks vault="<vault>" path="Diary/20260316 Diary.md"` |
| `links path=<path>` | Show outgoing links | `obsidian links vault="<vault>" path="Diary/20260316 Diary.md"` |
| `outline path=<path>` | Show heading structure | `obsidian outline vault="<vault>" path="Diary/20260316 Diary.md"` |
| `open path=<path>` | Open file in Obsidian | `obsidian open vault="<vault>" path="Diary/20260316 Diary.md"` |

## Syntax notes

- `\n` for newlines, `\t` for tabs in content values.
- Quote values containing spaces: `name="My Note"`
- Paths are relative to vault root.
- Output format: `format=json|tsv|csv|md`
