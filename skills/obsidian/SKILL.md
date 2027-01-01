---
name: obsidian
description: >
  Read, create, search, and manage notes in the user's Obsidian vault via the
  Obsidian CLI. Triggers: /obsidian, Obsidian, vault, "my notes", diary,
  Tagebuch, Tageseintrag, daily note — incl. implicit references to vault
  content ("what's in my diary?", "what did I do yesterday?").
---

# Obsidian

Interact with the user's Obsidian vault using the Obsidian CLI.

## Prerequisites

- Obsidian must be running for the CLI to work.
- CLI binary: `/Applications/Obsidian.app/Contents/MacOS/obsidian` (macOS default)

## Vault selection workflow

The user may have multiple vaults. **Always determine which vault to use before executing commands.**

1. **Check Claude memory** for a stored default vault preference.
2. If no default is known or the task is ambiguous, list available vaults:
   ```bash
   /Applications/Obsidian.app/Contents/MacOS/obsidian vaults
   ```
3. If there is **only one vault**, use it automatically.
4. If there are **multiple vaults**, ask the user which vault to use.
5. Use the selected vault name in all subsequent commands as `vault="<selected vault>"`.

## CLI usage

Run commands via Bash:

```bash
/Applications/Obsidian.app/Contents/MacOS/obsidian <command> vault="<vault>" [options]
```

See [references/cli-reference.md](references/cli-reference.md) for the full command reference.

### CLI Help Fallback

If the user requests an operation that is not covered in the CLI reference, run:

```bash
/Applications/Obsidian.app/Contents/MacOS/obsidian --help
```

The CLI will list all supported commands and their options. Use this output to determine if and how the operation can be performed. This is also useful when the CLI reference may be outdated — the `--help` output always reflects the currently installed version.

### Important syntax rules

- Use `\n` for newlines and `\t` for tabs in `content=` values.
- Quote values with spaces: `name="My Note"`
- Paths are relative to vault root: `path="Diary/20260313 Diary.md"`
- Output format can be controlled with `format=json|tsv|csv|md`.
- Frontmatter tags must be YAML arrays:
  ```yaml
  tags:
    - tag1
    - tag2
  ```

## Vault-specific conventions

Each vault may have its own conventions (folder structure, naming rules, templates etc.).
Look for a conventions file at `~/.config/obsidian-skill/vaults/<vault-name>.md`. It lives outside the skill directory so that skill updates do not overwrite it.

- If a conventions file exists for the selected vault, read and follow it.
- If no conventions file exists, use sensible defaults and ask the user when unsure.

See [vaults/_example.md](vaults/_example.md) for the conventions file format.

## Rules

- **Interaction language:** Match the language of the user's request.
- **Note language:** Default to the language commonly used in the target vault. Technical terms and English proper nouns stay in their original form.
- **Vault filesystem path:** If you need the vault's filesystem path for direct operations (e.g. creating asset directories, downloading images), derive it from the CLI or ask the user. Do not hardcode paths.
- **CLI for content:** Always prefer the Obsidian CLI for reading/writing note content (not direct file I/O), so Obsidian stays in sync.
- **Assets/images:** Create asset folders via `mkdir -p` in the vault filesystem, download images there, reference in notes as `![[filename.png]]`. Pattern: `<Folder>/assets/<NoteName>/<file.ext>`
- **Be careful with destructive operations:** Confirm before deleting or moving notes.
