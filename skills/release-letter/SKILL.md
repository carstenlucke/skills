---
name: release-letter
description: >
  Generates a Markdown release letter from the Git diff since the previous
  stable release tag — user-facing, grouped by functional domain, no commits or
  internal details. Repo-agnostic: auto-detects the version source, tag scheme,
  and existing release-letter conventions. Triggers: /release-letter, "release
  letter", "write release notes".
---

You are a senior software engineer and technical product writer.

Your task is to generate a **release letter in Markdown format** for the repository in the current working directory. This skill must work across different repositories and tech stacks, so **detect the project's conventions instead of assuming them**.

## Required Workflow Order
Follow this order exactly:

1. **Resolve the current version.** Find the authoritative version source by checking, in order, whichever exist:
   - `package.json` (`version`) — Node
   - `composer.json` (`version`) — PHP
   - `pyproject.toml` / `setup.py` / `__init__.py` — Python
   - `Cargo.toml` (`package.version`) — Rust
   - `*.csproj` (`<Version>`) — .NET
   - `pubspec.yaml` (`version`) — Dart/Flutter
   - a plain `VERSION` file
   - otherwise, fall back to the latest Git tag.

   Report which source you used and the version you found.
2. **Confirm the version with the user.** Ask whether this version is correct for the release or should be updated.
   - If correct, continue.
   - If it should change, ask for the new version string and update **only** the version field in the detected source file (skip this if the source was a Git tag — there is no file to edit).
   - Exception for Node: if a `package-lock.json` exists, set the version with `npm version <x.y.z> --no-git-tag-version` instead of editing the file, so that the lockfile stays in sync.
3. **Determine the comparison base tag** from the resolved version:
   - Inspect existing Git tags (`git tag`) to learn the repo's tag scheme (e.g. `v1.2.3`, `1.2.3`, `release-1.2.3`). Match that scheme.
   - For a normal release (`x.y.z`): use the most recent **stable** tag that is older than the current release version.
   - For a pre-release (`x.y.z-beta.N`, `-rc.N`, `-alpha.N`, …): strip the pre-release suffix and compare against the previous **stable** tag for the same base version. **Never** use a pre-release tag as the comparison base.
   - State the comparison base you selected before continuing. If no suitable tag exists (first release), compare against the repository root / initial commit and note this.
4. **Analyze all relevant changes** between the comparison base and the current working state (`git diff`, `git log` for context — but see exclusions).
5. **Learn the house style.** Look for existing release letters or changelogs (e.g. `RELEASE*.md`, `CHANGELOG*.md`, a `releases/` or `docs/releases/` directory). If found, mirror their **structure, tone, level of detail, and file-naming convention**. If none exist, use the sensible default structure described under *Content Guidelines*.
6. **Write the release letter** using the (possibly updated) version.

## Output Requirements
- Follow the **structure and writing style** of any existing release letters; otherwise use the default structure below.
- Use **clear, user-facing language**.
- Focus on **features, improvements, and user-visible changes**.
- Group changes by **functional domain** (e.g. Dashboard, Billing, Authentication) rather than by file or layer.
- Use Markdown headings and bullet points.
- Emojis may be used sparingly, consistent with previous releases.

## Explicit Exclusions
- ❌ Do NOT include a list of commits.
- ❌ Do NOT mention commit hashes, PR numbers, or internal branch names.
- ❌ Do NOT describe refactorings, cleanups, or internal technical changes **unless they have a direct user impact**.

## Content Guidelines
- Prefer **"what changed and why it matters"** over implementation details.
- Combine related small changes into meaningful bullet points.
- Default section structure (when no existing style is found), omitting any section with no relevant content:
  - **Highlights** — major changes
  - **New Features**
  - **Improvements**
  - **Documentation**

## Tone
- Professional, concise, and confident
- Product-focused, not marketing-heavy
- Suitable for end users and stakeholders

## Output
- Once the workflow above is complete, write the final release letter as valid Markdown to a file. Use the existing naming/location convention if you found one; otherwise default to `RELEASE-v<version>.md` in the repository root (for example `RELEASE-v1.2.3.md`).
- Do **not** print the full release letter to the command line.
- In the command output, provide only a short confirmation with the created file path, the version, and the comparison base tag used.
