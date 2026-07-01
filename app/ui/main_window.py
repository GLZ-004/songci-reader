from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QRadioButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.core.db import Database
from app.core.search import search_poems
from app.ui.drawer import Drawer
from app.ui.reader import ReaderView
from app.ui.sidebar import Sidebar
from app.ui.theme import load_stylesheet, sanitize_font_size


class MainWindow(QMainWindow):
    def __init__(self, db: Database, app_dir: Path):
        super().__init__()
        self.db = db
        self.app_dir = app_dir
        self.setWindowTitle("词书")
        self.setFixedSize(1280, 820)
        self.theme_mode = self.db.get_metadata("theme_mode") or "auto"
        if self.theme_mode not in {"light", "dark", "auto"}:
            self.theme_mode = "auto"
        self.font_size = sanitize_font_size(self.db.get_metadata("font_size"))

        self.root = QWidget()
        self.root.setObjectName("AppRoot")
        self.setCentralWidget(self.root)

        self.sidebar = Sidebar()
        self.drawer = Drawer()
        self.reader = ReaderView()

        layout = QHBoxLayout(self.root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addWidget(self.drawer)
        layout.addWidget(self.reader, 1)

        self._connect()
        self.apply_theme()
        self.load_initial_data()

    def apply_theme(self) -> None:
        qss_path = self.app_dir / "assets" / "style.qss"
        self.setStyleSheet(load_stylesheet(qss_path, self.theme_mode, self.font_size))

    def load_initial_data(self) -> None:
        self.sidebar.load_poets(self.db.list_poets())
        poem = self.db.get_daily_recommendation()
        if poem:
            self.load_poem(poem["id"], show_random=True)
        else:
            self.reader.show_empty("数据库未初始化。请先导入宋词文本。")

    def load_poem(self, poem_id: int, show_random: bool = False) -> None:
        self._show_reader_area()
        poem = self.db.get_poem(poem_id)
        if not poem:
            self.reader.show_empty("暂无作品")
            return
        self.reader.show_poem(poem, self.db.list_tags_for_poem(poem_id), self.db.get_note(poem_id))
        self.reader.set_random_button_visible(show_random)
        self.drawer.hide()

    def _connect(self) -> None:
        self.sidebar.today_requested.connect(self._show_today)
        self.sidebar.search_requested.connect(self._show_search)
        self.sidebar.favorites_requested.connect(self._show_favorites)
        self.sidebar.settings_requested.connect(self._show_settings)
        self.sidebar.poet_selected.connect(self._show_poet_poems)
        self.drawer.poem_selected.connect(self.load_poem)
        self.drawer.search_requested.connect(self._run_search)
        self.drawer.tag_search_requested.connect(self._show_tag_results)
        self.drawer.closed.connect(self._show_reader_area)
        self.reader.favorite_toggled.connect(self._set_favorite)
        self.reader.random_requested.connect(self._show_random_recommendation)
        self.reader.tag_added.connect(self._add_tag)
        self.reader.tag_removed.connect(self._remove_tag)
        self.reader.note_saved.connect(self._save_note)

        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._show_search)
        QShortcut(QKeySequence("Esc"), self, activated=self.drawer.hide_drawer)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self._save_current_note)

    def _show_today(self) -> None:
        self._show_reader_area()
        self.drawer.hide()
        poem = self.db.get_daily_recommendation()
        if poem:
            self.load_poem(poem["id"], show_random=True)

    def _show_random_recommendation(self) -> None:
        poem = self.db.get_random_recommendation(self.reader.current_poem_id)
        if poem:
            self.load_poem(poem["id"], show_random=True)

    def _show_search(self) -> None:
        self._show_drawer_area()
        self.drawer.show_search(self.db.list_tags())

    def _show_poet_poems(self, poet_id: int, poet_name: str) -> None:
        self._show_reader_area()
        rows = self.db.list_poems_by_poet(poet_id)
        poet = self.db.get_poet(poet_id)
        if poet:
            self.reader.show_poet(poet, len(rows))
        self.drawer.show_poems(poet_name, rows, f"{len(rows)} 首词")

    def _show_favorites(self) -> None:
        self._show_drawer_area()
        rows = self.db.list_favorites()
        self.drawer.show_favorites(rows)

    def _run_search(self, query: str) -> None:
        self._show_drawer_area()
        self.drawer.show_search_results(query, search_poems(self.db, query))

    def _show_tag_results(self, tag: str) -> None:
        self._show_drawer_area()
        self.drawer.show_tag_results(tag, self.db.list_poems_by_tag(tag))

    def _show_reader_area(self) -> None:
        self.reader.show()

    def _show_drawer_area(self) -> None:
        self.reader.hide()

    def _set_favorite(self, poem_id: int, enabled: bool) -> None:
        show_random = not self.reader.random_button.isHidden()
        self.db.set_favorite(poem_id, enabled)
        self.load_poem(poem_id, show_random=show_random)

    def _add_tag(self, poem_id: int, tag: str) -> None:
        show_random = not self.reader.random_button.isHidden()
        self.db.add_tag(poem_id, tag)
        self.load_poem(poem_id, show_random=show_random)

    def _remove_tag(self, poem_id: int, tag: str) -> None:
        show_random = not self.reader.random_button.isHidden()
        self.db.remove_tag(poem_id, tag)
        self.load_poem(poem_id, show_random=show_random)

    def _save_note(self, poem_id: int, content: str) -> None:
        show_random = not self.reader.random_button.isHidden()
        self.db.save_note(poem_id, content)
        self.load_poem(poem_id, show_random=show_random)

    def _save_current_note(self) -> None:
        if self.reader.current_poem_id is not None:
            self._save_note(self.reader.current_poem_id, self.reader.note_edit.toPlainText())

    def _show_settings(self) -> None:
        dialog = QDialog(self)
        dialog.setObjectName("SettingsDialog")
        dialog.setWindowTitle("设置")
        dialog.setModal(True)

        title = QLabel("主题模式")
        title.setObjectName("DialogTitle")
        hint = QLabel("自动模式会根据当前系统时间切换昼夜主题。")
        hint.setObjectName("MutedText")
        hint.setWordWrap(True)
        font_label = QLabel("字体大小")
        font_label.setObjectName("SectionTitle")
        font_size_input = QSpinBox()
        font_size_input.setRange(12, 22)
        font_size_input.setSingleStep(1)
        font_size_input.setSuffix(" px")
        font_size_input.setValue(self.font_size)

        group = QButtonGroup(dialog)
        options = [
            ("light", "浅色模式"),
            ("dark", "深色模式"),
            ("auto", "自动模式"),
        ]
        radio_buttons: dict[str, QRadioButton] = {}
        for value, label in options:
            radio = QRadioButton(label)
            radio.setObjectName("ThemeRadio")
            radio_buttons[value] = radio
            group.addButton(radio)
            if self.theme_mode == value:
                radio.setChecked(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("保存")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 22, 22, 18)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(hint)
        for value, _label in options:
            layout.addWidget(radio_buttons[value])
        layout.addSpacing(6)
        layout.addWidget(font_label)
        layout.addWidget(font_size_input)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            for value, radio in radio_buttons.items():
                if radio.isChecked():
                    self.theme_mode = value
                    self.db.set_metadata("theme_mode", value)
                    break
            self.font_size = sanitize_font_size(font_size_input.value())
            self.db.set_metadata("font_size", str(self.font_size))
            self.apply_theme()
