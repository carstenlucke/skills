---
name: open-in-sublime
description: >
  Saves the most recently generated text (e.g. an email draft) to a temporary
  file and opens it in Sublime Text. Triggers: /open-in-sublime, "open in
  Sublime", "in Sublime öffnen".
---

# Open text in Sublime Text

Save the most recently generated text (e.g., an email draft, reply, or other longer text from the current conversation) to a temporary file and open it in Sublime Text.

## Instructions

1. Identify the most recently generated text in the conversation (email draft, reply, generated text, etc.).
2. Save **only the plain content** -- without surrounding explanations, Markdown formatting, or code blocks -- to a temporary file and open it in Sublime Text:

```bash
tmpfile="/tmp/claude-text-$(date +%Y%m%d-%H%M%S).txt"
cat > "$tmpfile" << 'TEXTEOF'
<INSERT PLAIN TEXT HERE>
TEXTEOF
subl "$tmpfile"
```

3. Inform the user that the text has been opened in Sublime Text and provide the file path.

## Notes

- If no suitable text exists in the conversation, ask the user which text to open.
- If the user provides specific text as an argument, use it directly.
