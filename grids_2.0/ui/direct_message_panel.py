from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QLineEdit, QScrollArea, QPushButton,
)
from PySide6.QtCore import Qt


_SAMPLE_CONVERSATIONS = [
    ("cobe JM | outdoorsy travel", "shared a post", "8h", True),
    ("cobekgn", "shared a post", "11h", False),
    ("JM Baddies", "@kebrinasimms", "5w", True),
    ("JM NEW!!!", "removed bakarienelson", "8w", True),
    ("Ms. Phenomenal", "Reacted to your message", "28w", False),
    ("Aaliyah Newsome", "You: What's your friend @ tho?", "40w", False),
    ("Janus Cosmetic & Medical Spa", "135,000", "1y", False),
    ("Aparajitha's Laser Kingston", "This account cannot receive...", "1y", False),
    ("Judy Martin", "Reacted to your story", "1y", True),
    ("realmsprettie", "You: Send the link please", "1y", False),
]


class DirectMessagePanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DmPanel")
        self.setFixedWidth(360)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        self.refresh_btn = QPushButton("?")
        self.refresh_btn.setObjectName("DmIconBtn")
        self.refresh_btn.setToolTip("Refresh")
        self.refresh_btn.setFixedSize(28, 28)
        top_row.addWidget(self.refresh_btn)

        top_row.addStretch()

        self.compose_btn = QPushButton("?")
        self.compose_btn.setObjectName("DmIconBtn")
        self.compose_btn.setToolTip("Compose")
        self.compose_btn.setFixedSize(28, 28)
        top_row.addWidget(self.compose_btn)

        root.addLayout(top_row)

        search_row = QHBoxLayout()
        search_row.setContentsMargins(0, 0, 0, 0)
        search_row.setSpacing(6)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("DmSearch")
        self.search_input.setPlaceholderText("Search")
        search_row.addWidget(self.search_input)

        self.filter_btn = QPushButton("?")
        self.filter_btn.setObjectName("DmIconBtn")
        self.filter_btn.setToolTip("Filters")
        self.filter_btn.setFixedSize(28, 28)
        search_row.addWidget(self.filter_btn)

        root.addLayout(search_row)

        tabs = QHBoxLayout()
        tabs.setContentsMargins(2, 0, 2, 0)
        tabs.setSpacing(12)

        self.primary_lbl = QLabel("Primary")
        self.primary_lbl.setObjectName("DmTabActive")
        tabs.addWidget(self.primary_lbl)

        self.general_lbl = QLabel("General")
        self.general_lbl.setObjectName("DmTab")
        tabs.addWidget(self.general_lbl)
        tabs.addStretch()
        root.addLayout(tabs)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setObjectName("DmScroll")

        container = QWidget()
        self._list_layout = QVBoxLayout(container)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(2)
        self.scroll_area.setWidget(container)
        root.addWidget(self.scroll_area, 1)

        self._populate_list()

    def _populate_list(self):
        for name, preview, age, unread in _SAMPLE_CONVERSATIONS:
            row = self._build_row(name, preview, age, unread)
            self._list_layout.addWidget(row)
        self._list_layout.addStretch()

    def _build_row(self, name, preview, age, unread):
        row = QFrame()
        row.setObjectName("DmRow")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(4, 6, 4, 6)
        row_layout.setSpacing(8)

        avatar = QLabel((name[:1] or "?").upper())
        avatar.setObjectName("DmAvatar")
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFixedSize(36, 36)
        row_layout.addWidget(avatar)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)

        title = QLabel(name)
        title.setObjectName("DmName")
        text_col.addWidget(title)

        subtitle = QLabel(preview)
        subtitle.setObjectName("DmPreview")
        text_col.addWidget(subtitle)

        row_layout.addLayout(text_col, 1)

        tail = QVBoxLayout()
        tail.setContentsMargins(0, 0, 0, 0)
        tail.setSpacing(3)

        age_lbl = QLabel(age)
        age_lbl.setObjectName("DmAge")
        tail.addWidget(age_lbl, 0, Qt.AlignmentFlag.AlignRight)

        dot = QLabel("?" if unread else "")
        dot.setObjectName("DmUnread")
        tail.addWidget(dot, 0, Qt.AlignmentFlag.AlignRight)

        row_layout.addLayout(tail)

        return row
