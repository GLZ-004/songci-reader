from __future__ import annotations

from collections import defaultdict
from typing import Any

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget


class Sidebar(QWidget):
    today_requested = pyqtSignal()
    search_requested = pyqtSignal()
    favorites_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    poet_selected = pyqtSignal(int, str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(276)

        title = QLabel("词书")
        title.setObjectName("AppTitle")

        self.today_button = QPushButton("今日推荐")
        self.search_button = QPushButton("搜索")
        self.favorites_button = QPushButton("收藏")
        self.settings_button = QPushButton("⚙ 设置")
        nav_tones = [
            (self.today_button, "today"),
            (self.search_button, "search"),
            (self.favorites_button, "favorite"),
        ]
        for button, tone in nav_tones:
            button.setObjectName("NavButton")
            button.setProperty("tone", tone)
            button.setCheckable(True)
        self.settings_button.setObjectName("SettingsButton")
        self.settings_button.setProperty("tone", "settings")
        self.settings_button.setCheckable(False)
        self.today_button.clicked.connect(lambda: self._activate_top_button(self.today_button, self.today_requested))
        self.search_button.clicked.connect(lambda: self._activate_top_button(self.search_button, self.search_requested))
        self.favorites_button.clicked.connect(lambda: self._activate_top_button(self.favorites_button, self.favorites_requested))
        self.settings_button.clicked.connect(self.settings_requested)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemClicked.connect(self._on_item_clicked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(self.today_button)
        layout.addWidget(self.search_button)
        layout.addWidget(self.favorites_button)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.settings_button)

    def load_poets(self, poets: list[dict[str, Any]]) -> None:
        self.tree.clear()
        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for poet in poets:
            groups[poet["dynasty"]].append(poet)
        for dynasty in self._ordered_dynasties(groups):
            rows = groups[dynasty]
            dynasty_item = QTreeWidgetItem([dynasty])
            dynasty_item.setData(0, 256, None)
            self.tree.addTopLevelItem(dynasty_item)
            for poet in rows:
                item = QTreeWidgetItem([poet["name"]])
                item.setData(0, 256, poet["id"])
                item.setData(0, 257, poet["name"])
                dynasty_item.addChild(item)
            dynasty_item.setExpanded(True)

    def _on_item_clicked(self, item: QTreeWidgetItem) -> None:
        poet_id = item.data(0, 256)
        poet_name = item.data(0, 257)
        if poet_id:
            self._clear_top_buttons()
            self.poet_selected.emit(int(poet_id), str(poet_name))

    def _activate_top_button(self, button: QPushButton, signal: pyqtSignal) -> None:
        self.tree.clearSelection()
        self._clear_top_buttons()
        button.setChecked(True)
        signal.emit()

    def _clear_top_buttons(self) -> None:
        for button in [self.today_button, self.search_button, self.favorites_button]:
            button.setChecked(False)

    @staticmethod
    def _ordered_dynasties(groups: dict[str, list[dict[str, Any]]]) -> list[str]:
        preferred = ["唐五代", "两宋"]
        known = [name for name in preferred if name in groups]
        rest = sorted(name for name in groups if name not in preferred)
        return known + rest
