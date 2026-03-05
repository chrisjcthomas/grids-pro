from PySide6.QtWidgets import QWidget, QVBoxLayout, QStackedLayout
from PySide6.QtCore import Signal

from ui.stories_row import StoriesRow
from ui.grid_view import MultiColumnFeed
from ui.story_viewer import StoryViewer


class FeedPage(QWidget):
    story_open_requested = Signal(dict)

    def __init__(self, num_columns=4, target_rows=2, client=None, parent=None):
        super().__init__(parent)
        self.num_columns = num_columns
        self.target_rows = target_rows
        self.client = client

        # Use stacked layout so story viewer can overlay the feed
        self._stack = QStackedLayout(self)
        self._stack.setStackingMode(QStackedLayout.StackingMode.StackAll)

        # Base feed content
        self._feed_widget = QWidget()
        feed_layout = QVBoxLayout(self._feed_widget)
        feed_layout.setContentsMargins(0, 0, 0, 0)
        feed_layout.setSpacing(0)

        self.stories_row = StoriesRow()
        self.stories_row.story_clicked.connect(self._on_story_clicked)
        feed_layout.addWidget(self.stories_row)

        self.grid = MultiColumnFeed(num_columns=num_columns, target_rows=target_rows)
        feed_layout.addWidget(self.grid)

        self._stack.addWidget(self._feed_widget)

        # Story viewer overlay (hidden by default)
        self.story_viewer = StoryViewer(client=self.client)
        self.story_viewer.setVisible(False)
        self.story_viewer.closed.connect(self._on_story_viewer_closed)
        self._stack.addWidget(self.story_viewer)

    def set_client(self, client):
        self.client = client
        self.story_viewer.client = client

    def set_grid_layout(self, num_columns, target_rows):
        self.num_columns = num_columns
        self.target_rows = target_rows
        self.grid.set_layout(num_columns, target_rows)

    def set_stories(self, stories_list):
        self.stories_row.set_stories(stories_list)

    def set_feed(self, feed_items):
        self.grid.clear_items()
        for item in feed_items:
            self.grid.add_item(item)

    def add_item(self, media_info):
        self.grid.add_item(media_info)

    def is_story_viewer_open(self):
        return self.story_viewer.isVisible() and self._stack.currentWidget() == self.story_viewer

    def close_story_viewer(self):
        if self.is_story_viewer_open():
            self.story_viewer.close_viewer()

    def _on_story_clicked(self, story_info):
        self.story_open_requested.emit(story_info)
        if self.client:
            self.story_viewer.open_story(story_info)
            self._stack.setCurrentWidget(self.story_viewer)

    def _on_story_viewer_closed(self):
        self._stack.setCurrentWidget(self._feed_widget)
