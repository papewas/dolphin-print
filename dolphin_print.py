#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Dolphin Print: a KDE service menu for printing local images."""
import argparse
import json
import shutil
from dataclasses import dataclass, asdict
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

VERSION = "1.1.0"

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

UI_KEYS = ("gray_direct", "printer", "paper", "orientation", "automatic", "up", "margin",
           "gray", "copies", "preview", "previous", "next", "save_pdf", "print",
           "cancel", "no_printer", "submitted", "saved", "page", "pdf_error")
UI_LANGUAGES = {
    "en": ("Quick print A4 – grayscale", "Printer", "Paper", "Orientation", "Automatic",
           "Images per sheet", "Margin (mm)", "Black and white (grayscale)", "Copies",
           "Print preview", "Previous", "Next", "Save PDF…", "Print", "Cancel",
           "No printer available (PDF export works)", "Print job submitted", "PDF saved",
           "Page {page} of {total}", "Could not save PDF."),
    "de": ("Direktdruck A4 – Schwarz-Weiß", "Drucker", "Papierformat", "Ausrichtung", "Automatisch",
           "Bilder pro Blatt", "Rand (mm)", "Schwarz-Weiß (Graustufen)", "Kopien",
           "Druckvorschau", "Zurück", "Weiter", "PDF speichern …", "Drucken", "Abbrechen",
           "Kein Drucker verfügbar (PDF-Ausgabe möglich)", "Druckauftrag gesendet", "PDF gespeichert",
           "Seite {page} von {total}", "PDF konnte nicht gespeichert werden."),
    "fr": ("Impression directe A4 – noir et blanc", "Imprimante", "Papier", "Orientation", "Automatique",
           "Images par feuille", "Marge (mm)", "Noir et blanc (niveaux de gris)", "Copies",
           "Aperçu avant impression", "Précédent", "Suivant", "Enregistrer le PDF…", "Imprimer", "Annuler",
           "Aucune imprimante disponible (export PDF possible)", "Tâche d’impression envoyée", "PDF enregistré",
           "Page {page} sur {total}", "Impossible d’enregistrer le PDF."),
    "es": ("Impresión directa A4 – blanco y negro", "Impresora", "Papel", "Orientación", "Automática",
           "Imágenes por hoja", "Margen (mm)", "Blanco y negro (escala de grises)", "Copias",
           "Vista previa", "Anterior", "Siguiente", "Guardar PDF…", "Imprimir", "Cancelar",
           "No hay impresora disponible (se puede exportar a PDF)", "Trabajo de impresión enviado", "PDF guardado",
           "Página {page} de {total}", "No se pudo guardar el PDF."),
    "it": ("Stampa diretta A4 – bianco e nero", "Stampante", "Carta", "Orientamento", "Automatico",
           "Immagini per foglio", "Margine (mm)", "Bianco e nero (scala di grigi)", "Copie",
           "Anteprima di stampa", "Precedente", "Successivo", "Salva PDF…", "Stampa", "Annulla",
           "Nessuna stampante disponibile (esportazione PDF possibile)", "Lavoro di stampa inviato", "PDF salvato",
           "Pagina {page} di {total}", "Impossibile salvare il PDF."),
    "nl": ("Direct afdrukken A4 – zwart-wit", "Printer", "Papier", "Afdrukstand", "Automatisch",
           "Afbeeldingen per vel", "Marge (mm)", "Zwart-wit (grijstinten)", "Kopieën",
           "Afdrukvoorbeeld", "Vorige", "Volgende", "PDF opslaan…", "Afdrukken", "Annuleren",
           "Geen printer beschikbaar (PDF-export mogelijk)", "Afdruktaak verzonden", "PDF opgeslagen",
           "Pagina {page} van {total}", "PDF kon niet worden opgeslagen."),
    "pt": ("Impressão direta A4 – preto e branco", "Impressora", "Papel", "Orientação", "Automática",
           "Imagens por folha", "Margem (mm)", "Preto e branco (tons de cinza)", "Cópias",
           "Pré-visualização", "Anterior", "Seguinte", "Salvar PDF…", "Imprimir", "Cancelar",
           "Nenhuma impressora disponível (exportação PDF possível)", "Trabalho de impressão enviado", "PDF salvo",
           "Página {page} de {total}", "Não foi possível salvar o PDF."),
    "pl": ("Druk bezpośredni A4 – czarno-biały", "Drukarka", "Papier", "Orientacja", "Automatyczna",
           "Obrazy na arkusz", "Margines (mm)", "Czarno-biały (skala szarości)", "Kopie",
           "Podgląd wydruku", "Wstecz", "Dalej", "Zapisz PDF…", "Drukuj", "Anuluj",
           "Brak drukarki (można eksportować PDF)", "Zadanie drukowania wysłane", "PDF zapisany",
           "Strona {page} z {total}", "Nie można zapisać PDF."),
    "ro": ("Tipărire directă A4 – alb-negru", "Imprimantă", "Hârtie", "Orientare", "Automată",
           "Imagini pe coală", "Margine (mm)", "Alb-negru (tonuri de gri)", "Copii",
           "Previzualizare", "Înapoi", "Înainte", "Salvează PDF…", "Tipărește", "Anulează",
           "Nicio imprimantă disponibilă (export PDF posibil)", "Lucrare de tipărire trimisă", "PDF salvat",
           "Pagina {page} din {total}", "Nu s-a putut salva PDF-ul."),
    "uk": ("Швидкий друк A4 – чорно-білий", "Принтер", "Папір", "Орієнтація", "Автоматично",
           "Зображень на аркуші", "Поля (мм)", "Чорно-білий (відтінки сірого)", "Копії",
           "Попередній перегляд", "Назад", "Далі", "Зберегти PDF…", "Друк", "Скасувати",
           "Принтер недоступний (можна експортувати PDF)", "Завдання друку надіслано", "PDF збережено",
           "Сторінка {page} з {total}", "Не вдалося зберегти PDF."),
}
ORIENTATION_LABELS = {
    "en": ("Portrait", "Landscape"), "de": ("Hochformat", "Querformat"),
    "fr": ("Portrait", "Paysage"), "es": ("Vertical", "Horizontal"),
    "it": ("Verticale", "Orizzontale"), "nl": ("Staand", "Liggend"),
    "pt": ("Retrato", "Paisagem"), "pl": ("Pionowa", "Pozioma"),
    "ro": ("Portret", "Peisaj"), "uk": ("Книжкова", "Альбомна"),
}
ACTIONS = ("dialog", "portrait", "landscape", "gray_direct", "auto")
TITLE = "Dolphin Print"


def tr(key, lang="en"):
    if key in UI_KEYS:
        return UI_LANGUAGES.get(lang, UI_LANGUAGES["en"])[UI_KEYS.index(key)]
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


def fit_rect(width, height, available_width, available_height):
    """Centered aspect-ratio-preserving target inside the printable area."""
    if min(width, height, available_width, available_height) <= 0:
        raise PrintError("paper_error")
    scale = min(available_width / width, available_height / height)
    w, h = width * scale, height * scale
    return ((available_width - w) / 2, (available_height - h) / 2, w, h)


def default_printer_name():
    from PyQt6.QtPrintSupport import QPrinterInfo
    info = QPrinterInfo.defaultPrinter()
    if info.isNull() or not info.isDefault():
        raise PrintError("no_default")
    return info.printerName()


def selection_label(paths):
    """Show the actual input file rather than an ambiguous application name."""
    first = paths[0].name
    return first if len(paths) == 1 else f"{first} (+{len(paths) - 1})"


def job_title(paths):
    """Unique, readable IPP job name; no stale/reused generic job identifiers."""
    suffix = " [" + uuid.uuid4().hex[:8] + "]"
    # IPP nameWithoutLanguage permits 255 octets, not necessarily characters.
    prefix = f"{TITLE}: {selection_label(paths)}"
    prefix = "".join(c if c.isprintable() else " " for c in prefix)
    return prefix.encode("utf-8")[:220].decode("utf-8", "ignore") + suffix


# User preferences hold settings only, never previously selected paths.
PAPER_MM = {"A4": (210, 297), "A5": (148, 210), "Letter": (215.9, 279.4)}


@dataclass(frozen=True)
class Options:
    printer: str = ""
    paper: str = "A4"
    orientation: str = "auto"
    per_sheet: int = 1
    margin: int = 8
    gray: bool = False
    copies: int = 1


def settings_path():
    value = os.environ.get("XDG_CONFIG_HOME", "")
    base = Path(value) if value and Path(value).is_absolute() else Path.home() / ".config"
    return base / "dolphin-print" / "settings.json"


def read_settings(path=None):
    try:
        raw = json.loads((path or settings_path()).read_text())
        if not isinstance(raw, dict):
            return Options()
        defaults = Options()
        return Options(
            printer=raw.get("printer") if isinstance(raw.get("printer"), str) else "",
            paper=raw.get("paper") if raw.get("paper") in PAPER_MM else defaults.paper,
            orientation=raw.get("orientation") if raw.get("orientation") in ("auto", "portrait", "landscape") else defaults.orientation,
            per_sheet=raw.get("per_sheet") if type(raw.get("per_sheet")) is int and raw["per_sheet"] in (1, 2, 4) else defaults.per_sheet,
            margin=raw.get("margin") if type(raw.get("margin")) is int and 0 <= raw["margin"] <= 30 else defaults.margin,
            gray=raw.get("gray") if type(raw.get("gray")) is bool else False,
            copies=raw.get("copies") if type(raw.get("copies")) is int and 1 <= raw["copies"] <= 99 else 1)
    except (OSError, ValueError, TypeError):
        return Options()


def save_settings(options, path=None):
    atomic_write(path or settings_path(), json.dumps(asdict(options), ensure_ascii=False).encode(), 0o600)


def paper_dimensions(paper, orientation):
    width, height = PAPER_MM[paper]
    return (height, width) if orientation == "landscape" else (width, height)


def page_cells(options, orientation):
    """Printable image cells in millimeters, shared by preview and PDF."""
    width, height = paper_dimensions(options.paper, orientation)
    margin = options.margin
    if options.per_sheet == 1:
        cols, rows = 1, 1
    elif options.per_sheet == 2:
        cols, rows = (2, 1) if orientation == "landscape" else (1, 2)
    else:
        cols, rows = 2, 2
    gap = 4 if options.per_sheet > 1 else 0
    cell_w = (width - 2*margin - (cols-1)*gap)/cols
    cell_h = (height - 2*margin - (rows-1)*gap)/rows
    return [(margin+c*(cell_w+gap), margin+r*(cell_h+gap), cell_w, cell_h)
            for r in range(rows) for c in range(cols)]


def choose_orientation(images, options):
    if options.orientation != "auto":
        return options.orientation
    def score(orientation):
        cells = page_cells(options, orientation)
        return sum(fit_rect(im.width(), im.height(), cell[2], cell[3])[2] *
                   fit_rect(im.width(), im.height(), cell[2], cell[3])[3]
                   for im, cell in zip(images, cells))
    return max(("portrait", "landscape"), key=score)


def gray_image(image):
    from PyQt6.QtGui import QImage, QPainter
    from PyQt6.QtCore import Qt
    if image.hasAlphaChannel():
        opaque = QImage(image.size(), QImage.Format.Format_RGB32)
        opaque.fill(Qt.GlobalColor.white)
        painter = QPainter(opaque)
        painter.drawImage(0, 0, image)
        painter.end()
        image = opaque
    return image.convertToFormat(QImage.Format.Format_Grayscale8)


def paint_sheet(painter, images, options, orientation, width, height):
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QPainter
    mm_w, mm_h = paper_dimensions(options.paper, orientation)
    sx, sy = width/mm_w, height/mm_h
    painter.fillRect(QRectF(0, 0, width, height), Qt.GlobalColor.white)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    for image, (x, y, w, h) in zip(images, page_cells(options, orientation)):
        ix, iy, iw, ih = fit_rect(image.width(), image.height(), w, h)
        source = gray_image(image) if options.gray else image
        painter.drawImage(QRectF((x+ix)*sx, (y+iy)*sy, iw*sx, ih*sy), source)


def page_groups(paths, per_sheet):
    return [paths[i:i+per_sheet] for i in range(0, len(paths), per_sheet)]


def render_preview(paths, options, max_w=500, max_h=620):
    from PyQt6.QtGui import QImage, QPainter
    images = [read_image(path) for path in paths]
    orientation = choose_orientation(images, options)
    mm_w, mm_h = paper_dimensions(options.paper, orientation)
    scale = min(max_w/mm_w, max_h/mm_h)
    output = QImage(max(1, round(mm_w*scale)), max(1, round(mm_h*scale)), QImage.Format.Format_RGB32)
    painter = QPainter(output)
    try:
        paint_sheet(painter, images, options, orientation, output.width(), output.height())
    finally:
        painter.end()
    return output


def render_pdf(output, paths, options, title=None):
    """Render the exact sheet layout into an isolated PDF; one group per page."""
    from PyQt6.QtCore import QMarginsF
    from PyQt6.QtGui import QPageSize, QPageLayout, QPdfWriter, QPainter
    groups = page_groups(paths, options.per_sheet)
    if not groups:
        raise PrintError("print_error")
    writer = QPdfWriter(str(output))
    writer.setResolution(300)
    writer.setTitle(title or TITLE)
    writer.setCreator(TITLE)
    paper = {"A4": QPageSize.PageSizeId.A4, "A5": QPageSize.PageSizeId.A5,
             "Letter": QPageSize.PageSizeId.Letter}[options.paper]
    def layout(orientation):
        orient = QPageLayout.Orientation.Landscape if orientation == "landscape" else QPageLayout.Orientation.Portrait
        return QPageLayout(QPageSize(paper), orient, QMarginsF(0,0,0,0), QPageLayout.Unit.Millimeter)
    painter = QPainter()
    try:
        for index, group in enumerate(groups):
            images = [read_image(path) for path in group]
            orientation = choose_orientation(images, options)
            if not writer.setPageLayout(layout(orientation)):
                raise PrintError("paper_error")
            if index == 0:
                if not painter.begin(writer):
                    raise PrintError("print_error")
            elif not writer.newPage():
                raise PrintError("print_error")
            paint_sheet(painter, images, options, orientation, writer.width(), writer.height())
    finally:
        if painter.isActive():
            painter.end()
    del writer
    with Path(output).open("rb") as handle:
        if handle.read(5) != b"%PDF-":
            raise PrintError("print_error", "Invalid PDF output")


def save_pdf(output, paths, options):
    # Render completely before replacing a destination chosen by the user.
    output = Path(output)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".pdf", delete=False) as handle:
        temp = Path(handle.name)
    try:
        render_pdf(temp, paths, options, selection_label(paths))
        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)


def submit_layout(printer_name, paths, options):
    """Submit one immutable fresh PDF to CUPS, without automatic retries."""
    title = job_title(paths)
    with tempfile.TemporaryDirectory(prefix="dolphin-print-") as directory:
        pdf = Path(directory) / "document.pdf"
        render_pdf(pdf, paths, options, title)
        command = ["lp", "-d", printer_name, "-t", title, "-n", str(options.copies),
                   "-o", "media=" + options.paper, "-o", "fit-to-page", "-o", "number-up=1"]
        if options.gray:
            command += ["-o", "print-color-mode=monochrome"]
        command += ["--", str(pdf)]
        try:
            result = subprocess.run(command, capture_output=True, text=True, check=False)
        except OSError as exc:
            raise PrintError("print_error", str(exc)) from exc
        if result.returncode:
            raise PrintError("print_error", (result.stderr or result.stdout).strip())
        return result.stdout.strip()


def notify(title, message):
    executable = shutil.which("notify-send")
    if executable:
        try:
            result = subprocess.run([executable, "--app-name", TITLE, "--icon", "document-print",
                                     "--", title, message], capture_output=True, timeout=3)
            if result.returncode == 0:
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
    # Fallback for non-KDE desktops without a notification daemon.
    print(f"{title}: {message}")


def show_error(error, lang, parent=None):
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Icon.Critical, TITLE, tr(error.key, lang), parent=parent)
    box.setTextFormat(Qt.TextFormat.PlainText)
    if error.detail:
        box.setDetailedText(str(error.detail))
    box.exec()


def print_dialog(paths, lang, execute=True):
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtPrintSupport import QPrinterInfo
    from PyQt6.QtWidgets import (QDialog, QLabel, QComboBox, QSpinBox, QCheckBox, QPushButton,
        QFormLayout, QVBoxLayout, QHBoxLayout, QFileDialog, QFrame, QScrollArea)
    remembered = read_settings()
    dialog = QDialog()
    dialog.setWindowTitle(f"{TITLE} — {selection_label(paths)}")
    dialog.resize(870, 680)
    root = QHBoxLayout(dialog)
    left = QVBoxLayout()
    root.addLayout(left, 1)
    form = QFormLayout()
    left.addLayout(form)

    def label_combo(key, values, current):
        combo = QComboBox()
        for value, label in values:
            combo.addItem(label, value)
        index = combo.findData(current)
        combo.setCurrentIndex(max(0, index))
        form.addRow(tr(key, lang), combo)
        return combo

    names = QPrinterInfo.availablePrinterNames()
    default = QPrinterInfo.defaultPrinterName()
    choice = remembered.printer if remembered.printer in names else default
    printers = [(name, name) for name in names] or [("", tr("no_printer", lang))]
    printer = label_combo("printer", printers, choice)
    paper = label_combo("paper", [(x,x) for x in PAPER_MM], remembered.paper)
    orientations = ORIENTATION_LABELS.get(lang, ORIENTATION_LABELS["en"])
    orient = label_combo("orientation", [("auto",tr("automatic",lang)),
                        ("portrait",orientations[0]), ("landscape",orientations[1])], remembered.orientation)
    per_sheet = label_combo("up", [(i,str(i)) for i in (1,2,4)], remembered.per_sheet)
    margin = QSpinBox()
    margin.setRange(0,30)
    margin.setValue(remembered.margin)
    form.addRow(tr("margin",lang),margin)
    gray = QCheckBox(tr("gray",lang))
    gray.setChecked(remembered.gray)
    form.addRow(gray)
    copies = QSpinBox()
    copies.setRange(1,99)
    copies.setValue(remembered.copies)
    form.addRow(tr("copies",lang),copies)

    # Show the selected filenames, not just an ambiguous generic print title.
    selected = QLabel("\n".join(p.name for p in paths))
    selected.setTextFormat(Qt.TextFormat.PlainText)
    selected.setWordWrap(True)
    selected.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(selected)
    scroll.setMaximumHeight(120)
    left.addWidget(scroll)
    left.addStretch()
    pdf_button = QPushButton(tr("save_pdf",lang))
    print_button = QPushButton(tr("print",lang))
    cancel_button = QPushButton(tr("cancel",lang))
    print_button.setEnabled(bool(names))
    left.addWidget(pdf_button)
    left.addWidget(print_button)
    left.addWidget(cancel_button)

    right = QVBoxLayout()
    root.addLayout(right, 2)
    heading = QLabel(tr("preview",lang))
    right.addWidget(heading)
    preview_scroll = QScrollArea()
    preview_scroll.setWidgetResizable(True)
    preview = QLabel()
    preview.setTextFormat(Qt.TextFormat.PlainText)
    preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
    preview.setMinimumSize(320,360)
    preview_scroll.setWidget(preview)
    right.addWidget(preview_scroll,1)
    nav = QHBoxLayout()
    previous = QPushButton(tr("previous",lang))
    page_label = QLabel()
    page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    following = QPushButton(tr("next",lang))
    nav.addWidget(previous)
    nav.addWidget(page_label,1)
    nav.addWidget(following)
    right.addLayout(nav)

    page = 0
    def opts():
        return Options(printer.currentData(),paper.currentData(),orient.currentData(),
                       per_sheet.currentData(),margin.value(),gray.isChecked(),copies.value())

    def update():
        nonlocal page
        options = opts()
        groups = page_groups(paths, options.per_sheet)
        page = min(page, len(groups)-1)
        try:
            image = render_preview(groups[page], options, 460, 530)
            preview.setPixmap(QPixmap.fromImage(image))
            pdf_button.setEnabled(True)
            print_button.setEnabled(bool(names))
        except PrintError as error:
            preview.clear()
            preview.setText(tr(error.key,lang) + "\n" + error.detail)
            pdf_button.setEnabled(False)
            print_button.setEnabled(False)
        page_label.setText(tr("page",lang).format(page=page+1,total=len(groups)))
        previous.setEnabled(page > 0)
        following.setEnabled(page+1 < len(groups))

    def move(delta):
        nonlocal page
        page = max(0,page+delta)
        update()

    def remember(options):
        # A settings write failure must never resubmit a completed print job.
        try:
            save_settings(options)
        except OSError as error:
            print(f"{TITLE}: could not save preferences: {error}",file=sys.stderr)

    def do_pdf():
        options = opts()
        suggested = str(paths[0].parent / (paths[0].stem + ".pdf"))
        chooser = QFileDialog(dialog, tr("save_pdf",lang), suggested)
        chooser.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        chooser.setFileMode(QFileDialog.FileMode.AnyFile)
        chooser.setNameFilter("PDF (*.pdf)")
        chooser.setDefaultSuffix("pdf")
        if chooser.exec() != QDialog.DialogCode.Accepted:
            return
        target = Path(chooser.selectedFiles()[0])
        try:
            save_pdf(target,paths,options)
        except (PrintError,OSError) as exc:
            show_error(PrintError("pdf_error",str(exc)),lang,dialog)
            return
        remember(options)
        notify(tr("saved",lang),str(target))

    def do_print():
        options = opts()
        if not options.printer:
            show_error(PrintError("no_default"),lang,dialog)
            return
        # Disable the button before starting the synchronous submission.
        print_button.setEnabled(False)
        try:
            receipt = submit_layout(options.printer,paths,options)
        except (PrintError,OSError) as exc:
            error = exc if isinstance(exc,PrintError) else PrintError("print_error",str(exc))
            show_error(error,lang,dialog)
            print_button.setEnabled(True)
            return
        remember(options)
        notify(tr("submitted",lang), f"{selection_label(paths)} → {options.printer}\n{receipt}")
        dialog.accept()

    for item in (paper,orient,per_sheet):
        item.currentIndexChanged.connect(update)
    margin.valueChanged.connect(update)
    gray.toggled.connect(update)
    previous.clicked.connect(lambda: move(-1))
    following.clicked.connect(lambda: move(1))
    print_button.clicked.connect(do_print)
    pdf_button.clicked.connect(do_pdf)
    cancel_button.clicked.connect(dialog.reject)
    update()
    if execute:
        dialog.exec()
    return dialog


def print_images(mode, paths, lang):
    paths = [Path(path).absolute() for path in paths]
    if mode == "dialog":
        print_dialog(paths,lang)
        return []
    printer_name = default_printer_name()
    receipts = []
    if mode in ("auto","gray_direct"):
        for path in paths:
            try:
                receipts.append(submit_layout(printer_name,[path],
                    Options(printer=printer_name,orientation="auto",gray=mode=="gray_direct")))
            except (PrintError,OSError) as exc:
                if receipts:
                    raise PrintError("print_error", f"{path}\n{exc}\n" + "\n".join(receipts)) from exc
                raise
    else:
        receipts.append(submit_layout(printer_name,paths,Options(printer=printer_name,orientation=mode)))
    return [(printer_name,receipt) for receipt in receipts]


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
        receipts = print_images(args.mode, args.files, lang)
        if receipts:
            name = receipts[0][0]
            notify(tr("submitted",lang), f"{selection_label(args.files)} → {name}\n" +
                   "\n".join(receipt for _,receipt in receipts))
    except (PrintError,OSError) as error:
        show_error(error if isinstance(error,PrintError) else PrintError("print_error",str(error)),lang)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
