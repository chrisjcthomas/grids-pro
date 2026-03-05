import sys

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QStackedWidget, QLabel, QFrame, QApplication, QToolButton, QMenu,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup, QKeySequence, QPixmap, QPainter, QPainterPath, QIcon

from ui.feed_page import FeedPage
from ui.login_page import LoginPage
from ui.preferences_dialog import PreferencesDialog
from ui.direct_message_panel import DirectMessagePanel
from ui.workers import FeedLoaderThread, queue_image_download

NAV_PAGES = [
    "Feed", "Search and Explore", "Reels", "Profile", "Nearby",
    "Bookmarks", "News", "Direct Message",
]

MIN_COLS = 3
MAX_COLS = 7
DEFAULT_COLS = 4


class ToolbarButton(QPushButton):
    def __init__(self, text, tooltip, parent=None, checkable=False):
        super().__init__(text, parent)
        self.setObjectName("ToolbarBtn")
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(32, 28)
        self.setCheckable(checkable)


class ToolbarMenuButton(QToolButton):
    def __init__(self, text, tooltip, parent=None, checkable=False):
        super().__init__(parent)
        self.setObjectName("ToolbarBtn")
        self.setText(text)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(38, 28)
        self.setCheckable(checkable)


class PlaceholderPage(QWidget):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl = QLabel(title)
        lbl.setStyleSheet("color: #555; font-size: 24px; font-weight: bold;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)
        sub = QLabel("Coming soon")
        sub.setStyleSheet("color: #444; font-size: 13px;")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)


class MainWindow(QMainWindow):
    def __init__(self, client=None):
        super().__init__()
        self.setWindowTitle("Grids")
        self.resize(1200, 800)

        self.client = client
        self._logged_in = False
        self._columns = DEFAULT_COLS

        self.current_home_mode = "Home"
        self._history_stack = []
        self._restoring_state = False
        self._current_page_name = "Feed"
        self._dm_open = False

        self._bookmarked_profiles = set()
        self._current_profile_key = "profile-current"

        self._feed_items = []
        self._stories_items = []
        self._pages = {}

        self._require_login_actions = []
        self._require_login_widgets = []
        self._view_nav_actions = {}
        self._home_mode_actions = {}
        self._nav_buttons = {}

        self._profile_pic_url = ""

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._build_menu_bar()
        self._build_toolbar()
        root.addWidget(self.toolbar)
        self.toolbar.setVisible(False)

        self.content_shell = QFrame()
        shell_layout = QHBoxLayout(self.content_shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)

        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("MainArea")
        shell_layout.addWidget(self.content_stack, 1)

        self.dm_panel = DirectMessagePanel()
        self.dm_panel.setVisible(False)
        self.dm_panel.refresh_btn.clicked.connect(self._on_refresh)
        shell_layout.addWidget(self.dm_panel)

        root.addWidget(self.content_shell, 1)

        # Login page
        self.login_page = LoginPage(client=self.client)
        self.login_page.login_success.connect(self._on_login_success)
        self.content_stack.addWidget(self.login_page)

        # Feed + placeholder pages
        self.feed_page = FeedPage(
            num_columns=self._columns,
            target_rows=self._rows_for_columns(self._columns),
            client=self.client,
        )
        self.feed_page.story_open_requested.connect(self._on_story_open_requested)
        self.content_stack.addWidget(self.feed_page)
        self._pages["Feed"] = self.feed_page

        for name in NAV_PAGES:
            if name == "Feed":
                continue
            page = PlaceholderPage(name)
            self.content_stack.addWidget(page)
            self._pages[name] = page

        self.content_stack.setCurrentWidget(self.login_page)

        self._set_login_state(False)
        self._load_stylesheet()

    # ------------------------------------------------------------------ #
    #  Toolbar
    # ------------------------------------------------------------------ #
    def _build_toolbar(self):
        self.toolbar = QFrame()
        self.toolbar.setObjectName("Toolbar")
        self.toolbar.setFixedHeight(42)

        tb = QHBoxLayout(self.toolbar)
        tb.setContentsMargins(8, 0, 8, 0)
        tb.setSpacing(8)

        # Left group
        left = QFrame()
        left.setObjectName("ToolbarGroup")
        left_layout = QHBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)

        self._tb_back = ToolbarButton("?", "Back")
        self._tb_back.clicked.connect(self._on_back_clicked)
        left_layout.addWidget(self._tb_back)

        self._tb_refresh = ToolbarButton("?", "Reload")
        self._tb_refresh.clicked.connect(self._on_refresh)
        left_layout.addWidget(self._tb_refresh)

        self._tb_layout = ToolbarMenuButton("?", "Layout")
        self._tb_layout.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        layout_menu = QMenu(self._tb_layout)
        layout_menu.clear()
        for key in ("square", "brief", "vertical", "horizontal"):
            layout_menu.addAction(self._layout_actions[key])
        self._tb_layout.setMenu(layout_menu)
        left_layout.addWidget(self._tb_layout)

        tb.addWidget(left)
        tb.addStretch(1)

        # Center group
        center = QFrame()
        center.setObjectName("ToolbarGroup")
        center_layout = QHBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(6)

        self._tb_home = ToolbarMenuButton("?", self.current_home_mode, checkable=True)
        self._tb_home.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        home_menu = QMenu(self._tb_home)
        home_menu.clear()
        for mode in ["Home", "Following", "Favourites"]:
            act = QAction(mode, self, checkable=True)
            act.triggered.connect(lambda checked, m=mode: self._set_home_mode(m))
            self._home_mode_actions[mode] = act
            home_menu.addAction(act)
        self._home_mode_actions["Home"].setChecked(True)
        self._tb_home.setMenu(home_menu)
        self._tb_home.clicked.connect(self._on_home_clicked)
        center_layout.addWidget(self._tb_home)

        self._tb_search = ToolbarButton("?", "Search and Explore", checkable=True)
        self._tb_search.clicked.connect(lambda: self._navigate_to("Search and Explore"))
        center_layout.addWidget(self._tb_search)

        self._tb_reels = ToolbarButton("?", "Reels", checkable=True)
        self._tb_reels.clicked.connect(lambda: self._navigate_to("Reels"))
        center_layout.addWidget(self._tb_reels)

        self._tb_nearby = ToolbarButton("?", "Nearby", checkable=True)
        self._tb_nearby.clicked.connect(lambda: self._navigate_to("Nearby"))
        center_layout.addWidget(self._tb_nearby)

        self._tb_profile = ToolbarMenuButton("?", "Profile", checkable=True)
        self._tb_profile.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        profile_menu = QMenu(self._tb_profile)
        profile_menu.clear()
        profile_menu.addAction(self._edit_profile_act)
        profile_menu.addSeparator()
        profile_menu.addAction(self._new_post_act)
        profile_menu.addAction(self._new_story_act)
        profile_menu.addAction(self._new_reel_act)
        profile_menu.addSeparator()
        profile_menu.addAction(self._add_account_act)
        profile_menu.addAction(self._logout_act)
        self._tb_profile.setMenu(profile_menu)
        self._tb_profile.clicked.connect(lambda: self._navigate_to("Profile"))
        center_layout.addWidget(self._tb_profile)

        tb.addWidget(center)
        tb.addStretch(1)

        # Right group
        right = QFrame()
        right.setObjectName("ToolbarGroup")
        right_layout = QHBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(4)

        self._tb_post = ToolbarMenuButton("?", "Post")
        self._tb_post.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        post_menu = QMenu(self._tb_post)
        post_menu.clear()
        post_menu.addAction(self._new_post_act)
        post_menu.addAction(self._new_story_act)
        post_menu.addAction(self._new_reel_act)
        self._tb_post.setMenu(post_menu)
        right_layout.addWidget(self._tb_post)

        self._tb_bookmark = ToolbarButton("??", "Bookmarks", checkable=True)
        self._tb_bookmark.clicked.connect(self._on_bookmark_clicked)
        right_layout.addWidget(self._tb_bookmark)

        self._tb_notifs = ToolbarButton("?", "Notifs")
        self._tb_notifs.clicked.connect(lambda: self._navigate_to("News"))
        right_layout.addWidget(self._tb_notifs)

        self._tb_dm = ToolbarButton("?", "Direct Message")
        self._tb_dm.clicked.connect(self._on_direct_message_clicked)
        right_layout.addWidget(self._tb_dm)

        tb.addWidget(right)

        self._nav_buttons = {
            "Feed": self._tb_home,
            "Search and Explore": self._tb_search,
            "Reels": self._tb_reels,
            "Nearby": self._tb_nearby,
            "Profile": self._tb_profile,
        }

        self._require_login_widgets.extend([
            self._tb_back,
            self._tb_refresh,
            self._tb_layout,
            self._tb_home,
            self._tb_search,
            self._tb_reels,
            self._tb_nearby,
            self._tb_profile,
            self._tb_post,
            self._tb_bookmark,
            self._tb_notifs,
            self._tb_dm,
        ])

    # ------------------------------------------------------------------ #
    #  Menu Bar
    # ------------------------------------------------------------------ #
    def _build_menu_bar(self):
        mb = self.menuBar()
        mb.setObjectName("MainMenuBar")

        # -- File --
        file_menu = mb.addMenu("File")
        quit_act = QAction("Quit", self)
        quit_act.setShortcut("Ctrl+Q")
        quit_act.triggered.connect(QApplication.quit)
        file_menu.addAction(quit_act)

        # -- View --
        self.view_menu = mb.addMenu("View")

        self._back_act = QAction("Back", self)
        self._back_act.setShortcut("Backspace")
        self._back_act.triggered.connect(self._on_back_clicked)
        self.view_menu.addAction(self._back_act)
        self._require_login_actions.append(self._back_act)

        self._refresh_act = QAction("Refresh", self)
        self._refresh_act.setShortcut("Ctrl+R")
        self._refresh_act.triggered.connect(self._on_refresh)
        self.view_menu.addAction(self._refresh_act)
        self._require_login_actions.append(self._refresh_act)

        self.view_menu.addSeparator()

        nav_group = QActionGroup(self)
        nav_group.setExclusive(True)

        for name in ["Feed", "Search and Explore", "Reels", "Profile", "Nearby"]:
            act = QAction(name, self, checkable=True)
            if name == "Feed":
                act.setChecked(True)
            act.triggered.connect(lambda checked, n=name: self._navigate_to(n))
            nav_group.addAction(act)
            self.view_menu.addAction(act)
            self._view_nav_actions[name] = act
            self._require_login_actions.append(act)

        self.view_menu.addSeparator()

        for name in ["Bookmarks", "News", "Direct Message"]:
            act = QAction(name, self, checkable=True)
            act.triggered.connect(lambda checked, n=name: self._navigate_to(n))
            nav_group.addAction(act)
            self.view_menu.addAction(act)
            self._view_nav_actions[name] = act
            self._require_login_actions.append(act)

        self.view_menu.addSeparator()

        self._zoom_in_act = QAction("Zoom In", self)
        self._zoom_in_act.setShortcut(QKeySequence("Ctrl++"))
        self._zoom_in_act.triggered.connect(self._zoom_in)
        self.view_menu.addAction(self._zoom_in_act)
        self._require_login_actions.append(self._zoom_in_act)

        self._zoom_out_act = QAction("Zoom Out", self)
        self._zoom_out_act.setShortcut(QKeySequence("Ctrl+-"))
        self._zoom_out_act.triggered.connect(self._zoom_out)
        self.view_menu.addAction(self._zoom_out_act)
        self._require_login_actions.append(self._zoom_out_act)

        self.view_menu.addSeparator()

        self._full_images_act = QAction("Show Full Images", self, checkable=True)
        self.view_menu.addAction(self._full_images_act)
        self._require_login_actions.append(self._full_images_act)

        fullscreen_act = QAction("Full Screen", self)
        fullscreen_act.setShortcut("F11")
        fullscreen_act.triggered.connect(self._toggle_fullscreen)
        self.view_menu.addAction(fullscreen_act)

        # -- Layout --
        layout_menu = mb.addMenu("Layout")
        self._layout_actions = {}
        layout_group = QActionGroup(self)
        layout_group.setExclusive(True)

        for name in ["Square", "Brief", "Vertical", "Horizontal"]:
            act = QAction(name, self, checkable=True)
            if name == "Square":
                act.setChecked(True)
            act.triggered.connect(lambda checked, n=name: self._set_layout(n.lower()))
            layout_group.addAction(act)
            layout_menu.addAction(act)
            self._layout_actions[name.lower()] = act
            self._require_login_actions.append(act)

        # -- Account --
        account_menu = mb.addMenu("Account")

        self._edit_profile_act = QAction("Edit Profile...", self)
        account_menu.addAction(self._edit_profile_act)
        self._require_login_actions.append(self._edit_profile_act)

        account_menu.addSeparator()

        self._new_post_act = QAction("Add New Post...", self)
        account_menu.addAction(self._new_post_act)
        self._require_login_actions.append(self._new_post_act)

        self._new_story_act = QAction("Add New Story...", self)
        account_menu.addAction(self._new_story_act)
        self._require_login_actions.append(self._new_story_act)

        self._new_reel_act = QAction("Add New Reel...", self)
        account_menu.addAction(self._new_reel_act)
        self._require_login_actions.append(self._new_reel_act)

        account_menu.addSeparator()

        self._add_account_act = QAction("Add Account...", self)
        account_menu.addAction(self._add_account_act)

        self._logout_act = QAction("Log Out", self)
        self._logout_act.triggered.connect(self._on_logout)
        account_menu.addAction(self._logout_act)
        self._require_login_actions.append(self._logout_act)

        # -- Tools --
        tools_menu = mb.addMenu("Tools")

        reset_act = QAction("Reset Grids", self)
        reset_act.setShortcut("Ctrl+Shift+R")
        tools_menu.addAction(reset_act)

        prefs_act = QAction("Preferences", self)
        prefs_act.setShortcut("Ctrl+,")
        prefs_act.triggered.connect(self._show_preferences)
        tools_menu.addAction(prefs_act)

        # -- Help --
        help_menu = mb.addMenu("Help")
        help_menu.addAction(QAction("Get Support", self))
        help_menu.addAction(QAction("Check for Updates...", self))
        license_menu = help_menu.addMenu("License")
        license_menu.addAction(QAction("View License", self))
        help_menu.addSeparator()
        help_menu.addAction(QAction("Terms of Use", self))
        help_menu.addAction(QAction("Privacy Policy", self))
        help_menu.addAction(QAction("About", self))

    # ------------------------------------------------------------------ #
    #  State helpers
    # ------------------------------------------------------------------ #
    def _rows_for_columns(self, columns):
        return 2 if columns <= 4 else 3

    def _capture_state(self):
        return {
            "page": self._current_page_name,
            "dm_open": self._dm_open,
            "story_open": self.feed_page.is_story_viewer_open(),
        }

    def _push_history_state(self):
        if self._restoring_state or not self._logged_in:
            return
        state = self._capture_state()
        if self._history_stack and self._history_stack[-1] == state:
            return
        self._history_stack.append(state)

    def _apply_state(self, state):
        self._restoring_state = True
        try:
            if self.feed_page.is_story_viewer_open() and not state.get("story_open", False):
                self.feed_page.close_story_viewer()

            self._set_dm_open(state.get("dm_open", False), add_history=False)
            self._navigate_to(state.get("page", "Feed"), add_history=False)
        finally:
            self._restoring_state = False

    def _set_dm_open(self, opened, add_history=True):
        if opened == self._dm_open:
            return

        if add_history:
            self._push_history_state()

        self._dm_open = opened
        self.dm_panel.setVisible(opened)

    def _set_login_state(self, logged_in):
        self._logged_in = logged_in
        for act in self._require_login_actions:
            act.setEnabled(logged_in)
        for widget in self._require_login_widgets:
            widget.setEnabled(logged_in)

    # ------------------------------------------------------------------ #
    #  Navigation
    # ------------------------------------------------------------------ #
    def _navigate_to(self, name, add_history=True):
        if name not in self._pages:
            return

        if add_history and (
            name != self._current_page_name
            or self._dm_open
            or self.feed_page.is_story_viewer_open()
        ):
            self._push_history_state()

        self.content_stack.setCurrentWidget(self._pages[name])
        self._current_page_name = name

        if name in self._view_nav_actions:
            self._view_nav_actions[name].setChecked(True)

        for btn_name, btn in self._nav_buttons.items():
            btn.setChecked(btn_name == name)

        if name == "Profile":
            active_user = getattr(self.client, "_active_username", "") if self.client else ""
            self._current_profile_key = active_user or "profile-current"

        self._update_bookmark_state()

    def _set_home_mode(self, mode):
        self.current_home_mode = mode
        self._tb_home.setToolTip(mode)
        action = self._home_mode_actions.get(mode)
        if action:
            action.setChecked(True)

    # ------------------------------------------------------------------ #
    #  Toolbar events
    # ------------------------------------------------------------------ #
    def _on_back_clicked(self):
        if not self._logged_in:
            return

        if self._history_stack:
            self._apply_state(self._history_stack.pop())
            return

        if self.feed_page.is_story_viewer_open():
            self.feed_page.close_story_viewer()
            return

        if self._dm_open:
            self._set_dm_open(False, add_history=False)

    def _on_home_clicked(self):
        self._navigate_to("Feed")

    def _on_direct_message_clicked(self):
        if not self._logged_in:
            return
        self._set_dm_open(not self._dm_open, add_history=True)

    def _on_bookmark_clicked(self, checked):
        if self._current_page_name != "Profile":
            self._tb_bookmark.setChecked(False)
            return

        key = self._current_profile_key
        if checked:
            self._bookmarked_profiles.add(key)
        else:
            self._bookmarked_profiles.discard(key)

    def _update_bookmark_state(self):
        is_profile = self._current_page_name == "Profile"
        self._tb_bookmark.setEnabled(is_profile and self._logged_in)
        self._tb_bookmark.setToolTip("Bookmarks")

        if not is_profile:
            self._tb_bookmark.setChecked(False)
            return

        self._tb_bookmark.setChecked(self._current_profile_key in self._bookmarked_profiles)

    def _on_story_open_requested(self, story_info):
        self._push_history_state()

    # ------------------------------------------------------------------ #
    #  Layout + Zoom
    # ------------------------------------------------------------------ #
    def _set_layout(self, layout_name):
        cols = {
            "square": 4,
            "brief": 3,
            "vertical": 5,
            "horizontal": 7,
        }
        self._columns = cols.get(layout_name, DEFAULT_COLS)
        self._rebuild_feed()

    def _zoom_in(self):
        if self._columns > MIN_COLS:
            self._columns -= 1
            self._rebuild_feed()

    def _zoom_out(self):
        if self._columns < MAX_COLS:
            self._columns += 1
            self._rebuild_feed()

    def _rebuild_feed(self):
        target_rows = self._rows_for_columns(self._columns)
        self.feed_page.set_grid_layout(self._columns, target_rows)
        self.feed_page.set_feed(self._feed_items)
        self._navigate_to("Feed", add_history=False)

    # ------------------------------------------------------------------ #
    #  Window actions
    # ------------------------------------------------------------------ #
    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _show_preferences(self):
        dlg = PreferencesDialog(self)
        dlg.exec()

    # ------------------------------------------------------------------ #
    #  Refresh + data
    # ------------------------------------------------------------------ #
    def _on_refresh(self):
        if self._logged_in:
            self._load_feed_data()

    def show_feed(self):
        self._set_login_state(True)
        self.toolbar.setVisible(True)
        self.feed_page.set_client(self.client)

        self._history_stack.clear()
        self._set_dm_open(False, add_history=False)
        self._navigate_to("Feed", add_history=False)

        self._load_feed_data()

    def _load_feed_data(self):
        if not self.client:
            return
        self._feed_loader = FeedLoaderThread(self.client)
        self._feed_loader.feed_loaded.connect(self._on_feed_loaded)
        self._feed_loader.stories_loaded.connect(self._on_stories_loaded)
        self._feed_loader.start()

    def _on_feed_loaded(self, items):
        self._feed_items = items
        self.feed_page.set_feed(items)

    def _on_stories_loaded(self, stories):
        self._stories_items = stories
        self.feed_page.set_stories(stories)
        self._update_profile_icon_from_stories(stories)

    def _update_profile_icon_from_stories(self, stories):
        if not stories:
            return

        active_user = getattr(self.client, "_active_username", "") if self.client else ""
        pick = None

        if active_user:
            for story in stories:
                if story.get("username", "") == active_user:
                    pick = story
                    break

        if not pick:
            pick = stories[0]

        url = pick.get("profile_pic_url", "")
        if not url or url == self._profile_pic_url:
            return

        self._profile_pic_url = url
        queue_image_download(url, self._on_profile_icon_downloaded)

    def _on_profile_icon_downloaded(self, url, path):
        if url != self._profile_pic_url or not path:
            return

        pm = QPixmap(path)
        if pm.isNull():
            return

        pm = pm.scaled(18, 18, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
        canvas = QPixmap(18, 18)
        canvas.fill(Qt.GlobalColor.transparent)

        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addEllipse(0, 0, 18, 18)
        painter.setClipPath(clip)
        painter.drawPixmap(0, 0, 18, 18, pm)
        painter.end()

        self._tb_profile.setText("")
        self._tb_profile.setIcon(QIcon(canvas))
        self._tb_profile.setIconSize(canvas.size())

    # ------------------------------------------------------------------ #
    #  Login / Logout
    # ------------------------------------------------------------------ #
    def _on_login_success(self):
        self.show_feed()

    def _on_logout(self):
        if self.client:
            try:
                self.client.logout("")
            except Exception:
                pass
        QApplication.quit()

    # ------------------------------------------------------------------ #
    #  Styles
    # ------------------------------------------------------------------ #
    def _load_stylesheet(self):
        try:
            import os
            qss_path = os.path.join(os.path.dirname(__file__), "..", "assets", "styles", "modern.qss")
            with open(qss_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            print(f"Could not load stylesheet: {e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
