from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QScrollArea, QLabel,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QPainter, QPen, QBrush, QColor, QLinearGradient, QPainterPath

from ui.workers import queue_image_download


class StoryAvatar(QWidget):
    clicked = Signal(dict)

    AVATAR_SIZE = 44
    RING_SIZE = 2

    def __init__(self, story_info, parent=None):
        super().__init__(parent)
        self.story_info = story_info
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(56, 68)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 2, 3, 0)
        layout.setSpacing(1)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._avatar = QLabel()
        self._avatar.setFixedSize(self.AVATAR_SIZE, self.AVATAR_SIZE)
        self._avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._avatar.setStyleSheet(
            f"background-color: #333; border-radius: {self.AVATAR_SIZE // 2}px;"
        )
        layout.addWidget(self._avatar, 0, Qt.AlignmentFlag.AlignCenter)

        self._name = QLabel(story_info.get("username", "")[:9])
        self._name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._name.setStyleSheet("color: #c8c8c8; font-size: 8px; background: transparent;")
        self._name.setFixedWidth(50)
        layout.addWidget(self._name, 0, Qt.AlignmentFlag.AlignCenter)

        self._has_unseen = story_info.get("has_unseen", False)
        self._pixmap = None

        pic_url = story_info.get("profile_pic_url", "")
        if pic_url:
            queue_image_download(pic_url, self._on_image)

    def _on_image(self, url, path):
        if path:
            pm = QPixmap(path)
            if not pm.isNull():
                inner = self.AVATAR_SIZE - 10
                self._pixmap = pm.scaled(inner, inner, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                self._update_avatar()

    def _update_avatar(self):
        if not self._pixmap:
            return
        size = self.AVATAR_SIZE
        ring = self.RING_SIZE

        canvas = QPixmap(size, size)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self._has_unseen:
            grad = QLinearGradient(0, 0, size, size)
            grad.setColorAt(0, QColor("#f09433"))
            grad.setColorAt(0.5, QColor("#dc2743"))
            grad.setColorAt(1, QColor("#bc1888"))
            pen = QPen(QBrush(grad), ring)
        else:
            pen = QPen(QColor("#555"), ring)

        painter.setPen(pen)
        painter.drawEllipse(ring // 2, ring // 2, size - ring, size - ring)

        inner = size - ring * 2 - 4
        x = (size - inner) // 2
        clip = QPainterPath()
        clip.addEllipse(x, x, inner, inner)
        painter.setClipPath(clip)
        painter.drawPixmap(x, x, inner, inner, self._pixmap)
        painter.end()

        self._avatar.setPixmap(canvas)
        self._avatar.setStyleSheet("background: transparent;")

    def mousePressEvent(self, event):
        self.clicked.emit(self.story_info)


class StoriesRow(QScrollArea):
    story_clicked = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(74)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("background: transparent; border: none;")

        self._container = QWidget()
        self._layout = QHBoxLayout(self._container)
        self._layout.setContentsMargins(6, 2, 6, 2)
        self._layout.setSpacing(3)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._layout.addStretch()
        self.setWidget(self._container)

    def clear_stories(self):
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            if item:
                w = item.widget()
                if w:
                    w.deleteLater()

    def set_stories(self, stories_list):
        self.clear_stories()

        for story in stories_list:
            avatar = StoryAvatar(story)
            avatar.clicked.connect(self.story_clicked.emit)
            self._layout.insertWidget(self._layout.count() - 1, avatar)
