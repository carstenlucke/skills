# Skills

Agent skills by Carsten Lucke for Claude Code, Codex, OpenCode, Pi, and other agents that support `SKILL.md`.

## Installation

```bash
npx skills add carstenlucke/skills -g                        # choose interactively
npx skills add carstenlucke/skills -g --skill tech-scout     # a single skill
npx skills update -g                                         # update installed skills
```

The installer is [vercel-labs/skills](https://github.com/vercel-labs/skills).

## Skills

| Skill | Description |
|-------|-------------|
| [obsidian](skills/obsidian/) | Read, create, search, and manage notes in the user's Obsidian vault via the Obsidian CLI. |
| [open-in-sublime](skills/open-in-sublime/) | Saves the most recently generated text (e.g. an email draft) to a temporary file and opens it in Sublime Text. |
| [read-mail-macos](skills/read-mail-macos/) | Reads the message(s) currently selected in Apple Mail (macOS) including attachments, summarizes them, and optionally opens a reply draft. |
| [release-letter](skills/release-letter/) | Generates a Markdown release letter from the Git diff since the previous stable release tag — user-facing, grouped by functional domain, no commits or internal details. Repo-agnostic: auto-detects the version source, tag scheme, and existing release-letter conventions. |
| [synoptische-form](skills/synoptische-form/) | Änderungen an Modulhandbüchern (MH) und Prüfungsordnungen (PO) der THM in synoptischer Form, wie das Prüfungsamt sie erwartet: neuer Text in roter Schrift, gelöschter Text rot und durchgestrichen – als echte Formatierung in .docx, nicht als Word-Änderungsnachverfolgung. Markiert Einfügungen und Löschungen von Zeichen und Wörtern in bestehenden Word-Dateien, wandelt nachverfolgte Änderungen um, prüft Dokumente auf die Konvention und erzeugt Lese- bzw. Altfassungen. Schreibt keine eigenen Inhalte (kein Vorspann, keine Einleitungssätze, kein Abspann). |
| [tech-scout](skills/tech-scout/) | Creates concise, well-structured Markdown notes about frameworks, tools, or products (incl. web research). |

## About this repository

This repository contains releases only. It is generated from a separate source repository, so changes made here are overwritten by the next release. Issues are welcome.

## License

[MIT](LICENSE)
