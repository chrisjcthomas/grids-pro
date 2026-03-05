from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel,
    QRadioButton, QButtonGroup, QComboBox, QSlider, QCheckBox,
    QPushButton, QGroupBox, QFormLayout, QFrame, QSizePolicy,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class PreferencesDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Preferences")
        self.setMinimumSize(500, 450)
        self.resize(600, 500)
        self.setObjectName("PrefsDialog")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.setObjectName("PrefsTabs")

        # --- General Tab ---
        self.general_tab = QWidget()
        gen_layout = QVBoxLayout(self.general_tab)
        gen_layout.setContentsMargins(20, 20, 20, 20)
        gen_layout.setSpacing(15)

        # 1. Appearance Group
        appearance_group = QGroupBox("Appearance")
        app_layout = QFormLayout(appearance_group)
        app_layout.setContentsMargins(15, 15, 15, 15)
        app_layout.setSpacing(10)

        self._theme_combo = QComboBox()
        self._theme_combo.addItems(["Dark (Default)", "Light", "System"])
        app_layout.addRow("Theme:", self._theme_combo)

        self._spacing_slider = QSlider(Qt.Orientation.Horizontal)
        self._spacing_slider.setRange(0, 20)
        self._spacing_slider.setValue(6)
        app_layout.addRow("Grid Spacing:", self._spacing_slider)

        gen_layout.addWidget(appearance_group)

        # 2. Feed Group
        feed_group = QGroupBox("Feed behavior")
        feed_layout = QFormLayout(feed_group)
        feed_layout.setContentsMargins(15, 15, 15, 15)
        feed_layout.setSpacing(10)

        self._pic_size_slider = QSlider(Qt.Orientation.Horizontal)
        self._pic_size_slider.setRange(100, 400)
        self._pic_size_slider.setValue(240)
        feed_layout.addRow("Thumbnail Size:", self._pic_size_slider)

        self._auto_refresh = QCheckBox("Auto-refresh every 15 minutes")
        feed_layout.addRow(self._auto_refresh)

        gen_layout.addWidget(feed_group)
        gen_layout.addStretch()

        # --- Notification Tab ---
        self.notif_tab = QWidget()
        notif_layout = QVBoxLayout(self.notif_tab)
        notif_layout.setContentsMargins(20, 20, 20, 20)
        notif_layout.setSpacing(10)

        notif_layout.addWidget(QCheckBox("Enable desktop notifications"))
        notif_layout.addWidget(QCheckBox("Play sound for new messages"))
        notif_layout.addWidget(QCheckBox("Show unread count on taskbar"))
        notif_layout.addStretch()

        # --- About Tab ---
        self.about_tab = QWidget()
        about_layout = QVBoxLayout(self.about_tab)
        about_layout.setContentsMargins(30, 30, 30, 30)
        about_layout.setSpacing(10)

        title = QLabel("Grids 2.0")
        title.setStyleSheet("color: #e1306c; font-size: 20px; font-weight: bold;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(title)

        version = QLabel("Version 2.0.0-beta")
        version.setStyleSheet("color: #888; font-size: 13px;")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        about_layout.addWidget(version)

        about_layout.addSpacing(20)

        desc = QLabel(
            "A modern, clean Instagram desktop client.\n"
            "Built with Python and PySide6."
        )
        desc.setStyleSheet("color: #ccc; line-height: 1.4;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        about_layout.addWidget(desc)

        about_layout.addStretch()

        # --- Assemble Tabs ---
        self.tabs.addTab(self.general_tab, "General")
        self.tabs.addTab(self.notif_tab, "Notifications")
        self.tabs.addTab(self.about_tab, "About")
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)
        self.tabs.currentChanged.connect(self._on_tab_changed)

        layout.addWidget(self.tabs)

    def _on_tab_changed(self, index):
        titles = ["General", "Notification", "About"]
        if 0 <= index < len(titles):
            self.setWindowTitle(titles[index])
