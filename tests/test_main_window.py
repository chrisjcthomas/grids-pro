import pytest
from PySide6.QtCore import Qt

def test_toolbar_structure(app, qtbot):
    """Verify that all specified toolbar buttons exist and are in the correct groups."""
    # Ensure the toolbar is visible after login
    app.show_feed()
    qtbot.waitUntil(lambda: app.toolbar.isVisible(), timeout=5000)
    assert app.toolbar.isVisible()

    # Left Group
    assert app._tb_back.toolTip() == "Back"
    assert app._tb_refresh.toolTip() == "Reload"
    assert app._tb_layout.toolTip() == "Layout"

    # Center Group
    assert app._tb_home.toolTip() == "Home"
    assert app._tb_search.toolTip() == "Search and Explore"
    assert app._tb_reels.toolTip() == "Reels"
    assert app._tb_nearby.toolTip() == "Nearby"
    assert app._tb_profile.toolTip() == "Profile"

    # Right Group
    assert app._tb_post.toolTip() == "Post"
    assert app._tb_bookmark.toolTip() == "Bookmarks"
    assert app._tb_notifs.toolTip() == "Notifs"
    assert app._tb_dm.toolTip() == "Direct Message"

def test_navigation_history_stack(app, qtbot):
    """Test the navigation history and 'Back' button behavior."""
    app.show_feed()
    qtbot.waitUntil(lambda: app.toolbar.isVisible(), timeout=5000)
    
    # 1. Navigate through pages
    # Home (Feed) is default
    qtbot.waitUntil(lambda: app._tb_search.isEnabled(), timeout=5000)
    qtbot.mouseClick(app._tb_search, Qt.LeftButton)
    assert app._current_page_name == "Search and Explore"
    
    qtbot.waitUntil(lambda: app._tb_reels.isEnabled(), timeout=5000)
    qtbot.mouseClick(app._tb_reels, Qt.LeftButton)
    assert app._current_page_name == "Reels"
    
    # Check history stack length
    assert len(app._history_stack) == 2
    
    # 2. Open DM Drawer
    qtbot.waitUntil(lambda: app._tb_dm.isEnabled(), timeout=5000)
    qtbot.mouseClick(app._tb_dm, Qt.LeftButton)
    assert app._dm_open is True
    assert len(app._history_stack) == 3
    
    # 3. Use Back button
    # First pop: close DM Drawer
    qtbot.waitUntil(lambda: app._tb_back.isEnabled(), timeout=5000)
    qtbot.mouseClick(app._tb_back, Qt.LeftButton)
    assert app._dm_open is False
    assert app._current_page_name == "Reels"
    
    # Second pop: go back to Search and Explore
    qtbot.mouseClick(app._tb_back, Qt.LeftButton)
    assert app._current_page_name == "Search and Explore"
    
    # Third pop: go back to Home
    qtbot.mouseClick(app._tb_back, Qt.LeftButton)
    assert app._current_page_name == "Feed"

def test_home_dropdown_selection(app, qtbot):
    """Verify that selecting from the Home dropdown updates the UI state."""
    app.show_feed()
    qtbot.waitUntil(lambda: app.toolbar.isVisible(), timeout=5000)
    
    # Set to Favourites
    app._set_home_mode("Favourites")
    assert app.current_home_mode == "Favourites"
    assert app._tb_home.toolTip() == "Favourites"
    assert app._home_mode_actions["Favourites"].isChecked()
    
    # Set back to Home
    app._set_home_mode("Home")
    assert app.current_home_mode == "Home"
    assert app._tb_home.toolTip() == "Home"

def test_profile_bookmark_behavior(app, qtbot):
    """Test the UI-first bookmark behavior on the Profile page."""
    app.show_feed()
    qtbot.waitUntil(lambda: app.toolbar.isVisible(), timeout=5000)
    
    # Bookmark should be disabled initially (not on Profile)
    assert not app._tb_bookmark.isEnabled()
    
    # Navigate to Profile
    qtbot.waitUntil(lambda: app._tb_profile.isEnabled(), timeout=5000)
    app._tb_profile.click()
    qtbot.waitUntil(lambda: app._current_page_name == "Profile", timeout=5000)
    assert app._current_page_name == "Profile"
    assert app._tb_bookmark.isEnabled()
    
    # Toggle bookmark
    qtbot.mouseClick(app._tb_bookmark, Qt.LeftButton)
    assert app._current_profile_key in app._bookmarked_profiles
    assert app._tb_bookmark.isChecked()
    
    # Navigate away
    qtbot.waitUntil(lambda: app._tb_search.isEnabled(), timeout=5000)
    qtbot.mouseClick(app._tb_search, Qt.LeftButton)
    assert not app._tb_bookmark.isEnabled()
    assert not app._tb_bookmark.isChecked()
