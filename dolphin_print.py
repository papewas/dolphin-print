#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Dolphin Print: a KDE service menu for printing local images."""
import argparse
import os
import sys
import tempfile
from pathlib import Path

VERSION = "1.0.0"

# Menu labels, followed by our own error messages. Qt supplies the standard
# printer dialog controls in the languages for which its translations exist.
KEYS = ("menu", "dialog", "portrait", "landscape", "auto", "no_default",
        "read_error", "print_error", "paper_error")
LANGUAGES = {
    "en": (
        "Print", "Print image(s) …", "Quick print A4 – portrait",
        "Quick print A4 – landscape", "Print all selected images – auto orientation",
        "No default printer is configured. Choose a default printer in System Settings or use the print dialog.",
        "The image could not be opened.", "Printing failed. Some pages may already have been submitted.",
        "The printer does not support the requested paper size or orientation."),
    "de": (
        "Ausdrucken", "Bild(er) drucken …", "Direktdruck A4 – Hochformat",
        "Direktdruck A4 – Querformat", "Alle ausgewählten Bilder drucken – automatisch",
        "Kein Standarddrucker eingerichtet. Wähle einen Standarddrucker in den Systemeinstellungen oder nutze den Druckdialog.",
        "Das Bild konnte nicht geöffnet werden.", "Drucken fehlgeschlagen. Einige Seiten wurden möglicherweise bereits gesendet.",
        "Der Drucker unterstützt das gewünschte Papierformat oder die Ausrichtung nicht."),
    "fr": (
        "Imprimer", "Imprimer les images …", "Impression directe A4 – portrait",
        "Impression directe A4 – paysage", "Imprimer toutes les images sélectionnées – orientation automatique",
        "Aucune imprimante par défaut. Choisissez-en une dans la configuration du système ou utilisez la boîte de dialogue d’impression.",
        "Impossible d’ouvrir l’image.", "Échec de l’impression. Certaines pages ont peut-être déjà été envoyées.",
        "L’imprimante ne prend pas en charge le format ou l’orientation demandés."),
    "es": (
        "Imprimir", "Imprimir imágenes …", "Impresión directa A4 – vertical",
        "Impresión directa A4 – horizontal", "Imprimir todas las imágenes seleccionadas – orientación automática",
        "No hay impresora predeterminada. Elige una en la configuración del sistema o usa el diálogo de impresión.",
        "No se pudo abrir la imagen.", "Error de impresión. Es posible que ya se hayan enviado algunas páginas.",
        "La impresora no admite el tamaño o la orientación solicitados."),
    "it": (
        "Stampa", "Stampa immagini …", "Stampa diretta A4 – verticale",
        "Stampa diretta A4 – orizzontale", "Stampa tutte le immagini selezionate – orientamento automatico",
        "Nessuna stampante predefinita. Scegline una nelle impostazioni di sistema o usa la finestra di stampa.",
        "Impossibile aprire l’immagine.", "Stampa non riuscita. Alcune pagine potrebbero essere già state inviate.",
        "La stampante non supporta il formato o l’orientamento richiesto."),
    "nl": (
        "Afdrukken", "Afbeeldingen afdrukken …", "Direct afdrukken A4 – staand",
        "Direct afdrukken A4 – liggend", "Alle geselecteerde afbeeldingen afdrukken – automatische stand",
        "Geen standaardprinter ingesteld. Kies er een in de systeeminstellingen of gebruik het afdrukvenster.",
        "De afbeelding kon niet worden geopend.", "Afdrukken mislukt. Mogelijk zijn enkele pagina’s al verzonden.",
        "De printer ondersteunt het gevraagde papierformaat of de afdrukstand niet."),
    "pt": (
        "Imprimir", "Imprimir imagens …", "Impressão direta A4 – retrato",
        "Impressão direta A4 – paisagem", "Imprimir todas as imagens selecionadas – orientação automática",
        "Nenhuma impressora padrão configurada. Escolha uma nas configurações do sistema ou use a caixa de diálogo de impressão.",
        "Não foi possível abrir a imagem.", "Falha na impressão. Algumas páginas podem já ter sido enviadas.",
        "A impressora não aceita o formato ou a orientação solicitados."),
    "pl": (
        "Drukuj", "Drukuj obrazy …", "Druk bezpośredni A4 – pionowo",
        "Druk bezpośredni A4 – poziomo", "Drukuj wszystkie zaznaczone obrazy – automatyczna orientacja",
        "Nie ustawiono drukarki domyślnej. Wybierz ją w ustawieniach systemu lub użyj okna drukowania.",
        "Nie można otworzyć obrazu.", "Drukowanie nie powiodło się. Niektóre strony mogły już zostać wysłane.",
        "Drukarka nie obsługuje żądanego formatu papieru lub orientacji."),
    "ro": (
        "Tipărire", "Tipărește imagini …", "Tipărire directă A4 – portret",
        "Tipărire directă A4 – peisaj", "Tipărește toate imaginile selectate – orientare automată",
        "Nu este configurată nicio imprimantă implicită. Alege una în configurările sistemului sau folosește dialogul de tipărire.",
        "Imaginea nu a putut fi deschisă.", "Tipărirea a eșuat. Este posibil ca unele pagini să fi fost deja trimise.",
        "Imprimanta nu acceptă formatul hârtiei sau orientarea solicitată."),
    "uk": (
        "Друк", "Друкувати зображення …", "Швидкий друк A4 – книжкова орієнтація",
        "Швидкий друк A4 – альбомна орієнтація", "Друкувати всі вибрані зображення – автоматична орієнтація",
        "Типовий принтер не налаштовано. Виберіть його в системних налаштуваннях або скористайтеся діалогом друку.",
        "Не вдалося відкрити зображення.", "Не вдалося надрукувати. Деякі сторінки вже могли бути надіслані.",
        "Принтер не підтримує потрібний формат паперу або орієнтацію."),
}

ACTIONS = ("dialog", "portrait", "landscape", "auto")
TITLE = "Dolphin Print"


def tr(key, lang="en"):
    return LANGUAGES.get(lang, LANGUAGES["en"])[KEYS.index(key)]


def language():
    from PyQt6.QtCore import QLocale
    # KDE may set LANGUAGE independently of LC_MESSAGES.
    candidates = os.environ.get("LANGUAGE", "").split(":")
    candidates += QLocale.system().uiLanguages()
    for candidate in candidates:
        code = candidate.split(".")[0].split("_")[0].split("-")[0].lower()
        if code in LANGUAGES:
            return code
    return "en"


def data_home():
    configured = os.environ.get("XDG_DATA_HOME", "")
    return Path(configured) if configured and Path(configured).is_absolute() else Path.home() / ".local/share"


def install_paths(root=None):
    root = data_home() if root is None else Path(root)
    return (root / "dolphin-print" / "dolphin_print.py",
            root / "kio" / "servicemenus" / "dolphin-print.desktop")


def exec_quote(value):
    """Quote one desktop-entry Exec token, not a shell argument."""
    # The desktop-entry string escaping is processed before Exec tokenization.
    value = str(value).replace("%", "%%")
    for character in ('\\', '"', '`', '$'):
        value = value.replace(character, "\\" + character)
    return '"' + value.replace("\\", "\\\\") + '"'


def desktop_text(program, interpreter=sys.executable):
    lines = ["[Desktop Entry]", "Type=Service", "Name=Dolphin Print",
             "MimeType=image/*;", "Icon=document-print",
             "X-KDE-Protocol=file", "X-KDE-Priority=TopLevel",
             "X-KDE-Submenu=" + tr("menu"), "Actions=" + ";".join(ACTIONS) + ";",
             "X-KDE-StartupNotify=false"]
    for locale in LANGUAGES:
        if locale != "en":
            lines.append(f"X-KDE-Submenu[{locale}]=" + tr("menu", locale))
    for action in ACTIONS:
        lines.extend(["", f"[Desktop Action {action}]", "Name=" + tr(action)])
        for locale in LANGUAGES:
            if locale != "en":
                lines.append(f"Name[{locale}]=" + tr(action, locale))
        lines.extend(["Icon=document-print",
                      f"Exec={exec_quote(interpreter)} {exec_quote(program)} --mode {action} -- %F"])
    return "\n".join(lines) + "\n"


def atomic_write(path, data, mode=0o755):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            temp.chmod(mode)
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def install(root=None):
    # Check dependencies before writing anything.
    from PyQt6 import QtPrintSupport, QtWidgets, QtGui  # noqa: F401
    program, desktop = install_paths(root)
    raw = Path(__file__).read_bytes()
    atomic_write(program, raw)
    atomic_write(desktop, desktop_text(program).encode("utf-8"))
    return desktop


def uninstall(root=None):
    program, desktop = install_paths(root)
    desktop.unlink(missing_ok=True)
    program.unlink(missing_ok=True)
    try:
        program.parent.rmdir()  # only remove if empty
    except OSError:
        pass


class PrintError(Exception):
    def __init__(self, key, detail=""):
        self.key = key
        self.detail = detail
        super().__init__(key, detail)


def read_image(path):
    from PyQt6.QtGui import QImageReader
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    image = reader.read()
    if image.isNull():
        raise PrintError("read_error", f"{path}\n{reader.errorString()}")
    return image


def orientation_for(image):
    from PyQt6.QtGui import QPageLayout
    return (QPageLayout.Orientation.Landscape if image.width() > image.height()
            else QPageLayout.Orientation.Portrait)


def set_a4(printer, orientation):
    from PyQt6.QtCore import QMarginsF
    from PyQt6.QtGui import QPageSize, QPageLayout
    if not printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4)):
        raise PrintError("paper_error")
    if not printer.setPageOrientation(orientation):
        raise PrintError("paper_error")
    printer.setFullPage(False)
    # Keep an 8 mm margin, or the printer's larger minimum where required.
    layout = printer.pageLayout()
    layout.setUnits(QPageLayout.Unit.Millimeter)
    limit = layout.minimumMargins()
    printer.setPageMargins(QMarginsF(*(max(8.0, s) for s in
        (limit.left(), limit.top(), limit.right(), limit.bottom()))),
        QPageLayout.Unit.Millimeter)


def fit_rect(width, height, available_width, available_height):
    """Centered aspect-ratio-preserving target inside the printable area."""
    if min(width, height, available_width, available_height) <= 0:
        raise PrintError("paper_error")
    scale = min(available_width / width, available_height / height)
    w, h = width * scale, height * scale
    return ((available_width - w) / 2, (available_height - h) / 2, w, h)


def draw_pages(printer, paths, first_image=None):
    """Render one image per page. QPrinter uses the printable area's origin."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QPainter
    from PyQt6.QtPrintSupport import QPrinter
    paths = list(paths)
    if not paths or not printer.isValid():
        raise PrintError("print_error")
    # QPrinter's native driver normally deals with copies. For engines that
    # don't, make the extra copies in the application instead.
    jobs = list(enumerate(paths))
    if printer.pageOrder() == QPrinter.PageOrder.LastPageFirst:
        jobs.reverse()
    if not printer.supportsMultipleCopies():
        copies = max(1, printer.copyCount())
        if printer.collateCopies():
            jobs *= copies
        else:
            jobs = [job for job in jobs for _ in range(copies)]
        printer.setCopyCount(1)
    painter = QPainter()
    if not painter.begin(printer):
        raise PrintError("print_error")
    ok = False
    try:
        for index, (original_index, path) in enumerate(jobs):
            image = first_image if original_index == 0 and first_image is not None else read_image(path)
            if index and not printer.newPage():
                raise PrintError("print_error", str(path))
            area = printer.pageLayout().paintRectPixels(printer.resolution())
            x, y, w, h = fit_rect(image.width(), image.height(), area.width(), area.height())
            painter.fillRect(QRectF(0, 0, area.width(), area.height()), Qt.GlobalColor.white)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            painter.drawImage(QRectF(x, y, w, h), image)
        ok = True
    finally:
        if not ok:
            printer.abort()
        finished = painter.end()
    if not finished or printer.printerState() in (
            QPrinter.PrinterState.Error, QPrinter.PrinterState.Aborted):
        raise PrintError("print_error")


def default_printer():
    from PyQt6.QtPrintSupport import QPrinter, QPrinterInfo
    info = QPrinterInfo.defaultPrinter()
    if info.isNull():
        raise PrintError("no_default")
    if not info.isDefault():
        raise PrintError("no_default")
    printer = QPrinter(info, QPrinter.PrinterMode.HighResolution)
    if not printer.isValid():
        raise PrintError("no_default")
    return printer


def print_images(mode, paths, lang):
    from PyQt6.QtGui import QPageLayout
    from PyQt6.QtPrintSupport import QPrinter, QPrintDialog, QAbstractPrintDialog
    from PyQt6.QtWidgets import QDialog
    first = read_image(paths[0])
    if mode == "dialog":
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDocName(TITLE)
        # PDF is also available on systems without a configured printer.
        if not printer.isValid():
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        set_a4(printer, orientation_for(first))
        dialog = QPrintDialog(printer)
        dialog.setWindowTitle(tr("dialog", lang))
        options = QAbstractPrintDialog.PrintDialogOption
        dialog.setOptions(options.PrintToFile | options.PrintShowPageSize | options.PrintCollateCopies)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            draw_pages(printer, paths, first)
        return
    if mode == "auto":
        # Separate jobs permit a different orientation for every image.
        for index, path in enumerate(paths):
            image = first if index == 0 else read_image(path)
            printer = default_printer()
            printer.setDocName(path.name)
            set_a4(printer, orientation_for(image))
            draw_pages(printer, [path], image)
        return
    printer = default_printer()
    printer.setDocName(TITLE)
    orientation = (QPageLayout.Orientation.Portrait if mode == "portrait"
                   else QPageLayout.Orientation.Landscape)
    set_a4(printer, orientation)
    draw_pages(printer, paths, first)


def load_qt_translation(app, lang):
    from PyQt6.QtCore import QLibraryInfo, QLocale, QTranslator
    directory = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    translator = QTranslator(app)
    if translator.load(QLocale(lang), "qtbase", "_", directory):
        app.installTranslator(translator)
    elif lang == "pt" and translator.load("qtbase_pt_BR", directory):
        app.installTranslator(translator)
    return translator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--install", action="store_true", help="install for the current user")
    operation.add_argument("--uninstall", action="store_true", help="uninstall for the current user")
    operation.add_argument("--mode", choices=ACTIONS, default="dialog")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    if args.install:
        try:
            print(f"Installed: {install()}")
            print("Reopen Dolphin if the menu does not appear.")
        except (ImportError, OSError) as exc:
            parser.exit(1, f"Installation failed: {exc}\nInstall Python 3 and PyQt6 first.\n")
        return 0
    if args.uninstall:
        uninstall()
        print("Dolphin Print removed.")
        return 0
    if not args.files:
        parser.error("select at least one local image")
    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication, QMessageBox
    except ImportError as exc:
        parser.exit(1, f"PyQt6 is required: {exc}\n")
    app = QApplication([TITLE])
    app.setApplicationName(TITLE)
    lang = language()
    translator = load_qt_translation(app, lang)
    try:
        print_images(args.mode, args.files, lang)
    except PrintError as error:
        box = QMessageBox(QMessageBox.Icon.Critical, TITLE, tr(error.key, lang))
        box.setTextFormat(Qt.TextFormat.PlainText)
        if error.detail:
            box.setDetailedText(error.detail)
        box.exec()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
