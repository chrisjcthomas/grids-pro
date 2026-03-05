from math import ceil

from PySide6.QtWidgets import (
    QWidget, QGridLayout, QScrollArea, QFrame, QLabel, QSizePolicy,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap

from ui.workers import queue_image_download


class MediaCard(QFrame):
    def __init__(self, media_info, parent=None):
        super().__init__(parent)
        self.setObjectName("MediaCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._media_info = media_info
        self._pixmap = None

        self.image_label = QLabel(self)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background-color: #2a2a2a;")
        self.image_label.setText("Loading...")

        image_url = media_info.get("thumbnail_url") or media_info.get("image_url", "")
        if image_url:
            queue_image_download(image_url, self._on_image_loaded)
        else:
            self.image_label.setText("No image")

    def set_tile_size(self, size):
        size = max(80, int(size))
        self.setFixedSize(size, size)
        self.image_label.setFixedSize(size, size)
        self._apply_square_crop()

    def _on_image_loaded(self, url, path):
        if not path:
            self.image_label.setText("Failed")
            return
        pm = QPixmap(path)
        if pm.isNull():
            self.image_label.setText("Failed")
            return
        self._pixmap = pm
        self._apply_square_crop()

    def _apply_square_crop(self):
        if not self._pixmap:
            return
        size = max(1, self.width())
        src = self._pixmap
        sq = min(src.width(), src.height())
        x = (src.width() - sq) // 2
        y = (src.height() - sq) // 2
        cropped = src.copy(x, y, sq, sq)
        self.image_label.setPixmap(
            cropped.scaled(
                QSize(size, size),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_square_crop()


class MultiColumnFeed(QScrollArea):
    def __init__(self, num_columns=4, target_rows=2, parent=None):
        super().__init__(parent)
        self.num_columns = max(3, min(7, int(num_columns)))
        self.target_rows = max(2, int(target_rows))
        self._items = []
        self._cards = []

        self._outer_margin = 6
        self._spacing = 4

        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea { border: none; }")

        self.container = QWidget()
        self.setWidget(self.container)

        self.main_layout = QGridLayout(self.container)
        self.main_layout.setContentsMargins(
            self._outer_margin,
            self._outer_margin,
            self._outer_margin,
            self._outer_margin,
        )
        self.main_layout.setHorizontalSpacing(self._spacing)
        self.main_layout.setVerticalSpacing(self._spacing)
        self.main_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

    def set_layout(self, columns, target_rows):
        self.num_columns = max(3, min(7, int(columns)))
        self.target_rows = max(2, int(target_rows))
        self._reflow_cards()
        self._update_card_sizes()

    def add_item(self, media_info):
        self._items.append(media_info)
        card = MediaCard(media_info)
        self._cards.append(card)

        index = len(self._cards) - 1
        row = index // self.num_columns
        col = index % self.num_columns
        self.main_layout.addWidget(card, row, col)
        self._update_card_sizes()

    def clear_items(self):
        self._items.clear()
        while self._cards:
            card = self._cards.pop()
            self.main_layout.removeWidget(card)
            card.deleteLater()
        self._update_container_height(0)

    def _reflow_cards(self):
        for card in self._cards:
            self.main_layout.removeWidget(card)

        for index, card in enumerate(self._cards):
            row = index // self.num_columns
            col = index % self.num_columns
            self.main_layout.addWidget(card, row, col)

        self._update_container_height(len(self._cards))

    def _tile_size_for_viewport(self):
        vp = self.viewport().size()
        width = max(200, vp.width())
        height = max(200, vp.height())

        usable_w = width - (self._outer_margin * 2) - (self._spacing * (self.num_columns - 1))
        usable_h = height - (self._outer_margin * 2) - (self._spacing * (self.target_rows - 1))

        by_width = usable_w // self.num_columns
        by_height = usable_h // self.target_rows

        return max(90, min(by_width, by_height))

    def _update_container_height(self, item_count):
        rows = max(1, ceil(item_count / self.num_columns)) if item_count else 1
        tile = self._tile_size_for_viewport()
        total_h = (self._outer_margin * 2) + (rows * tile) + (max(0, rows - 1) * self._spacing)
        self.container.setMinimumHeight(total_h)

    def _update_card_sizes(self):
        tile = self._tile_size_for_viewport()
        for card in self._cards:
            card.set_tile_size(tile)
        self._update_container_height(len(self._cards))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_card_sizes()
