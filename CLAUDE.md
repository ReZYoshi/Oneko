# Oneko für Windows

Eine Pixel-Katze, die dem Mauszeiger über den Desktop folgt (Nachbau von adryd325/oneko.js).
Repo: github.com/ReZYoshi/Oneko. Der Nutzer spricht Deutsch – Antworten, Menütexte und
Commit-Messages auf Deutsch.

## Grundregeln

- **Nur Python-Standardbibliothek.** Keine pip-Pakete; Nutzer installieren nur Python und
  doppelklicken `oneko.pyw`. Grafik per `tkinter`, Windows-Zugriffe per `ctypes`.
- **Alles steckt in einer Datei: `oneko.pyw`.** Nicht in Module aufteilen, ohne den Updater zu
  bedenken (siehe unten).
- Im Code (Kommentare, Strings) **keine Umlaute**: `ae/oe/ue/ss` (z. B. „Koerbchen“). In
  README/LIES MICH sind Umlaute ok.
- Nur Windows. Ein Test geht nur durch Starten der Katze (`pythonw oneko.pyw`); es gibt keine
  automatischen Tests.

## Neue Version veröffentlichen

1. `VERSION` oben in `oneko.pyw` hochzählen **und** denselben Wert in `version.txt` (ohne Zeilenumbruch).
2. Bei neuen Funktionen `README.md` und `LIES MICH.txt` ergänzen.
3. Commit-Message im Stil `v1.20: kurze Beschreibung` (siehe `git log`).

Der Updater (`check_update` / `install_update`) vergleicht `version.txt` auf GitHub (main) mit
`VERSION`, lädt dann alle Dateien aus `UPDATE_FILES`, prüft, dass `VERSION = "<neu>"` in der
geladenen `oneko.pyw` steht, und startet neu. Daraus folgt:

- Passen `VERSION` und `version.txt` nicht zusammen → Update schlägt fehl bzw. Neustart-Schleife.
- **Neue Dateien, die das Programm braucht, müssen in `UPDATE_FILES`.** Ältere installierte
  Versionen laden aber nur *ihre* Liste – eine neue Pflicht-Datei braucht also eine
  Übergangsversion, sonst startet die Katze bei Bestandsnutzern nach dem Update nicht mehr.
- Was auf `main` gepusht wird, landet automatisch bei allen Nutzern. Nur funktionierende Stände pushen.

## Fallen (haben schon Abstürze verursacht)

- **Neben-Threads dürfen Tk nie anfassen** (auch kein `root.after`). Sie legen Funktionen in
  `self.inbox` (Queue), `check_inbox` führt sie im Hauptthread aus. Sonst: „Fatal Error: alloc:
  invalid block“.
- **Beenden/Neustart ohne Tk-Aufräumen**: `quit_app` beendet den Prozess hart
  (`TerminateProcess`/`os._exit`). Kein `root.destroy()` einbauen.
- Fenster sind randlose `Toplevel`s mit Transparenzfarbe `KEY` (`#ff00ff`) – diese Farbe nie in
  Grafiken verwenden. Reihenfolge der Fenster (Katze vor Bett usw.) regelt `stack_windows`.
- Größen immer mit `self.scale` (Windows-Skalierung) multiplizieren; Konstanten oben sind
  „Pixel vor Skalierung“.

## Wo liegt was

- Einstellungen: `%APPDATA%\Oneko\oneko_settings.json` (`load_settings`/`save_settings`; jede
  Änderung wird sofort gespeichert). Alte Datei neben `oneko.pyw` zieht `move_old_settings` um.
- Absturz-Protokoll: `%APPDATA%\Oneko\crash.log` (`start_crash_log`) – bei Fehlerberichten zuerst
  dort nachschauen lassen.
- `oneko.gif`: Sprite-Sheet (32×32-Kacheln), Positionen in `SPRITES`.

Aufbau von `oneko.pyw` (von oben nach unten):

1. Einstellbare Konstanten (Tempo, Farben, Zeiten für Futter/Spielen …)
2. Windows-Helfer: DPI, Monitore, Vollbild-/Programm-Erkennung (`should_hide`), Fenster-Reihenfolge
3. Pixel-Grafik in Code: Bett, Herz, Spielmaus, Napf, Hammer (`raster_image`/`art_image`),
   Farb-Helfer, PNG-Erzeugung für Menü-Grafiken (`shape`, `color_wheel`), Fellmuster
   (`PATTERNS`, `pattern_runs` – Muster entlang der Körperachse jedes Einzelbilds, `tinted_sheet`)
4. `FancyMenu`: das Rechtsklick-Menü (Startseite, Einstellungs-Seite, Farbkreis, Pipette, Name)
5. `Neko`: die Katze – `tick` (Verhalten, alle `FRAME_MS`) und `move_loop` (flüssiges Laufen,
   alle `MOVE_MS`), Bett, Aktivitäten (`activity` = `None`/`"eat"`/`"play"`), Streicheln,
   Namensschild, Hammer (`#hammer` im Namen), Update
6. `start_crash_log` und Start
