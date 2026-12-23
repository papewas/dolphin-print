# Dolphin Print

A small, multilingual KDE Dolphin service menu for printing images straight from the file manager. No image viewer, ImageMagick, ExifTool or KIM6 needed.

**[English](#english) · [Deutsch](#deutsch)**

## English

### Features

Right-click one or more local image files, then select **Print**:

| Action | Result |
| --- | --- |
| Print image(s) … | Opens the Qt print dialog to select printer, paper, orientation, copies and other printer settings. Can also print to PDF. Initially chooses A4 and the first image's orientation. |
| Quick print A4 – portrait | Prints the selection on the configured default printer, one image per portrait A4 page. |
| Quick print A4 – landscape | Same, with landscape A4 pages. |
| Print all selected images – auto orientation | Directly prints each image in its own A4 job with portrait or landscape chosen automatically. |

Images are centered and scaled to the printable area, preserving aspect ratio without cropping. Direct printing uses an 8 mm margin or the printer's larger minimum margins. EXIF orientation is respected. Multiple selected files are printed one image per page; no extra filename or label is added to the page. Animated images are printed as their first frame.

### Installation

Requirements: KDE Dolphin (Plasma 6 / KDE Frameworks 6), Python 3, PyQt6 including Qt Print Support, and a working system printer (usually CUPS). The PDF option in the print dialog does not require a physical printer.

For Arch Linux / EndeavourOS:

    sudo pacman -S --needed python-pyqt6 qt6-translations

For Debian / Ubuntu:

    sudo apt install python3-pyqt6 qt6-translations-l10n

For Fedora:

    sudo dnf install python3-qt6 qt6-qttranslations

If printing already works on your system, no additional CUPS configuration is required. Otherwise install and configure CUPS according to your distribution's documentation.

If published in the KDE Store, Dolphin Print can be installed from **Settings → Configure Dolphin → Context Menu → Download New Services**. Install PyQt6 first if it is missing. Alternatively, download or clone this repository, then from its folder run:

    python3 dolphin_print.py --install

The installation is per-user and does not require administrator privileges. It installs the program and a service-menu file below the XDG data directory (normally `~/.local/share`). Other service menus, including KIM6, are not modified.

If necessary, close and reopen Dolphin. Check **Settings → Configure Dolphin → Context Menu** and enable Dolphin Print if it is not shown. Re-running the installation updates an existing copy.

Uninstall:

    python3 dolphin_print.py --uninstall

### Languages

The menu and custom error messages follow the desktop language:

English, Deutsch, Français, Español, Italiano, Nederlands, Português, Polski, Română, Українська.

Qt itself translates its standard printer controls when a corresponding Qt translation package is available. If unavailable, those controls may remain in English. Contributions to translations and additional languages are welcome.

### Notes

- Direct printing sends jobs immediately, without a confirmation dialog, to the configured default printer. Configure a default printer first or use the normal print dialog.
- The regular print dialog uses the same chosen page orientation for all selected images. The auto-orientation action submits separate jobs that can use different orientations.
- Local image files in formats supported by the installed Qt image plugins are accepted. Remote URLs (e.g. smb://) are intentionally not supported; locally mounted folders work.
- The printer must support the requested paper size. The application cannot guarantee how an individual printer driver handles duplex, margins, grayscale or physical printing. The printer's settings are used.
- Dolphin Print has no network code, telemetry or external image uploads. Files are read locally and handed to the system print subsystem.
- Tested headlessly with Qt PDF output; physical printer testing depends on hardware.

### Tests

    QT_QPA_PLATFORM=offscreen python3 -m unittest -v test_dolphin_print

These tests use generated images and temporary files. They do not print to a physical device.

## Deutsch

### Was die Erweiterung macht

Im Dateimanager ein oder mehrere Bilder markieren, mit der rechten Maustaste klicken und **Ausdrucken** wählen:

| Menüpunkt | Funktion |
| --- | --- |
| Bild(er) drucken … | Öffnet den Qt-Druckdialog mit Druckerauswahl, Papierformat, Ausrichtung, Kopien und PDF-Ausgabe. A4 und die Ausrichtung des ersten Bildes sind voreingestellt. |
| Direktdruck A4 – Hochformat | Druckt jedes ausgewählte Bild auf eine A4-Hochformatseite am Standarddrucker. |
| Direktdruck A4 – Querformat | Dasselbe im Querformat. |
| Alle ausgewählten Bilder drucken – automatisch | Druckt jedes Bild direkt am Standarddrucker, mit individuell automatisch gewählter Ausrichtung. |

Alle Bilder werden mittig eingepasst, ohne Beschnitt und unter Beibehaltung der Proportionen. Beim Direktdruck beträgt der Rand 8 mm oder der größere vom Drucker vorgegebene Mindestrand. Besonders praktisch für Ausmalbilder. EXIF-Drehinformationen werden berücksichtigt. Bei animierten Bildern wird das erste Einzelbild verwendet.

### Installation unter EndeavourOS / Arch Linux

Voraussetzungen: Dolphin mit KDE Frameworks 6, Python 3, PyQt6 und ein eingerichteter Drucker (bzw. PDF-Ausgabe ohne Drucker).

    sudo pacman -S --needed python-pyqt6 qt6-translations

Nach dem Herunterladen oder Klonen des Repositories im Projektordner:

    python3 dolphin_print.py --install

Alternativ kann das fertige Archiv mit dem KDE-Dienstmenü-Installer installiert werden (`servicemenuinstaller install dolphin-print-1.0.0.tar.gz`). Sobald es im KDE Store veröffentlicht ist, ist es auch über **Dolphin → Einstellungen → Dolphin einrichten → Kontextmenü → Neue Dienste herunterladen** zu finden.

Die Erweiterung wird ohne Root-Rechte im persönlichen XDG-Datenverzeichnis installiert, normalerweise unter `~/.local/share`. Andere Erweiterungen, auch KIM6, bleiben unverändert.

Falls das Menü nicht sofort erscheint, Dolphin schließen und neu öffnen. Unter **Einstellungen → Dolphin einrichten → Kontextmenü** lässt sich Dolphin Print ggf. aktivieren. Der gleiche Installationsbefehl aktualisiert vorhandene Kopien.

Deinstallation:

    python3 dolphin_print.py --uninstall

### Hinweise

Die Direktdruck-Aktionen senden Druckaufträge **sofort** an den Standarddrucker. Im Druckdialog lässt sich stattdessen der Drucker frei auswählen. Beim automatischen Stapeldruck wird jedes Bild als eigener Auftrag gesendet, damit Hoch- und Querformat gemischt werden können.

Die Erweiterung enthält Menütexte und eigene Fehlermeldungen in zehn Sprachen. Die Übersetzung der übrigen Druckdialog-Elemente hängt von den installierten Qt-Sprachpaketen ab.

Die Erweiterung verarbeitet lokale Bilddateien. Es findet kein Upload von Bildern statt. Bildformate hängen von den lokalen Qt-Bildformat-Plugins ab. Physische Druckertests sind vom jeweiligen Drucker und dessen Treiber abhängig.

## License

GNU General Public License, version 3 or later (GPL-3.0-or-later). See [LICENSE](LICENSE).
