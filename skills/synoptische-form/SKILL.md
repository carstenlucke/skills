---
name: synoptische-form
description: >
  Änderungen an Modulhandbüchern (MH) und Prüfungsordnungen (PO) der THM in
  synoptischer Form, wie das Prüfungsamt sie erwartet: neuer Text in roter Schrift,
  gelöschter Text rot und durchgestrichen – als echte Formatierung in .docx, nicht als
  Word-Änderungsnachverfolgung. Markiert Einfügungen und Löschungen von Zeichen und
  Wörtern in bestehenden Word-Dateien, wandelt nachverfolgte Änderungen um, prüft
  Dokumente auf die Konvention und erzeugt Lese- bzw. Altfassungen. Schreibt keine
  eigenen Inhalte (kein Vorspann, keine Einleitungssätze, kein Abspann).
  Triggers: /synoptische-form, synoptische Form, Synopse, Änderungsdokument,
  PO-Änderung, MH-Änderung, Modulhandbuch ändern, Modulbeschreibung ändern,
  Prüfungsordnung ändern, "rot und durchgestrichen", Prüfungsamt.
---

# Synoptische Form (THM)

## Konvention

| Art | Darstellung | Formatierung |
|---|---|---|
| neuer Text / neue Zeichen | rot | Schriftfarbe `#EE0000` |
| gelöschter Text | rot + durchgestrichen | `#EE0000` + einfache Durchstreichung |
| unveränderter Text | wie im Original | unverändert |

- **Keine** Word-Änderungsnachverfolgung (`w:ins`/`w:del`) im Endergebnis – das Prüfungsamt
  erwartet sichtbare Formatierung.
- Keine Unterstreichung, kein Hervorheben, keine anderen Rottöne.
- Bei Ersetzungen steht die Löschung **vor** der Einfügung: `[-Projekt-]{+Klausur+}`.
- Nur das tatsächlich Geänderte markieren (wortgenau), Formatierung des Umfelds übernehmen.
- Textnotation in Chat/Terminal (Rot ist dort nicht darstellbar): `{+neu+}` und `[-alt-]`.
- Der Skill markiert ausschließlich die gewünschten Änderungen. Keinen Vorspann, keine
  Einleitungssätze, keinen Abspann und keine sonstigen Zusatztexte ergänzen.

## Werkzeug: `scripts/synopse.py`

Nur Python-Standardbibliothek. Der Pfad ist relativ zum Ordner dieser SKILL.md;
für den Aufruf den absoluten Pfad daraus bilden.

| Befehl | Zweck |
|---|---|
| `dump IN.docx [--nur-aenderungen]` | Text inkl. Tabellen mit `{+…+}`/`[-…-]`; `--nur-aenderungen` mit Absatznummer `[#n]` und Kontext (letzte Überschrift) |
| `pruefen IN.docx` | Statistik + Verstöße (Nachverfolgung, schwarze Streichungen, andere Rottöne, Unterstreichung, Kommentare); Exit 1 bei Fehlern |
| `anwenden IN.docx EDITS.json OUT.docx` | Änderungen synoptisch eintragen |
| `aus-nachverfolgung IN.docx OUT.docx` | Word-Nachverfolgung → Rot/Durchgestrichen; schaltet Nachverfolgung aus |
| `lesefassung IN.docx OUT.docx` | neue Fassung: Gestrichenes weg, Rot → schwarz, leere Absätze/Zeilen entfernt |
| `altfassung IN.docx OUT.docx` | alte Fassung: Eingefügtes weg, Streichungen aufgehoben |

### EDITS.json (Liste, Abarbeitung in Reihenfolge)

```json
[
  {"nach": ["WK_2615 Machine Learning", "Prüfungsleistungen"], "alt": "Projekt", "neu": "Klausur"},
  {"nach": "WK_2615 Machine Learning", "alt": "Vorlesung, Übung", "neu": "Vorlesung, Praktikum", "ganzer_absatz": true},
  {"nach": ["WK_2615 Machine Learning", "Lehrende"], "alt": "Erika Mustermann", "neu": "Erika Mustermann, Max Mustermann"},
  {"nach": "WK_2615 Machine Learning", "absatz_loeschen": "Weitere aktuelle Publikationen."},
  {"nach": "WK_2615 Machine Learning", "absatz_nach": "Tan, P.: Introduction to Data Mining", "neu": ["Neuer Literaturtitel"]},
  {"nach": "Zuordnung von Wahlpflichtmodulen", "zeile_nach": "WK_2629", "zellen": ["WK_2630", "Neues Modul", "x", "", ""]},
  {"nach": "Zuordnung von Wahlpflichtmodulen", "zeile_loeschen": "WK_2609"}
]
```

- `nach`: Anker (String oder Liste, nacheinander gesucht) – begrenzt die Suche auf den Bereich
  **hinter** dem Anker. Für Modulhandbücher immer die Modulüberschrift `WK_xxxx Name` und ggf.
  die Feldbezeichnung angeben, sonst trifft die Suche das erste Modul im Dokument.
- `alt`/`neu`: Text innerhalb **eines** Absatzes (bzw. einer Tabellenzelle); darf über
  Formatierungsgrenzen gehen. Reine Einfügung: `alt` = Nachbarwörter, `neu` = Nachbarwörter + Zusatz.
  `\n` in `neu` = Zeilenumbruch. Optional `vorkommen` (n-ter Treffer), `ganzer_absatz`
  (Absatztext muss exakt `alt` sein), `modus: "ganz"` (alles streichen + alles neu statt Wortdiff –
  sinnvoll bei komplett umformulierten Sätzen).
- Gesucht wird im **aktuellen** Stand (bereits gestrichener Text zählt nicht); wird bereits rot
  eingefügter Text geändert, wird er entfernt statt gestrichen.
- `absatz_nach` fügt neue Absätze (rot) mit Absatzformat des Ankers ein (auch Aufzählungspunkte).
- `zeile_nach` kopiert die Tabellenzeile des Ankers und füllt `zellen` rot; `zeile_loeschen` streicht die Zeile.
  Enthält die Ankerzeile vertikal verbundene Zellen, bricht `zeile_nach` mit `FEHL` ab – dann
  die Zeile manuell in Word einfügen oder eine andere Ankerzeile wählen.

## Workflow

1. **Grundlage klären**: aktuelle Fassung von PO/MH als .docx (bevorzugt die amtliche bzw.
   zuletzt eingereichte Datei) und die gewünschten Änderungen. Fehlt die Grundlage, danach
   fragen – Änderungen nie aus dem Gedächtnis „rekonstruieren“.
2. **Nie das Original bearbeiten**: Ausgabe als neue Datei daneben, z. B.
   `<Name>_synoptisch.docx`; Originale in OneDrive nicht überschreiben.
3. **Eingangsdokument ansehen**: `pruefen` + `dump --nur-aenderungen`. Enthält es
   Nachverfolgung → zuerst `aus-nachverfolgung`.
4. **Änderungen eintragen**: EDITS.json im Scratchpad schreiben, `anwenden` ausführen.
   Meldet das Skript `FEHL`, Anker/Text mit `dump` nachschlagen (Leerzeichen, Silbentrennung,
   geschützte Leerzeichen) und nur die fehlgeschlagenen Einträge erneut anwenden – auf die
   bereits erzeugte Ausgabedatei, nicht erneut auf das Original.
5. **Kontrolle**: `pruefen` (muss „OK“ melden) und `dump --nur-aenderungen`; bei Bedarf
   Sichtprüfung per `qlmanage -t -s 1400 -o <scratchpad> OUT.docx` und PNG lesen.
   Zusätzlich `lesefassung` gegenlesen: ergibt sie den gewünschten neuen Wortlaut?
6. **Bericht an den Nutzer**: Ausgabedatei, Liste der Änderungen in `{+…+}`/`[-…-]`-Notation,
   fehlgeschlagene Stellen.

## Hinweise

- Liegen nur Alt- und Neutext vor (ohne .docx), die Änderungen als `{+…+}`/`[-…-]`-Text
  liefern und anbieten, sie in die Word-Datei einzutragen.
- Soll neuer Text ohne Vorlagedatei als .docx entstehen: mit dem `docx`-Skill erzeugen und
  Rot `#EE0000` bzw. Rot + Durchstreichung direkt als Zeichenformat setzen; anschließend `pruefen`.
