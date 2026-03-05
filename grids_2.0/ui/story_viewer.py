import time
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QSizePolicy, QProgressBar,
)
from PySide6.QtCore import Qt, Signal, QThread, QTimer, QSize
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont, QPainterPath

from ui.workers import queue_image_download


class StoryViewer(QWidget):
    closed = Signal()

    def __init__(self, client=None, parent=None):
        super().__init__(parent)
        self.client = client
        self._current_story = None
        self._current_items = []
        self._current_index = 0

        self.setObjectName("StoryViewer")
        self.setStyleSheet("""
            #StoryViewer {
                background-color: rgba(0, 0, 0, 230);
            }
        """)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)

        # Top progress bars
        self._progress_layout = QHBoxLayout()
        self._progress_layout.setContentsMargins(10, 10, 10, 5)
        self._progress_layout.setSpacing(4)
        self._layout.addLayout(self._progress_layout)

        # Header (User info)
        header = QWidget()
        header.setFixedHeight(60)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(15, 0, 15, 0)

        self._pfp = QLabel()
        self._pfp.setFixedSize(32, 32)
        self._pfp.setStyleSheet("background-color: #333; border-radius: 16px;")
        h_layout.addWidget(self._pfp)

        self._username = QLabel("Username")
        self._username.setStyleSheet("color: white; font-weight: bold; font-size: 14px;")
        h_layout.addWidget(self._username)

        self._timestamp = QLabel("Time")
        self._timestamp.setStyleSheet("color: #888; font-size: 12px;")
        h_layout.addWidget(self._timestamp)

        h_layout.addStretch()

        self._close_btn = QLabel("?")
        self._close_btn.setFixedSize(30, 30)
        self._close_btn.setStyleSheet("color: white; font-size: 20px;")
        self._close_btn.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.mousePressEvent = lambda e: self.close_viewer()
        h_layout.addWidget(self._close_btn)

        self._layout.addWidget(header)

        # Content (Image)
        self._image_label = QLabel()
        self._image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._image_label.setStyleSheet("background: transparent;")
        self._layout.addWidget(self._image_label, 1)

        # Loading overlay
        self._loading = QLabel("Loading...")
        self._loading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._loading.setStyleSheet("color: white; font-size: 16px;")
        self._loading.setVisible(False)

        # Timer for story progression
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._on_timer_tick)
        self._elapsed = 0
        self._duration = 5000 # 5 seconds per story item

    def open_story(self, story_info):
        self._current_story = story_info
        self._username.setText(story_info.get("username", "Unknown"))
        self._pfp.clear()
        
        # Load profile pic
        pic_url = story_info.get("profile_pic_url", "")
        if pic_url:
            queue_image_download(pic_url, self._on_pfp_loaded)

        self.setVisible(True)
        self.setFocus()
        
        # In a real app, we'd fetch items here.
        # For now, we'll simulate with the story_info itself if it has media
        if "items" in story_info:
            self._current_items = story_info["items"]
        else:
            # Mock single item
            self._current_items = [story_info]
            
        self._setup_progress_bars(len(self._current_items))
        self._show_item(0)

    def close_viewer(self):
        self._timer.stop()
        self.setVisible(False)
        self.closed.emit()

    def _on_pfp_loaded(self, url, path):
        if path:
            pm = QPixmap(path).scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            canvas = QPixmap(32, 32)
            canvas.fill(Qt.GlobalColor.transparent)
            painter = QPainter(canvas)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            clip = QPainterPath()
            clip.addEllipse(0, 0, 32, 32)
            painter.setClipPath(clip)
            painter.drawPixmap(0, 0, 32, 32, pm)
            painter.end()
            self._pfp.setPixmap(canvas)

    def _setup_progress_bars(self, count):
        # Clear old bars
        while self._progress_layout.count():
            item = self._progress_layout.takeAt(0)
            if item is not None:
                w = item.widget()
                if w is not None:
                    w.deleteLater()
        
        self._bars = []
        for i in range(count):
            bar = QProgressBar()
            bar.setTextVisible(False)
            bar.setFixedHeight(2)
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setStyleSheet("""
                QProgressBar {
                    background-color: rgba(255, 255, 255, 0.3);
                    border: none;
                    border-radius: 1px;
                }
                QProgressBar::chunk {
                    background-color: white;
                }
            """)
            self._progress_layout.addWidget(bar)
            self._bars.append(bar)

    def _show_item(self, index):
        if not (0 <= index < len(self._current_items)):
            self.close_viewer()
            return

        self._current_index = index
        item = self._current_items[index]
        
        # Update progress bars
        for i, bar in enumerate(self._bars):
            if i < index: bar.setValue(100)
            elif i > index: bar.setValue(0)
            else: bar.setValue(0)

        self._elapsed = 0
        self._duration = 5000
        
        # Display image
        image_url = item.get("image_url") or item.get("thumbnail_url")
        if image_url:
            self._image_label.setText("Loading...")
            queue_image_download(image_url, self._on_item_image_loaded)
        
        self._timer.start()

    def _on_item_image_loaded(self, url, path):
        if path:
            pm = QPixmap(path)
            if not pm.isNull():
                self._current_pixmap = pm
                self._update_display_image()

    def _update_display_image(self):
        if hasattr(self, "_current_pixmap"):
            pm = self._current_pixmap
            available = self._image_label.size()
            if not available.isEmpty():
                scaled = pm.scaled(available, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                self._image_label.setPixmap(scaled)

    def _on_timer_tick(self):
        self._elapsed += 50
        progress = int((self._elapsed / self._duration) * 100)
        if self._current_index < len(self._bars):
            self._bars[self._current_index].setValue(progress)
        
        if self._elapsed >= self._duration:
            self._next_story()

    def _next_story(self):
        if self._current_index < len(self._current_items) - 1:
            self._show_item(self._current_index + 1)
        else:
            self.close_viewer()

    def _prev_story(self):
        if self._current_index > 0:
            self._show_item(self._current_index - 1)
        else:
            self._show_item(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_display_image()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_viewer()
        elif event.key() == Qt.Key.Key_Left:
            self._prev_story()
        elif event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Space):
            self._next_story()
        else:
            super().keyPressEvent(event)
