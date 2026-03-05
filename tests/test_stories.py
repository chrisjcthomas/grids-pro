import pytest
from PySide6.QtCore import Qt

def test_stories_row_compactness(app):
    """Verify that the Stories rail maintains its compact footprint (74px height)."""
    app.show_feed()
    stories_row = app.feed_page.stories_row
    
    # Policy: Height must be exactly 74px
    assert stories_row.height() == 74
    
    # Internal layout margins should be tight
    layout = stories_row._layout
    assert layout.contentsMargins().top() <= 2
    assert layout.contentsMargins().bottom() <= 2

def test_story_avatar_size(app):
    """Verify that individual story avatars are compact (56x68)."""
    app.show_feed()
    stories_row = app.feed_page.stories_row
    
    # Check if we have at least one story (from mock_client)
    # The first story added is at index 0 (insertWidget inserts at count-1)
    if stories_row._layout.count() > 1:
        avatar = stories_row._layout.itemAt(0).widget()
        assert avatar.width() == 56
        assert avatar.height() == 68

def test_story_click_signal(app, qtbot):
    """Verify that clicking a story avatar triggers the story_clicked signal."""
    app.show_feed()
    stories_row = app.feed_page.stories_row
    
    # Spy on the signal
    with qtbot.waitSignal(stories_row.story_clicked, timeout=2000) as blocker:
        if stories_row._layout.count() > 1:
            avatar = stories_row._layout.itemAt(0).widget()
            qtbot.mouseClick(avatar, Qt.LeftButton)
    
    assert blocker.signal_triggered
    assert blocker.args[0]["username"] == "testuser"
