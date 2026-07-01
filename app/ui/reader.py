from __future__ import annotations

from typing import Any

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class FlowLayout(QGridLayout):
    def __init__(self, parent: QWidget | None = None, margin: int = 0, spacing: int = 8):
        super().__init__(parent)
        self.setContentsMargins(margin, margin, margin, margin)
        self.setSpacing(spacing)


class ReaderView(QScrollArea):
    favorite_toggled = pyqtSignal(int, bool)
    random_requested = pyqtSignal()
    tag_added = pyqtSignal(int, str)
    tag_removed = pyqtSignal(int, str)
    note_saved = pyqtSignal(int, str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.current_poem_id: int | None = None
        self.current_favorite = False
        self.current_tags: list[str] = []
        self.current_note_content = ""
        self.is_tag_editing = False

        self.surface = QWidget()
        self.surface.setObjectName("ReaderSurface")
        self.setWidget(self.surface)

        self.root_layout = QHBoxLayout(self.surface)
        self.root_layout.setContentsMargins(36, 56, 36, 56)
        self.root_layout.setSpacing(20)

        self.spine = QFrame()
        self.spine.setObjectName("PoemSpine")
        self.root_layout.addWidget(self.spine)

        self.content = QWidget()
        self.content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.content.setMinimumWidth(860)
        self.content.setMaximumWidth(920)
        self.layout = QVBoxLayout(self.content)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(18)
        self.root_layout.addWidget(self.content, 1)

        self._build()
        self.show_empty()

    def _build(self) -> None:
        self.title = QLabel("")
        self.title.setObjectName("PoemTitle")
        self.title.setWordWrap(True)
        self.author = QLabel("")
        self.author.setObjectName("PoemAuthor")

        self.favorite_button = QPushButton("☆")
        self.favorite_button.setObjectName("StarButton")
        self.favorite_button.clicked.connect(self._toggle_favorite)
        self.random_button = QPushButton("随机刷新")
        self.random_button.setObjectName("RecordButton")
        self.random_button.clicked.connect(self.random_requested.emit)
        self.random_button.hide()

        title_row = QHBoxLayout()
        title_row.setSpacing(12)
        title_row.addWidget(self.title, 1)
        title_row.addWidget(self.random_button)
        title_row.addWidget(self.favorite_button)

        self.original_title = self._section_title("原文")
        self.original = self._section_body()
        self._set_widget_object_name(self.original, "PoemOriginal")
        self.notes_title = self._section_title("注释")
        self.notes_header = QWidget()
        notes_header_layout = QHBoxLayout(self.notes_header)
        notes_header_layout.setContentsMargins(0, 0, 0, 0)
        notes_header_layout.setSpacing(8)
        self.notes_toggle_button = QPushButton("收起")
        self.notes_toggle_button.setObjectName("InlineButton")
        self.notes_toggle_button.clicked.connect(self._toggle_notes_tail)
        notes_header_layout.addWidget(self.notes_title, 1)
        notes_header_layout.addWidget(self.notes_toggle_button)
        self.notes = self._section_body()
        self.notes.setObjectName("PoemNotes")
        self.translation_title = self._section_title("翻译")
        self.translation = self._section_body()
        self.translation.setObjectName("PoemTranslation")

        self.records_panel = QWidget()
        self.records_panel.setObjectName("RecordsPanel")
        records_layout = QVBoxLayout(self.records_panel)
        records_layout.setContentsMargins(0, 0, 0, 0)
        records_layout.setSpacing(10)

        self.tags_title = QLabel("标签")
        self.tags_title.setObjectName("SectionTitle")
        self.tags = QLabel("")
        self.tags.setObjectName("RecordText")
        self.tags.setWordWrap(True)
        self.tag_buttons = QWidget()
        self.tag_buttons_layout = FlowLayout(self.tag_buttons)
        self.tag_buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.tag_buttons_layout.setSpacing(6)

        self.add_tag_toggle_button = QPushButton("+ 添加标签")
        self.add_tag_toggle_button.setObjectName("TagAddButton")
        self.add_tag_toggle_button.clicked.connect(self._show_tag_editor)

        self.tag_display_row = QWidget()
        tag_display_layout = QHBoxLayout(self.tag_display_row)
        tag_display_layout.setContentsMargins(0, 0, 0, 0)
        tag_display_layout.setSpacing(8)
        tag_display_layout.addWidget(self.tags)
        tag_display_layout.addWidget(self.tag_buttons)
        tag_display_layout.addWidget(self.add_tag_toggle_button)
        tag_display_layout.addStretch(1)

        self.tag_editor = QWidget()
        tag_row = QHBoxLayout(self.tag_editor)
        tag_row.setContentsMargins(0, 0, 0, 0)
        tag_row.setSpacing(8)
        self.tag_input = QLineEdit()
        self.tag_input.setPlaceholderText("添加标签")
        self.tag_input.setMinimumWidth(240)
        self.tag_input.setMaximumWidth(320)
        self.tag_input.returnPressed.connect(self._add_tag)
        self.tag_button = QPushButton("添加")
        self.tag_button.setObjectName("TagTextButton")
        self.tag_button.clicked.connect(self._add_tag)
        self.cancel_tag_button = QPushButton("取消")
        self.cancel_tag_button.setObjectName("TagTextButton")
        self.cancel_tag_button.clicked.connect(self._hide_tag_editor)
        tag_row.addWidget(self.tag_input)
        tag_row.addWidget(self.tag_button)
        tag_row.addWidget(self.cancel_tag_button)
        tag_row.addStretch(1)
        self._set_tag_editor_visible(False)

        self.note_title = QLabel("笔记")
        self.note_title.setObjectName("SectionTitle")
        self.note_preview = QLabel("暂无笔记")
        self.note_preview.setObjectName("NotePreview")
        self.note_preview.setWordWrap(True)
        self.note_action_button = QPushButton("+ 添加笔记")
        self.note_action_button.setObjectName("TagAddButton")
        self.note_action_button.clicked.connect(self._show_note_editor)

        note_preview_row = QWidget()
        note_preview_layout = QHBoxLayout(note_preview_row)
        note_preview_layout.setContentsMargins(0, 0, 0, 0)
        note_preview_layout.setSpacing(8)
        note_preview_layout.addWidget(self.note_preview, 1)
        note_preview_layout.addWidget(self.note_action_button)
        self.note_preview_status = QLabel("")
        self.note_preview_status.setObjectName("MutedText")

        self.note_editor = QWidget()
        note_editor_layout = QVBoxLayout(self.note_editor)
        note_editor_layout.setContentsMargins(0, 0, 0, 0)
        note_editor_layout.setSpacing(8)
        self.note_edit = QTextEdit()
        self.note_edit.setPlaceholderText("写下你的理解、疑问或引用位置")
        self.note_edit.setObjectName("RecordNoteEdit")
        self.save_note_button = QPushButton("保存笔记")
        self.save_note_button.setObjectName("TagTextButton")
        self.save_note_button.clicked.connect(self._save_note)
        self.cancel_note_button = QPushButton("取消")
        self.cancel_note_button.setObjectName("TagTextButton")
        self.cancel_note_button.clicked.connect(self._hide_note_editor)

        self.status = QLabel("")
        self.status.setObjectName("MutedText")
        status_row = QHBoxLayout()
        status_row.setContentsMargins(0, 0, 0, 0)
        status_row.addWidget(self.status, 1)
        status_row.addWidget(self.save_note_button)
        status_row.addWidget(self.cancel_note_button)
        note_editor_layout.addWidget(self.note_edit)
        note_editor_layout.addLayout(status_row)
        self._set_note_editor_visible(False)

        records_layout.addWidget(self.tags_title)
        records_layout.addWidget(self.tag_display_row)
        records_layout.addWidget(self.tag_editor)
        records_layout.addSpacing(8)
        records_layout.addWidget(self.note_title)
        records_layout.addWidget(note_preview_row)
        records_layout.addWidget(self.note_preview_status)
        records_layout.addWidget(self.note_editor)

        self.layout.addLayout(title_row)
        self.layout.addWidget(self.author)
        self.layout.addSpacing(12)
        for widget in [self.original_title, self.original, self.notes_header, self.notes,
                       self.translation_title, self.translation]:
            self.layout.addWidget(widget)
        self.layout.addSpacing(10)
        self.layout.addWidget(self.records_panel)
        self.layout.addStretch(1)

    def show_empty(self, message: str = "请选择一首词开始阅读") -> None:
        self.current_poem_id = None
        self.title.setText(message)
        self.author.setText("")
        self.favorite_button.setEnabled(False)
        self.random_button.hide()
        self.original.setText("")
        self.notes.setText("")
        self.translation.setText("")
        self.tags.setText("")
        self.current_tags = []
        self._render_tag_buttons()
        self._hide_tag_editor()
        self.current_note_content = ""
        self._render_note_preview()
        self._hide_note_editor()
        self.note_edit.setPlainText("")
        self._set_note_status("")

    def show_poem(self, poem: dict[str, Any], tags: list[str], note: dict[str, Any] | None) -> None:
        poem_id = int(poem["id"])
        preserve_tail = self.current_poem_id == poem_id and not self.notes.isHidden()
        self._set_poem_sections_visible(True)
        self.current_poem_id = poem_id
        self.current_favorite = bool(poem.get("is_favorite"))
        self.current_tags = tags
        self.title.setText(poem["title"])
        self.author.setText(f"{poem['dynasty']} · {poem['author_name']}")
        self.favorite_button.setEnabled(True)
        self.favorite_button.setText("★" if self.current_favorite else "☆")
        self._set_notes_tail_visible(preserve_tail)
        self.original_title.setVisible(True)
        self.original.setVisible(True)
        self._set_widget_object_name(self.original, "PoemOriginal")
        self.original.setText(poem["content"])
        self.notes.setText(poem["notes"] or "暂无注释")
        self.translation.setText(poem["translation"] or "暂无白话翻译")
        self.tags.setText("" if tags else "暂无标签")
        self._render_tag_buttons()
        self._hide_tag_editor()
        note_content = note["content"] if note else ""
        self.current_note_content = note_content
        self.note_edit.setPlainText(note_content)
        self._set_note_status(f"上次保存：{note['created_at']}" if note else "上次保存：暂无")
        self._render_note_preview()
        self._hide_note_editor()

    def set_random_button_visible(self, visible: bool) -> None:
        self.random_button.setVisible(visible)

    def show_poet(self, poet: dict[str, Any], poem_count: int) -> None:
        self.current_poem_id = None
        self.current_favorite = False
        self.title.setText(str(poet["name"]))
        self.author.setText(f"{poet['dynasty']} · {poem_count} 首词")
        self.favorite_button.setEnabled(False)
        self.random_button.hide()
        self.favorite_button.setText("☆")
        self._set_poem_sections_visible(False)
        bio = str(poet.get("bio") or "").strip()
        self.original_title.setText("词人简介")
        self._set_widget_object_name(self.original, "PoetBio")
        self.original.setText(bio)
        self.original_title.setVisible(bool(bio))
        self.original.setVisible(bool(bio))
        self.status.setText("")

    def _section_title(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("SectionTitle")
        return label

    def _section_body(self) -> QLabel:
        label = QLabel("")
        label.setObjectName("SectionBody")
        label.setWordWrap(True)
        label.setTextInteractionFlags(label.textInteractionFlags())
        return label

    def _toggle_favorite(self) -> None:
        if self.current_poem_id is not None:
            self.favorite_toggled.emit(self.current_poem_id, not self.current_favorite)

    def _add_tag(self) -> None:
        if self.current_poem_id is not None:
            tag = self._normalize_tag_input(self.tag_input.text())
            if tag and tag not in self.current_tags:
                self.current_tags.append(tag)
                self.tags.setText("")
                self._render_tag_buttons()
                self.tag_added.emit(self.current_poem_id, tag)
                self.tag_input.clear()
                self._hide_tag_editor()
            elif tag:
                self.tag_input.clear()

    def _save_note(self) -> None:
        if self.current_poem_id is not None:
            content = self.note_edit.toPlainText()
            self.current_note_content = content
            self._render_note_preview()
            self.note_saved.emit(self.current_poem_id, content)
            self._hide_note_editor()

    def _set_poem_sections_visible(self, visible: bool) -> None:
        self.favorite_button.setVisible(visible)
        for widget in [
            self.notes_header,
            self.notes,
            self.translation_title,
            self.translation,
            self.records_panel,
        ]:
            widget.setVisible(visible)
        self.original_title.setText("原文")

    def _toggle_notes_tail(self) -> None:
        self._set_notes_tail_visible(self.notes.isHidden())

    def _set_notes_tail_visible(self, visible: bool) -> None:
        self.notes_title.setVisible(visible)
        for widget in [
            self.notes,
            self.translation_title,
            self.translation,
            self.records_panel,
        ]:
            widget.setVisible(visible)
        self.notes_toggle_button.setText("收起" if visible else "展开")

    def _render_tag_buttons(self) -> None:
        while self.tag_buttons_layout.count():
            item = self.tag_buttons_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        columns = 4
        for index, tag in enumerate(self.current_tags):
            chip = QPushButton(f"{tag}  ×")
            chip.setObjectName("TagChipButton")
            chip.setProperty("tone", ["green", "blue", "purple", "gold"][index % 4])
            chip.clicked.connect(lambda _checked=False, value=tag: self._remove_tag(value))
            self.tag_buttons_layout.addWidget(chip, index // columns, index % columns)

    def _remove_tag(self, tag: str) -> None:
        if self.current_poem_id is not None:
            if tag in self.current_tags:
                self.current_tags.remove(tag)
                self.tags.setText("" if self.current_tags else "暂无标签")
                self._render_tag_buttons()
            self.tag_removed.emit(self.current_poem_id, tag)

    def _show_tag_editor(self) -> None:
        self._set_tag_editor_visible(True)
        self.tag_input.setFocus()

    def _hide_tag_editor(self) -> None:
        self.tag_input.clear()
        self._set_tag_editor_visible(False)

    def _set_tag_editor_visible(self, visible: bool) -> None:
        self.is_tag_editing = visible
        self.tag_editor.setVisible(visible)
        self.add_tag_toggle_button.setVisible(not visible)

    def _show_note_editor(self) -> None:
        self.note_edit.setPlainText(self.current_note_content)
        self._set_note_editor_visible(True)
        self.note_edit.setFocus()

    def _hide_note_editor(self) -> None:
        self.note_edit.setPlainText(self.current_note_content)
        self._set_note_editor_visible(False)

    def _set_note_editor_visible(self, visible: bool) -> None:
        self.note_editor.setVisible(visible)
        self.note_preview.setVisible(not visible)
        self.note_action_button.setVisible(not visible)
        self.note_preview_status.setVisible(not visible)

    def _render_note_preview(self) -> None:
        content = self.current_note_content.strip()
        if content:
            self.note_preview.setText(content)
            self.note_preview.setProperty("empty", False)
            self.note_action_button.setText("编辑笔记")
        else:
            self.note_preview.setText("暂无笔记")
            self.note_preview.setProperty("empty", True)
            self.note_action_button.setText("+ 添加笔记")
        for widget in [self.note_preview, self.note_action_button]:
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def _set_note_status(self, text: str) -> None:
        self.status.setText(text)
        self.note_preview_status.setText(text)

    @staticmethod
    def _normalize_tag_input(value: str) -> str:
        return value.strip().lstrip("#").strip()

    @staticmethod
    def _set_widget_object_name(widget: QWidget, name: str) -> None:
        widget.setObjectName(name)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
