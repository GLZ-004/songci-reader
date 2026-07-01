from __future__ import annotations

import re
from typing import Any

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


def poem_row_label(row: dict[str, Any], show_author: bool = True) -> str:
    title = str(row["title"])
    content = str(row.get("content") or "").strip()
    first_sentence = _first_sentence(content)
    label = f"{title}（{first_sentence}）" if first_sentence else title
    author = str(row.get("author_name") or "").strip()
    if show_author and author:
        return f"{label}  ·  {author}"
    return label


def _first_sentence(content: str) -> str:
    normalized = re.sub(r"\s+", "", content)
    if not normalized:
        return ""
    match = re.search(r"[，,。！？!?；;：:、]", normalized)
    if match:
        return normalized[: match.start()]
    return normalized[:18]


class Drawer(QWidget):
    poem_selected = pyqtSignal(int)
    search_requested = pyqtSignal(str)
    tag_search_requested = pyqtSignal(str)
    closed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Drawer")
        self._set_expanded(False)
        self._rows: list[dict[str, Any]] = []
        self._tags: list[str] = []

        self.title = QLabel("列表")
        self.title.setObjectName("DrawerTitle")
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("MutedText")
        self.close_button = QPushButton("关闭")
        self.close_button.clicked.connect(self.hide_drawer)

        header = QHBoxLayout()
        header.addWidget(self.title, 1)
        header.addWidget(self.close_button)

        self.word_mode_button = QPushButton("词语检索")
        self.word_mode_button.setObjectName("ModeButton")
        self.word_mode_button.setCheckable(True)
        self.tag_mode_button = QPushButton("标签检索")
        self.tag_mode_button.setObjectName("ModeButton")
        self.tag_mode_button.setCheckable(True)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_group.addButton(self.word_mode_button)
        self.mode_group.addButton(self.tag_mode_button)
        self.word_mode_button.clicked.connect(lambda: self.show_search(self._tags))
        self.tag_mode_button.clicked.connect(self.show_tag_search)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        mode_row.addWidget(self.word_mode_button)
        mode_row.addWidget(self.tag_mode_button)
        mode_row.addStretch(1)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入作者、标题或正文关键词")
        self.search_input.setMaximumWidth(820)
        self.search_button = QPushButton("搜索")
        self.search_button.setObjectName("PrimaryButton")
        self.search_button.clicked.connect(self._emit_search)
        self.search_input.returnPressed.connect(self._emit_search)

        search_row = QHBoxLayout()
        search_row.addWidget(self.search_input, 1)
        search_row.addWidget(self.search_button)

        self.message = QLabel("")
        self.message.setObjectName("EmptyState")
        self.list_widget = QListWidget()
        self.list_widget.setMaximumWidth(900)
        self.list_widget.itemActivated.connect(self._select_item)
        self.list_widget.itemClicked.connect(self._select_item)
        self.tag_list_widget = QListWidget()
        self.tag_list_widget.setMaximumWidth(900)
        self.tag_list_widget.itemActivated.connect(self._select_tag)
        self.tag_list_widget.itemClicked.connect(self._select_tag)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        layout.addLayout(header)
        layout.addWidget(self.subtitle)
        layout.addLayout(mode_row)
        layout.addLayout(search_row)
        layout.addWidget(self.message)
        layout.addWidget(self.list_widget, 1)
        layout.addWidget(self.tag_list_widget, 1)
        self.hide()

    def show_poems(
        self,
        title: str,
        rows: list[dict[str, Any]],
        subtitle: str = "",
        *,
        expanded: bool = False,
        show_author: bool = False,
        empty_text: str = "暂无作品",
    ) -> None:
        self._set_expanded(expanded)
        self.title.setText(title)
        self.subtitle.setText(subtitle)
        self.word_mode_button.hide()
        self.tag_mode_button.hide()
        self.search_input.hide()
        self.search_button.hide()
        self.tag_list_widget.hide()
        self.list_widget.show()
        self._set_rows(rows, empty_text, show_author=show_author)
        if rows:
            self.message.setText("")
        self.show()
        self.raise_()
        self.list_widget.setFocus()

    def show_search(self, tags: list[str] | None = None) -> None:
        if tags is not None:
            self._tags = tags
        self._set_expanded(True)
        self.title.setText("搜索")
        self.subtitle.setText("词语检索")
        self.word_mode_button.show()
        self.tag_mode_button.show()
        self.word_mode_button.setChecked(True)
        self.search_input.show()
        self.search_button.show()
        self.list_widget.show()
        self.tag_list_widget.hide()
        self._render_tags()
        self.message.setText("输入作者、标题或正文关键词后点击搜索")
        self.list_widget.clear()
        self._rows = []
        self.show()
        self.raise_()
        self.search_input.setFocus()

    def show_search_results(self, query: str, rows: list[dict[str, Any]]) -> None:
        self._set_expanded(True)
        self.title.setText("搜索结果")
        self.subtitle.setText(f"关键词：{query}")
        self.word_mode_button.show()
        self.tag_mode_button.show()
        self.word_mode_button.setChecked(True)
        self.search_input.show()
        self.search_button.show()
        self.list_widget.show()
        self.tag_list_widget.hide()
        self._set_rows(rows, "没有找到匹配的词", show_author=True)

    def show_tag_search(self) -> None:
        self._set_expanded(True)
        self.title.setText("搜索")
        self.subtitle.setText("标签检索")
        self.word_mode_button.show()
        self.tag_mode_button.show()
        self.tag_mode_button.setChecked(True)
        self.search_input.hide()
        self.search_button.hide()
        self.list_widget.hide()
        self.tag_list_widget.show()
        self._render_tags()
        self.message.setText("暂无标签" if not self._tags else "点击标签查看对应作品")
        self.show()
        self.raise_()
        self.tag_list_widget.setFocus()

    def show_tag_results(self, tag: str, rows: list[dict[str, Any]]) -> None:
        self._set_expanded(True)
        self.title.setText("标签检索")
        self.subtitle.setText(f"标签：#{tag}")
        self.word_mode_button.show()
        self.tag_mode_button.show()
        self.tag_mode_button.setChecked(True)
        self.search_input.hide()
        self.search_button.hide()
        self.tag_list_widget.hide()
        self.list_widget.show()
        self._set_rows(rows, "该标签下暂无作品", show_author=True)

    def show_favorites(self, rows: list[dict[str, Any]]) -> None:
        self.show_poems(
            "收藏",
            rows,
            f"{len(rows)} 首词",
            expanded=True,
            show_author=True,
            empty_text="暂无收藏作品",
        )

    def hide_drawer(self) -> None:
        self.hide()
        self.closed.emit()

    def _set_rows(self, rows: list[dict[str, Any]], empty_text: str, *, show_author: bool) -> None:
        self._rows = rows
        self.list_widget.clear()
        self.message.setText(f"找到 {len(rows)} 首词" if rows else empty_text)
        for row in rows:
            item = QListWidgetItem(poem_row_label(row, show_author=show_author))
            item.setData(256, row["id"])
            self.list_widget.addItem(item)

    def _render_tags(self) -> None:
        self.tag_list_widget.clear()
        for tag in self._tags:
            item = QListWidgetItem(f"#{tag}")
            item.setData(256, tag)
            self.tag_list_widget.addItem(item)

    def _set_expanded(self, expanded: bool) -> None:
        if expanded:
            self.setMinimumWidth(0)
            self.setMaximumWidth(16777215)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        else:
            self.setFixedWidth(360)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)

    def _select_item(self, item: QListWidgetItem) -> None:
        poem_id = item.data(256)
        if poem_id:
            self.poem_selected.emit(int(poem_id))

    def _select_tag(self, item: QListWidgetItem) -> None:
        tag = item.data(256)
        if tag:
            self.tag_search_requested.emit(str(tag))

    def _emit_search(self) -> None:
        query = self.search_input.text().strip()
        if query:
            self.search_requested.emit(query)
