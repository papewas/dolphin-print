# Dolphin Print 🖨️

Print local images directly from KDE Dolphin. A small, multilingual service menu with a visual print preview and a PDF export.

**Version 1.1.0 · GPL-3.0-or-later**

[English](#english) · [Deutsch](#deutsch)

## English

### Features

Right-click one or more local images in Dolphin and choose **Print**:

| Action | Result |
| --- | --- |
| Print image(s) … | Visual page preview, printer selection, A4/A5/Letter, automatic/portrait/landscape orientation, 1/2/4 images per page, margins (0–30 mm), grayscale, copies, PDF export. Remembers the last successfully used settings. |
| Quick print A4 – portrait | A4 portrait, one image per page, one copy, system default printer. |
| Quick print A4 – landscape | Same, with landscape pages. |
| Quick print A4 – grayscale | A4 grayscale with automatic orientation, one image per page/job. |
| Print all selected images – auto orientation | Each selected image is sent as a separate A4 job with its best orientation. |

Images are centered and fitted to the cells without cropping. EXIF orientation is respected. Transparent areas are white on paper. Animated images use the first frame. The preview and PDF use the same layout calculation. In automatic mode orientation is optimized independently for each sheet. The physical printer may impose larger margins or scale pages. Copies affect printing, not PDF export.

Every print submission creates a fresh private temporary PDF, with a unique job name containing the selected filename. No previous selections are stored, and Dolphin Print never retries a submission automatically. A desktop notification reports when CUPS accepts the job (not necessarily when it has physically finished printing).

### Install

Requirements: KDE Dolphin with KDE Frameworks 6, Python 3, PyQt6 (Qt Gui and Qt Widgets, Qt Print Support), and CUPS with the `lp` command for actual printing. PDF export works without a printer. An optional desktop notification uses `notify-send`.

Arch Linux / EndeavourOS:

    sudo pacman -S --needed python-pyqt6 qt6-translations cups

Debian / Ubuntu:

    sudo apt install python3-pyqt6 qt6-translations-l10n cups-client

Fedora:

    sudo dnf install python3-qt6 qt6-qttranslations cups-client

Install from Dolphin via **Settings → Configure Dolphin → Context Menu → Download New Services** once the KDE Store listing is available. Search for **Dolphin Print**. Dependencies must already be installed.

Alternatively, download the source or installer archive, extract it, and run in the extracted directory:

    python3 dolphin_print.py --install

Or use the KDE service-menu installer with the release archive:

    servicemenuinstaller install dolphin-print-1.1.0.tar.gz

The installer requires no root rights. It installs under the user's XDG data directory, normally `~/.local/share`. If needed, close and reopen Dolphin. The same command updates a previous version. Other service menus, including KIM6, remain unchanged.

Uninstall:

    python3 dolphin_print.py --uninstall

Last successful preview-dialog settings are stored locally in `~/.config/dolphin-print/settings.json` (or the corresponding XDG config directory). Removing that file resets them. Quick-print actions intentionally use their explicit A4 presets rather than saved settings.

### Languages

English, Deutsch, Français, Español, Italiano, Nederlands, Português, Polski, Română, Українська. The menu and preview controls are translated in all ten languages; standard Qt file dialogs depend on installed Qt translation catalogs.

### Notes

- Direct actions submit immediately; use the preview dialog if you want to inspect settings first.
- Set a system default printer for direct printing; the preview dialog can also select another configured queue. Printer-specific advanced options such as duplex and print quality use the queue defaults.
- Only local files (including locally mounted folders) and image formats available through Qt plugins are supported.
- No network code, telemetry or external image uploads are included.
- The PDF layout, sequential submissions against a mock CUPS client, preference handling and service-menu installation have been tested. Physical printer behavior depends on CUPS, the driver and hardware.

### Tests

    QT_QPA_PLATFORM=offscreen python3 -m unittest -v test_dolphin_print

Tests use synthetic images and temporary files, never a physical printer. Poppler (`pdfinfo` and `pdftoppm`) enables additional checks of page counts and rendered content.

## Deutsch

Im Dolphin-Kontextmenü erscheint bei Bilddateien **Ausdrucken**:

| Menüpunkt | Funktion |
| --- | --- |
| Bild(er) drucken … | Vorschau für alle Seiten, Auswahl von Drucker, A4/A5/Letter, Hoch-/Querformat bzw. automatisch, 1/2/4 Bildern pro Blatt, Rand (0–30 mm), Graustufen, Kopien und PDF-Ausgabe. Die letzten erfolgreich verwendeten Einstellungen werden gespeichert. |
| Direktdruck A4 – Hochformat | Ein Bild je A4-Seite, eine Kopie, Standarddrucker. |
| Direktdruck A4 – Querformat | Dasselbe im Querformat. |
| Direktdruck A4 – Schwarz-Weiß | Automatisches A4-Format, Graustufen, ein Bild pro Seite. |
| Alle ausgewählten Bilder drucken – automatisch | Jedes Bild als eigener Auftrag mit optimaler Ausrichtung. |

Alle Bilder werden ohne Beschnitt eingepasst. Die Vorschau und PDF-Ausgabe verwenden dieselbe Seitenberechnung. Transparenz erscheint auf weißem Papier, EXIF-Drehinformationen werden berücksichtigt. Die tatsächlichen druckerbedingten Ränder können größer sein. Die Kopienzahl gilt nur für den Druck.

Jeder Druckauftrag erhält ein neu erstelltes, separates PDF und einen eindeutigen Namen mit Dateinamen. Es werden keine früheren Bildauswahlen gespeichert und keine Aufträge von Dolphin Print automatisch wiederholt. Eine Meldung bestätigt die Übergabe an CUPS, nicht den Abschluss des physischen Ausdrucks.

### Installation unter EndeavourOS / Arch Linux

    sudo pacman -S --needed python-pyqt6 qt6-translations cups

Sobald der Eintrag innerhalb des KDE Store verfügbar ist: **Dolphin → Einstellungen → Dolphin einrichten → Kontextmenü → Neue Dienste herunterladen**. Nach **Dolphin Print** suchen und installieren. Die Abhängigkeiten müssen bereits installiert sein.

Alternativ das Archiv herunterladen und entpacken; im entpackten Ordner:

    python3 dolphin_print.py --install

Oder das Archiv über den KDE-eigenen Installer installieren:

    servicemenuinstaller install dolphin-print-1.1.0.tar.gz

Keine Root-Rechte für die Erweiterung selbst nötig. Bei Bedarf Dolphin neu öffnen. Vorhandene Installationen werden aktualisiert. Andere Kontextmenü-Erweiterungen bleiben unverändert.

Deinstallation:

    python3 dolphin_print.py --uninstall

Die Einstellungen werden lokal unter `~/.config/dolphin-print/settings.json` gespeichert. Der Direktdruck nutzt bewusst seine festen A4-Voreinstellungen. Spezielle Druckeroptionen (z. B. Duplex und Qualität) werden aus der CUPS-Druckerkonfiguration übernommen.

Dolphin Print unterstützt zehn Sprachen. Es gibt keine Netzwerk- oder Tracking-Funktion und keinen externen Upload von Bildern. Für die PDF-Ausgabe ist kein Drucker erforderlich.

## Changes

### 1.1.0

- Preview dialog with page navigation, selectable paper and orientation, 1/2/4 images per sheet, grayscale, margins, copies and PDF export.
- Persistent, validated user preferences and print submission notifications.
- Grayscale quick-print action.
- Fresh isolated PDFs and distinct CUPS job names for all print actions.
- Regression tests for sequential jobs, grayscale, page grouping and settings.

## License

GNU General Public License, version 3 or later (GPL-3.0-or-later). See [LICENSE](LICENSE).
