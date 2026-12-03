import sys
import os
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtGui import QAction, QFont, QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGridLayout, QSplitter, QListWidget,
    QListWidgetItem, QStackedWidget, QLineEdit, QTextEdit, QComboBox,
    QCheckBox, QSlider, QToolButton, QMenu, QFileDialog, QMessageBox,
    QStatusBar, QInputDialog, QSpinBox, QColorDialog, QFontComboBox, QScrollArea, QKeySequenceEdit
)

APP_NAME = "Kran Generator"
APP_VERSION = "0.2.0"


class TitleBar(QFrame):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setObjectName("TitleBar")
        self.drag_offset = None
        row = QHBoxLayout(self)
        row.setContentsMargins(9, 0, 5, 0)
        mark = QLabel("K")
        mark.setObjectName("AppMark")
        mark.setFixedSize(24, 24)
        mark.setAlignment(Qt.AlignCenter)
        title = QLabel("Kran Generator  |  Prank Creator")
        title.setObjectName("WindowTitle")
        row.addWidget(mark)
        row.addWidget(title)
        row.addStretch()
        for text, name, callback in [
            ("—", "WindowButton", window.showMinimized),
            ("□", "WindowButton", self.toggle_maximize),
            ("×", "CloseButton", window.close),
        ]:
            button = QPushButton(text)
            button.setObjectName(name)
            button.setFixedSize(34, 26)
            button.clicked.connect(callback)
            row.addWidget(button)

    def toggle_maximize(self):
        self.window.showNormal() if self.window.isMaximized() else self.window.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and not self.window.isMaximized():
            self.drag_offset = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.window.move(event.globalPosition().toPoint() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        self.drag_offset = None


class FrameObject(QLabel):
    """Selectable frame with eight-direction resizing, confined to the virtual desktop."""
    HANDLE = 11
    def __init__(self, desktop, text, style, on_select, object_id):
        super().__init__(text, desktop)
        self.desktop, self.object_id = desktop, object_id
        self.style_data, self.on_select = dict(style or {}), on_select
        self.drag_origin = self.start_geometry = None
        self.resize_edges = set()
        self.setAlignment(Qt.AlignCenter); self.setWordWrap(True)
        self.setMinimumSize(90, 48); self.setGeometry(90, 90, 340, 120)
        self.setMouseTracking(True); self.apply_style(); self.show()

    def apply_style(self, selected=False):
        self.selected = bool(selected)
        d = self.style_data
        family = d.get("font_family", "Segoe UI")
        size = max(8, min(72, int(d.get("font_size", 17))))
        fg, bg = d.get("text_color") or "#ffffff", d.get("background_color") or "#24577d"
        border = d.get("border_color") or "#163b58"
        bw = max(0, min(12, int(d.get("border_width", 3))))
        padding = max(0, min(60, int(d.get("padding", 12))))
        outline = "2px dashed #2679bd" if self.selected else f"{bw}px solid {border}"
        weight = QFont.Bold if d.get("bold", True) else QFont.Normal
        font = QFont(family, size, weight)
        font.setItalic(bool(d.get("italic", False)))
        self.setFont(font)
        alignment = d.get("alignment", "center")
        align = {"left": Qt.AlignVCenter | Qt.AlignLeft,
                 "right": Qt.AlignVCenter | Qt.AlignRight}.get(alignment, Qt.AlignCenter)
        self.setAlignment(align)
        radius = max(0, min(40, int(d.get("radius", 0))))
        self.setStyleSheet("QLabel { color:%s; background:%s; border:%s; padding:%dpx; border-radius:%dpx; }" %
                           (fg, bg, outline, padding, radius))

    def _edges_at(self, p):
        edges=set()
        if p.x() <= self.HANDLE: edges.add("left")
        elif p.x() >= self.width()-self.HANDLE: edges.add("right")
        if p.y() <= self.HANDLE: edges.add("top")
        elif p.y() >= self.height()-self.HANDLE: edges.add("bottom")
        return edges

    def _set_edge_cursor(self, edges):
        if edges in ({"left","top"},{"right","bottom"}): c=Qt.SizeFDiagCursor
        elif edges in ({"right","top"},{"left","bottom"}): c=Qt.SizeBDiagCursor
        elif "left" in edges or "right" in edges: c=Qt.SizeHorCursor
        elif "top" in edges or "bottom" in edges: c=Qt.SizeVerCursor
        else: c=Qt.OpenHandCursor
        self.setCursor(c)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_select(self)
            self.drag_origin=event.globalPosition().toPoint()
            self.start_geometry=self.geometry()
            self.resize_edges=self._edges_at(event.position().toPoint())
            event.accept(); return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_origin is not None and event.buttons() & Qt.LeftButton:
            delta=event.globalPosition().toPoint()-self.drag_origin
            g=self.start_geometry
            l,t,r,b=g.x(),g.y(),g.x()+g.width(),g.y()+g.height()
            if "left" in self.resize_edges: l=min(r-90,max(0,l+delta.x()))
            if "right" in self.resize_edges: r=max(l+90,min(self.desktop.width(),r+delta.x()))
            if "top" in self.resize_edges: t=min(b-48,max(0,t+delta.y()))
            if "bottom" in self.resize_edges: b=max(t+48,min(self.desktop.height(),b+delta.y()))
            if self.resize_edges: self.setGeometry(l,t,r-l,b-t)
            else:
                self.move(max(0,min(self.desktop.width()-g.width(),g.x()+delta.x())),
                          max(0,min(self.desktop.height()-g.height(),g.y()+delta.y())))
            event.accept(); return
        self._set_edge_cursor(self._edges_at(event.position().toPoint()))
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag_origin=self.start_geometry=None
        self.resize_edges=set()
        self._set_edge_cursor(self._edges_at(event.position().toPoint()))
        if self.desktop.selection_callback: self.desktop.selection_callback(self)
        super().mouseReleaseEvent(event)


class VirtualDesktop(QFrame):
    """A contained desktop simulation. It never controls the host Windows shell."""
    def __init__(self):
        super().__init__()
        self.setObjectName("VirtualDesktop")
        self.task_manager_enabled = True
        self.taskbar_enabled = True
        self.start_enabled = True
        self.input_settings = {
            "Mouse": {"Pointer movement": True, "Left click": True, "Right click": True,
                      "Middle click": True, "Scroll wheel": True},
            "Keyboard": {"Typing": True, "Ctrl shortcuts": True, "Alt shortcuts": True,
                         "Windows key": True, "Function keys": True, "Navigation keys": True},
        }
        self.icons_enabled = True
        self.windows = []
        self.frame_objects = []
        self.selected_frame_object = None
        self.selection_callback = None
        self.next_frame_id = 1
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.wallpaper = QWidget()
        self.wallpaper.setObjectName("Wallpaper")
        self.wallpaper_layout = QVBoxLayout(self.wallpaper)
        self.wallpaper_layout.setContentsMargins(14, 14, 14, 10)
        self.icon_grid = QGridLayout()
        self.icon_grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.icon_grid.setSpacing(8)
        self.wallpaper_layout.addLayout(self.icon_grid)
        self.wallpaper_layout.addStretch()
        self.window_area = QVBoxLayout()
        self.window_area.setAlignment(Qt.AlignCenter)
        self.wallpaper_layout.addLayout(self.window_area)
        self.input_status = QLabel("Виртуальный ввод включён")
        self.input_status.setStyleSheet("color: white; background: rgba(20,30,40,150); padding: 4px;")
        self.wallpaper_layout.addWidget(self.input_status)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)

        self.start_menu = QFrame(self.wallpaper)
        self.start_menu.setObjectName("VirtualStartMenu")
        menu_layout = QVBoxLayout(self.start_menu)
        menu_layout.addWidget(QLabel("Start"))
        for app_name in ["File Explorer", "Notepad", "Settings", "Task Manager"]:
            button = QPushButton(app_name)
            button.clicked.connect(lambda checked=False, n=app_name: self.open_app(n))
            menu_layout.addWidget(button)
        self.start_menu.hide()

        for name, symbol in [("This PC", "▣"), ("Recycle Bin", "♲"), ("Documents", "▤"), ("Notepad", "▧")]:
            self.add_icon(name, symbol)

        self.taskbar = QFrame()
        self.taskbar.setObjectName("VirtualTaskbar")
        task = QHBoxLayout(self.taskbar)
        task.setContentsMargins(7, 3, 9, 3)
        self.start_button = QPushButton("⊞")
        self.start_button.setObjectName("VirtualStartButton")
        self.start_button.setFixedSize(38, 30)
        self.start_button.clicked.connect(self.toggle_start)
        task.addWidget(self.start_button)
        self.running_apps = QHBoxLayout()
        task.addLayout(self.running_apps)
        task.addStretch()
        self.clock = QLabel()
        self.clock.setObjectName("VirtualClock")
        task.addWidget(self.clock)
        root.addWidget(self.wallpaper, 1)
        root.addWidget(self.taskbar)
        self.effect_overlay = QLabel(self)
        self.effect_overlay.setObjectName("EffectOverlay")
        self.effect_overlay.setAlignment(Qt.AlignCenter)
        self.effect_overlay.setWordWrap(True)
        self.effect_overlay.hide()
        self.effect_flash_timer = QTimer(self)
        self.effect_flash_timer.timeout.connect(self._flash_effect_overlay)
        self.effect_hide_timer = QTimer(self)
        self.effect_hide_timer.setSingleShot(True)
        self.effect_hide_timer.timeout.connect(self.stop_effect_preview)
        self.effect_flash_state = True
        self.text_clip_timer = QTimer(self)
        self.text_clip_timer.setSingleShot(True)
        self.text_clip_timer.timeout.connect(self.hide_text_clip)
        self.text_clip_label = QLabel(self)
        self.text_clip_label.setAlignment(Qt.AlignCenter)
        self.text_clip_label.setWordWrap(True)
        self.text_clip_label.hide()
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()

    def add_frame_object(self, text, style=None, geometry=None):
        style = dict(style or {})
        object_id = self.next_frame_id
        self.next_frame_id += 1
        obj = FrameObject(self, text, style, self.select_frame_object, object_id)
        if geometry is None:
            offset = (len(self.frame_objects) % 8) * 28
            geometry = [70 + offset, 65 + offset, 340, 120]
        if geometry and len(geometry) == 4:
            x, y, width, height = [int(v) for v in geometry]
            width = max(90, min(self.width(), width))
            height = max(48, min(self.height(), height))
            x = max(0, min(self.width() - width, x))
            y = max(0, min(self.height() - height, y))
            obj.setGeometry(x, y, width, height)
        self.frame_objects.append(obj)
        self.select_frame_object(obj)
        self.notice("Frame object added to the virtual desktop")
        return obj

    def select_frame_object(self, obj):
        if obj not in self.frame_objects: return
        self.selected_frame_object = obj
        for candidate in self.frame_objects:
            candidate.apply_style(selected=(candidate is obj))
        if self.selection_callback: self.selection_callback(obj)

    def duplicate_frame_object(self, obj=None):
        source = obj or self.selected_frame_object
        if source not in self.frame_objects: return None
        g = source.geometry()
        x = min(max(0, g.x()+24), max(0, self.width()-g.width()))
        y = min(max(0, g.y()+24), max(0, self.height()-g.height()))
        return self.add_frame_object(source.text(), dict(source.style_data),
                                     [x,y,g.width(),g.height()])

    def move_frame_object_layer(self, obj, direction):
        if obj not in self.frame_objects: return
        i=self.frame_objects.index(obj)
        target=max(0,min(len(self.frame_objects)-1,i+int(direction)))
        if target==i: return
        self.frame_objects.pop(i); self.frame_objects.insert(target,obj)
        for item in self.frame_objects: item.raise_()
        self.select_frame_object(obj)

    def remove_frame_object(self, obj):
        if obj not in self.frame_objects:
            return
        self.frame_objects.remove(obj)
        if self.selected_frame_object is obj:
            self.selected_frame_object = None
        obj.deleteLater()
        if self.frame_objects:
            self.select_frame_object(self.frame_objects[-1])

    def export_frame_objects(self):
        result = []
        for obj in self.frame_objects:
            g = obj.geometry()
            result.append({
                "text": obj.text(),
                "style": dict(obj.style_data),
                "geometry": [g.x(), g.y(), g.width(), g.height()],
            })
        return result

    def restore_frame_objects(self, objects):
        for obj in list(self.frame_objects):
            obj.deleteLater()
        self.frame_objects.clear()
        self.selected_frame_object = None
        self.next_frame_id = 1
        for entry in objects if isinstance(objects, list) else []:
            if not isinstance(entry, dict):
                continue
            style = entry.get("style", {})
            if not isinstance(style, dict):
                style = {}
            geometry = entry.get("geometry")
            if not isinstance(geometry, (list, tuple)) or len(geometry) != 4:
                geometry = None
            else:
                try:
                    geometry = [int(value) for value in geometry]
                except (TypeError, ValueError, OverflowError):
                    geometry = None
            self.add_frame_object(str(entry.get("text", "Frame text"))[:2000],
                                  style, geometry)
        if self.frame_objects:
            self.select_frame_object(self.frame_objects[-1])

    def preview_effect(self, effect, duration=5, intensity=50, color="#397eae", animation="Pulse"):
        self.effect_flash_timer.stop()
        self.effect_flash_state = True
        safe_color = color if isinstance(color, str) and color.startswith("#") and len(color) == 7 else "#397eae"
        alpha = max(35, min(220, int(35 + intensity * 1.85)))
        styles = {
            "Windows 10 Blue Screen (2015)": ("#0078d7", "#ffffff", ":(\\nYour PC ran into a problem and needs to restart.\n\nMalta virtual simulation"),
            "Windows Update Screen (simulation)": ("#0078d7", "#ffffff", "Working on updates\n\n{}% complete\n\nDon't turn off your PC".format(intensity)),
            "Fake System Error (2014–2018)": ("#e9e9e9", "#202020", "Malta — System Error\n\nA simulated application error occurred.\n\n[ OK ]"),
            "CRT Scanlines": ("#111820", "#a8c7df", "CRT DISPLAY\n" + ("━━━━━━━━━━━━━━━━━━━━\n" * 8)),
            "VHS / RGB Split": ("#191323", "#ff6688", "VHS SIGNAL DISTORTION\n" + ("▓▒░  SIGNAL  ░▒▓\n" * 5)),
            "Pixel Corruption": ("#171717", "#b8ffb8", "PIXEL CORRUPTION\n" + ("▓░▒█▒░▓█░▒▓\n" * 6)),
            "Aero Glass Overlay": ("rgba(35, 55, 75, 190)", "#ffffff", "Aero Glass — virtual overlay"),
            "Screen Flicker": ("#202020", "#ffffff", "DISPLAY FLICKER"),
            "Color Inversion": ("#f4f4f4", "#111111", "COLOR INVERSION"),
            "Desktop Warning": ("#b52c24", "#ffffff", "WARNING\nVirtual desktop alert"),
        }
        bg, fg, message = styles.get(effect, (safe_color, "#ffffff", effect))
        if effect in ("Windows 10 Blue Screen (2015)", "Windows Update Screen (simulation)"):
            self.effect_overlay.setGeometry(self.rect())
        else:
            self.effect_overlay.setGeometry(self.rect().adjusted(35, 35, -35, -35))
        if effect == "Fake System Error (2014–2018)":
            self.effect_overlay.setStyleSheet(
                "QLabel { background:%s; color:%s; border:2px solid #777; padding:24px; "
                "font-size:12pt; font-weight:normal; }" % (bg, fg))
        else:
            self.effect_overlay.setStyleSheet(
                "QLabel { background:%s; color:%s; border:2px solid %s; padding:24px; "
                "font-size:16pt; font-weight:600; }" % (bg, fg, safe_color))
        self.effect_overlay.setText(message)
        self.effect_overlay.setAlignment(Qt.AlignCenter)
        self.effect_overlay.show()
        self.effect_overlay.raise_()
        animated = animation in ("Pulse", "Flash") or effect in (
            "Screen Flicker", "Pixel Corruption", "VHS / RGB Split", "CRT Scanlines")
        if animated:
            self.effect_flash_timer.start(max(70, 300 - int(intensity * 2)))
        self.effect_hide_timer.start(max(1, int(duration)) * 1000)
        self.notice("Preview effect: " + effect)

    def show_text_clip(self, text, frame_style="Classic", duration=4, font_family="Segoe UI", font_size=17, text_color=None, background_color=None, border_color=None, border_width=3, padding=18, radius=0, alignment="center", bold=True, italic=False):
        styles = {
            "Classic": ("#f2f2f2", "#202020", "#777777"),
            "Blue Panel": ("#24577d", "#ffffff", "#163b58"),
            "Warning": ("#f3d36a", "#332600", "#9b6d00"),
            "Dark Glass": ("rgba(18, 20, 24, 225)", "#ffffff", "#aeb7c2"),
            "Red Alert": ("#8d2525", "#ffffff", "#501414"),
            "Terminal": ("#101810", "#7dff91", "#3a9b4c"),
            "Neon": ("#24143b", "#f5eaff", "#b77cff"),
        }
        background, foreground, border = styles.get(frame_style, styles["Classic"])
        background = background_color or background
        foreground = text_color or foreground
        border = border_color or border
        self.text_clip_label.setText(text)
        weight = QFont.DemiBold if bold else QFont.Normal
        font = QFont(font_family or "Segoe UI", max(8, min(72, int(font_size))), weight)
        font.setItalic(bool(italic))
        self.text_clip_label.setFont(font)
        alignments = {"left": Qt.AlignLeft | Qt.AlignVCenter,
                      "right": Qt.AlignRight | Qt.AlignVCenter,
                      "center": Qt.AlignCenter}
        self.text_clip_label.setAlignment(alignments.get(alignment, Qt.AlignCenter))
        self.text_clip_label.setStyleSheet(
            "QLabel { background: %s; color: %s; border: %dpx solid %s; padding: %dpx; border-radius: %dpx; }" %
            (background, foreground, max(0, min(12, int(border_width))), border,
             max(0, min(60, int(padding))), max(0, min(40, int(radius)))))
        width = min(max(300, self.width() - 140), 760)
        self.text_clip_label.setGeometry((self.width() - width) // 2,
                                         max(24, self.height() // 5), width, 125)
        self.text_clip_label.show()
        self.text_clip_label.raise_()
        self.text_clip_timer.start(max(1, int(duration)) * 1000)
        self.notice("Text clip: " + frame_style)

    def hide_text_clip(self):
        self.text_clip_label.hide()

    def _flash_effect_overlay(self):
        self.effect_flash_state = not self.effect_flash_state
        self.effect_overlay.setVisible(self.effect_flash_state)

    def stop_effect_preview(self):
        self.effect_flash_timer.stop()
        self.effect_hide_timer.stop()
        self.effect_overlay.hide()

    def set_input_option(self, group, option, enabled):
        if group in self.input_settings and option in self.input_settings[group]:
            self.input_settings[group][option] = bool(enabled)
            self.input_status.setText("{}: {} — {}".format(
                group, option, "включено" if enabled else "отключено"))

    def mouseMoveEvent(self, event):
        if self.input_settings["Mouse"]["Pointer movement"]:
            point = event.position().toPoint()
            self.input_status.setText("Виртуальный указатель: {}, {}".format(point.x(), point.y()))
        else:
            self.input_status.setText("Перемещение виртуального указателя отключено")
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        button_map = {Qt.LeftButton: "Left click", Qt.RightButton: "Right click",
                      Qt.MiddleButton: "Middle click"}
        option = button_map.get(event.button())
        if option and not self.input_settings["Mouse"].get(option, True):
            self.input_status.setText("Виртуальное действие отключено: " + option)
            event.accept()
            return
        if option:
            self.input_status.setText("Виртуальное действие: " + option)
        super().mousePressEvent(event)

    def wheelEvent(self, event):
        if not self.input_settings["Mouse"]["Scroll wheel"]:
            self.input_status.setText("Виртуальная прокрутка отключена")
            event.accept()
            return
        self.input_status.setText("Виртуальная прокрутка: {}".format(event.angleDelta().y()))
        super().wheelEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Control:
            option = "Ctrl shortcuts"
        elif key == Qt.Key_Alt:
            option = "Alt shortcuts"
        elif key == Qt.Key_Meta:
            option = "Windows key"
        elif Qt.Key_F1 <= key <= Qt.Key_F35:
            option = "Function keys"
        elif key in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down,
                     Qt.Key_Home, Qt.Key_End, Qt.Key_PageUp, Qt.Key_PageDown,
                     Qt.Key_Insert, Qt.Key_Delete):
            option = "Navigation keys"
        else:
            option = "Typing"
        if not self.input_settings["Keyboard"].get(option, True):
            self.input_status.setText("Виртуальная клавиша заблокирована: " + (event.text() or str(key)))
            event.accept()
            return
        self.input_status.setText("Виртуальная клавиша: {}".format(event.text() or key))
        super().keyPressEvent(event)

    def update_clock(self):
        self.clock.setText(datetime.now().strftime("%H:%M\n%d.%m.%Y"))

    def add_icon(self, name, symbol):
        button = QToolButton()
        button.setObjectName("DesktopIcon")
        button.setText(symbol + "\n" + name)
        button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        button.setFixedSize(82, 70)
        button.clicked.connect(lambda checked=False, n=name: self.open_app(n))
        self.icon_grid.addWidget(button, self.icon_grid.count(), 0)

    def toggle_start(self):
        if not self.start_enabled:
            return
        self.start_menu.setVisible(not self.start_menu.isVisible())
        self.start_menu.move(7, max(8, self.wallpaper.height() - 275))
        self.start_menu.raise_()

    def open_app(self, name):
        if name == "Task Manager" and not self.task_manager_enabled:
            self.notice("Task Manager is disabled in this virtual scenario.")
            return
        panel = QFrame()
        panel.setObjectName("VirtualAppWindow")
        panel.setMinimumSize(300, 175)
        layout = QVBoxLayout(panel)
        header = QHBoxLayout()
        caption = QLabel(name)
        caption.setStyleSheet("font-weight: 600;")
        close = QPushButton("×")
        close.setFixedWidth(28)
        close.clicked.connect(panel.deleteLater)
        header.addWidget(caption)
        header.addStretch()
        header.addWidget(close)
        layout.addLayout(header)

        if name == "File Explorer":
            content = QListWidget()
            for entry in ["Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos"]:
                content.addItem("📁  " + entry)
            content.itemDoubleClicked.connect(
                lambda item: self.notice("Virtual folder: " + item.text()))
        elif name == "Notepad":
            content = QTextEdit()
            content.setPlaceholderText("Введите текст виртуальной заметки...")
        elif name == "Task Manager":
            content = QListWidget()
            for process, cpu, memory in [
                ("Malta Desktop", "2%", "84 MB"),
                ("Virtual Explorer", "1%", "42 MB"),
                ("Virtual Notepad", "0%", "18 MB"),
                ("Virtual Runtime", "3%", "96 MB"),
            ]:
                content.addItem("{}     CPU {}     RAM {}".format(process, cpu, memory))
        elif name == "Settings":
            content = QLabel("Виртуальные настройки\n\nРабочий стол: Malta\nРежим: изолированный")
            content.setAlignment(Qt.AlignCenter)
        else:
            content = QLabel(name + "\n\nПриложение запущено внутри виртуального процесса Malta.")
            content.setAlignment(Qt.AlignCenter)
        layout.addWidget(content, 1)

        task_button = QPushButton(name)
        task_button.setMaximumWidth(150)
        task_button.clicked.connect(lambda checked=False, p=panel: p.raise_())
        self.running_apps.addWidget(task_button)
        panel.destroyed.connect(task_button.deleteLater)
        self.window_area.addWidget(panel)
        self.windows.append(panel)
        panel.setFocus()
        self.notice("Открыто виртуальное приложение: " + name)

    def show_simulated_message(self, title, message, kind):
        panel = QFrame()
        panel.setObjectName("VirtualAppWindow")
        panel.setMinimumSize(320, 190)
        layout = QVBoxLayout(panel)
        header = QHBoxLayout()
        caption = QLabel(title)
        caption.setStyleSheet("font-weight: 600;")
        close = QPushButton("×")
        close.setFixedWidth(28)
        close.clicked.connect(panel.deleteLater)
        header.addWidget(caption)
        header.addStretch()
        header.addWidget(close)
        layout.addLayout(header)
        body = QLabel(kind + "\n\n" + message)
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignCenter)
        layout.addWidget(body, 1)
        self.window_area.addWidget(panel)
        self.windows.append(panel)
        self.notice("Previewed virtual message: " + title)

    def notice(self, message):
        self.setToolTip(message)

    def set_component(self, component, enabled):
        if component == "Taskbar":
            self.taskbar.setVisible(enabled)
        elif component == "Start menu":
            self.start_enabled = enabled
            self.start_button.setEnabled(enabled)
            if not enabled:
                self.start_menu.hide()
        elif component == "Desktop icons":
            self.icons_enabled = enabled
            for i in range(self.icon_grid.count()):
                widget = self.icon_grid.itemAt(i).widget()
                if widget:
                    widget.setVisible(enabled)
        elif component == "Task Manager":
            self.task_manager_enabled = enabled

    def reset(self):
        """Restore only the embedded Malta desktop to its default state."""
        self.stop_effect_preview()
        self.text_clip_timer.stop()
        self.text_clip_label.hide()
        self.set_component("Taskbar", True)
        self.set_component("Start menu", True)
        self.set_component("Desktop icons", True)
        self.set_component("Task Manager", True)
        self.start_menu.hide()
        while self.window_area.count():
            item = self.window_area.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.windows.clear()
        while self.running_apps.count():
            item = self.running_apps.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for obj in list(self.frame_objects):
            obj.deleteLater()
        self.frame_objects.clear()
        self.selected_frame_object = None
        self.next_frame_id = 1
        if self.selection_callback:
            self.selection_callback(None)
        self.input_status.setText("Виртуальный рабочий стол сброшен")


class Page(QWidget):
    def __init__(self, title, description):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 10)
        layout.setSpacing(7)
        heading = QLabel(title)
        heading.setObjectName("PageHeading")
        desc = QLabel(description)
        desc.setObjectName("PageDescription")
        desc.setWordWrap(True)
        layout.addWidget(heading)
        layout.addWidget(desc)

        # Every tool page is scrollable: controls remain reachable on small screens
        # and long labels no longer disappear below the bottom edge.
        self.scroll = QScrollArea()
        self.scroll.setObjectName("PageScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.content = QWidget()
        self.body = QVBoxLayout(self.content)
        self.body.setContentsMargins(1, 4, 8, 8)
        self.body.setSpacing(10)
        self.scroll.setWidget(self.content)
        layout.addWidget(self.scroll, 1)


class MaltaWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(980, 640)
        self.resize(1280, 820)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.project_name = "Untitled project"
        self.event_log = []
        self.desktop = None
        self.setCentralWidget(QWidget())
        root = QVBoxLayout(self.centralWidget())
        root.setContentsMargins(1, 1, 1, 1)
        root.setSpacing(0)
        root.addWidget(TitleBar(self))
        self.add_menu(root)

        split = QSplitter(Qt.Horizontal)
        root.addWidget(split, 1)
        self.nav = QListWidget()
        self.nav.setObjectName("Navigation")
        self.nav.setMinimumWidth(165)
        self.nav.setMaximumWidth(205)
        split.addWidget(self.nav)
        self.stack = QStackedWidget()
        split.addWidget(self.stack)
        self.props = self.build_properties()
        self.props.setMinimumWidth(165)
        self.props.setMaximumWidth(205)
        split.addWidget(self.props)
        split.setChildrenCollapsible(False)
        split.setSizes([175, 850, 180])

        self.pages = {}
        tools = [
            ("Dashboard", "🏠", "Workspace overview and recent project activity."),
            ("Процесс", "🖥️", "Изолированное виртуальное окружение внутри Kran Generator."),
            ("Messages", "💬", "Design simulated messages and dialog windows."),
            ("Windows", "🪟", "Create and preview virtual application windows."),
            ("Mouse", "🖱️", "Configure mouse behaviour inside the virtual desktop."),
            ("Keyboard", "⌨️", "Configure virtual keys and shortcut behaviour."),
            ("Taskbar & Start", "📌", "Control simulated taskbar, Start menu and desktop items."),
            ("Audio", "🎵", "Импорт и воспроизведение собственных аудиодорожек."),
            ("Visual Effects", "✨", "Add visual effects to the contained simulation."),
            ("Scenario", "🎬", "Собери сценарий из простых карточек действий."),
            ("Learning", "📚", "Guided lessons for building safe virtual simulations."),
            ("Virtual Files", "📁", "Manage project-owned virtual files."),
            ("Event Log", "📋", "Review actions performed in the virtual environment."),
            ("Settings", "⚙️", "Configure Kran Generator workspace preferences."),
            ("Emergency Stop", "🛑", "Остановка розыгрыша и очистка виртуальной сцены по локальной комбинации клавиш."),
        ]
        for name, glyph, desc in tools:
            self.add_page(name, glyph, desc)
        self.nav.currentRowChanged.connect(self.change_page)
        self.nav.setCurrentRow(0)

        self.timeline = self.build_timeline()
        self.timeline.hide()
        self.build_scenario_builder()
        self.timeline_timer = QTimer(self)
        self.timeline_timer.setSingleShot(True)
        self.timeline_timer.timeout.connect(self._advance_timeline)
        self.timeline_playing = False
        self.timeline_remaining_ms = 0
        self.timeline_frame_objects = []
        self.emergency_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F12"), self)
        self.emergency_shortcut.setContext(Qt.WindowShortcut)
        self.emergency_shortcut.activated.connect(self.emergency_stop_simulation)
        root.addWidget(self.timeline)
        self.status = QStatusBar()
        self.status.showMessage("Ready  |  Virtual environment stopped")
        root.addWidget(self.status)
        self.apply_style()
        self.change_language("Русский")

    def add_menu(self, root):
        bar = QFrame()
        bar.setObjectName("MenuBar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(7, 1, 7, 1)
        for name, entries in {
            "File": ["New Project", "Open Project", "Save Project", "Exit"],
            "Edit": ["Undo", "Redo"],
            "View": ["Reset Layout"],
            "Tools": ["Open Virtual Desktop", "Emergency Reset", "Clear Event Log"],
            "Help": ["About Malta"],
        }.items():
            button = QToolButton()
            button.setText(name)
            button.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(button)
            for entry in entries:
                action = QAction(entry, self)
                action.triggered.connect(lambda checked=False, e=entry: self.menu_action(e))
                menu.addAction(action)
            button.setMenu(menu)
            row.addWidget(button)
        row.addStretch()
        root.addWidget(bar)

    def add_page(self, name, glyph, description):
        item = QListWidgetItem(glyph + "   " + name)
        item.setToolTip(description)
        self.nav.addItem(item)
        page = Page(name, description)
        self.pages[name] = page
        self.stack.addWidget(page)
        self.configure_page(name, page)
        for label in page.findChildren(QLabel):
            label.setWordWrap(True)
        page.body.addStretch(1)

    def configure_page(self, name, page):
        if name == "Dashboard":
            intro = QLabel("Добро пожаловать в Malta")
            intro.setObjectName("WelcomeHeading")
            page.body.addWidget(intro)
            page.body.addWidget(QLabel("Malta — конструктор визуальных сценариев. Добавляй готовые действия карточками, меняй их порядок и запускай симуляцию одной кнопкой. Никаких дорожек."))
            page.body.addWidget(self.button("1. Открыть виртуальный рабочий стол", lambda: self.select_tool("Процесс")))
            page.body.addWidget(self.button("2. Создать сообщение", lambda: self.select_tool("Messages")))
            page.body.addWidget(self.button("3. Добавить визуальный эффект", lambda: self.select_tool("Visual Effects")))
            page.body.addWidget(self.button("4. Открыть конструктор сценария", lambda: self.select_tool("Scenario")))
            page.body.addWidget(self.button("Создать новый проект", lambda: self.project_action("New Project")))
            page.body.addWidget(QLabel("Быстрый порядок работы"))
            page.body.addWidget(QLabel("• Создай элементы на страницах «Сообщения» и «Визуальные эффекты».\n• Добавь действия в конструкторе сценария.\n• Перетаскивай карточки, чтобы изменить порядок.\n• Нажми «Запустить симуляцию», чтобы посмотреть результат внутри виртуального рабочего стола.\n• Сохрани проект через меню File → Save Project."))
            page.body.addWidget(QLabel("Все эффекты и действия работают только внутри виртуального рабочего стола Malta и не меняют настоящую Windows."))
        elif name == "Процесс":
            self.desktop = VirtualDesktop()
            self.desktop.selection_callback = self.on_frame_canvas_selection
            page.body.addWidget(self.desktop, 1)
            row = QHBoxLayout()
            row.addWidget(self.button("Open File Explorer", lambda: self.desktop.open_app("File Explorer")))
            row.addWidget(self.button("Open Notepad", lambda: self.desktop.open_app("Notepad")))
            row.addWidget(self.button("Reset desktop", self.reset_desktop))
            page.body.addLayout(row)
        elif name == "Messages":
            page.body.addWidget(QLabel("Текстовые клипы — отдельные надписи с рамками, временем появления и длительностью."))
            self.msg_title = QLineEdit("Malta message")
            self.msg_text = QTextEdit("Введите текст для виртуального экрана...")
            self.msg_text.setMaximumHeight(90)
            self.msg_type = QComboBox()
            self.msg_type.addItems(["Information", "Warning", "Error", "Question"])
            page.body.addWidget(QLabel("Заголовок виртуального окна"))
            page.body.addWidget(self.msg_title)
            page.body.addWidget(QLabel("Текст вставки"))
            page.body.addWidget(self.msg_text)
            page.body.addWidget(QLabel("Готовая рамка / оформление"))
            self.text_frame = QComboBox()
            self.text_frame.addItems(["Classic", "Blue Panel", "Warning", "Dark Glass", "Red Alert", "Terminal", "Neon"])
            page.body.addWidget(self.text_frame)
            page.body.addWidget(QLabel("Шрифт и оформление"))
            font_row = QHBoxLayout()
            self.text_font = QFontComboBox()
            self.text_font.setCurrentFont(QFont("Segoe UI"))
            self.text_font_size = QSpinBox()
            self.text_font_size.setRange(8, 72)
            self.text_font_size.setValue(17)
            self.text_font_size.setSuffix(" pt")
            font_row.addWidget(self.text_font, 1)
            font_row.addWidget(self.text_font_size)
            page.body.addLayout(font_row)
            color_row = QHBoxLayout()
            self.text_color = "#ffffff"
            self.text_background = ""
            self.text_border_color = ""
            self.text_border_width = QSpinBox()
            self.text_border_width.setRange(0, 12)
            self.text_border_width.setValue(3)
            self.text_border_width.setSuffix(" px")
            self.frame_padding = QSpinBox()
            self.frame_padding.setRange(0, 60)
            self.frame_padding.setValue(12)
            self.frame_radius = QSpinBox()
            self.frame_radius.setRange(0, 40)
            self.frame_radius.setSuffix(" px")
            self.frame_alignment = QComboBox()
            self.frame_alignment.addItems(["center", "left", "right"])
            self.frame_bold = QCheckBox("Жирный")
            self.frame_bold.setChecked(True)
            self.frame_italic = QCheckBox("Курсив")
            self.text_color_button = self.button("Цвет текста", lambda: self.choose_text_color("text"))
            self.text_bg_button = self.button("Фон", lambda: self.choose_text_color("background"))
            self.text_border_button = self.button("Обводка", lambda: self.choose_text_color("border"))
            color_row.addWidget(self.text_color_button)
            color_row.addWidget(self.text_bg_button)
            color_row.addWidget(self.text_border_button)
            page.body.addLayout(color_row)
            border_row = QHBoxLayout()
            border_row.addWidget(QLabel("Толщина рамки"))
            border_row.addWidget(self.text_border_width)
            page.body.addLayout(border_row)
            detail_style = QHBoxLayout()
            detail_style.addWidget(QLabel("Отступ"))
            detail_style.addWidget(self.frame_padding)
            detail_style.addWidget(QLabel("Скругление"))
            detail_style.addWidget(self.frame_radius)
            page.body.addLayout(detail_style)
            detail_style2 = QHBoxLayout()
            detail_style2.addWidget(QLabel("Выравнивание"))
            detail_style2.addWidget(self.frame_alignment, 1)
            detail_style2.addWidget(self.frame_bold)
            detail_style2.addWidget(self.frame_italic)
            page.body.addLayout(detail_style2)
            timing = QHBoxLayout()
            self.text_start = QSpinBox()
            self.text_start.setRange(0, 3600)
            self.text_start.setSuffix(" сек")
            self.text_start.setToolTip("Через сколько секунд после запуска события появится текст")
            self.text_duration = QSpinBox()
            self.text_duration.setRange(1, 3600)
            self.text_duration.setValue(4)
            self.text_duration.setSuffix(" сек")
            timing.addWidget(QLabel("Появление через"))
            timing.addWidget(self.text_start)
            timing.addWidget(QLabel("Длительность"))
            timing.addWidget(self.text_duration)
            page.body.addLayout(timing)
            page.body.addWidget(self.button("Предпросмотр текстовой вставки", self.preview_text_clip))
            page.body.addWidget(self.button("Добавить сообщение в сценарий", self.add_text_clip_to_timeline))
            page.body.addWidget(QLabel("Редактор рамок — объекты виртуального рабочего стола"))
            self.frame_object_list = QListWidget()
            self.frame_object_list.setMaximumHeight(105)
            self.frame_object_list.currentRowChanged.connect(self.select_frame_from_list)
            page.body.addWidget(self.frame_object_list)
            self.frame_object_text = QLineEdit("Новая рамка")
            page.body.addWidget(QLabel("Текст выбранной рамки"))
            page.body.addWidget(self.frame_object_text)
            self.frame_preset = QComboBox()
            self.frame_preset.addItems(["Windows 7 Aero dialog", "Windows 10 notification", "Classic error dialog",
                                        "Blue system screen", "Terminal panel", "Warning banner",
                                        "Progress window", "Information panel", "Security notice", "Critical alert",
                                        "Loading panel", "Update complete", "Warning notification", "Progress complete"])
            preset_row = QHBoxLayout()
            preset_row.addWidget(self.frame_preset, 1)
            preset_row.addWidget(self.button("Создать из шаблона", self.create_frame_preset))
            page.body.addLayout(preset_row)
            geometry_row = QHBoxLayout()
            self.frame_x=QSpinBox(); self.frame_x.setRange(0,10000); self.frame_x.setPrefix("X ")
            self.frame_y=QSpinBox(); self.frame_y.setRange(0,10000); self.frame_y.setPrefix("Y ")
            self.frame_w=QSpinBox(); self.frame_w.setRange(90,10000); self.frame_w.setPrefix("W ")
            self.frame_h=QSpinBox(); self.frame_h.setRange(48,10000); self.frame_h.setPrefix("H ")
            for c in (self.frame_x,self.frame_y,self.frame_w,self.frame_h): geometry_row.addWidget(c)
            page.body.addWidget(QLabel("Позиция и размер (px)"))
            page.body.addLayout(geometry_row)
            for c in (self.frame_x,self.frame_y,self.frame_w,self.frame_h): c.editingFinished.connect(self.update_frame_geometry)
            frame_actions = QHBoxLayout()
            frame_actions.addWidget(self.button("Добавить рамку", self.create_frame_object))
            frame_actions.addWidget(self.button("Применить", self.apply_frame_object))
            frame_actions.addWidget(self.button("Дублировать", self.duplicate_frame_object))
            frame_actions.addWidget(self.button("Удалить", self.delete_frame_object))
            page.body.addLayout(frame_actions)
            layer_actions=QHBoxLayout()
            layer_actions.addWidget(self.button("На передний план", lambda: self.change_frame_layer(1)))
            layer_actions.addWidget(self.button("На задний план", lambda: self.change_frame_layer(-1)))
            page.body.addLayout(layer_actions)
            page.body.addWidget(self.button("Добавить выбранную рамку в сценарий", self.add_frame_object_to_timeline))
            page.body.addWidget(QLabel("Выбор на холсте синхронизируется со списком. Перетаскивайте рамку для перемещения; тяните за любую сторону или угол для изменения размера."))
            page.body.addWidget(QLabel("Обычные диалоговые окна"))
            page.body.addWidget(self.msg_type)
            page.body.addWidget(self.button("Предпросмотр диалогового окна", self.preview_message))
        elif name == "Windows":
            self.window_name = QLineEdit("Новое окно")
            page.body.addWidget(QLabel("Название окна"))
            page.body.addWidget(self.window_name)
            page.body.addWidget(self.button("Создать виртуальное окно", lambda: self.desktop.open_app(self.window_name.text()) if self.desktop else self.select_tool("Virtual Desktop")))
        elif name == "Mouse":
            page.body.addWidget(QLabel("Эти настройки влияют только на модель ввода внутри виртуального рабочего стола."))
            for label in ["Движение указателя", "Левый щелчок", "Правый щелчок", "Средний щелчок", "Колесо прокрутки"]:
                cb = QCheckBox("Включить: " + label.lower())
                cb.setChecked(True)
                cb.stateChanged.connect(lambda state, n=label: self.set_virtual_input_option("Mouse", n, bool(state)))
                page.body.addWidget(cb)
        elif name == "Keyboard":
            page.body.addWidget(QLabel("Настройки виртуальной клавиатуры. Сочетания клавиш настоящей Windows не перехватываются."))
            for label in ["Ввод текста", "Сочетания Ctrl", "Сочетания Alt", "Клавиша Windows", "Функциональные клавиши", "Клавиши навигации"]:
                cb = QCheckBox("Enable " + label.lower())
                cb.setChecked(True)
                cb.stateChanged.connect(lambda state, n=label: self.set_virtual_input_option("Keyboard", n, bool(state)))
                page.body.addWidget(cb)
        elif name == "Taskbar & Start":
            for label in ["Taskbar", "Start menu", "Desktop icons", "Task Manager"]:
                cb = QCheckBox("Enable " + label)
                cb.setChecked(True)
                cb.stateChanged.connect(lambda state, n=label: self.toggle_virtual_component(n, bool(state)))
                page.body.addWidget(cb)
            page.body.addWidget(QLabel("Изменения применяются только к виртуальному рабочему столу Malta."))
        elif name == "Audio":
            self.audio_list = QListWidget()
            self.audio_list.setMinimumHeight(170)
            self.audio_list.currentRowChanged.connect(self.select_audio_track)
            page.body.addWidget(QLabel("Дорожки проекта"))
            page.body.addWidget(self.audio_list)
            actions = QHBoxLayout()
            actions.addWidget(self.button("Добавить аудио", self.import_audio))
            actions.addWidget(self.button("Удалить", self.remove_audio_track))
            actions.addWidget(self.button("↑", lambda: self.move_audio_track(-1)))
            actions.addWidget(self.button("↓", lambda: self.move_audio_track(1)))
            page.body.addLayout(actions)

            transport = QHBoxLayout()
            transport.addWidget(self.button("▶ Воспроизвести всё", self.play_audio))
            transport.addWidget(self.button("Ⅱ Пауза", self.pause_audio))
            transport.addWidget(self.button("■ Стоп", self.stop_audio))
            page.body.addLayout(transport)

            page.body.addWidget(QLabel("Позиция выбранной дорожки"))
            self.audio_position = QSlider(Qt.Horizontal)
            self.audio_position.setRange(0, 0)
            self.audio_position.sliderMoved.connect(self.seek_audio)
            page.body.addWidget(self.audio_position)
            self.audio_time = QLabel("00:00 / 00:00")
            page.body.addWidget(self.audio_time)

            page.body.addWidget(QLabel("Обрезка выбранной дорожки (секунды, конец 0 = до конца файла)"))
            trim_row = QHBoxLayout()
            self.audio_trim_start = QSpinBox()
            self.audio_trim_start.setRange(0, 36000)
            self.audio_trim_start.setSuffix(" с")
            self.audio_trim_start.setToolTip("Начало фрагмента")
            self.audio_trim_end = QSpinBox()
            self.audio_trim_end.setRange(0, 36000)
            self.audio_trim_end.setSuffix(" с")
            self.audio_trim_end.setToolTip("Конец фрагмента; 0 — до конца файла")
            trim_row.addWidget(QLabel("Начало"))
            trim_row.addWidget(self.audio_trim_start)
            trim_row.addWidget(QLabel("Конец"))
            trim_row.addWidget(self.audio_trim_end)
            page.body.addLayout(trim_row)
            self.audio_trim_start.valueChanged.connect(lambda value: self.set_audio_clip_bound("start", value))
            self.audio_trim_end.valueChanged.connect(lambda value: self.set_audio_clip_bound("end", value))

            page.body.addWidget(QLabel("Плавное появление / затухание"))
            fade_row = QHBoxLayout()
            self.audio_fade_in = QSpinBox()
            self.audio_fade_in.setRange(0, 60)
            self.audio_fade_in.setSuffix(" с")
            self.audio_fade_in.setToolTip("Fade In")
            self.audio_fade_out = QSpinBox()
            self.audio_fade_out.setRange(0, 60)
            self.audio_fade_out.setSuffix(" с")
            self.audio_fade_out.setToolTip("Fade Out")
            fade_row.addWidget(QLabel("Fade In"))
            fade_row.addWidget(self.audio_fade_in)
            fade_row.addWidget(QLabel("Fade Out"))
            fade_row.addWidget(self.audio_fade_out)
            page.body.addLayout(fade_row)
            self.audio_fade_in.valueChanged.connect(lambda value: self.set_audio_fade("in", value))
            self.audio_fade_out.valueChanged.connect(lambda value: self.set_audio_fade("out", value))

            flags = QHBoxLayout()
            self.audio_loop = QCheckBox("Повтор")
            self.audio_mute = QCheckBox("Без звука")
            self.audio_solo = QCheckBox("Solo")
            self.audio_mute.toggled.connect(self.set_selected_mute)
            self.audio_solo.toggled.connect(self.set_selected_solo)
            flags.addWidget(self.audio_loop)
            flags.addWidget(self.audio_mute)
            flags.addWidget(self.audio_solo)
            flags.addStretch()
            page.body.addLayout(flags)

            page.body.addWidget(QLabel("Громкость дорожки"))
            self.volume = QSlider(Qt.Horizontal)
            self.volume.setRange(0, 100)
            self.volume.setValue(100)
            self.volume.valueChanged.connect(self.set_audio_volume)
            page.body.addWidget(self.volume)
            page.body.addWidget(QLabel("Общая громкость"))
            self.master_volume = QSlider(Qt.Horizontal)
            self.master_volume.setRange(0, 100)
            self.master_volume.setValue(80)
            self.master_volume.valueChanged.connect(self.set_master_audio_volume)
            page.body.addWidget(self.master_volume)

            page.body.addWidget(QLabel("Скорость воспроизведения"))
            self.speed = QSlider(Qt.Horizontal)
            self.speed.setRange(50, 200)
            self.speed.setValue(100)
            self.speed.valueChanged.connect(self.set_audio_speed)
            page.body.addWidget(self.speed)
            self.speed_label = QLabel("Скорость: 1.00×")
            page.body.addWidget(self.speed_label)

            self.audio_tracks = []
            self.audio_player = None
            self.audio_output = None
            self.audio_track_volumes = []
            self.audio_track_muted = []
            self.audio_solo_index = -1
            self.audio_fx_timer = QTimer(self)
            self.audio_fx_timer.setInterval(30)
            self.audio_fx_timer.timeout.connect(self._update_audio_effects)
        elif name == "Visual Effects":
            page.body.addWidget(QLabel("Конструктор визуальных сценариев в стиле 2014–2018. Предпросмотр действует только внутри Malta."))
            self.effect_choice = QComboBox()
            self.effect_choice.addItems(["Windows 10 Blue Screen (2015)", "CRT Scanlines", "VHS / RGB Split", "Pixel Corruption", "Screen Flicker", "Aero Glass Overlay", "Fake System Error (2014–2018)", "Windows Update Screen (simulation)", "Color Inversion", "Desktop Warning"])
            page.body.addWidget(QLabel("Тип эффекта"))
            page.body.addWidget(self.effect_choice)
            self.effect_intensity = QSpinBox()
            self.effect_intensity.setRange(1, 100)
            self.effect_intensity.setValue(55)
            self.effect_intensity.setSuffix(" %")
            page.body.addWidget(QLabel("Интенсивность"))
            page.body.addWidget(self.effect_intensity)
            self.effect_duration = QSpinBox()
            self.effect_duration.setRange(1, 120)
            self.effect_duration.setValue(5)
            self.effect_duration.setSuffix(" сек")
            page.body.addWidget(QLabel("Длительность"))
            page.body.addWidget(self.effect_duration)
            self.effect_animation = QComboBox()
            self.effect_animation.addItems(["Pulse", "Flash", "Steady"])
            page.body.addWidget(QLabel("Анимация"))
            page.body.addWidget(self.effect_animation)
            color_row = QHBoxLayout()
            self.effect_color = "#397eae"
            self.effect_color_button = self.button("Цвет: синий", self.choose_effect_color)
            color_row.addWidget(self.effect_color_button)
            color_row.addStretch()
            page.body.addLayout(color_row)
            page.body.addWidget(self.button("Предпросмотр эффекта", self.preview_selected_effect))
            page.body.addWidget(self.button("Добавить в таймлайн", self.add_selected_effect_to_timeline))
            self.build_effect_catalog(page.body)
        elif name == "Timeline":
            page.body.addWidget(QLabel("Собери сценарий из событий. Выбери событие в списке ниже, чтобы изменить его параметры или порядок."))
            controls = QHBoxLayout()
            self.timeline_track = QComboBox()
            self.timeline_track.addItems(["Эффекты", "Аудио", "Сообщения", "Рамки", "Рабочий стол"])
            self.timeline_duration = QSpinBox()
            self.timeline_duration.setRange(1, 3600)
            self.timeline_duration.setValue(5)
            self.timeline_duration.setSuffix(" сек")
            controls.addWidget(QLabel("Дорожка"))
            controls.addWidget(self.timeline_track)
            controls.addWidget(QLabel("Длительность"))
            controls.addWidget(self.timeline_duration)
            page.body.addLayout(controls)
            actions = QHBoxLayout()
            actions.addWidget(self.button("Добавить событие", self.add_timeline_event))
            actions.addWidget(self.button("Применить", self.update_timeline_event))
            actions.addWidget(self.button("Удалить", self.remove_timeline_event))
            actions.addWidget(self.button("Выше", lambda: self.move_timeline_event(-1)))
            actions.addWidget(self.button("Ниже", lambda: self.move_timeline_event(1)))
            page.body.addLayout(actions)
            playback = QHBoxLayout()
            playback.addWidget(self.button("▶ Запустить сценарий", self.play_timeline))
            playback.addWidget(self.button("Ⅱ Пауза", self.pause_timeline))
            playback.addWidget(self.button("■ Остановить", self.stop_timeline))
            page.body.addLayout(playback)
            self.timeline_play_status = QLabel("Сценарий остановлен")
            page.body.addWidget(self.timeline_play_status)
            page.body.addWidget(QLabel("События выполняются по очереди только внутри виртуальной сцены Malta."))
        elif name == "Learning":
            self.learning_text = QTextEdit()
            self.learning_text.setReadOnly(True)
            self.learning_text.setMinimumHeight(300)
            lessons = [
                ("1. Начало работы", "На главной странице создай проект. Проект Malta сохраняется в формате .vlp. Для сохранения используй меню File → Save Project."),
                ("2. Виртуальный рабочий стол", "Открой страницу «Процесс». Это сцена, в которой отображаются созданные окна и сообщения. Кнопки Start, панель задач и приложения внутри неё являются симуляцией."),
                ("3. Создание сообщения", "Открой «Сообщения». Введи заголовок и текст, выбери оформление. Нажми «Предпросмотр текстовой вставки», чтобы увидеть результат. Затем нажми «Добавить текстовый клип в Timeline»."),
                ("4. Создание рамки", "На странице «Сообщения» найди редактор рамок. Нажми «Создать из шаблона» или «Добавить рамку». Выбери рамку в списке, измени текст и стиль. Рамку можно перетаскивать и менять её размер прямо на виртуальном рабочем столе."),
                ("5. Визуальные эффекты", "Открой «Визуальные эффекты», выбери эффект, настрой интенсивность и длительность. Сначала нажми «Предпросмотр», затем «Добавить в таймлайн»."),
                ("6. Timeline — сборка сценария", "Открой «Таймлайн». События отображаются в списке в порядке выполнения. Выбери событие, чтобы изменить дорожку или длительность. Кнопками вверх и вниз меняй порядок. Нажми ▶ Запустить сценарий для воспроизведения."),
                ("7. Аудио", "На странице «Audio» нажми «Добавить аудио» и выбери звуковой файл. Настрой громкость, обрезку и затухание. Аудиофайл остаётся на исходном месте и не изменяется."),
                ("8. Сохранение и сброс", "Сохраняй проект через File → Save Project. Файл .vlp хранит элементы и Timeline. «Сбросить процесс» очищает виртуальную сцену Malta."),
                ("Важно", "Malta — изолированный визуальный симулятор. Программа не блокирует настоящую клавиатуру, мышь, Диспетчер задач, меню Пуск и системные сочетания Windows.")
            ]
            for title, body in lessons:
                self.learning_text.append(title + "\n" + body + "\n")
            page.body.addWidget(self.learning_text)
            page.body.addWidget(self.button("Open Timeline lesson", lambda: self.select_tool("Timeline")))
        elif name == "Virtual Files":
            page.body.addWidget(QLabel("Файлы принадлежат проекту Malta и не создают файлы в Windows."))
            self.virtual_file_list = QListWidget()
            self.virtual_file_list.setMinimumHeight(220)
            page.body.addWidget(self.virtual_file_list)
            file_actions = QHBoxLayout()
            file_actions.addWidget(self.button("Создать", self.create_virtual_file))
            file_actions.addWidget(self.button("Переименовать", self.rename_virtual_file))
            file_actions.addWidget(self.button("Удалить", self.delete_virtual_file))
            page.body.addLayout(file_actions)
        elif name == "Event Log":
            self.event_list = QListWidget()
            page.body.addWidget(self.event_list)
            page.body.addWidget(self.button("Clear event log", self.clear_log))
        elif name == "Settings":
            page.body.addWidget(QLabel("Язык интерфейса"))
            self.language_select = QComboBox()
            self.language_select.addItems(["Русский", "English"])
            self.language_select.currentTextChanged.connect(self.change_language)
            page.body.addWidget(self.language_select)
            page.body.addWidget(QLabel("Оформление окна: классическая рамка Malta"))
            page.body.addWidget(QLabel("Тема: классический светлый интерфейс"))
            page.body.addWidget(QLabel("Режим: изолированная виртуальная среда"))
            page.body.addWidget(self.button("Сбросить виртуальный рабочий стол", self.reset_desktop))
        elif name == "Emergency Stop":
            page.body.addWidget(QLabel("🛑  Быстрая остановка всех активных эффектов, звука и воспроизведения сценария."))
            page.body.addWidget(QLabel("Комбинация работает только когда окно Kran Generator активно. Она не перехватывает клавиши в других программах и не меняет настройки Windows."))
            page.body.addWidget(QLabel("Горячая клавиша остановки"))
            self.emergency_hotkey_enabled = QCheckBox("Включить горячую клавишу")
            self.emergency_hotkey_enabled.setChecked(True)
            self.emergency_hotkey_enabled.toggled.connect(self.toggle_emergency_shortcut)
            page.body.addWidget(self.emergency_hotkey_enabled)
            self.emergency_key_edit = QKeySequenceEdit(QKeySequence("Ctrl+Shift+F12"))
            self.emergency_key_edit.setToolTip("Комбинация действует только внутри окна Kran Generator")
            page.body.addWidget(self.emergency_key_edit)
            page.body.addWidget(self.button("Сохранить комбинацию", self.apply_emergency_shortcut))
            page.body.addWidget(self.button("🛑  ОСТАНОВИТЬ РОЗЫГРЫШ СЕЙЧАС", self.emergency_stop_simulation))
            self.emergency_key_label = QLabel("Текущая комбинация: Ctrl + Shift + F12")
            page.body.addWidget(self.emergency_key_label)
            page.body.addWidget(QLabel("После остановки виртуальная сцена очищается. Сам Kran Generator остаётся открытым."))

    def build_properties(self):
        panel = QFrame()
        panel.setObjectName("PropertiesPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 12, 10, 10)
        heading = QLabel("Properties")
        heading.setObjectName("PanelHeading")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Selected tool"))
        self.selected_tool = QLabel("Dashboard")
        self.selected_tool.setObjectName("PropertyValue")
        layout.addWidget(self.selected_tool)
        layout.addWidget(QLabel("Project"))
        self.project_label = QLabel(self.project_name)
        self.project_label.setWordWrap(True)
        layout.addWidget(self.project_label)
        layout.addWidget(QLabel("Environment"))
        layout.addWidget(QLabel("Contained simulation"))
        layout.addStretch()
        layout.addWidget(QLabel("Malta Visual Simulation Studio"))
        layout.addWidget(QLabel("Version " + APP_VERSION))
        return panel


    def build_effect_catalog(self, layout):
        """Create a searchable library of individually selectable virtual-scene effects."""
        from PySide6.QtWidgets import QLineEdit, QListWidget, QListWidgetItem, QComboBox, QGroupBox
        from PySide6.QtCore import Qt
        from effect_catalog import EFFECT_CATALOG, EFFECT_CATEGORIES

        self.effect_catalog = EFFECT_CATALOG
        heading = QLabel("Библиотека эффектов — {} вариантов".format(len(EFFECT_CATALOG)))
        heading.setStyleSheet("font-size: 15pt; font-weight: 700;")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Отмечай отдельные эффекты. Каждый пункт имеет собственную цветовую схему и параметры."))
        filters = QHBoxLayout()
        self.effect_search = QLineEdit()
        self.effect_search.setPlaceholderText("Поиск среди 280 эффектов...")
        self.effect_category_filter = QComboBox()
        self.effect_category_filter.addItem("Все категории")
        self.effect_category_filter.addItems(EFFECT_CATEGORIES)
        filters.addWidget(self.effect_search, 2)
        filters.addWidget(self.effect_category_filter, 1)
        layout.addLayout(filters)
        self.effect_catalog_list = QListWidget()
        self.effect_catalog_list.setMinimumHeight(330)
        self.effect_catalog_list.setMaximumHeight(460)
        self.effect_catalog_items = {}
        for effect in EFFECT_CATALOG:
            item = QListWidgetItem("{}  ·  {}".format(effect["name"], effect["category"]))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
            item.setCheckState(Qt.Unchecked)
            item.setData(Qt.UserRole, effect)
            self.effect_catalog_list.addItem(item)
            self.effect_catalog_items[effect["id"]] = item
        layout.addWidget(self.effect_catalog_list)
        self.effect_selected_label = QLabel("Выбери эффект, чтобы увидеть его настройки.")
        layout.addWidget(self.effect_selected_label)
        options = QHBoxLayout()
        self.effect_catalog_duration = QSpinBox()
        self.effect_catalog_duration.setRange(1, 3600)
        self.effect_catalog_duration.setValue(5)
        self.effect_catalog_duration.setSuffix(" сек")
        self.effect_catalog_intensity = QSpinBox()
        self.effect_catalog_intensity.setRange(1, 100)
        self.effect_catalog_intensity.setValue(55)
        self.effect_catalog_intensity.setSuffix(" %")
        self.effect_catalog_animation = QComboBox()
        self.effect_catalog_animation.addItems(["Pulse", "Flash", "Steady"])
        options.addWidget(QLabel("Длительность"))
        options.addWidget(self.effect_catalog_duration)
        options.addWidget(QLabel("Интенсивность"))
        options.addWidget(self.effect_catalog_intensity)
        options.addWidget(QLabel("Анимация"))
        options.addWidget(self.effect_catalog_animation)
        layout.addLayout(options)
        self.effect_search.textChanged.connect(self.filter_effect_catalog)
        self.effect_category_filter.currentTextChanged.connect(self.filter_effect_catalog)
        self.effect_catalog_list.currentItemChanged.connect(self.show_effect_catalog_details)
        self.effect_catalog_list.itemChanged.connect(self.update_effect_catalog_count)
        self.effect_catalog_count = QLabel("Выбрано: 0 / {}".format(len(EFFECT_CATALOG)))
        layout.addWidget(self.effect_catalog_count)
        layout.addWidget(self.button("Добавить отмеченные эффекты в сценарий", self.add_checked_catalog_effects))
        layout.addWidget(self.button("Снять все галочки", self.clear_checked_catalog_effects))

    def filter_effect_catalog(self, *_):
        if not hasattr(self, "effect_catalog_list"):
            return
        query = self.effect_search.text().strip().casefold()
        category = self.effect_category_filter.currentText()
        for index in range(self.effect_catalog_list.count()):
            item = self.effect_catalog_list.item(index)
            data = item.data(Qt.UserRole) or {}
            matches_query = query in data.get("name", "").casefold() or query in data.get("category", "").casefold()
            matches_category = category == "Все категории" or data.get("category") == category
            item.setHidden(not (matches_query and matches_category))

    def show_effect_catalog_details(self, current, previous=None):
        if not current:
            return
        data = current.data(Qt.UserRole) or {}
        self.effect_selected_label.setText("{} — {}. Цветовая схема: {}".format(
            data.get("name", "Эффект"), data.get("category", ""), data.get("color", "#397eae")))

    def update_effect_catalog_count(self, *_):
        if not hasattr(self, "effect_catalog_list"):
            return
        count = sum(self.effect_catalog_list.item(i).checkState() == Qt.Checked
                    for i in range(self.effect_catalog_list.count()))
        self.effect_catalog_count.setText("Выбрано: {} / {}".format(count, len(self.effect_catalog)))

    def clear_checked_catalog_effects(self):
        for item in self.effect_catalog_items.values():
            item.setCheckState(Qt.Unchecked)
        self.update_effect_catalog_count()

    def add_checked_catalog_effects(self):
        selected = [item.data(Qt.UserRole) for item in self.effect_catalog_items.values()
                    if item.checkState() == Qt.Checked]
        if not selected:
            self.status.showMessage("Сначала отметь хотя бы один эффект")
            return
        for effect in selected:
            self.add_timeline_item(effect["name"], "Effects", self.effect_catalog_duration.value())
            item = self.timeline_list.currentItem()
            data = item.data(Qt.UserRole) or {}
            data.update({"effect_id": effect["id"], "intensity": self.effect_catalog_intensity.value(),
                         "color": effect["color"], "animation": self.effect_catalog_animation.currentText()})
            item.setData(Qt.UserRole, data)
        self.status.showMessage("Добавлено эффектов в сценарий: {}".format(len(selected)))
        if hasattr(self, "scenario_status"):
            self.scenario_status.setText("Добавлено эффектов: {}".format(len(selected)))

    def build_scenario_builder(self):
        """Simple ordered action cards; timeline data remains an internal playback format."""
        page = self.pages.get("Scenario")
        if not page:
            return
        page.body.addWidget(QLabel("Добавляй карточки действий. Они выполняются сверху вниз в виртуальной среде Malta."))
        page.body.addWidget(QLabel("Библиотека сценариев"))
        library = QGridLayout()
        presets = [
            ("Окно-предупреждение", "Messages", 5),
            ("Системное сообщение", "Messages", 6),
            ("Мем-уведомление", "Messages", 5),
            ("Имитация экрана блокировки", "Effects", 12),
            ("Синий экран — симуляция", "Effects", 8),
            ("Глитч-эффект", "Effects", 4),
            ("Мерцание экрана", "Effects", 4),
            ("Имитация обновления", "Effects", 15),
            ("Окно загрузки", "Frames", 10),
            ("Терминал — декорация", "Frames", 10),
            ("Открыть виртуальный блокнот", "Desktop", 8),
            ("Скрыть эффект / очистить сцену", "Effects", 2),
        ]
        for index, (label, track, duration) in enumerate(presets):
            btn = self.button("+ " + label, lambda checked=False, n=label, t=track, d=duration: self.add_scenario_card(n, t, d))
            library.addWidget(btn, index // 2, index % 2)
        page.body.addLayout(library)
        page.body.addWidget(QLabel("Мой сценарий — перетаскивай карточки для изменения порядка"))
        self.timeline_list.setMinimumHeight(220)
        self.timeline_list.setMaximumHeight(420)
        self.timeline_list.setDragDropMode(QListWidget.InternalMove)
        self.timeline_list.setDefaultDropAction(Qt.MoveAction)
        page.body.addWidget(self.timeline_list)
        controls = QHBoxLayout()
        self.scenario_duration = QSpinBox()
        self.scenario_duration.setRange(1, 3600)
        self.scenario_duration.setValue(5)
        self.scenario_duration.setSuffix(" сек.")
        controls.addWidget(QLabel("Длительность выбранного действия"))
        controls.addWidget(self.scenario_duration)
        controls.addWidget(self.button("Применить", self._apply_scenario_duration))
        page.body.addLayout(controls)
        actions = QHBoxLayout()
        actions.addWidget(self.button("↑ Выше", lambda: self.move_timeline_event(-1)))
        actions.addWidget(self.button("↓ Ниже", lambda: self.move_timeline_event(1)))
        actions.addWidget(self.button("Удалить", self.remove_timeline_event))
        page.body.addLayout(actions)
        playback = QHBoxLayout()
        playback.addWidget(self.button("▶ Запустить симуляцию", self.play_timeline))
        playback.addWidget(self.button("Ⅱ Пауза", self.pause_timeline))
        playback.addWidget(self.button("■ Стоп", self.stop_timeline))
        page.body.addLayout(playback)
        self.scenario_status = QLabel("Сценарий пока пуст. Выбери действие выше.")
        self.scenario_status.setObjectName("PageDescription")
        page.body.addWidget(self.scenario_status)
        page.body.addWidget(QLabel("Важно: все «винлокеры», мем-вирусы и системные экраны здесь являются только визуальными постановками. Они не блокируют настоящую Windows, ввод или доступ к файлам."))
        self.timeline_list.currentRowChanged.connect(self._sync_scenario_duration)
        self.timeline_list.model().rowsMoved.connect(lambda *args: self.refresh_timeline_labels())

    def add_scenario_card(self, name, track, duration):
        if name == "Скрыть эффект / очистить сцену":
            self.add_timeline_item(name, "Effects", duration)
        else:
            self.add_timeline_item(name, track, duration)
        if hasattr(self, "scenario_status"):
            self.scenario_status.setText("Добавлено: " + name + ". Карточку можно перетащить в другое место.")

    def _sync_scenario_duration(self, row):
        if row < 0 or not hasattr(self, "scenario_duration"):
            return
        data = self.timeline_list.item(row).data(Qt.UserRole) or {}
        self.scenario_duration.setValue(max(1, int(data.get("duration", 5))))

    def _apply_scenario_duration(self):
        row = self.timeline_list.currentRow()
        if row < 0:
            return
        item = self.timeline_list.item(row)
        data = item.data(Qt.UserRole) or {}
        data["duration"] = self.scenario_duration.value()
        item.setData(Qt.UserRole, data)
        self.refresh_timeline_labels()
        self.scenario_status.setText("Длительность действия обновлена.")

    def build_timeline(self):
        panel = QFrame()
        panel.setObjectName("TimelinePanel")
        panel.setMinimumHeight(145)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 6, 10, 7)
        top = QHBoxLayout()
        heading = QLabel("Timeline")
        heading.setObjectName("PanelHeading")
        top.addWidget(heading)
        top.addStretch()
        top.addWidget(self.button("+ Add event", lambda: self.add_event("New event")))
        layout.addLayout(top)
        self.timeline_list = QListWidget()
        self.timeline_undo_stack = [[]]
        self.timeline_redo_stack = []
        self.timeline_list.setMinimumHeight(48)
        self.timeline_list.setMaximumHeight(78)
        self.timeline_list.setSelectionMode(QListWidget.SingleSelection)
        self.timeline_list.currentRowChanged.connect(self.sync_timeline_controls)
        layout.addWidget(self.timeline_list)
        return panel

    def button(self, text, callback):
        button = QPushButton(text)
        button.clicked.connect(callback)
        return button

    def select_tool(self, name):
        aliases = {
            "Процесс": {"Процесс", "Process"},
            "Process": {"Процесс", "Process"},
            "Главная": {"Главная", "Dashboard"},
            "Dashboard": {"Главная", "Dashboard"},
            "Timeline": {"Конструктор", "Scenario", "Timeline"},
            "Scenario": {"Конструктор", "Scenario", "Timeline"},
            "Visual Effects": {"Visual Effects", "Визуальные эффекты", "Эффекты"},
            "Визуальные эффекты": {"Visual Effects", "Визуальные эффекты", "Эффекты"},
            "Emergency Stop": {"Emergency Stop", "Аварийное выключение"},
            "Аварийное выключение": {"Emergency Stop", "Аварийное выключение"},
        }
        candidates = aliases.get(name, {name})
        for i in range(self.nav.count()):
            label = self.nav.item(i).text().split("   ", 1)[-1]
            if label in candidates:
                self.nav.setCurrentRow(i)
                return True
        return False

    def change_page(self, index):
        if index < 0:
            return
        self.stack.setCurrentIndex(index)
        name = self.nav.item(index).text().split("   ", 1)[-1]
        self.selected_tool.setText(name)
        if hasattr(self, "status"):
            self.status.showMessage("Selected tool: " + name)

    def log(self, message):
        self.event_log.append(message)
        if hasattr(self, "event_list"):
            self.event_list.addItem(message)
        self.status.showMessage(message)

    def set_virtual_input_option(self, group, option, enabled):
        if self.desktop:
            self.desktop.set_input_option(group, option, enabled)
        self.log("{} / {}: {}".format(group, option, "включено" if enabled else "отключено"))

    def toggle_virtual_component(self, name, enabled):
        if self.desktop:
            self.desktop.set_component(name, enabled)
        self.log(name + ": " + ("enabled" if enabled else "disabled"))

    def apply_emergency_shortcut(self):
        sequence = self.emergency_key_edit.keySequence()
        if sequence.isEmpty():
            QMessageBox.warning(self, "Горячая клавиша", "Выберите комбинацию клавиш.")
            return
        self.emergency_shortcut.setKey(sequence)
        enabled = getattr(self, "emergency_hotkey_enabled", None)
        self.emergency_shortcut.setEnabled(enabled.isChecked() if enabled else True)
        if hasattr(self, "emergency_key_label"):
            state = "включена" if self.emergency_shortcut.isEnabled() else "отключена"
            self.emergency_key_label.setText("Текущая комбинация: " + sequence.toString(QKeySequence.PortableText) + " (" + state + ")")
        self.log("Комбинация аварийной остановки " + ("включена: " if self.emergency_shortcut.isEnabled() else "сохранена, но отключена: ") + sequence.toString(QKeySequence.PortableText))

    def toggle_emergency_shortcut(self, enabled):
        self.emergency_shortcut.setEnabled(bool(enabled))
        if hasattr(self, "emergency_key_edit"):
            self.emergency_key_edit.setEnabled(bool(enabled))
        if hasattr(self, "emergency_key_label"):
            sequence = self.emergency_shortcut.key().toString(QKeySequence.PortableText)
            self.emergency_key_label.setText("Текущая комбинация: " + sequence + (" (включена)" if enabled else " (отключена)"))
        if hasattr(self, "status"):
            self.status.showMessage("Горячая клавиша аварийной остановки " + ("включена" if enabled else "отключена"))

    def emergency_stop_simulation(self):
        """Stop only the contained prank simulation; never affect the host desktop."""
        self.stop_timeline()
        if self.desktop:
            self.desktop.reset()
            if hasattr(self, "frame_object_list"):
                self._refresh_frame_object_list()
        self.status.showMessage("🛑 Розыгрыш остановлен. Виртуальная сцена очищена.", 8000)
        self.log("Аварийная остановка: симуляция остановлена, виртуальная сцена сброшена")

    def reset_desktop(self):
        if self.desktop:
            self.stop_timeline()
            self.desktop.reset()
            self._refresh_frame_object_list()
            self.log("Virtual desktop reset")
        else:
            self.status.showMessage("Open the virtual desktop first")

    def choose_effect_color(self):
        color = QColorDialog.getColor(parent=self, title="Цвет визуального эффекта")
        if color.isValid():
            self.effect_color = color.name()
            self.effect_color_button.setText("Цвет: " + self.effect_color)

    def preview_selected_effect(self):
        if not self.desktop:
            self.select_tool("Процесс")
        effect = self.effect_choice.currentText()
        self.desktop.preview_effect(effect, self.effect_duration.value(), self.effect_intensity.value(),
                                    self.effect_color, self.effect_animation.currentText())
        self.log("Предпросмотр эффекта: " + effect)

    def add_selected_effect_to_timeline(self):
        effect = self.effect_choice.currentText()
        self.add_timeline_item(effect, "Effects", self.effect_duration.value())
        item = self.timeline_list.currentItem()
        data = item.data(Qt.UserRole) or {}
        data.update({"intensity": self.effect_intensity.value(), "color": self.effect_color,
                     "animation": self.effect_animation.currentText()})
        item.setData(Qt.UserRole, data)
        self.log("Параметры эффекта сохранены в событии таймлайна")

    def play_timeline(self):
        if self.timeline_list.count() == 0:
            self.status.showMessage("Сначала добавьте события в таймлайн")
            return
        if self.timeline_timer.isActive():
            return
        self.timeline_playing = True
        if self.timeline_remaining_ms > 0:
            self.play_audio()
            self.timeline_timer.start(self.timeline_remaining_ms)
            self.timeline_play_status.setText("Сценарий продолжается")
            return
        row = self.timeline_list.currentRow()
        if row < 0:
            row = 0
        self.timeline_list.setCurrentRow(row)
        self._run_timeline_event(row)

    def pause_timeline(self):
        self.pause_audio()
        if self.timeline_timer.isActive():
            self.timeline_remaining_ms = max(0, self.timeline_timer.remainingTime())
            self.timeline_timer.stop()
        self.timeline_playing = False
        if hasattr(self, "timeline_play_status"):
            self.timeline_play_status.setText("Сценарий на паузе")

    def stop_timeline(self):
        self.timeline_timer.stop()
        self.timeline_playing = False
        self.timeline_remaining_ms = 0
        if getattr(self, "audio_tracks", None):
            self.stop_audio()
        if self.desktop:
            self.desktop.stop_effect_preview()
            self.desktop.text_clip_timer.stop()
            self.desktop.hide_text_clip()
            for frame_obj in list(self.timeline_frame_objects):
                self._remove_timeline_frame_object(frame_obj)
        if hasattr(self, "timeline_play_status"):
            self.timeline_play_status.setText("Сценарий остановлен")
        self.status.showMessage("Воспроизведение сценария остановлено")

    def _run_timeline_event(self, row):
        if not self.timeline_playing or row < 0 or row >= self.timeline_list.count():
            self.stop_timeline()
            return
        item = self.timeline_list.item(row)
        data = item.data(Qt.UserRole) or {}
        name = data.get("name", "Event")
        track = data.get("track", "Effects")
        duration = max(1, int(data.get("duration", 5)))
        if not self.desktop:
            self.select_tool("Процесс")
        if track == "Effects":
            effect_aliases = {
                "Имитация экрана блокировки": "Desktop Warning",
                "Синий экран — симуляция": "Windows 10 Blue Screen (2015)",
                "Глитч-эффект": "Pixel Corruption",
                "Мерцание экрана": "Screen Flicker",
                "Имитация обновления": "Windows Update Screen (simulation)",
                "Скрыть эффект / очистить сцену": "Color Inversion",
            }
            effect_name = effect_aliases.get(name, name)
            self.desktop.preview_effect(effect_name, duration, int(data.get("intensity", 55)),
                                        data.get("color", "#397eae"), data.get("animation", "Pulse"))
        elif track == "Messages":
            if name in ("Окно-предупреждение", "Системное сообщение", "Мем-уведомление"):
                messages = {
                    "Окно-предупреждение": ("Внимание", "Это демонстрационное предупреждение внутри Malta.", "Warning"),
                    "Системное сообщение": ("Системное сообщение", "Виртуальная система работает в режиме симуляции.", "Information"),
                    "Мем-уведомление": ("ВАС ЗАМЕТИЛИ", "Это мем-уведомление. Оно существует только в виртуальной сцене.", "Information"),
                }
                title, message, kind = messages[name]
                self.desktop.show_simulated_message(title, message, kind)
            elif data.get("text_clip"):
                delay = max(0, int(data.get("start_time", 0)))
                clip_text = data.get("text", name)
                frame = data.get("frame", "Classic")
                clip_duration = max(1, int(data.get("clip_duration", duration)))
                style = {key: data[key] for key in ("font_family", "font_size", "text_color",
                         "background_color", "border_color", "border_width", "padding", "radius", "alignment", "bold", "italic") if key in data}
                QTimer.singleShot(delay * 1000, lambda t=clip_text, f=frame, d=clip_duration, st=style, r=row:
                                  self.desktop.show_text_clip(t, f, d, **st)
                                  if self.timeline_playing and self.timeline_list.currentRow() == r else None)
            else:
                self.desktop.show_simulated_message(name, "Событие из таймлайна Malta", "Information")
        elif track == "Frames":
            if name == "Окно загрузки":
                frame_text = "Подготовка виртуальной симуляции...\nПожалуйста, подождите"
            elif name == "Терминал — декорация":
                frame_text = "Malta Virtual Console\n> Simulation started\n> No host system changes"
            else:
                frame_text = data.get("frame_text", name)
            geometry = data.get("frame_geometry", [80, 80, 340, 120])
            style = data.get("frame_style", {})
            frame_text = locals().get("frame_text", data.get("frame_text", name))
            frame_obj = self.desktop.add_frame_object(frame_text, style, geometry)
            self.timeline_frame_objects.append(frame_obj)
            QTimer.singleShot(duration * 1000, lambda obj=frame_obj:
                              self._remove_timeline_frame_object(obj))
        elif track == "Desktop":
            self.desktop.open_app(name)
        elif track == "Audio":
            matching = [t for t in getattr(self, "audio_tracks", [])
                        if t["name"] in name or name.endswith(t["name"])]
            if matching:
                for track_data in matching:
                    track_data["player"].play()
            else:
                self.play_audio()
        self.timeline_remaining_ms = duration * 1000
        self.timeline_timer.start(self.timeline_remaining_ms)
        if hasattr(self, "timeline_play_status"):
            self.timeline_play_status.setText(
                "Событие {} из {}: {} ({} сек)".format(
                    row + 1, self.timeline_list.count(), name, duration))
        self.status.showMessage("Сценарий: " + name)

    def _advance_timeline(self):
        if not self.timeline_playing:
            return
        next_row = self.timeline_list.currentRow() + 1
        self.timeline_remaining_ms = 0
        if next_row >= self.timeline_list.count():
            self.stop_timeline()
            if hasattr(self, "timeline_play_status"):
                self.timeline_play_status.setText("Сценарий завершён")
            return
        self.timeline_list.setCurrentRow(next_row)
        self._run_timeline_event(next_row)

    def add_event(self, name):
        self.add_timeline_item(name, "Effects", 5)

    def _timeline_snapshot(self):
        snapshot = []
        for index in range(self.timeline_list.count()):
            data = self.timeline_list.item(index).data(Qt.UserRole) or {}
            snapshot.append({
                "name": data.get("name", "Event"),
                "track": data.get("track", "Effects"),
                "duration": int(data.get("duration", 5)),
                **{key: data[key] for key in ("text_clip", "text", "frame", "start_time", "clip_duration",
                   "font_family", "font_size", "text_color", "background_color", "border_color",
                   "border_width", "padding", "radius", "alignment", "bold", "italic", "intensity", "color", "animation", "frame_event", "frame_text", "frame_style", "frame_geometry")
                   if key in data},
            })
        return snapshot

    def _push_timeline_undo(self):
        self.timeline_undo_stack.append(self._timeline_snapshot())
        if len(self.timeline_undo_stack) > 51:
            self.timeline_undo_stack.pop(0)
        self.timeline_redo_stack.clear()

    def _restore_timeline_snapshot(self, snapshot):
        self.timeline_list.clear()
        for data in snapshot:
            self.add_timeline_item(
                data.get("name", "Event"),
                data.get("track", "Effects"),
                int(data.get("duration", 5)),
                record_undo=False)
            self.timeline_list.item(self.timeline_list.count() - 1).setData(Qt.UserRole, dict(data))
        self.refresh_timeline_labels()

    def undo_timeline(self):
        if not self.timeline_undo_stack:
            self.status.showMessage("Нет действий для отмены")
            return
        self.timeline_redo_stack.append(self._timeline_snapshot())
        snapshot = self.timeline_undo_stack.pop()
        self._restore_timeline_snapshot(snapshot)
        self.status.showMessage("Отменено последнее действие таймлайна")

    def redo_timeline(self):
        if not self.timeline_redo_stack:
            self.status.showMessage("Нет действий для повтора")
            return
        self.timeline_undo_stack.append(self._timeline_snapshot())
        snapshot = self.timeline_redo_stack.pop()
        self._restore_timeline_snapshot(snapshot)
        self.status.showMessage("Повторено действие таймлайна")

    def refresh_timeline_labels(self):
        elapsed = 0
        for index in range(self.timeline_list.count()):
            item = self.timeline_list.item(index)
            data = item.data(Qt.UserRole) or {}
            duration = max(1, int(data.get("duration", 5)))
            minutes, seconds = divmod(elapsed, 60)
            item.setText("{:02d}  |  {:02d}:{:02d}  |  {:<9} | {:>3}s | {}".format(
                index + 1, minutes, seconds, data.get("track", "Effects"),
                duration, data.get("name", "Event")))
            elapsed += duration

    def add_timeline_item(self, name, track, duration, record_undo=True):
        if record_undo:
            self._push_timeline_undo()
        index = self.timeline_list.count()
        item = QListWidgetItem("{:02d}  |  {:02d}:00  |  {:<9} | {:>3}s | {}".format(
            index + 1, index * 3, track, duration, name))
        item.setData(Qt.UserRole, {"name": name, "track": track, "duration": duration})
        self.timeline_list.addItem(item)
        self.timeline_list.setCurrentItem(item)
        self.refresh_timeline_labels()
        self.log("Timeline event added: " + name)

    def add_timeline_event(self):
        name, ok = QInputDialog.getText(self, "Add timeline event", "Event name:", text="New event")
        if not ok or not name.strip():
            return
        self.add_timeline_item(name.strip(), self.timeline_track.currentText(), self.timeline_duration.value())

    def sync_timeline_controls(self, row):
        if row < 0 or not hasattr(self, "timeline_track"):
            return
        item = self.timeline_list.item(row)
        data = item.data(Qt.UserRole) or {}
        self.timeline_track.setCurrentText(data.get("track", "Effects"))
        self.timeline_duration.setValue(int(data.get("duration", 5)))

    def update_timeline_event(self):
        row = self.timeline_list.currentRow()
        if row < 0:
            return
        self._push_timeline_undo()
        item = self.timeline_list.item(row)
        data = item.data(Qt.UserRole) or {}
        name = data.get("name", "Event")
        track = self.timeline_track.currentText()
        duration = self.timeline_duration.value()
        data.update({"name": name, "track": track, "duration": duration})
        item.setData(Qt.UserRole, data)
        item.setText("{:02d}  |  {:02d}:00  |  {:<9} | {:>3}s | {}".format(
            row + 1, row * 3, track, duration, name))
        self.refresh_timeline_labels()
        self.log("Timeline event updated: " + name)

    def remove_timeline_event(self):
        row = self.timeline_list.currentRow()
        if row < 0:
            return
        self._push_timeline_undo()
        item = self.timeline_list.takeItem(row)
        self.refresh_timeline_labels()
        self.log("Timeline event removed: " + item.text())

    def move_timeline_event(self, offset):
        row = self.timeline_list.currentRow()
        target = row + offset
        if row < 0 or target < 0 or target >= self.timeline_list.count():
            return
        self._push_timeline_undo()
        item = self.timeline_list.takeItem(row)
        self.timeline_list.insertItem(target, item)
        self.timeline_list.setCurrentRow(target)
        self.refresh_timeline_labels()
        self.log("Timeline event reordered")

    def _refresh_frame_object_list(self, select_index=None):
        if not hasattr(self, "frame_object_list"):
            return
        self.frame_object_list.blockSignals(True)
        self.frame_object_list.clear()
        if self.desktop:
            for index, obj in enumerate(self.desktop.frame_objects):
                self.frame_object_list.addItem("Frame {} — {}".format(index + 1, obj.text()[:28]))
        if select_index is not None and 0 <= select_index < self.frame_object_list.count():
            self.frame_object_list.setCurrentRow(select_index)
        self.frame_object_list.blockSignals(False)

    def on_frame_canvas_selection(self, obj):
        if not hasattr(self, "frame_object_list") or not self.desktop or obj not in self.desktop.frame_objects: return
        index=self.desktop.frame_objects.index(obj)
        self._refresh_frame_object_list(index)
        self.frame_object_text.setText(obj.text())
        g=obj.geometry()
        for c,v in ((self.frame_x,g.x()),(self.frame_y,g.y()),(self.frame_w,g.width()),(self.frame_h,g.height())):
            c.blockSignals(True); c.setValue(v); c.blockSignals(False)
        d=obj.style_data
        self.text_font.setCurrentFont(QFont(d.get("font_family","Segoe UI")))
        self.text_font_size.setValue(int(d.get("font_size",17)))
        self.text_color=d.get("text_color","#ffffff")
        self.text_background=d.get("background_color","")
        self.text_border_color=d.get("border_color","")
        self.text_border_width.setValue(int(d.get("border_width",3)))
        self.frame_padding.setValue(int(d.get("padding",12)))
        self.frame_radius.setValue(int(d.get("radius",0)))
        self.frame_alignment.setCurrentText(d.get("alignment","center"))
        self.frame_bold.setChecked(bool(d.get("bold",True)))
        self.frame_italic.setChecked(bool(d.get("italic",False)))

    def select_frame_from_list(self, row):
        if not self.desktop or row < 0 or row >= len(self.desktop.frame_objects): return
        self.desktop.select_frame_object(self.desktop.frame_objects[row])

    def update_frame_geometry(self):
        if not self.desktop or not self.desktop.selected_frame_object: return
        obj=self.desktop.selected_frame_object
        w=min(self.frame_w.value(),max(90,self.desktop.width()))
        h=min(self.frame_h.value(),max(48,self.desktop.height()))
        x=min(self.frame_x.value(),max(0,self.desktop.width()-w))
        y=min(self.frame_y.value(),max(0,self.desktop.height()-h))
        obj.setGeometry(x,y,w,h)
        self.on_frame_canvas_selection(obj)

    def duplicate_frame_object(self):
        if not self.desktop or not self.desktop.selected_frame_object: return
        obj=self.desktop.duplicate_frame_object()
        if obj: self._refresh_frame_object_list(self.desktop.frame_objects.index(obj))

    def change_frame_layer(self, direction):
        if not self.desktop or not self.desktop.selected_frame_object: return
        obj=self.desktop.selected_frame_object
        self.desktop.move_frame_object_layer(obj,direction)
        self._refresh_frame_object_list(self.desktop.frame_objects.index(obj))

    def _remove_timeline_frame_object(self, obj):
        if obj in self.timeline_frame_objects:
            self.timeline_frame_objects.remove(obj)
        if self.desktop and obj in self.desktop.frame_objects:
            self.desktop.remove_frame_object(obj)

    def add_frame_object_to_timeline(self):
        if not self.desktop or not self.desktop.selected_frame_object:
            self.status.showMessage("Сначала выберите рамку")
            return
        obj = self.desktop.selected_frame_object
        g = obj.geometry()
        name = "Frame: " + (obj.text().replace("\n", " ")[:28] or "Untitled")
        duration = self.timeline_duration.value() if hasattr(self, "timeline_duration") else 5
        self.add_timeline_item(name, "Frames", duration)
        item = self.timeline_list.currentItem()
        data = item.data(Qt.UserRole) or {}
        data.update({"frame_event": True, "frame_text": obj.text(),
                     "frame_style": dict(obj.style_data),
                     "frame_geometry": [g.x(), g.y(), g.width(), g.height()]})
        item.setData(Qt.UserRole, data)
        self.log("Рамка добавлена в Timeline как отдельное событие")

    def create_frame_preset(self):
        if not self.desktop:
            self.select_tool("Процесс")
        presets = {
            "Windows 7 Aero dialog": ("Malta — Application", {"font_family":"Segoe UI","font_size":14,"text_color":"#202020","background_color":"#e8f1f8","border_color":"#6b91ad","border_width":1,"padding":14,"radius":5,"alignment":"left","bold":False}, [110,90,420,190]),
            "Windows 10 notification": ("New notification", {"font_family":"Segoe UI","font_size":15,"text_color":"#ffffff","background_color":"#292929","border_color":"#555555","border_width":1,"padding":18,"radius":3,"alignment":"left","bold":True}, [150,80,390,130]),
            "Classic error dialog": ("Error\nThe operation could not be completed.", {"font_family":"Tahoma","font_size":12,"text_color":"#202020","background_color":"#eeeeee","border_color":"#777777","border_width":2,"padding":16,"radius":0,"alignment":"left","bold":False}, [120,100,380,150]),
            "Blue system screen": (":(\nYour PC ran into a problem.", {"font_family":"Segoe UI Light","font_size":24,"text_color":"#ffffff","background_color":"#0078d7","border_color":"#0078d7","border_width":0,"padding":28,"radius":0,"alignment":"left","bold":False}, [0,0,760,440]),
            "Terminal panel": ("C:\\> Malta simulation\nReady.", {"font_family":"Consolas","font_size":15,"text_color":"#8cff9b","background_color":"#101810","border_color":"#3c8a4b","border_width":1,"padding":14,"radius":0,"alignment":"left","bold":False}, [100,100,420,180]),
            "Warning banner": ("WARNING\nSimulated virtual desktop alert", {"font_family":"Arial","font_size":18,"text_color":"#332600","background_color":"#f3d36a","border_color":"#9b6d00","border_width":3,"padding":14,"radius":0,"alignment":"center","bold":True}, [90,90,500,120]),
            "Progress window": ("Installing updates...\n\n[==============      ] 70%", {"font_family":"Segoe UI","font_size":14,"text_color":"#202020","background_color":"#f4f4f4","border_color":"#777777","border_width":1,"padding":18,"radius":2,"alignment":"left","bold":False}, [130,100,420,170]),
            "Information panel": ("Information\nThe simulated operation completed.", {"font_family":"Tahoma","font_size":12,"text_color":"#202020","background_color":"#f0f0f0","border_color":"#777777","border_width":1,"padding":16,"radius":0,"alignment":"left","bold":False}, [140,110,380,145]),
            "Security notice": ("Malta Simulation\n\nThis is a contained demonstration.", {"font_family":"Segoe UI","font_size":13,"text_color":"#202020","background_color":"#f4f4f4","border_color":"#6b91ad","border_width":1,"padding":18,"radius":3,"alignment":"left","bold":False}, [150,110,390,150]),
            "Critical alert": ("CRITICAL ALERT\n\nA simulated event requires attention.", {"font_family":"Tahoma","font_size":14,"text_color":"#ffffff","background_color":"#9e2525","border_color":"#651717","border_width":2,"padding":18,"radius":0,"alignment":"center","bold":True}, [120,100,430,160]),
            "Loading panel": ("Please wait...\n\nLoading virtual components", {"font_family":"Segoe UI","font_size":14,"text_color":"#202020","background_color":"#f2f2f2","border_color":"#8a8a8a","border_width":1,"padding":18,"radius":2,"alignment":"left","bold":False}, [140,120,400,150]),
            "Update complete": ("Updates completed\n\nThe virtual simulation is ready.", {"font_family":"Segoe UI","font_size":14,"text_color":"#ffffff","background_color":"#0078d7","border_color":"#005a9e","border_width":1,"padding":22,"radius":0,"alignment":"center","bold":False}, [130,100,440,170]),
            "Warning notification": ("Warning\n\nA virtual desktop event has occurred.", {"font_family":"Segoe UI","font_size":13,"text_color":"#332600","background_color":"#fff1c2","border_color":"#c89b35","border_width":1,"padding":16,"radius":3,"alignment":"left","bold":True}, [170,70,370,125]),
            "Progress complete": ("Operation complete\n\n[####################] 100%", {"font_family":"Consolas","font_size":13,"text_color":"#173b21","background_color":"#e9f6ec","border_color":"#6a9c75","border_width":1,"padding":16,"radius":2,"alignment":"left","bold":False}, [140,130,420,150]),
        }
        name=self.frame_preset.currentText()
        text,style,geometry=presets[name]
        obj=self.desktop.add_frame_object(text,style,geometry)
        self._refresh_frame_object_list(self.desktop.frame_objects.index(obj))
        self.frame_object_text.setText(obj.text())
        self.log("Добавлен шаблон рамки: "+name)

    def create_frame_object(self):
        if not self.desktop:
            self.select_tool("Процесс")
        text = self.frame_object_text.text().strip() or "Новая рамка"
        obj = self.desktop.add_frame_object(text, self._text_clip_style())
        self._refresh_frame_object_list(self.desktop.frame_objects.index(obj))
        self.frame_object_text.setText(obj.text())
        self.log("Создан объект рамки на виртуальном рабочем столе")

    def apply_frame_object(self):
        if not self.desktop or not self.desktop.selected_frame_object:
            self.status.showMessage("Сначала выберите рамку на виртуальном экране")
            return
        obj = self.desktop.selected_frame_object
        text = self.frame_object_text.text().strip()
        if text:
            obj.setText(text)
        obj.style_data = self._text_clip_style()
        obj.apply_style(selected=True)
        self.update_frame_geometry()
        index = self.desktop.frame_objects.index(obj)
        self._refresh_frame_object_list(index)
        self.log("Изменены текст и оформление выбранной рамки")

    def delete_frame_object(self):
        if not self.desktop or not self.desktop.selected_frame_object:
            self.status.showMessage("Нет выбранной рамки")
            return
        self.desktop.remove_frame_object(self.desktop.selected_frame_object)
        self._refresh_frame_object_list(
            len(self.desktop.frame_objects) - 1 if self.desktop.frame_objects else None)
        self.frame_object_text.clear()
        self.log("Объект рамки удалён")

    def choose_text_color(self, target):
        current = {"text": self.text_color, "background": self.text_background or "#202020",
                   "border": self.text_border_color or "#777777"}[target]
        color = QColorDialog.getColor(QColor(current), self, "Выберите цвет")
        if not color.isValid():
            return
        value = color.name()
        if target == "text":
            self.text_color = value
            self.text_color_button.setStyleSheet("background: %s; color: white;" % value)
        elif target == "background":
            self.text_background = value
            self.text_bg_button.setStyleSheet("background: %s; color: white;" % value)
        else:
            self.text_border_color = value
            self.text_border_button.setStyleSheet("background: %s; color: white;" % value)

    def _text_clip_style(self):
        return {
            "font_family": self.text_font.currentFont().family(),
            "font_size": self.text_font_size.value(),
            "text_color": self.text_color,
            "background_color": self.text_background,
            "border_color": self.text_border_color,
            "border_width": self.text_border_width.value(),
            "padding": self.frame_padding.value(),
            "radius": self.frame_radius.value(),
            "alignment": self.frame_alignment.currentText(),
            "bold": self.frame_bold.isChecked(),
            "italic": self.frame_italic.isChecked(),
        }

    def preview_text_clip(self):
        text = self.msg_text.toPlainText().strip()
        if not text:
            self.status.showMessage("Сначала введите текст вставки")
            return
        if not self.desktop:
            self.select_tool("Процесс")
        self.desktop.show_text_clip(text, self.text_frame.currentText(), self.text_duration.value(), **self._text_clip_style())
        self.log("Предпросмотр текстовой рамки: " + self.text_frame.currentText())

    def add_text_clip_to_timeline(self):
        text = self.msg_text.toPlainText().strip()
        if not text:
            self.status.showMessage("Сначала введите текст вставки")
            return
        delay = self.text_start.value()
        duration = self.text_duration.value()
        label = text.replace("\\n", " ")[:36]
        self.add_timeline_item("Текст: " + label, "Messages", delay + duration)
        item = self.timeline_list.currentItem()
        data = item.data(Qt.UserRole) or {}
        data.update({"text_clip": True, "text": text, "frame": self.text_frame.currentText(),
                     "start_time": delay, "clip_duration": duration, **self._text_clip_style()})
        item.setData(Qt.UserRole, data)
        self.log("Текстовый клип добавлен: появление через {} сек., показ {} сек.".format(delay, duration))

    def preview_message(self):
        title = self.msg_title.text().strip() or "Malta message"
        message = self.msg_text.toPlainText()
        kind = self.msg_type.currentText()
        if not self.desktop:
            self.select_tool("Процесс")
        self.desktop.show_simulated_message(title, message, kind)
        self.log("Virtual message previewed: " + title)

    def _selected_audio_index(self):
        return self.audio_list.currentRow() if hasattr(self, "audio_list") else -1

    def _selected_audio_player(self):
        index = self._selected_audio_index()
        if 0 <= index < len(self.audio_tracks):
            return self.audio_tracks[index]["player"]
        return None

    def _refresh_audio_labels(self):
        if not hasattr(self, "audio_list"):
            return
        current = self.audio_list.currentRow()
        self.audio_list.blockSignals(True)
        self.audio_list.clear()
        for index, track in enumerate(self.audio_tracks):
            flags = []
            if self.audio_track_muted[index]:
                flags.append("MUTE")
            if self.audio_solo_index == index:
                flags.append("SOLO")
            suffix = "  [" + ", ".join(flags) + "]" if flags else ""
            item = QListWidgetItem(track["name"] + suffix)
            item.setToolTip(track["path"])
            self.audio_list.addItem(item)
        if self.audio_tracks:
            self.audio_list.setCurrentRow(max(0, min(current, len(self.audio_tracks) - 1)))
        self.audio_list.blockSignals(False)
        self._sync_audio_track_controls()

    def _sync_audio_track_controls(self):
        index = self._selected_audio_index()
        valid = 0 <= index < len(self.audio_tracks)
        for control in (self.volume, self.audio_mute, self.audio_solo,
                        self.audio_trim_start, self.audio_trim_end,
                        self.audio_fade_in, self.audio_fade_out):
            control.setEnabled(valid)
        if not valid:
            self.audio_position.setRange(0, 0)
            self.audio_time.setText("00:00 / 00:00")
            return
        self.volume.blockSignals(True)
        self.volume.setValue(self.audio_track_volumes[index])
        self.volume.blockSignals(False)
        self.audio_mute.blockSignals(True)
        self.audio_mute.setChecked(self.audio_track_muted[index])
        self.audio_mute.blockSignals(False)
        self.audio_solo.blockSignals(True)
        self.audio_solo.setChecked(self.audio_solo_index == index)
        self.audio_solo.blockSignals(False)
        track = self.audio_tracks[index]
        for control, key in ((self.audio_trim_start, "clip_start"),
                             (self.audio_trim_end, "clip_end"),
                             (self.audio_fade_in, "fade_in"),
                             (self.audio_fade_out, "fade_out")):
            control.blockSignals(True)
            value = track.get(key, 0)
            control.setValue(int(value / 1000) if key.startswith("clip_") else int(value))
            control.blockSignals(False)
        player = track["player"]
        self.audio_position.setRange(0, max(0, player.duration()))
        self.audio_position.setValue(player.position())
        self.audio_time.setText("{} / {}".format(
            self.format_time(player.position()), self.format_time(player.duration())))
        self.audio_player = player
        self.audio_output = self.audio_tracks[index]["output"]

    def _apply_audio_mix(self):
        master = self.master_volume.value() / 100.0 if hasattr(self, "master_volume") else 0.8
        for index, track in enumerate(getattr(self, "audio_tracks", [])):
            muted = self.audio_track_muted[index]
            if self.audio_solo_index >= 0 and index != self.audio_solo_index:
                muted = True
            base = 0.0 if muted else (self.audio_track_volumes[index] / 100.0) * master
            player = track["player"]
            position = player.position()
            duration = player.duration()
            clip_start = max(0, track.get("clip_start", 0))
            clip_end = track.get("clip_end", 0) or duration
            gain = 1.0
            fade_in = max(0, track.get("fade_in", 0)) * 1000
            fade_out = max(0, track.get("fade_out", 0)) * 1000
            if fade_in and position < clip_start + fade_in:
                gain = min(gain, max(0.0, (position - clip_start) / fade_in))
            if fade_out and clip_end > 0 and position > clip_end - fade_out:
                gain = min(gain, max(0.0, (clip_end - position) / fade_out))
            track["output"].setVolume(max(0.0, min(1.0, base * gain)))

    def import_audio(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Добавить аудиофайлы", "",
            "Аудио (*.mp3 *.wav *.ogg *.flac *.m4a *.aac *.wma)")
        if paths:
            self._add_audio_paths(paths, add_timeline=True)

    def _add_audio_paths(self, paths, volumes=None, muted=None, add_timeline=False):
        added = 0
        for path in paths:
            if not os.path.isfile(path):
                self.log("Аудиофайл не найден: " + path)
                continue
            name = os.path.basename(path)
            output = QAudioOutput(self)
            player = QMediaPlayer(self)
            player.setAudioOutput(output)
            player.setSource(QUrl.fromLocalFile(path))
            player.setPlaybackRate(self.speed.value() / 100.0)
            player.positionChanged.connect(
                lambda position, p=player: self.update_audio_position(position)
                if p is self._selected_audio_player() else None)
            player.durationChanged.connect(
                lambda duration, p=player: self.update_audio_duration(duration)
                if p is self._selected_audio_player() else None)
            player.errorOccurred.connect(
                lambda error, message, n=name: self.status.showMessage(
                    "Ошибка аудио «{}»: {}".format(n, message)))
            player.mediaStatusChanged.connect(
                lambda status, p=player: self._handle_audio_status(p, status))
            player.positionChanged.connect(
                lambda position, p=player: self._enforce_audio_clip(p, position))
            player.playbackStateChanged.connect(self._audio_playback_state_changed)
            saved = getattr(self, "_audio_restore_settings", [])
            saved_track = next((entry for entry in saved if entry.get("path") == path), {})
            self.audio_tracks.append({
                "name": name, "path": path, "player": player, "output": output,
                "clip_start": int(saved_track.get("clip_start", 0)),
                "clip_end": int(saved_track.get("clip_end", 0)),
                "fade_in": int(saved_track.get("fade_in", 0)),
                "fade_out": int(saved_track.get("fade_out", 0)),
            })
            index = len(self.audio_tracks) - 1
            self.audio_track_volumes.append(
                int(saved_track.get("volume", volumes[index] if volumes and index < len(volumes) else 100)))
            self.audio_track_muted.append(
                bool(saved_track.get("muted", muted[index] if muted and index < len(muted) else False)))
            if add_timeline:
                self.add_timeline_item("Audio: " + name, "Audio", 10)
            added += 1
        self._refresh_audio_labels()
        if self.audio_tracks:
            self.audio_list.setCurrentRow(max(0, len(self.audio_tracks) - added))
        self._apply_audio_mix()
        if added:
            self.log("Добавлено аудиодорожек: {}".format(added))

    def _clear_audio_tracks(self):
        for track in self.audio_tracks:
            track["player"].stop()
            track["player"].deleteLater()
            track["output"].deleteLater()
        self.audio_tracks.clear()
        self.audio_track_volumes.clear()
        self.audio_track_muted.clear()
        self.audio_solo_index = -1
        if hasattr(self, "audio_fx_timer"):
            self.audio_fx_timer.stop()
        self.audio_list.clear()
        self.audio_player = None
        self.audio_output = None
        self._sync_audio_track_controls()

    def _handle_audio_status(self, player, media_status):
        if media_status == QMediaPlayer.EndOfMedia and self.audio_loop.isChecked():
            track = self._audio_track_for_player(player)
            player.setPosition(track.get("clip_start", 0) if track else 0)
            player.play()

    def _audio_track_for_player(self, player):
        return next((track for track in self.audio_tracks if track["player"] is player), None)

    def _audio_playback_state_changed(self, state):
        if not hasattr(self, "audio_fx_timer"):
            return
        if any(track["player"].playbackState() == QMediaPlayer.PlayingState for track in self.audio_tracks):
            if not self.audio_fx_timer.isActive():
                self.audio_fx_timer.start()
        elif self.audio_fx_timer.isActive():
            self.audio_fx_timer.stop()
        self._apply_audio_mix()

    def _update_audio_effects(self):
        self._apply_audio_mix()
        if not any(track["player"].playbackState() == QMediaPlayer.PlayingState for track in self.audio_tracks):
            self.audio_fx_timer.stop()

    def _enforce_audio_clip(self, player, position):
        track = self._audio_track_for_player(player)
        if not track:
            return
        clip_end = track.get("clip_end", 0) or player.duration()
        clip_start = track.get("clip_start", 0)
        if clip_end > 0 and position >= clip_end:
            if self.audio_loop.isChecked() and player.playbackState() == QMediaPlayer.PlayingState:
                player.setPosition(clip_start)
            else:
                player.pause()
                player.setPosition(clip_end)
        if player is self._selected_audio_player():
            self._apply_audio_mix()

    def set_audio_clip_bound(self, bound, seconds):
        index = self._selected_audio_index()
        if not 0 <= index < len(self.audio_tracks):
            return
        track = self.audio_tracks[index]
        value = max(0, int(seconds) * 1000)
        if bound == "start":
            track["clip_start"] = value
            if track["clip_end"] and track["clip_end"] <= value:
                track["clip_end"] = 0
                self.audio_trim_end.blockSignals(True)
                self.audio_trim_end.setValue(0)
                self.audio_trim_end.blockSignals(False)
        else:
            if value and value <= track["clip_start"]:
                self.status.showMessage("Конец фрагмента должен быть позже начала")
                self.audio_trim_end.blockSignals(True)
                self.audio_trim_end.setValue(0)
                self.audio_trim_end.blockSignals(False)
                return
            track["clip_end"] = value
        self._apply_audio_mix()

    def set_audio_fade(self, direction, seconds):
        index = self._selected_audio_index()
        if not 0 <= index < len(self.audio_tracks):
            return
        self.audio_tracks[index]["fade_" + direction] = max(0, int(seconds))
        self._apply_audio_mix()

    def select_audio_track(self, row):
        if row < 0 or row >= len(self.audio_tracks):
            self.audio_player = None
            self.audio_output = None
            self._sync_audio_track_controls()
            return
        self.audio_player = self.audio_tracks[row]["player"]
        self.audio_output = self.audio_tracks[row]["output"]
        self._sync_audio_track_controls()

    def play_audio(self):
        if not self.audio_tracks:
            self.status.showMessage("Сначала добавьте аудиофайл")
            return
        for track in self.audio_tracks:
            player = track["player"]
            start = max(0, track.get("clip_start", 0))
            end = track.get("clip_end", 0)
            if player.position() < start or (end and player.position() >= end):
                player.setPosition(start)
            if player.playbackState() != QMediaPlayer.PlayingState:
                player.play()
        self.status.showMessage("Воспроизведение аудиомикса")

    def pause_audio(self):
        for track in self.audio_tracks:
            track["player"].pause()

    def stop_audio(self):
        for track in self.audio_tracks:
            track["player"].stop()
            track["player"].setPosition(track.get("clip_start", 0))
        if hasattr(self, "audio_fx_timer"):
            self.audio_fx_timer.stop()
        self._sync_audio_track_controls()

    def remove_audio_track(self):
        index = self._selected_audio_index()
        if index < 0 or index >= len(self.audio_tracks):
            return
        track = self.audio_tracks.pop(index)
        track["player"].stop()
        track["player"].deleteLater()
        track["output"].deleteLater()
        self.audio_track_volumes.pop(index)
        self.audio_track_muted.pop(index)
        if self.audio_solo_index == index:
            self.audio_solo_index = -1
        elif self.audio_solo_index > index:
            self.audio_solo_index -= 1
        self._refresh_audio_labels()
        self._apply_audio_mix()
        self.log("Аудиодорожка удалена")

    def move_audio_track(self, offset):
        index = self._selected_audio_index()
        target = index + offset
        if index < 0 or target < 0 or target >= len(self.audio_tracks):
            return
        for collection in (self.audio_tracks, self.audio_track_volumes, self.audio_track_muted):
            collection[index], collection[target] = collection[target], collection[index]
        if self.audio_solo_index == index:
            self.audio_solo_index = target
        elif self.audio_solo_index == target:
            self.audio_solo_index = index
        self._refresh_audio_labels()
        self.audio_list.setCurrentRow(target)
        self._apply_audio_mix()

    def set_selected_mute(self, muted):
        index = self._selected_audio_index()
        if 0 <= index < len(self.audio_track_muted):
            self.audio_track_muted[index] = bool(muted)
            self._refresh_audio_labels()
            self._apply_audio_mix()

    def set_selected_solo(self, solo):
        index = self._selected_audio_index()
        if index < 0:
            return
        self.audio_solo_index = index if solo else -1
        self._refresh_audio_labels()
        self._apply_audio_mix()

    def set_audio_volume(self, value):
        index = self._selected_audio_index()
        if 0 <= index < len(self.audio_track_volumes):
            self.audio_track_volumes[index] = value
            self._apply_audio_mix()

    def set_master_audio_volume(self, value):
        self._apply_audio_mix()

    def set_audio_speed(self, value):
        rate = value / 100.0
        for track in getattr(self, "audio_tracks", []):
            track["player"].setPlaybackRate(rate)
        if hasattr(self, "speed_label"):
            self.speed_label.setText("Скорость: {:.2f}×".format(rate))

    def seek_audio(self, position):
        player = self._selected_audio_player()
        if player:
            player.setPosition(position)

    def update_audio_position(self, position):
        player = self._selected_audio_player()
        if not player:
            return
        if not self.audio_position.isSliderDown():
            self.audio_position.setValue(position)
        self.audio_time.setText("{} / {}".format(
            self.format_time(position), self.format_time(player.duration())))

    def update_audio_duration(self, duration):
        player = self._selected_audio_player()
        if not player:
            return
        self.audio_position.setRange(0, max(0, duration))
        self.audio_time.setText("{} / {}".format(
            self.format_time(player.position()), self.format_time(duration)))

    @staticmethod
    def format_time(milliseconds):
        seconds = max(0, int(milliseconds / 1000))
        return "{:02d}:{:02d}".format(seconds // 60, seconds % 60)

    def change_language(self, language):
        russian = language == "Русский"
        ru = ["Главная", "Процесс", "Сообщения", "Окна", "Мышь", "Клавиатура",
              "Панель задач и Пуск", "Аудио", "Визуальные эффекты", "Конструктор",
              "Обучение", "Файлы проекта", "Журнал событий", "Настройки", "Аварийное выключение"]
        en = ["Dashboard", "Process", "Messages", "Windows", "Mouse", "Keyboard",
              "Taskbar & Start", "Audio", "Visual Effects", "Scenario Builder",
              "Learning", "Virtual Files", "Event Log", "Settings", "Emergency Stop"]
        descriptions_ru = [
            "Обзор рабочего пространства и недавних действий.",
            "Изолированное виртуальное окружение внутри Malta.",
            "Создание макетов сообщений и диалоговых окон.",
            "Создание и просмотр виртуальных окон приложений.",
            "Настройка мыши внутри виртуального окружения.",
            "Настройка виртуальной клавиатуры.",
            "Управление виртуальной панелью задач и меню Пуск.",
            "Импорт и воспроизведение собственных аудиодорожек.",
            "Добавление визуальных эффектов в симуляцию.",
            "Сборка сценария из карточек действий без дорожек.",
            "Уроки по созданию безопасных симуляций.",
            "Управление файлами проекта.",
            "Просмотр журнала действий.",
            "Настройки Kran Generator.",
            "Остановка розыгрыша локальной комбинацией клавиш."
        ]
        descriptions_en = [
            "Workspace overview and recent project activity.",
            "Isolated virtual environment inside Malta.",
            "Design simulated messages and dialog windows.",
            "Create and preview virtual application windows.",
            "Configure mouse behaviour inside the virtual desktop.",
            "Configure virtual keyboard behaviour.",
            "Control the simulated taskbar, Start menu and desktop items.",
            "Import and play your own audio tracks.",
            "Add visual effects to the contained simulation.",
            "Arrange events, tracks and durations.",
            "Guided lessons for safe virtual simulations.",
            "Manage project-owned virtual files.",
            "Review actions performed in the virtual environment.",
            "Configure Kran Generator workspace preferences.",
            "Stop the prank using an app-local keyboard shortcut."
        ]
        for index, label in enumerate(ru if russian else en):
            if index < self.nav.count():
                glyph = self.nav.item(index).text().split("   ", 1)[0]
                self.nav.item(index).setText(glyph + "   " + label)
                page = self.stack.widget(index)
                if page and page.layout():
                    heading = page.layout().itemAt(0).widget()
                    description = page.layout().itemAt(1).widget()
                    if heading:
                        heading.setText(label)
                    if description:
                        description.setText((descriptions_ru if russian else descriptions_en)[index])
        self.setWindowTitle("Kran Generator — конструктор розыгрышей" if russian else "Kran Generator")
        self.status.showMessage("Язык интерфейса: Русский" if russian else "Interface language: English")

    def create_virtual_file(self):
        name, ok = QInputDialog.getText(self, "Новый виртуальный файл", "Имя файла:")
        if ok and name.strip():
            self.virtual_file_list.addItem(name.strip())
            self.log("Создан виртуальный файл: " + name.strip())

    def rename_virtual_file(self):
        item = self.virtual_file_list.currentItem()
        if not item:
            return
        name, ok = QInputDialog.getText(
            self, "Переименовать файл", "Новое имя:", text=item.text())
        if ok and name.strip():
            old_name = item.text()
            item.setText(name.strip())
            self.log("Виртуальный файл переименован: {} → {}".format(old_name, name.strip()))

    def delete_virtual_file(self):
        row = self.virtual_file_list.currentRow()
        if row < 0:
            return
        item = self.virtual_file_list.takeItem(row)
        self.log("Удалён виртуальный файл: " + item.text())

    def project_action(self, action):
        self.menu_action(action)

    def clear_log(self):
        self.event_log.clear()
        if hasattr(self, "event_list"):
            self.event_list.clear()
        self.status.showMessage("Event log cleared")

    def menu_action(self, action):
        if action == "Undo":
            self.undo_timeline()
        elif action == "Redo":
            self.redo_timeline()
        elif action == "Reset Layout":
            self.findChild(QSplitter).setSizes([190, 700, 240])
            self.status.showMessage("Раскладка восстановлена")
        elif action == "Exit":
            self.close()
        elif action == "About Malta":
            QMessageBox.about(self, "About Malta", "Malta Visual Simulation Studio\\nVersion " + APP_VERSION)
        elif action == "Open Virtual Desktop":
            self.select_tool("Процесс")
        elif action == "Emergency Reset":
            self.reset_desktop()
        elif action == "Clear Event Log":
            self.clear_log()
        elif action == "New Project":
            name, ok = QInputDialog.getText(self, "New project", "Project name:", text="Untitled project")
            if ok and name.strip():
                self.stop_timeline()
                self.timeline_list.clear()
                self._clear_audio_tracks()
                self.virtual_file_list.clear()
                self.event_log.clear()
                if hasattr(self, "event_list"):
                    self.event_list.clear()
                if self.desktop:
                    self.desktop.reset()
                self._refresh_frame_object_list()
                self.project_name = name.strip()[:120]
                self.project_label.setText(self.project_name)
                self.timeline_undo_stack = [[]]
                self.timeline_redo_stack.clear()
                self.status.showMessage("Created project: " + self.project_name)
        elif action == "Save Project":
            self.save_project()
        elif action == "Open Project":
            self.open_project()

    def save_project(self):
        import json
        path, _ = QFileDialog.getSaveFileName(self, "Save Malta project", self.project_name + ".vlp", "Malta Project (*.vlp)")
        if not path:
            return
        desktop_state = {}
        if self.desktop:
            desktop_state = {
                "input_settings": {group: dict(options) for group, options in self.desktop.input_settings.items()},
                "taskbar_enabled": self.desktop.taskbar_enabled,
                "start_enabled": self.desktop.start_enabled,
                "task_manager_enabled": self.desktop.task_manager_enabled,
                "icons_enabled": self.desktop.icons_enabled,
            }
        data = {
            "app": APP_NAME,
            "version": APP_VERSION,
            "project": self.project_name,
            "timeline": [{"text": self.timeline_list.item(i).text(),
                          "data": self.timeline_list.item(i).data(Qt.UserRole) or {}}
                         for i in range(self.timeline_list.count())],
            "events": self.event_log,
            "frame_objects": self.desktop.export_frame_objects() if self.desktop else [],
            "desktop_state": desktop_state,
            "virtual_files": [self.virtual_file_list.item(i).text() for i in range(self.virtual_file_list.count())],
            "audio": {
                "tracks": [{"path": track["path"], "volume": self.audio_track_volumes[i],
                            "muted": self.audio_track_muted[i],
                            "clip_start": track.get("clip_start", 0),
                            "clip_end": track.get("clip_end", 0),
                            "fade_in": track.get("fade_in", 0),
                            "fade_out": track.get("fade_out", 0)}
                           for i, track in enumerate(self.audio_tracks)],
                "solo": self.audio_solo_index,
                "master_volume": self.master_volume.value(),
                "speed": self.speed.value(),
                "loop": self.audio_loop.isChecked(),
            },
        }
        try:
            temporary_path = path + ".tmp"
            with open(temporary_path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            os.replace(temporary_path, path)
            self.status.showMessage("Project saved: " + path)
        except (OSError, TypeError, ValueError) as exc:
            try:
                if os.path.exists(path + ".tmp"):
                    os.remove(path + ".tmp")
            except OSError:
                pass
            QMessageBox.critical(self, "Save error", str(exc))

    def open_project(self):
        import json
        path, _ = QFileDialog.getOpenFileName(self, "Open Malta project", "", "Malta Project (*.vlp)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, dict) or data.get("app") not in (None, APP_NAME):
                raise ValueError("Это не поддерживаемый проект Malta (.vlp).")
            timeline_data = data.get("timeline", [])
            frame_data = data.get("frame_objects", [])
            desktop_data = data.get("desktop_state", {})
            virtual_file_data = data.get("virtual_files", [])
            event_data = data.get("events", [])
            audio_data = data.get("audio", {})
            if not isinstance(timeline_data, list):
                raise ValueError("Повреждён проект: список Timeline имеет неверный формат.")
            if not isinstance(frame_data, list):
                raise ValueError("Повреждён проект: список рамок имеет неверный формат.")
            if not isinstance(desktop_data, dict):
                raise ValueError("Повреждён проект: настройки рабочего стола имеют неверный формат.")
            if not isinstance(virtual_file_data, list) or not isinstance(event_data, list):
                raise ValueError("Повреждён проект: файлы или журнал имеют неверный формат.")
            if not isinstance(audio_data, dict) or not isinstance(audio_data.get("tracks", []), list):
                raise ValueError("Повреждён проект: аудиодорожки имеют неверный формат.")
            for entry in timeline_data:
                if isinstance(entry, dict) and not isinstance(entry.get("data", {}), dict):
                    raise ValueError("Повреждён проект: данные события Timeline повреждены.")
            self.project_name = str(data.get("project", "Imported project"))[:120]
            self.virtual_file_list.clear()
            saved_virtual_files = virtual_file_data
            if isinstance(saved_virtual_files, list):
                self.virtual_file_list.addItems([str(entry)[:240] for entry in saved_virtual_files])
            self.project_label.setText(self.project_name)
            if self.desktop:
                self.desktop.restore_frame_objects(frame_data)
                state = data.get("desktop_state", {})
                if isinstance(state, dict):
                    saved_inputs = state.get("input_settings", {})
                    if isinstance(saved_inputs, dict):
                        for group, options in saved_inputs.items():
                            if group in self.desktop.input_settings and isinstance(options, dict):
                                for option, enabled in options.items():
                                    if option in self.desktop.input_settings[group]:
                                        self.desktop.set_input_option(group, option, bool(enabled))
                    for component, key in (("Taskbar", "taskbar_enabled"), ("Start menu", "start_enabled"),
                                           ("Task Manager", "task_manager_enabled"), ("Desktop icons", "icons_enabled")):
                        if key in state:
                            self.desktop.set_component(component, bool(state[key]))
                self._refresh_frame_object_list(
                    len(self.desktop.frame_objects) - 1 if self.desktop.frame_objects else None)
            self.timeline_list.clear()
            for entry in data.get("timeline", []):
                if isinstance(entry, dict):
                    item = QListWidgetItem(str(entry.get("text", "Timeline event")))
                    item.setData(Qt.UserRole, entry.get("data", {}))
                    self.timeline_list.addItem(item)
                else:
                    self.timeline_list.addItem(str(entry))
            saved_events = event_data
            self.event_log = [str(entry) for entry in saved_events] if isinstance(saved_events, list) else []
            if hasattr(self, "event_list"):
                self.event_list.clear()
                self.event_list.addItems(self.event_log)
            self._clear_audio_tracks()
            saved_tracks = audio_data.get("tracks", [])
            paths = [entry.get("path", "") for entry in saved_tracks if isinstance(entry, dict)]
            volumes = [entry.get("volume", 100) for entry in saved_tracks if isinstance(entry, dict)]
            muted = [entry.get("muted", False) for entry in saved_tracks if isinstance(entry, dict)]
            self._audio_restore_settings = [entry for entry in saved_tracks if isinstance(entry, dict)]
            self._add_audio_paths(paths, volumes, muted, add_timeline=False)
            self._audio_restore_settings = []
            self.audio_solo_index = int(audio_data.get("solo", -1))
            if self.audio_solo_index >= len(self.audio_tracks):
                self.audio_solo_index = -1
            self.master_volume.setValue(int(audio_data.get("master_volume", 80)))
            self.speed.setValue(int(audio_data.get("speed", 100)))
            self.audio_loop.setChecked(bool(audio_data.get("loop", False)))
            self._refresh_audio_labels()
            self._apply_audio_mix()
            self.refresh_timeline_labels()
            self.timeline_undo_stack = [self._timeline_snapshot()]
            self.timeline_redo_stack.clear()
            self.status.showMessage("Project opened: " + path)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            QMessageBox.critical(self, "Open error", str(exc))

    def apply_style(self):
        self.setStyleSheet("""
            QWidget { font-family: 'Segoe UI'; font-size: 10pt; color: #202020; }
            #PageScroll { background: transparent; }
            #WelcomeHeading { font-size: 17pt; font-weight: 600; color: #244e6d; padding: 8px 0; }
            #TitleBar { background: #dce8f2; border-bottom: 1px solid #aebdca; min-height: 34px; max-height: 34px; }
            #AppMark { background: #397eae; color: white; font-weight: bold; border: 1px solid #245b88; }
            #WindowTitle { color: #263746; }
            #WindowButton, #CloseButton { background: transparent; border: none; color: #263746; }
            #WindowButton:hover { background: #c4d8e8; }
            #CloseButton:hover { background: #d9534f; color: white; }
            #MenuBar { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffffff, stop:1 #e9eef3); border-bottom: 1px solid #b8c7d4; }
            QToolButton { padding: 4px 8px; background: transparent; border: 1px solid transparent; }
            QToolButton:hover { background: #e4edf5; border: 1px solid #b8cbdc; }
            #Navigation { background: #f2f2f2; border: none; border-right: 1px solid #c5c5c5; padding: 5px; }
            #Navigation::item { padding: 9px 7px; border: 1px solid transparent; min-height: 24px; }
            #Navigation::item:selected { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #d7eafa, stop:1 #edf6fc); border: 1px solid #8fb5d3; color: #153f61; }
            #Navigation::item:hover { background: #e3eff8; border: 1px solid #c3d8e8; }
            #PropertiesPanel, #TimelinePanel { background: #f2f2f2; border-left: 1px solid #c5c5c5; }
            #TimelinePanel { border-left: none; border-top: 1px solid #c5c5c5; }
            #PanelHeading, #PageHeading { font-size: 11pt; font-weight: 600; color: #263f55; }
            #PageDescription { color: #686868; }
            #PageScroll QWidget { background: transparent; }
            QLabel { min-height: 18px; }
            QPushButton { min-height: 30px; padding: 6px 10px; }
            QComboBox, QLineEdit, QSpinBox { min-height: 27px; }
            QCheckBox { min-height: 25px; }
            #PropertyValue { background: white; border: 1px solid #c5c5c5; padding: 5px; }
            QPushButton { background: #f7f7f7; border: 1px solid #b8b8b8; padding: 5px 10px; min-height: 22px; }
            QPushButton:hover { background: #e8f1f8; border-color: #8eafca; }
            QPushButton:pressed { background: #d8e7f3; }
            QLineEdit, QTextEdit, QComboBox, QListWidget { background: white; border: 1px solid #bcbcbc; padding: 4px; }
            QCheckBox { spacing: 7px; }
            QSlider::groove:horizontal { height: 5px; background: #d0d0d0; }
            QSlider::handle:horizontal { background: #4388b8; width: 13px; margin: -5px 0; border: 1px solid #28638f; }
            QStatusBar { background: #eeeeee; border-top: 1px solid #c7c7c7; }
            #VirtualDesktop { border: 1px solid #9baab5; }
            #EffectOverlay { border-radius: 4px; }
            #Wallpaper { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #397ba1, stop:1 #78a6b7); }
            #VirtualTaskbar { background: #263746; border-top: 1px solid #172633; }
            #VirtualStartButton { background: transparent; color: white; font-size: 18pt; border: none; }
            #VirtualStartButton:hover { background: #3d5d75; }
            #VirtualClock { color: white; padding: 2px 8px; }
            #DesktopIcon { background: transparent; color: white; border: 1px solid transparent; }
            #DesktopIcon:hover { background: rgba(255,255,255,35); border: 1px solid rgba(255,255,255,90); }
            #VirtualStartMenu { background: #f3f3f3; border: 1px solid #8d9aa4; min-width: 220px; }
            #VirtualAppWindow { background: #f5f5f5; border: 1px solid #8295a4; }
        """)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setFont(QFont("Segoe UI", 10))
    window = MaltaWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
