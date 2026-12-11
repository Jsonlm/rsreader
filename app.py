#!/usr/bin/env python3
"""RS Reader: explorador de imágenes y discos con particiones Linux."""

from __future__ import annotations

import os
import json
import posixpath
import ctypes
import io
import shutil
import subprocess
import sys
import threading
import traceback
from pathlib import Path
from tkinter import filedialog, ttk
import tkinter as tk

# PyInstaller windowed builds set stdout/stderr to None. CustomTkinter may
# write a harmless font-fallback warning during import, so provide safe streams
# before importing UI libraries.
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

import customtkinter as ctk
from tkinterdnd2 import COPY, DND_FILES, REFUSE_DROP, TkinterDnD

from localization import LANGUAGES, translate

from diskreader.browse import VolumeSession
from diskreader.device_notifications import WindowsDiskChangeListener
from diskreader.disks import assign_fat_partition_letter, list_physical_disks, mounted_fat_partition_root
from diskreader.io import is_physical_path
from diskreader.native_writer import Ext4ImageWriter, WriteUnavailable, ext4_write_block_reason
from diskreader.sample import write_samples

APP_TITLE = "RS Reader"
SAFE_MODE = "ORIGEN PROTEGIDO · escritura con confirmación"

THEME_PALETTES = {
    "Oscuro": {
        "app": "#0b1018", "surface": "#131b27", "card": "#172130", "card_alt": "#1d2938",
        "input": "#202d3e", "text": "#f1f5fa", "muted": "#9aabc0", "border": "#2b3a4d",
        "accent": "#3285d8", "accent_hover": "#246fb9", "success": "#23864b", "success_hover": "#1d713e",
        "tree": "#111925", "tree_text": "#e5ecf4", "tree_head": "#202c3b", "tree_head_text": "#c5d1df",
        "selected": "#245a91", "selected_text": "#ffffff", "badge": "#342b1a", "badge_text": "#e4b84f",
        "switch_unselected": "#1d2938", "switch_hover": "#2b3a4d",
        "dialog": "#151e2b", "separator": "#29374a", "scroll": "#41536b",
        "warning": "#d49b2d", "danger": "#d44f4f",
    },
    "Claro": {
        "app": "#edf2f8", "surface": "#ffffff", "card": "#ffffff", "card_alt": "#f3f6fa",
        "input": "#edf2f8", "text": "#172436", "muted": "#65758a", "border": "#d6e0eb",
        "button": "#cfe6fc", "button_hover": "#b6d8f7", "button_border": "#648bb4",
        "accent": "#176fc1", "accent_hover": "#105a9e", "success": "#218447", "success_hover": "#176c38",
        "tree": "#ffffff", "tree_text": "#172436", "tree_head": "#e8eef5", "tree_head_text": "#43536a",
        "selected": "#d5e8fb", "selected_text": "#123b65", "badge": "#fff2d3", "badge_text": "#855a0a",
        "switch_unselected": "#53677d", "switch_hover": "#3d536c",
        "dialog": "#ffffff", "separator": "#ccd8e5", "scroll": "#aab8c8",
        "warning": "#a96b00", "danger": "#c43d3d",
    },
    "Sepia": {
        "app": "#eee4d2", "surface": "#f9f2e5", "card": "#fbf6eb", "card_alt": "#f2e8d6",
        "input": "#efe4cf", "text": "#3e3326", "muted": "#81725d", "border": "#ded0b8",
        "accent": "#9a622f", "accent_hover": "#7f4d24", "success": "#658044", "success_hover": "#506a34",
        "tree": "#fcf8ef", "tree_text": "#413627", "tree_head": "#eadcc5", "tree_head_text": "#5e4a32",
        "selected": "#dcc49e", "selected_text": "#392814", "badge": "#f4e2b8", "badge_text": "#77551c",
        "switch_unselected": "#66543f", "switch_hover": "#50402f",
        "dialog": "#fbf6eb", "separator": "#d8c7ab", "scroll": "#b9a585",
        "warning": "#92601e", "danger": "#b13f35",
    },
}


def _fmt_size(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    for unit, div in (("KiB", 1024), ("MiB", 1024**2), ("GiB", 1024**3), ("TiB", 1024**4)):
        if n < div * 1024 or unit == "TiB":
            return f" {n / div:.1f} {unit}".strip()
    return str(n)


class App(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self) -> None:
        # Every visible control uses THEME_PALETTES. Keep CustomTkinter's
        # global mode fixed so a palette change doesn't redraw every widget
        # once globally and then again in _apply_theme().
        ctk.set_appearance_mode("dark")
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        self.title(APP_TITLE)
        self.geometry("1360x820")
        self.minsize(1020, 640)
        settings = self._load_settings()
        self._theme_name = settings.get("theme", "Oscuro")
        self._language = settings.get("language", "es")
        self._text_widgets = []
        self._headings = []
        self._disk_placeholder = "(sin discos)"
        self._displayed_count = None
        self._theme_labels = []
        self._theme_buttons = []
        self._theme_surfaces = []
        self._theme_textboxes = []
        self._theme_scrollbars = []
        ctk.set_default_color_theme("blue")

        self.session: VolumeSession | None = None
        self.cwd = "/"
        self._disks = []
        self._writing = False
        self._fat_mount_root: str | None = None
        self._context_menu = None
        self._busy_window = None
        self._busy_label = None
        self._busy_progress = None
        self._disk_scan_running = False
        self._partition_loading = False
        self._device_listener = None
        self._device_refresh_after_id = None
        self._pending_device_event = None
        self._pending_auto_refresh = False
        self._pending_auto_refresh_kind = None
        self._automatic_retry_count = 0
        self._drag_drop_available = not (os.name == "nt" and ctypes.windll.shell32.IsUserAnAdmin())
        try:
            self._writer = Ext4ImageWriter()
        except WriteUnavailable:
            self._writer = None

        self._build()
        self._apply_theme()
        self.after(100, self._center_window)
        self.after_idle(self._install_disk_change_listener)
        self.after(200, self.refresh_disks)

    def _center_window(self) -> None:
        """Keep the main window centered after Windows dialogs and disk loads."""
        try:
            self.update_idletasks()
            width = self.winfo_width()
            height = self.winfo_height()
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            x = max(0, (screen_width - width) // 2)
            y = max(0, (screen_height - height) // 2)
            self.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass

    @staticmethod
    def _settings_base() -> Path:
        return Path(os.getenv("APPDATA", Path.home() / "AppData" / "Roaming"))

    def _load_settings(self) -> dict[str, str]:
        settings = {}
        for app_folder in ("RSReader", "ExtLinuxReader"):
            try:
                path = self._settings_base() / app_folder / "settings.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                if data.get("theme") in THEME_PALETTES:
                    settings.setdefault("theme", data["theme"])
                if data.get("language") in LANGUAGES:
                    settings.setdefault("language", data["language"])
            except (OSError, ValueError, AttributeError, TypeError):
                continue
        return settings

    def _save_settings(self) -> None:
        path = self._settings_base() / "RSReader" / "settings.json"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps({"theme": self._theme_name, "language": self._language}, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _tr(self, message: str, *values: object) -> str:
        return translate(self._language, message, *values)

    def _register_text(self, widget, text: str) -> None:
        self._text_widgets.append((widget, text))
        widget.configure(text=self._tr(text))

    def _theme_labels_by_name(self) -> dict[str, str]:
        return {self._tr(name): name for name in ("Claro", "Oscuro", "Sepia")}

    def _update_theme_switch(self) -> None:
        labels = self._theme_labels_by_name()
        self.theme_switch.configure(values=list(labels))
        self.theme_switch.set(self._tr(self._theme_name))

    def _set_language(self, label: str) -> None:
        language = next((code for code, name in LANGUAGES.items() if name == label), self._language)
        if language == self._language:
            return
        old_placeholder = self._tr(self._disk_placeholder)
        self._language = language
        for widget, text in self._text_widgets:
            widget.configure(text=self._tr(text))
        for tree, key, text in self._headings:
            tree.heading(key, text=self._tr(text))
        self._update_theme_switch()
        self.safety_badge.configure(text=f"  ●  {self._tr(SAFE_MODE)}  ")
        labels = [disk.label() for disk in self._disks]
        placeholder = self._tr(self._disk_placeholder)
        self.disk_menu.configure(values=[placeholder, *labels])
        if self.disk_menu.get() == old_placeholder:
            self.disk_menu.set(placeholder)
        if self.session is not None:
            self._update_medium_labels()
            if self.session.active is not None:
                self._show_partition_details(self.session.active)
            else:
                self._show_partition_notes()
        self._update_directory_label()
        self.set_status(self._tr("Idioma actualizado."))
        self._save_settings()

    def _themed_label(self, parent, role: str, **kwargs):
        widget = ctk.CTkLabel(parent, **kwargs)
        self._theme_labels.append((widget, role))
        if "text" in kwargs:
            self._register_text(widget, kwargs["text"])
        return widget

    def _themed_button(self, parent, role: str, **kwargs):
        widget = ctk.CTkButton(parent, **kwargs)
        self._theme_buttons.append((widget, role))
        if "text" in kwargs:
            self._register_text(widget, kwargs["text"])
        return widget

    def _themed_scrollbar(self, parent, command):
        p = THEME_PALETTES[self._theme_name]
        widget = ctk.CTkScrollbar(
            parent, orientation="vertical", command=command, width=14,
            corner_radius=8, border_spacing=3, fg_color=p["card"],
            button_color=p["scroll"], button_hover_color=p["accent"],
        )
        self._theme_scrollbars.append(widget)
        return widget

    def set_theme(self, name: str) -> None:
        if name not in THEME_PALETTES:
            return
        self._theme_name = name
        self._apply_theme()
        self._save_settings()

    def _apply_theme(self) -> None:
        p = THEME_PALETTES[self._theme_name]
        self.configure(fg_color=p["app"])
        for widget, role in self._theme_surfaces:
            # Rounded CTkFrame corners reveal bg_color. Set it explicitly to
            # the parent surface because CTk cannot infer ttk.Panedwindow's
            # color from its child frames.
            widget.configure(fg_color=p[role], bg_color=p["app"], border_color=p["border"])
        for widget, role in self._theme_labels:
            if role == "badge":
                widget.configure(text_color=p["badge_text"], fg_color=p["badge"])
            else:
                widget.configure(text_color=p[role])
        for widget, role in self._theme_buttons:
            if role == "primary":
                widget.configure(fg_color=p["accent"], hover_color=p["accent_hover"], text_color="#ffffff", border_color=p["accent"])
            elif role == "success":
                widget.configure(fg_color=p["success"], hover_color=p["success_hover"], text_color="#ffffff", border_color=p["success"])
            else:
                widget.configure(
                    fg_color=p.get("button", "transparent"),
                    hover_color=p.get("button_hover", p["card_alt"]),
                    text_color=p["text"],
                    border_color=p.get("button_border", p["border"]),
                )
        for widget, role in self._theme_textboxes:
            widget.configure(
                fg_color=p[role], text_color=p["text"], border_color=p["border"],
                scrollbar_button_color=p["scroll"], scrollbar_button_hover_color=p["accent"],
            )
        for scrollbar in self._theme_scrollbars:
            scrollbar.configure(
                fg_color=p["card"], button_color=p["scroll"], button_hover_color=p["accent"],
                corner_radius=8, border_spacing=3,
            )
        self.theme_switch.configure(
            fg_color=p["card_alt"], selected_color=p["accent"], selected_hover_color=p["accent_hover"],
            unselected_color=p["switch_unselected"], unselected_hover_color=p["switch_hover"],
            text_color="#ffffff",
        )
        for menu in (self.disk_menu, self.language_menu):
            menu.configure(
                fg_color=p["input"], button_color=p["accent"], button_hover_color=p["accent_hover"],
                text_color=p["text"], dropdown_fg_color=p["surface"], dropdown_hover_color=p["card_alt"],
                dropdown_text_color=p["text"],
            )
        self._tree_style.configure("Treeview", background=p["tree"], foreground=p["tree_text"], fieldbackground=p["tree"], rowheight=31)
        self._tree_style.configure("Treeview.Heading", background=p["tree_head"], foreground=p["tree_head_text"])
        self._tree_style.map("Treeview", background=[("selected", p["selected"])], foreground=[("selected", p["selected_text"])])
        self._tree_style.map("Treeview.Heading", background=[("active", p["card_alt"])])
        self._tree_style.configure("TScrollbar", background=p["scroll"], troughcolor=p["surface"], arrowcolor=p["muted"], bordercolor=p["surface"])
        self._tree_style.configure("TPanedwindow", background=p["app"])
        if self._busy_window is not None:
            self._busy_window.configure(fg_color=p["dialog"])
            if self._busy_label:
                self._busy_label.configure(text_color=p["text"])
            if self._busy_progress:
                self._busy_progress.configure(progress_color=p["accent"], fg_color=p["card_alt"])
        if self._context_menu is not None:
            self._context_menu.configure(bg=p["surface"], fg=p["text"], activebackground=p["accent"], activeforeground="#ffffff")

    def _build(self) -> None:
        self.configure(fg_color=("#f3f5f8", "#11151d"))
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 10))
        brand = ctk.CTkFrame(top, fg_color="transparent")
        brand.pack(side="left", fill="x", expand=True)
        self._themed_label(brand, "text", text="RS Reader", font=ctk.CTkFont(size=27, weight="bold")).pack(anchor="w")
        self._themed_label(brand, "muted", text="Explora y organiza archivos de medios Linux desde Windows", font=ctk.CTkFont(size=13)).pack(anchor="w", pady=(3, 0))
        top_controls = ctk.CTkFrame(top, fg_color="transparent")
        top_controls.pack(side="right", anchor="e")
        settings_row = ctk.CTkFrame(top_controls, fg_color="transparent")
        settings_row.pack(anchor="e")
        self._themed_label(settings_row, "muted", text="Idioma", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 8))
        self.language_menu = ctk.CTkOptionMenu(
            settings_row, values=list(LANGUAGES.values()), command=self._set_language,
            width=164, height=34, corner_radius=11, dynamic_resizing=False,
            font=ctk.CTkFont(size=12, weight="bold"), dropdown_font=ctk.CTkFont(size=13),
        )
        self.language_menu.set(LANGUAGES[self._language])
        self.language_menu.pack(side="left", padx=(0, 14))
        self.theme_switch = ctk.CTkSegmentedButton(
            settings_row, values=list(self._theme_labels_by_name()),
            command=lambda label: self.set_theme(self._theme_labels_by_name()[label]),
            width=270, height=38, corner_radius=11,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.theme_switch.pack(side="left")
        self._update_theme_switch()
        self.safety_badge = self._themed_label(top_controls, "badge", text=f"  ●  {self._tr(SAFE_MODE)}  ", corner_radius=14, font=ctk.CTkFont(size=11, weight="bold"))
        self.safety_badge.pack(anchor="e", pady=(7, 0))

        app_bg = THEME_PALETTES[self._theme_name]["app"]
        bar = ctk.CTkFrame(self, corner_radius=14, border_width=1, bg_color=app_bg)
        bar.pack(fill="x", padx=22, pady=(0, 12))
        self._theme_surfaces.append((bar, "surface"))
        self._themed_button(bar, "primary", text="Abrir imagen…", command=self.open_image, width=145, height=38, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(12, 8), pady=10)
        self._themed_button(bar, "outline", text="Actualizar discos", command=self.refresh_disks, width=140, height=38, fg_color="transparent", border_width=1).pack(side="left", padx=4, pady=10)
        self.disk_menu = ctk.CTkOptionMenu(bar, values=[self._tr(self._disk_placeholder)], width=360, height=38, command=lambda _: None)
        self.disk_menu.pack(side="left", padx=8, pady=10, fill="x", expand=True)
        self._themed_button(bar, "outline", text="Abrir disco…", command=self.open_selected_disk, width=140, height=38, fg_color="transparent", border_width=1).pack(side="left", padx=4, pady=10)
        self._themed_button(bar, "outline", text="Crear muestras", command=self.create_samples, width=130, height=38, fg_color="transparent", border_width=1).pack(side="left", padx=(4, 12), pady=10)

        self.path_label = self._themed_label(self, "muted", text="Ningún medio abierto · abre un archivo .img/.dd o selecciona un disco USB", anchor="w", height=30)
        self.path_label.pack(fill="x", padx=26, pady=(0, 4))

        paned = ttk.Panedwindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=22, pady=(0, 12))

        left = ctk.CTkFrame(paned, corner_radius=14, border_width=1, bg_color=app_bg)
        right = ctk.CTkFrame(paned, corner_radius=14, border_width=1, bg_color=app_bg)
        self._theme_surfaces.extend(((left, "card"), (right, "card")))
        paned.add(left, weight=4)
        paned.add(right, weight=6)

        self._themed_label(left, "text", text="Particiones", font=ctk.CTkFont(size=17, weight="bold")).pack(anchor="w", padx=14, pady=(12, 0))
        self._themed_label(left, "muted", text="Selecciona una partición para ver su contenido").pack(anchor="w", padx=14, pady=(2, 8))
        part_wrap = ctk.CTkFrame(left, fg_color="transparent")
        part_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        self.part_tree = ttk.Treeview(
            part_wrap,
            columns=("num", "scheme", "fs", "label", "size", "type", "offset"),
            show="headings",
            height=12,
        )
        headings = [
            ("num", "#", 38),
            ("scheme", "Tabla", 58),
            ("fs", "Sistema", 76),
            ("label", "Etiqueta", 110),
            ("size", "Tamaño", 82),
            ("type", "Tipo", 135),
            ("offset", "Offset", 84),
        ]
        for key, title, w in headings:
            self._headings.append((self.part_tree, key, title))
            self.part_tree.heading(key, text=self._tr(title))
            self.part_tree.column(key, width=w, stretch=(key in ("label", "type")), anchor="w")
        self.part_tree.pack(side="left", fill="both", expand=True)
        part_scroll = self._themed_scrollbar(part_wrap, self.part_tree.yview)
        part_scroll.pack(side="right", fill="y")
        self.part_tree.configure(yscrollcommand=part_scroll.set)
        self.part_tree.bind("<<TreeviewSelect>>", self.on_part_select)

        self.detail = ctk.CTkTextbox(left, height=105, corner_radius=9, font=ctk.CTkFont(size=12))
        self.detail.pack(fill="x", padx=10, pady=(0, 10))
        self._theme_textboxes.append((self.detail, "input"))

        nav = ctk.CTkFrame(right, fg_color="transparent")
        nav.pack(fill="x", padx=12, pady=(12, 8))
        self._themed_label(nav, "text", text="Archivos", font=ctk.CTkFont(size=17, weight="bold")).pack(side="left", padx=(2, 12))
        self._themed_button(nav, "outline", text="Raíz", width=68, height=34, command=lambda: self.browse("/"), fg_color="transparent", border_width=1).pack(side="left", padx=3)
        self._themed_button(nav, "outline", text="Subir", width=68, height=34, command=self.go_up, fg_color="transparent", border_width=1).pack(side="left", padx=3)
        self.import_button = self._themed_button(nav, "success", text="Agregar archivos…", width=145, height=34, command=self.import_files, fg_color="#238636", hover_color="#1c7130", state="normal" if self._writer else "disabled")
        self.import_button.pack(side="right", padx=(6, 0))
        self._themed_button(nav, "outline", text="Extraer carpeta", width=135, height=34, command=self.extract_cwd, fg_color="transparent", border_width=1).pack(side="right", padx=(6, 0))
        self._themed_button(nav, "primary", text="Extraer selección", width=140, height=34, command=self.extract_selected).pack(side="right", padx=(6, 0))

        self.cwd_label = self._themed_label(right, "muted", text="Directorio: /", anchor="w")
        self.cwd_label.pack(fill="x", padx=16, pady=(0, 4), anchor="w", side="top")

        file_wrap = ctk.CTkFrame(right, fg_color="transparent")
        file_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.file_tree = ttk.Treeview(file_wrap, columns=("name", "size", "kind", "extra"), show="headings", height=16, selectmode="extended")
        for key, title, w in (("name", "Nombre", 260), ("size", "Tamaño", 90), ("kind", "Tipo", 80), ("extra", "Info", 180)):
            self._headings.append((self.file_tree, key, title))
            self.file_tree.heading(key, text=self._tr(title))
            self.file_tree.column(key, width=w, stretch=True)
        self.file_tree.pack(side="left", fill="both", expand=True)
        file_scroll = self._themed_scrollbar(file_wrap, self.file_tree.yview)
        file_scroll.pack(side="right", fill="y")
        self.file_tree.configure(yscrollcommand=file_scroll.set)
        self.file_tree.bind("<Double-1>", self.on_file_double)
        self.file_tree.bind("<Button-3>", self.on_file_context)
        self.file_tree.bind("<Control-v>", self.on_paste_files)
        if self._drag_drop_available:
            self.file_tree.drop_target_register(DND_FILES)
            self.file_tree.dnd_bind("<<Drop>>", self.on_drop_files)

        self.status = self._themed_label(self, "muted", text="Listo · abre una imagen o un disco USB para comenzar", anchor="w", height=34)
        self.status.pack(fill="x", padx=26, pady=(0, 10))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Treeview", rowheight=31, borderwidth=0, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", relief="flat", font=("Segoe UI", 9, "bold"))
        self._tree_style = style

    def set_status(self, text: str) -> None:
        self.status.configure(text=text)

    def _show_busy(self, text: str) -> None:
        if self._busy_window is not None:
            if self._busy_label:
                self._busy_label.configure(text=text)
            return
        dialog = ctk.CTkToplevel(self)
        dialog.title(APP_TITLE)
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.protocol("WM_DELETE_WINDOW", lambda: None)
        palette = THEME_PALETTES[self._theme_name]
        dialog.configure(fg_color=palette["dialog"])
        label = ctk.CTkLabel(dialog, text=text, text_color=palette["text"], font=ctk.CTkFont(size=14, weight="bold"))
        label.pack(padx=24, pady=(22, 12))
        progress = ctk.CTkProgressBar(dialog, mode="indeterminate", width=300, height=12, progress_color=palette["accent"], fg_color=palette["card_alt"])
        progress.pack(padx=24, pady=(0, 20))
        progress.start()
        self.update_idletasks()
        x = self.winfo_rootx() + max(0, (self.winfo_width() - 350) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - 110) // 2)
        dialog.geometry(f"350x110+{x}+{y}")
        dialog.grab_set()
        self._busy_window = dialog
        self._busy_label = label
        self._busy_progress = progress

    def _hide_busy(self) -> None:
        dialog = self._busy_window
        self._busy_window = None
        self._busy_label = None
        self._busy_progress = None
        if dialog is None:
            return
        try:
            dialog.grab_release()
            dialog.destroy()
        except tk.TclError:
            pass

    def _message_dialog(self, message: str, kind: str = "info", confirm: bool = False, confirm_text: str = "Continuar") -> bool:
        palette = THEME_PALETTES[self._theme_name]
        colors = {
            "info": ("i", palette["accent"]),
            "question": ("?", palette["accent"]),
            "warning": ("!", palette["warning"]),
            "error": ("×", palette["danger"]),
        }
        symbol, accent = colors.get(kind, colors["info"])
        lines = sum(max(1, (len(line) + 64) // 65) for line in str(message).splitlines())
        height = min(500, max(200, 118 + lines * 22))
        dialog = ctk.CTkToplevel(self)
        dialog.title(APP_TITLE)
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.configure(fg_color=palette["dialog"])
        result = {"value": False}

        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=22, pady=(22, 10))
        ctk.CTkLabel(body, text=symbol, width=38, height=38, corner_radius=19, fg_color=accent, text_color="white", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left", anchor="n", padx=(0, 14))
        ctk.CTkLabel(body, text=str(message), justify="left", anchor="w", wraplength=480, text_color=palette["text"], font=ctk.CTkFont(size=13)).pack(side="left", fill="both", expand=True, anchor="n")

        buttons = ctk.CTkFrame(dialog, fg_color="transparent")
        buttons.pack(fill="x", padx=22, pady=(4, 18))
        buttons.grid_columnconfigure(0, weight=1)
        buttons.grid_columnconfigure(1, weight=1)

        def finish(value: bool) -> None:
            result["value"] = value
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))

        if confirm:
            ctk.CTkButton(buttons, text=self._tr('Cancelar'), command=lambda: finish(False), fg_color=palette["surface"], hover_color=palette["card_alt"], border_width=1, border_color=palette["border"], text_color=palette["text"], width=112).grid(row=0, column=0, sticky="e", padx=(0, 8))
            ctk.CTkButton(buttons, text=self._tr(confirm_text), command=lambda: finish(True), fg_color=accent, hover_color=accent, text_color="#ffffff", width=132).grid(row=0, column=1, sticky="w", padx=(8, 0))
        else:
            ctk.CTkButton(buttons, text=self._tr('Entendido'), command=lambda: finish(True), fg_color=accent, hover_color=accent, text_color="#ffffff", width=120).grid(row=0, column=1, sticky="e")

        self.update_idletasks()
        width = 560
        x = self.winfo_rootx() + max(0, (self.winfo_width() - width) // 2)
        y = self.winfo_rooty() + max(0, (self.winfo_height() - height) // 2)
        dialog.geometry(f"{width}x{height}+{x}+{y}")
        dialog.grab_set()
        dialog.focus_force()
        self.wait_window(dialog)
        return bool(result["value"])

    def showinfo(self, _title: str, message: str, **_kwargs) -> None:
        self._message_dialog(message, kind="info")

    def showwarning(self, _title: str, message: str, **_kwargs) -> None:
        self._message_dialog(message, kind="warning")

    def showerror(self, _title: str, message: str, **_kwargs) -> None:
        self._message_dialog(message, kind="error")

    def askyesno(self, _title: str, message: str, **kwargs) -> bool:
        kind = kwargs.get("icon", "question")
        return self._message_dialog(message, kind=kind, confirm=True, confirm_text=kwargs.get("confirm_text", "Continuar"))

    def askokcancel(self, _title: str, message: str, **kwargs) -> bool:
        return self._message_dialog(message, kind=kwargs.get("icon", "question"), confirm=True, confirm_text="Abrir")

    def _can_import_selected(self) -> bool:
        if not self.session or not self.session.active or not self.session.can_browse():
            return False
        if is_physical_path(self.session.path):
            return (
                self.session._fs_kind == "fat"
                and self.session.active.fs_label.upper() == "EEROMS"
                and self.session.active.filesystem.upper() == "FAT32"
                and bool(self._fat_mount_root)
            )
        return bool(self._writer and self.session._fs_kind == "ext")

    def _can_delete_selected(self) -> bool:
        return bool(
            self._can_import_selected()
            and self.session
            and is_physical_path(self.session.path)
            and self.session._fs_kind == "fat"
            and self.session.active
            and self.session.active.filesystem.upper() == "FAT32"
            and self.session.active.fs_label.upper() == "EEROMS"
            and self._fat_mount_root
        )

    def _install_disk_change_listener(self) -> None:
        if os.name != "nt" or self._device_listener is not None:
            return
        try:
            self.update_idletasks()
            self._device_listener = WindowsDiskChangeListener(
                self.winfo_id(), self._queue_disk_device_refresh
            )
        except Exception:
            self._device_listener = None
            self.set_status(self._tr('Detección USB automática no disponible; usa Actualizar discos.'))

    def _queue_disk_device_refresh(self, event: str) -> None:
        self._pending_device_event = event
        self._automatic_retry_count = 0
        if self._device_refresh_after_id is not None:
            try:
                self.after_cancel(self._device_refresh_after_id)
            except tk.TclError:
                pass
        # Wait for Windows to finish enumerating the USB storage device before
        # asking CIM for the physical-disk list.
        self._device_refresh_after_id = self.after(1200, self._refresh_after_device_event)

    def _refresh_after_device_event(self) -> None:
        self._device_refresh_after_id = None
        if self._writing or self._busy_window is not None:
            self._device_refresh_after_id = self.after(1000, self._refresh_after_device_event)
            return
        event = self._pending_device_event
        self._pending_device_event = None
        self.refresh_disks(automatic=True, event=event)

    def refresh_disks(self, automatic: bool = False, event: str | None = None) -> None:
        if self._disk_scan_running:
            if automatic:
                self._pending_auto_refresh = True
                self._pending_auto_refresh_kind = event
            return
        self._disk_scan_running = True
        self._show_busy(self._tr('Buscando unidades USB…'))

        def work():
            disks = []
            err = None
            try:
                disks = list_physical_disks()
            except Exception as exc:
                err = str(exc)
            self.after(0, lambda: self._finish_refresh_disks(disks, err, automatic, event))

        threading.Thread(target=work, daemon=True).start()

    def _finish_refresh_disks(self, disks, err: str | None, automatic: bool = False, event: str | None = None) -> None:
        self._disk_scan_running = False
        self._hide_busy()
        selected_before = self.disk_menu.get()
        self._disks = disks
        if self._pending_auto_refresh:
            pending_event = self._pending_auto_refresh_kind
            self._pending_auto_refresh = False
            self._pending_auto_refresh_kind = None
            self.after(1000, lambda: self.refresh_disks(automatic=True, event=pending_event))
        if err:
            self.set_status(self._tr('No se pudieron listar las unidades USB: {0}', err))
            self._set_disk_placeholder("(error al buscar USB)")
            return
        if not self._disks:
            self._set_disk_placeholder("(ninguna unidad USB detectada)")
            if automatic and event == "connected" and self._automatic_retry_count == 0:
                self._automatic_retry_count = 1
                self.set_status(self._tr('USB conectada; esperando a que Windows la termine de reconocer…'))
                self.after(1400, lambda: self.refresh_disks(automatic=True, event=event))
            elif automatic and event == "removed":
                self.set_status(self._tr('USB desconectada. La lista de unidades se actualizó.'))
            elif automatic:
                self.set_status(self._tr('Hubo un cambio en los dispositivos USB, pero no se detectaron discos nuevos.'))
            else:
                self.set_status(self._tr('No se detectaron unidades USB. El disco interno queda oculto por seguridad.'))
            return
        labels = [d.label() for d in self._disks]
        self._set_disk_placeholder("(selecciona una unidad USB)", labels)
        if automatic and selected_before in labels:
            self.disk_menu.set(selected_before)
        if automatic and event == "connected":
            self._automatic_retry_count = 0
            self.set_status(self._tr('USB detectada. Lista actualizada con {0} unidad(es); selecciona una para abrirla.', len(self._disks)))
        elif automatic and event == "removed":
            self.set_status(self._tr('USB desconectada. Lista actualizada: {0} unidad(es) disponible(s).', len(self._disks)))
        elif automatic:
            self.set_status(self._tr('Lista de unidades USB actualizada: {0} unidad(es).', len(self._disks)))
        else:
            self.set_status(self._tr('{0} unidad(es) USB detectada(s). Selecciona una para abrirla.', len(self._disks)))

    def _set_disk_placeholder(self, message: str, labels=()) -> None:
        self._disk_placeholder = message
        placeholder = self._tr(message)
        self.disk_menu.configure(values=[placeholder, *labels])
        self.disk_menu.set(placeholder)

    def open_image(self) -> None:
        path = filedialog.askopenfilename(
            title=self._tr('Abrir imagen de disco (solo lectura)'),
            filetypes=[
                (self._tr('Imágenes de disco'), "*.img *.dd *.raw *.iso *.bin"),
                (self._tr('Todos'), "*.*"),
            ],
        )
        if path:
            self._open_path(path, 512)

    def open_selected_disk(self) -> None:
        label = self.disk_menu.get()
        disk = next((d for d in self._disks if d.label() == label), None)
        if disk is None:
            self.showinfo(APP_TITLE, self._tr('No hay disco seleccionado.'))
            return
        if not self.askokcancel(
            APP_TITLE,
            self._tr('Se abrirá {0} en SOLO LECTURA.\n\nWindows pedirá permiso de administrador para acceder al disco.\nAbrirlo no modifica datos. La copia a EEROMS se confirma por separado.', disk.path),
        ):
            return
        if os.name == "nt" and not ctypes.windll.shell32.IsUserAnAdmin():
            args = ["--open-disk", disk.path, str(disk.bytes_per_sector)]
            if not getattr(sys, "frozen", False):
                args.insert(0, str(Path(__file__).resolve()))
            params = subprocess.list2cmdline(args)
            result = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, params,
                str(Path(__file__).resolve().parent), 1,
            )
            if result <= 32:
                self.showerror(APP_TITLE, self._tr('No se pudo solicitar el permiso de administrador.'))
                return
            self.destroy()
            return
        self._open_path(disk.path, disk.bytes_per_sector)

    def _open_path(self, path: str, sector_size: int) -> None:
        if self._writing:
            self.showinfo(APP_TITLE, self._tr('Espera a que termine la escritura actual antes de abrir otro medio.'))
            return
        self.set_status(self._tr('Abriendo {0}…', path))
        self._show_busy(self._tr('Abriendo el disco y leyendo sus particiones…'))

        def work() -> None:
            err = None
            sess = None
            try:
                sess = VolumeSession(path, sector_size=sector_size)
            except Exception as exc:
                err = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            self.after(0, lambda: self._opened(path, sess, err))

        threading.Thread(target=work, daemon=True).start()

    def _opened(self, path: str, sess: VolumeSession | None, err: str | None, keep_busy: bool = False) -> None:
        if not keep_busy:
            self._hide_busy()
        if err or sess is None:
            self.showerror(APP_TITLE, self._tr('No se pudo abrir:\n{0}', err))
            self.set_status(self._tr('Error al abrir.'))
            return
        if self.session:
            self.session.close()
        self._fat_mount_root = None
        self.session = sess
        if self.import_button:
            self.import_button.configure(state="disabled")
        self._displayed_count = None
        self._update_medium_labels()
        self._update_directory_label()
        for row in self.part_tree.get_children():
            self.part_tree.delete(row)
        for p in sess.table.partitions:
            label = p.fs_label or p.name
            self.part_tree.insert(
                "",
                "end",
                iid=str(id(p)),
                values=(
                    p.number,
                    p.scheme,
                    p.filesystem,
                    label,
                    _fmt_size(p.size),
                    f"{p.type_name} ({p.type_id})",
                    f"{p.offset:#x}",
                ),
            )
        self._show_partition_notes()
        self.file_tree_clear()
        self.set_status(self._tr('{0} partición(es) detectadas · selecciona ext o FAT para explorar archivos', len(sess.table.partitions)))
        self.after_idle(self._center_window)

    def _update_medium_labels(self) -> None:
        self.path_label.configure(
            text=self._tr(
                "{0}   ·   Tabla {1}   ·   {2}",
                self.session.path, self.session.table.scheme.upper(), self._tr(SAFE_MODE),
            )
        )

    def _show_partition_notes(self) -> None:
        notes = "\n".join(self.session.table.notes) or self._tr('Sin notas de tabla.')
        if self.session.table.disk_guid:
            notes = self._tr('Disk GUID: {0}\n', self.session.table.disk_guid) + notes
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", notes)

    def _part_from_iid(self, iid: str):
        if not self.session:
            return None
        for p in self.session.table.partitions:
            if str(id(p)) == iid:
                return p
        return None

    def _show_partition_details(self, part) -> None:
        info = [
            self._tr('Partición {0}  {1}', part.number, part.scheme),
            self._tr('Offset {0} ({1})  tamaño {2} ({3})', part.offset, format(part.offset, '#x'), part.size, _fmt_size(part.size)),
            self._tr('Tipo {0}  {1}', part.type_name, part.type_id),
            self._tr('Sistema de archivos: {0}', part.filesystem or '?'),
        ]
        if part.fs_label:
            info.append(self._tr('Etiqueta: {0}', part.fs_label))
        if part.fs_detail:
            info.append(part.fs_detail)
        if part.gpt_guid:
            info.append(self._tr('GUID partición: {0}', part.gpt_guid))
        if part.extra:
            info.append(part.extra)
        if part.bootable:
            info.append(self._tr('Arrancable (bit activo MBR)'))
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", "\n".join(info))

    def on_part_select(self, _evt=None) -> None:
        sel = self.part_tree.selection()
        if not sel or not self.session or self._partition_loading or self._writing:
            return
        session = self.session
        part = self._part_from_iid(sel[0])
        if part is None:
            return
        self._show_partition_details(part)
        keep_dir = session.active is part
        target_path = self.cwd if keep_dir else "/"
        self._partition_loading = True
        self._show_busy(self._tr('Leyendo la partición {0}…', part.number))

        def work():
            kind = ""
            mount_root = None
            items = []
            err = None
            try:
                kind = session.open_partition(part)
                if is_physical_path(session.path) and kind == "fat":
                    disk_number = int(session.path.rsplit("PhysicalDrive", 1)[1])
                    mount_root = mounted_fat_partition_root(disk_number, part.number)
                if session.can_browse():
                    items = session.listdir(target_path)
            except Exception as exc:
                err = str(exc)
            self.after(0, lambda: self._finish_partition_select(session, part, kind, target_path, items, mount_root, err))

        threading.Thread(target=work, daemon=True).start()

    def _finish_partition_select(self, session, part, kind: str, path: str, items, mount_root, err: str | None) -> None:
        self._partition_loading = False
        self._hide_busy()
        if self.session is not session:
            return
        self._fat_mount_root = mount_root
        if err:
            self.file_tree_clear()
            self.showerror(APP_TITLE, self._tr('No se pudo leer la partición:\n\n{0}', err))
            self.set_status(self._tr('Error al leer la partición.'))
            return
        if session.can_browse():
            self._display_items(path, items)
            self.set_status(self._tr('Explorando {0} · partición {1} · doble clic en una carpeta para entrar', kind, part.number))
        else:
            self.file_tree_clear()
            self.cwd_label.configure(text=self._tr('Directorio: (no navegable)'))
            self.set_status(self._tr('Detectado {0}: no se puede recorrer esta partición.', part.filesystem or self._tr('desconocido')))

        needs_mount = (
            is_physical_path(session.path)
            and kind == "fat"
            and part.filesystem.upper() == "FAT32"
            and part.fs_label.upper() == "EEROMS"
            and not self._fat_mount_root
        )
        if needs_mount:
            accepted = self._message_dialog(
                self._tr('Windows no ha asignado una letra a EEROMS.\n\n¿Quieres asignarle una letra libre para habilitar copiar y eliminar archivos? Esto monta la partición con Windows; no la formatea ni cambia sus datos.'),
                kind="warning", confirm=True, confirm_text="Asignar letra",
            )
            if accepted:
                self._assign_eeroms_letter(session.path, part.number)
            else:
                self.set_status(self._tr('EEROMS sigue en solo lectura. Confirma el montaje para habilitar cambios.'))
        self._update_file_actions()

    def _assign_eeroms_letter(self, media_path: str, partition_number: int) -> None:
        self._partition_loading = True
        self._show_busy(self._tr('Asignando una letra libre a EEROMS…'))

        def work():
            root = None
            err = None
            try:
                disk_number = int(media_path.rsplit("PhysicalDrive", 1)[1])
                root = assign_fat_partition_letter(disk_number, partition_number)
                if not root:
                    raise RuntimeError(self._tr('Windows no devolvió una letra de unidad válida.'))
            except Exception as exc:
                err = str(exc)
            self.after(0, lambda: self._finish_eeroms_mount(root, err))

        threading.Thread(target=work, daemon=True).start()

    def _finish_eeroms_mount(self, root: str | None, err: str | None) -> None:
        self._partition_loading = False
        self._hide_busy()
        if err:
            self.showerror(APP_TITLE, self._tr('No se pudo montar EEROMS:\n\n{0}', err))
            self.set_status(self._tr('No se pudo montar EEROMS. Revisa permisos y Administrador de discos.'))
        else:
            self._fat_mount_root = root
            self.set_status(self._eeroms_ready_status(root))
        self._update_file_actions()

    def _update_file_actions(self) -> None:
        if self.import_button:
            self.import_button.configure(state="normal" if self._can_import_selected() else "disabled")
        if self._can_delete_selected():
            self.set_status(self._eeroms_ready_status(self._fat_mount_root))

    def _eeroms_ready_status(self, root: str | None) -> str:
        if self._drag_drop_available:
            return self._tr('EEROMS lista en {0}: arrastra archivos o usa Ctrl+V; clic derecho elimina.', root)
        return self._tr('EEROMS lista en {0}: usa Agregar archivos… o Ctrl+V; clic derecho elimina. Windows bloquea el arrastre en modo administrador.', root)

    def file_tree_clear(self) -> None:
        for row in self.file_tree.get_children():
            self.file_tree.delete(row)

    def browse(self, path: str) -> None:
        if not self.session or not self.session.can_browse():
            return
        try:
            items = self.session.listdir(path)
        except Exception as exc:
            self.showerror(APP_TITLE, str(exc))
            return
        self._display_items(path, items)

    def _update_directory_label(self) -> None:
        if self.session is not None and self.session.active is not None and not self.session.can_browse():
            text = self._tr("Directorio: (no navegable)")
        elif self._displayed_count is not None:
            text = self._tr("Directorio:  {0}   ·   {1} elemento(s)", self.cwd, self._displayed_count)
        else:
            text = self._tr("Directorio: /")
        self.cwd_label.configure(text=text)

    def _display_items(self, path: str, items) -> None:
        self.cwd = path or "/"
        self._displayed_count = len(items)
        self._update_directory_label()
        self.file_tree_clear()
        for it in items:
            self.file_tree.insert(
                "",
                "end",
                iid=it.path,
                values=(it.name + ("/" if it.is_dir else ""), _fmt_size(it.size) if not it.is_dir else "", it.kind, it.extra),
            )

    def on_drop_files(self, event):
        try:
            sources = list(self.tk.splitlist(event.data))
        except Exception as exc:
            self.showerror(APP_TITLE, self._tr('No se pudieron leer los archivos arrastrados:\n{0}', exc))
            return REFUSE_DROP
        if not sources:
            return REFUSE_DROP
        row = self.file_tree.identify_row(event.y)
        if row and self.session:
            item = next((entry for entry in self.session.listdir(self.cwd) if entry.path == row), None)
            if item and item.is_dir:
                self.browse(item.path)
        self.import_files(sources)
        return COPY

    def on_paste_files(self, _event=None):
        if os.name != "nt":
            return "break"
        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        user32.OpenClipboard.argtypes = [ctypes.c_void_p]
        user32.OpenClipboard.restype = ctypes.c_int
        user32.GetClipboardData.argtypes = [ctypes.c_uint]
        user32.GetClipboardData.restype = ctypes.c_void_p
        shell32.DragQueryFileW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_uint]
        shell32.DragQueryFileW.restype = ctypes.c_uint
        if not user32.OpenClipboard(self.winfo_id()):
            self.showwarning(APP_TITLE, self._tr('El portapapeles esta ocupado. Intenta pegar de nuevo.'))
            return "break"
        try:
            if not user32.IsClipboardFormatAvailable(15):  # CF_HDROP: archivos copiados en Explorer
                self.showinfo(APP_TITLE, self._tr('Copia primero uno o varios archivos en el Explorador de Windows y luego usa Ctrl+V aqui.'))
                return "break"
            hdrop = user32.GetClipboardData(15)
            count = shell32.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
            sources = []
            for index in range(count):
                length = shell32.DragQueryFileW(hdrop, index, None, 0)
                buffer = ctypes.create_unicode_buffer(length + 1)
                shell32.DragQueryFileW(hdrop, index, buffer, length + 1)
                sources.append(buffer.value)
        finally:
            user32.CloseClipboard()
        self.import_files(sources)
        return "break"

    def on_file_context(self, event):
        row = self.file_tree.identify_row(event.y)
        if not row:
            return
        if row not in self.file_tree.selection():
            self.file_tree.selection_set(row)
        selected_count = len(self.file_tree.selection())
        if self._context_menu is None:
            self._context_menu = tk.Menu(self, tearoff=False, bg="#252c38", fg="#e7ebf1", activebackground="#2457a7", activeforeground="#ffffff")
            self._context_menu.add_command(label=self._tr('Eliminar archivo(s)…'), command=self.delete_selected_file)
        self._context_menu.entryconfigure(0, label=self._tr('Eliminar {0} archivo(s)…', selected_count))
        enabled = selected_count > 0 and self._can_delete_selected() and not self._writing
        self._context_menu.entryconfigure(0, state="normal" if enabled else "disabled")
        self._context_menu.tk_popup(event.x_root, event.y_root)

    def delete_selected_file(self) -> None:
        if self._writing or not self.session or not self.session.active or not self._can_delete_selected():
            return
        sel = self.file_tree.selection()
        if not sel:
            return
        entries = {entry.path: entry for entry in self.session.listdir(self.cwd)}
        selected = [entries[path] for path in sel if path in entries]
        if len(selected) != len(sel):
            self.showerror(APP_TITLE, self._tr('Uno o varios elementos seleccionados ya no aparecen en esta carpeta.'))
            return
        folders = [item.name for item in selected if item.is_dir]
        if folders:
            shown = "\n".join(folders[:8])
            if len(folders) > 8:
                shown += self._tr('\n… y {0} más', len(folders) - 8)
            self.showinfo(APP_TITLE, self._tr('Por seguridad, desde este menú solo se eliminan archivos. Quita las carpetas de la selección:\n\n{0}', shown))
            return
        names = [item.name for item in selected]
        shown = "\n".join(names[:10])
        if len(names) > 10:
            shown += self._tr('\n… y {0} más', len(names) - 10)
        prompt = self._tr('¿Eliminar {0} archivo(s) de EEROMS?\n\n{1}\n\nEsta acción no se puede deshacer.', len(names), shown)
        if not self.askyesno(APP_TITLE, prompt, icon="warning"):
            return
        root = self._fat_mount_root
        root_abs = os.path.abspath(root)
        targets = []
        try:
            for item in selected:
                relative = posixpath.normpath(item.path).lstrip("/")
                if not relative or relative == ".." or relative.startswith("../"):
                    raise ValueError(self._tr('La ruta no es válida: {0}', item.name))
                target = os.path.abspath(os.path.join(root_abs, *relative.split("/")))
                if os.path.commonpath([root_abs, target]).casefold() != root_abs.casefold():
                    raise ValueError(self._tr('La ruta sale de EEROMS: {0}', item.name))
                targets.append((item.name, target))
        except (OSError, ValueError) as exc:
            self.showerror(APP_TITLE, self._tr('No se puede eliminar el archivo:\n{0}', exc))
            return
        media_path = self.session.path
        sector_size = self.session.media.sector_size
        part_number = self.session.active.number
        cwd = self.cwd
        self.session.close()
        self.session = None
        self._writing = True
        self.import_button.configure(state="disabled")
        self.set_status(self._tr('Eliminando {0} archivo(s) de EEROMS…', len(targets)))
        self._show_busy(self._tr('Eliminando {0} archivo(s)…', len(targets)))

        def work():
            deleted = 0
            errors = []
            for name, target in targets:
                try:
                    os.remove(target)
                    deleted += 1
                except Exception as exc:
                    errors.append(f"{name}: {exc}")
            self.after(0, lambda: self._finish_delete(media_path, sector_size, part_number, cwd, deleted, len(targets), errors))

        threading.Thread(target=work, daemon=True).start()

    def _finish_delete(self, media_path: str, sector_size: int, part_number: int, cwd: str, deleted: int, total: int, errors: list[str]):
        self._show_busy(self._tr('Actualizando la lista de archivos…'))
        try:
            sess = VolumeSession(media_path, sector_size=sector_size)
            self._opened(media_path, sess, None, keep_busy=True)
            part = next((p for p in sess.table.partitions if p.number == part_number), None)
            if part:
                self.session.open_partition(part)
                try:
                    disk_number = int(media_path.rsplit("PhysicalDrive", 1)[1])
                    self._fat_mount_root = mounted_fat_partition_root(disk_number, part.number)
                except (ValueError, IndexError):
                    self._fat_mount_root = None
                self.browse(cwd)
                self.part_tree.selection_set(str(id(part)))
        except Exception as reopen_error:
            errors.append(self._tr('No se pudo reabrir el disco: {0}', reopen_error))
        finally:
            self._writing = False
            self._hide_busy()
        self.import_button.configure(state="normal" if self._can_import_selected() else "disabled")
        if errors:
            shown_errors = "\n".join(errors[:8])
            if len(errors) > 8:
                shown_errors += self._tr('\n… y {0} error(es) más', len(errors) - 8)
            self.showerror(APP_TITLE, self._tr('Se eliminaron {0} de {1} archivo(s).\n\n{2}', deleted, total, shown_errors))
            self.set_status(self._tr('Eliminación parcial: {0}/{1} archivo(s).', deleted, total))
        else:
            self.set_status(self._tr('Eliminados {0} archivo(s) de EEROMS.', deleted))

    def go_up(self) -> None:
        if self.cwd in ("/", ""):
            return
        parent = self.cwd.rsplit("/", 1)[0] or "/"
        self.browse(parent)

    def on_file_double(self, _evt=None) -> None:
        sel = self.file_tree.selection()
        if not sel or not self.session:
            return
        path = sel[0]
        items = {i.path: i for i in self.session.listdir(self.cwd)}
        it = items.get(path)
        if it and it.is_dir:
            self.browse(it.path)

    def _ask_dest(self) -> str:
        return filedialog.askdirectory(title=self._tr('Carpeta de destino (se escribe aquí, no en el disco origen)'))

    def extract_selected(self) -> None:
        sel = self.file_tree.selection()
        if not sel:
            self.showinfo(APP_TITLE, self._tr('Selecciona un archivo o carpeta en el listado.'))
            return
        dest = self._ask_dest()
        if dest:
            self._extract(sel[0], dest)

    def extract_cwd(self) -> None:
        dest = self._ask_dest()
        if dest:
            self._extract(self.cwd or "/", dest)

    def _import_files_image_legacy(self) -> None:
        if self._writing:
            return
        if not self.session or not self.session.active:
            self.showinfo(APP_TITLE, "Abre una imagen y selecciona una partición ext2/3/4 primero.")
            return
        if not self._writer:
            self.showerror(APP_TITLE, "No está compilado el puente nativo. Consulta native/README.md.")
            return
        if self.session.path.startswith("\\\\.\\PhysicalDrive"):
            self.showwarning(APP_TITLE, "La escritura directa a tarjetas físicas aún no está habilitada.")
            return
        part = self.session.active
        if not part.filesystem.lower().startswith("ext"):
            self.showinfo(APP_TITLE, "Agregar archivos está disponible por ahora solo en particiones ext2/3/4.")
            return
        reason = ext4_write_block_reason(self.session.media, part.offset)
        if reason:
            self.showwarning(APP_TITLE, f"Esta partición queda protegida contra escritura:\n\n{reason}")
            return

        sources = filedialog.askopenfilenames(title="Selecciona juegos o archivos para copiar a la imagen")
        if not sources:
            return
        existing = {item.name.casefold() for item in self.session.listdir(self.cwd)}
        targets = [Path(src).name for src in sources]
        duplicate_names = len({name.casefold() for name in targets}) != len(targets)
        conflicts = [name for name in targets if name.casefold() in existing]
        if duplicate_names:
            self.showwarning(APP_TITLE, "La selección tiene nombres repetidos. No se copiará ningún archivo.")
            return
        if conflicts:
            names = "\n".join(conflicts[:8])
            if len(conflicts) > 8:
                names += self._tr('\n… y {0} más', len(conflicts) - 8)
            self.showwarning(APP_TITLE, f"Ya existen estos nombres en la carpeta de destino:\n\n{names}\n\nNo se reemplazan archivos para proteger la copia actual.")
            return

        total = sum(os.path.getsize(src) for src in sources)
        part_label = part.fs_label or part.name or f"Partición {part.number}"
        summary = (
            "Se escribirán datos en una imagen de disco Linux.\n\n"
            f"Imagen: {self.session.path}\n"
            f"Partición: {part.number} · {part_label} · {part.filesystem}\n"
            f"Carpeta de destino: {self.cwd}\n"
            f"Archivos: {len(sources)} · tamaño total: {_fmt_size(total)}\n\n"
            "Se recomienda trabajar sobre una copia de la imagen. ¿Continuar?"
        )
        if not self.askyesno(APP_TITLE, summary, icon="warning"):
            return

        image_path = self.session.path
        sector_size = self.session.media.sector_size
        part_offset, part_size = part.offset, part.size
        target_dir = self.cwd
        self.session.close()
        self.session = None
        self._writing = True
        self.import_button.configure(state="disabled")
        self.set_status(f"Copiando {len(sources)} archivo(s) a {part.filesystem}, partición {part.number}…")
        self._show_busy(f"Copiando {len(sources)} archivo(s) a la imagen…")

        def work() -> None:
            copied = 0
            err = None
            try:
                for src in sources:
                    target = posixpath.join(target_dir, Path(src).name)
                    self._writer.write_file(image_path, part_offset, part_size, target, src)
                    copied += 1
            except Exception as exc:
                err = str(exc)
            self.after(0, lambda: self._finish_import(image_path, sector_size, part.number, target_dir, copied, len(sources), err))

        threading.Thread(target=work, daemon=True).start()

    def import_files(self, sources=None) -> None:
        if self._writing:
            return
        if not self.session or not self.session.active:
            self.showinfo(APP_TITLE, self._tr('Abre un medio y selecciona una particion compatible.'))
            return

        part = self.session.active
        physical = is_physical_path(self.session.path)
        mounted_root = self._fat_mount_root
        target_directory = None

        if physical:
            if self.session._fs_kind != "fat" or part.filesystem.upper() != "FAT32" or part.fs_label.upper() != "EEROMS":
                self.showwarning(APP_TITLE, self._tr('La copia a una tarjeta fisica esta limitada a la particion FAT32 etiquetada EEROMS.'))
                return
            if not mounted_root:
                self.showwarning(
                    APP_TITLE,
                    self._tr('Windows no monto esta particion FAT32. Vuelve a seleccionar EEROMS y acepta asignarle una letra libre.'),
                )
                return
            try:
                relative = posixpath.normpath(self.cwd or "/").lstrip("/")
                if relative == ".":
                    relative = ""
                if relative == ".." or relative.startswith("../"):
                    raise ValueError(self._tr('La ruta de destino sale de la particion.'))
                root_abs = os.path.abspath(mounted_root)
                target_directory = os.path.abspath(os.path.join(root_abs, *relative.split("/"))) if relative else root_abs
                if os.path.commonpath([root_abs, target_directory]).casefold() != root_abs.casefold():
                    raise ValueError(self._tr('La ruta de destino sale de la particion.'))
                if not os.path.isdir(target_directory):
                    raise OSError(self._tr('La carpeta actual no esta disponible en la unidad FAT32 montada.'))
            except (OSError, ValueError) as exc:
                self.showerror(APP_TITLE, self._tr('No se puede usar la carpeta de destino:\n{0}', exc))
                return
        else:
            if not self._writer:
                self.showerror(APP_TITLE, self._tr('No esta compilado el puente nativo. Consulta native/README.md.'))
                return
            if self.session._fs_kind != "ext":
                self.showinfo(APP_TITLE, self._tr('En imagenes solo se admite escritura ext2/3/4 por ahora.'))
                return
            reason = ext4_write_block_reason(self.session.media, part.offset)
            if reason:
                self.showwarning(APP_TITLE, self._tr('Esta particion queda protegida contra escritura:\n\n{0}', reason))
                return

        if sources is None:
            sources = filedialog.askopenfilenames(title=self._tr('Selecciona los juegos o archivos que quieres copiar'))
        sources = tuple(sources)
        if not sources:
            return
        invalid = [src for src in sources if not os.path.isfile(src)]
        if invalid:
            self.showwarning(APP_TITLE, self._tr('Arrastra o pega archivos, no carpetas.\n\n') + "\n".join(invalid[:5]))
            return
        existing = {item.name.casefold() for item in self.session.listdir(self.cwd)}
        targets = [Path(src).name for src in sources]
        duplicate_names = len({name.casefold() for name in targets}) != len(targets)
        conflicts = [name for name in targets if name.casefold() in existing]
        if duplicate_names:
            self.showwarning(APP_TITLE, self._tr('La seleccion tiene nombres repetidos. No se copiara ningun archivo.'))
            return
        if conflicts:
            names = "\n".join(conflicts[:8])
            if len(conflicts) > 8:
                names += self._tr('\n... y {0} mas', len(conflicts) - 8)
            self.showwarning(APP_TITLE, self._tr('Ya existen estos nombres en la carpeta:\n\n{0}\n\nNo se reemplazan archivos.', names))
            return

        sizes = [os.path.getsize(src) for src in sources]
        total_size = sum(sizes)
        if physical:
            too_large = [Path(src).name for src, size in zip(sources, sizes) if size > 0xFFFFFFFF]
            if too_large:
                self.showwarning(APP_TITLE, self._tr('FAT32 no admite archivos individuales de mas de 4 GiB:\n\n') + "\n".join(too_large[:8]))
                return
            try:
                free = shutil.disk_usage(mounted_root).free
            except OSError:
                free = None
            if free is not None and total_size > free:
                self.showwarning(APP_TITLE, self._tr('No hay espacio suficiente en EEROMS.\n\nNecesario: {0}\nDisponible: {1}', _fmt_size(total_size), _fmt_size(free)))
                return
            target_summary = (
                self._tr('USB: {0}\nParticion: {1} - {2} (FAT32)\nDestino: {3}\nUnidad montada: {4}', self.session.path, part.number, part.fs_label or part.name, self.cwd, mounted_root)
            )
            intro = self._tr('Se copiaran los archivos mediante el controlador FAT32 de Windows.')
        else:
            target_summary = (
                self._tr('Imagen: {0}\nParticion: {1} - {2} ({3})\nDestino: {4}', self.session.path, part.number, part.fs_label or part.name, part.filesystem, self.cwd)
            )
            intro = self._tr('Se escribiran datos en una imagen de disco Linux. Trabaja sobre una copia.')
        summary = (
            self._tr('{0}\n\n{1}\nArchivos: {2} - tamano total: {3}\n\nNo se reemplazaran archivos existentes. Confirmas la copia?', intro, target_summary, len(sources), _fmt_size(total_size))
        )
        if not self.askyesno(APP_TITLE, summary, icon="warning"):
            return

        image_path = self.session.path
        sector_size = self.session.media.sector_size
        part_offset, part_size = part.offset, part.size
        part_number = part.number
        target_dir = self.cwd
        self.session.close()
        self.session = None
        self._writing = True
        self.import_button.configure(state="disabled")
        self.set_status(self._tr('Copiando {0} archivo(s) a {1}...', len(sources), part.fs_label or part.filesystem))
        self._show_busy(self._tr('Copiando {0} archivo(s)…', len(sources)))

        def work() -> None:
            copied = 0
            err = None
            try:
                for src in sources:
                    if physical:
                        target = os.path.join(target_directory, Path(src).name)
                        created = False
                        try:
                            with open(target, "xb") as output_file:
                                created = True
                                with open(src, "rb") as input_file:
                                    shutil.copyfileobj(input_file, output_file, length=1024 * 1024)
                                output_file.flush()
                                os.fsync(output_file.fileno())
                        except Exception:
                            if created:
                                try:
                                    os.remove(target)
                                except OSError:
                                    pass
                            raise
                    else:
                        target = posixpath.join(target_dir, Path(src).name)
                        self._writer.write_file(image_path, part_offset, part_size, target, src)
                    copied += 1
            except Exception as exc:
                err = str(exc)
            self.after(0, lambda: self._finish_import_any(
                image_path, sector_size, part_number, target_dir, copied, len(sources), err, physical
            ))

        threading.Thread(target=work, daemon=True).start()

    def _finish_import_any(self, media_path: str, sector_size: int, part_number: int, cwd: str, copied: int, total: int, err: str | None, physical: bool) -> None:
        self._show_busy(self._tr('Actualizando la lista de archivos…'))
        try:
            sess = VolumeSession(media_path, sector_size=sector_size)
            self._opened(media_path, sess, None, keep_busy=True)
            part = next((p for p in sess.table.partitions if p.number == part_number), None)
            if part:
                kind = self.session.open_partition(part)
                if physical and kind == "fat":
                    try:
                        disk_number = int(media_path.rsplit("PhysicalDrive", 1)[1])
                        self._fat_mount_root = mounted_fat_partition_root(disk_number, part.number)
                    except (ValueError, IndexError):
                        self._fat_mount_root = None
                self.browse(cwd)
                self.part_tree.selection_set(str(id(part)))
        except Exception as reopen_error:
            if not err:
                err = self._tr('Se copiaron {0}/{1} archivos, pero no se pudo reabrir el medio: {2}', copied, total, reopen_error)
        finally:
            self._writing = False
            self._hide_busy()
        self.import_button.configure(state="normal" if self._can_import_selected() else "disabled")
        if err:
            self.showerror(APP_TITLE, self._tr('Copiados {0} de {1} archivos.\n\n{2}', copied, total, err))
            self.set_status(self._tr('Copia parcial: {0}/{1} archivo(s)', copied, total))
            return
        self.set_status(self._tr('Copiados {0} archivo(s) a {1} en particion {2}', copied, cwd, part_number))
        self.showinfo(APP_TITLE, self._tr('Listo: {0} archivo(s) copiados en {1}.', copied, cwd))

    def _finish_import(self, image_path: str, sector_size: int, part_number: int, cwd: str, copied: int, total: int, err: str | None) -> None:
        self._show_busy("Actualizando la imagen y su contenido…")
        try:
            sess = VolumeSession(image_path, sector_size=sector_size)
            self._opened(image_path, sess, None, keep_busy=True)
            part = next((p for p in sess.table.partitions if p.number == part_number), None)
            if part:
                self.session.open_partition(part)
                self.browse(cwd)
                self.part_tree.selection_set(str(id(part)))
        except Exception as reopen_error:
            if not err:
                err = f"Se escribieron {copied}/{total} archivo(s), pero no se pudo volver a abrir la imagen: {reopen_error}"
        finally:
            self._writing = False
            self._hide_busy()
        can_import = bool(
            self._writer
            and self.session
            and self.session.can_browse()
            and self.session._fs_kind == "ext"
            and not self.session.path.startswith("\\\\.\\PhysicalDrive")
        )
        self.import_button.configure(state="normal" if can_import else "disabled")
        if err:
            self.showerror(APP_TITLE, f"Copiados {copied} de {total} archivo(s).\n\n{err}")
            self.set_status(f"Importación parcial · {copied}/{total} archivo(s)")
            return
        self.set_status(f"Agregados {copied} archivo(s) a la imagen · partición {part_number}")
        self.showinfo(APP_TITLE, f"Listo: {copied} archivo(s) copiados a {cwd} en la imagen.")

    def _extract(self, src: str, dest: str) -> None:
        if not self.session:
            return
        self.set_status(self._tr('Extrayendo {0} → {1}…', src, dest))
        self._show_busy(self._tr('Extrayendo {0}…', src))

        def work() -> None:
            err = None
            n = 0
            try:
                n = self.session.extract(src, dest)
            except FileExistsError as exc:
                err = self._tr("El destino ya existe: {0}", exc.filename or dest)
            except Exception as exc:
                err = str(exc)
            self.after(0, lambda: self._extracted(n, dest, err))

        threading.Thread(target=work, daemon=True).start()

    def _extracted(self, n: int, dest: str, err: str | None) -> None:
        self._hide_busy()
        if err:
            self.showerror(APP_TITLE, self._tr(err))
            self.set_status(self._tr('Error al extraer.'))
            return
        self.set_status(self._tr('Extraídos {0} elemento(s) en {1}', n, dest))
        self.showinfo(APP_TITLE, self._tr('Listo: {0} elemento(s) copiados a\n{1}', n, dest))

    def create_samples(self) -> None:
        folder = filedialog.askdirectory(title=self._tr('Dónde guardar imágenes de prueba'))
        if not folder:
            return
        mbr, gpt = write_samples(__import__("pathlib").Path(folder))
        self.set_status(self._tr('Creadas {0} y {1}', mbr.name, gpt.name))
        if self.askyesno(APP_TITLE, self._tr('Muestras creadas:\n{0}\n{1}\n\n¿Abrir la MBR?', mbr, gpt)):
            self._open_path(str(mbr), 512)

    def on_close(self) -> None:
        if self._writing or self._busy_window is not None:
            if self._busy_label:
                self._busy_label.configure(text=self._tr('Espera a que termine la operación antes de cerrar…'))
            return
        if self._device_refresh_after_id is not None:
            try:
                self.after_cancel(self._device_refresh_after_id)
            except tk.TclError:
                pass
            self._device_refresh_after_id = None
        if self._device_listener is not None:
            try:
                self._device_listener.close()
            except Exception:
                pass
            self._device_listener = None
        if self.session:
            self.session.close()
        self.destroy()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    if len(sys.argv) >= 4 and sys.argv[1] == "--open-disk":
        disk_path = sys.argv[2]
        try:
            sector_size = int(sys.argv[3])
        except ValueError:
            sector_size = 512
        app.after(500, lambda: app._open_path(disk_path, sector_size))
    app.mainloop()


if __name__ == "__main__":
    main()
