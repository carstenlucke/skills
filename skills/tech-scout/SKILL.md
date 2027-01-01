---
name: tech-scout
description: >
  Creates concise, well-structured Markdown notes about frameworks, tools, or
  products (incl. web research). Triggers: /tech-scout, "Write a note about
  [X]", "What is [tool]?", "Do you know [framework]?", or a bare product
  name/URL.
---

# Tech Scout

Research frameworks, tools, and products on the web and produce a ready-to-use Markdown note.

## Workflow

1. **Analyze input:** Identify name, URL, or both.
2. **Ask for note language:** Use the Ask tool to ask the user which language the note should be written in (options: German (recommended), English; free text allowed for other languages).
3. **Web research:** Research official website, features, use cases, license/pricing, alternatives.
4. **Generate note:** Use the template from [references/template.md](references/template.md) and fill it in using the chosen language.
5. **Output Markdown only:** No meta-comments, no explanations, no filler. Just the finished note.

## Rules

- **Interaction language:** Match the language of the user's request (e.g. if the user writes in German, respond in German).
- **Note language:** Use the language chosen by the user in step 2. Keep technical terms and proper nouns in their original form.
- **Tone:** Factual, concise, non-promotional. No marketing speak.
- **Uncertainty:** If information is unclear, document it under "Open Questions" instead of guessing.
- **Timeliness:** Mark rapidly changing data (prices, versions) with "As of: YYYY-MM-DD".
- **URLs:** Use clean, short URLs without tracking parameters.
- **Template:** Omit sections that clearly don't apply. Adapt slightly if it makes sense.

## Input types

| Input | Approach |
|-------|----------|
| URL only | Use URL as primary source, verify if official, research additionally |
| Name only | Search for official website, verify the correct product was found |
| Name + URL | Prefer URL, use name for verification |
| Little info available | Create a brief note, document limited information, note open questions |
