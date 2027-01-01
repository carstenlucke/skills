---
name: read-mail-macos
description: >
  Reads the message(s) currently selected in Apple Mail (macOS) including
  attachments, summarizes them, and optionally opens a reply draft. Triggers:
  /read-mail-macos, "read the selected mail", "markierte Mail lesen",
  "lies die Mail".
---

# Read selected Apple Mail message(s)

Lese die aktuell in Apple Mail markierte(n) E-Mail(s) aus und stelle sie dem Nutzer strukturiert dar.

## Schritt 1: E-Mails auslesen

Führe das folgende AppleScript via `osascript` aus, um die selektierten Mails aus Apple Mail zu extrahieren. Das Skript gibt die Daten als JSON aus:

```bash
osascript -e '
use AppleScript version "2.4"
use scripting additions
use framework "Foundation"

property attachmentDir : "/tmp/claude-mail-attachments/"

tell application "Mail"
    set selectedMessages to selection as list
    set msgCount to count of selectedMessages
    if msgCount = 0 then
        return "FEHLER: Keine E-Mail in Apple Mail ausgewählt. Bitte markiere mindestens eine E-Mail."
    end if

    set output to ""
    set msgIndex to 0

    repeat with theMsg in selectedMessages
        set msgIndex to msgIndex + 1
        set theSubject to subject of theMsg
        set theSender to sender of theMsg
        set theDate to date received of theMsg as string
        set theContent to content of theMsg

        -- Recipients
        set toList to ""
        repeat with r in to recipients of theMsg
            if toList is not "" then set toList to toList & ", "
            set toList to toList & (name of r) & " <" & (address of r) & ">"
        end repeat

        set ccList to ""
        repeat with r in cc recipients of theMsg
            if ccList is not "" then set ccList to ccList & ", "
            set ccList to ccList & (name of r) & " <" & (address of r) & ">"
        end repeat

        -- Attachments
        set attachCount to count of mail attachments of theMsg
        set attachInfo to ""
        if attachCount > 0 then
            do shell script "mkdir -p " & quoted form of attachmentDir
            repeat with a in mail attachments of theMsg
                set attachName to name of a
                set attachPath to attachmentDir & attachName
                try
                    save a in POSIX file attachPath
                    if attachInfo is not "" then set attachInfo to attachInfo & linefeed
                    set attachInfo to attachInfo & "  - " & attachName & " -> " & attachPath
                end try
            end repeat
        end if

        -- Build output
        if msgIndex > 1 then set output to output & linefeed & "---" & linefeed
        set output to output & "=== Mail " & msgIndex & "/" & msgCount & " ===" & linefeed
        set output to output & "Betreff: " & theSubject & linefeed
        set output to output & "Von: " & theSender & linefeed
        set output to output & "An: " & toList & linefeed
        if ccList is not "" then set output to output & "Cc: " & ccList & linefeed
        set output to output & "Datum: " & theDate & linefeed
        if attachCount > 0 then
            set output to output & "Anhänge (" & attachCount & "):" & linefeed & attachInfo & linefeed
        end if
        set output to output & linefeed & "--- Inhalt ---" & linefeed & theContent
    end repeat

    return output
end tell'
```

## Schritt 2: Anhänge lesen

Falls Anhänge vorhanden sind (erkennbar an den gespeicherten Dateipfaden unter `/tmp/claude-mail-attachments/`):
- **PDF-Dateien:** Mit dem Read-Tool lesen (ggf. mit `pages` Parameter bei großen PDFs)
- **Bild-Dateien** (png, jpg, jpeg, gif): Mit dem Read-Tool anzeigen
- **Text/CSV/JSON-Dateien:** Mit dem Read-Tool lesen
- **Andere Dateitypen:** Dem Nutzer den Dateipfad nennen

## Schritt 3: Zusammenfassung

Stelle dem Nutzer die E-Mail(s) strukturiert dar:
- Header-Infos (Von, An, Cc, Datum, Betreff)
- E-Mail-Text
- Zusammenfassung der Anhänge / deren Inhalte

Antworte auf Deutsch.

## Schritt 4: Antwort verfassen (optional)

Wenn der Nutzer in den ARGUMENTS eine Antwort-Anweisung mitgibt oder nach dem Auslesen um eine Antwort bittet:

1. **Antworttext formulieren** — basierend auf der Anweisung des Nutzers. Sprache an die Originalmail anpassen (Englisch auf Englisch, Deutsch auf Deutsch). Antwort dem Nutzer zur Prüfung zeigen.
2. **Reply-Fenster öffnen und Text einfügen** — mit folgendem AppleScript:

```bash
osascript -e '
set replyText to "ANTWORTTEXT_HIER"

set the clipboard to replyText

tell application "Mail"
    set selectedMessages to selection as list
    if (count of selectedMessages) = 0 then
        return "FEHLER: Keine E-Mail ausgewählt."
    end if
    set theMsg to item 1 of selectedMessages
    reply theMsg with opening window
    activate
end tell

delay 1

tell application "System Events"
    tell process "Mail"
        keystroke "v" using command down
    end tell
end tell

return "Reply geöffnet und Text eingefügt."'
```

**Wichtig:**
- Ersetze `ANTWORTTEXT_HIER` durch den formulierten Antworttext
- Einfache Anführungszeichen im Text müssen mit `'\''` escaped werden (Shell-Escaping innerhalb von `osascript -e '...'`)
- Die E-Mail wird **nicht automatisch gesendet** — sie wird nur als Entwurf im Reply-Fenster geöffnet
- Der Nutzer kann den Text vor dem Senden noch prüfen und anpassen
- Falls der Nutzer die Signatur selbst anpasst: keinen Absender-Block im Text einfügen
