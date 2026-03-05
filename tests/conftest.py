import os
import sys
import pytest
from unittest.mock import MagicMock

# Add grids_2.0 to path so tests can find the modules
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "grids_2.0"))

from core.client import ClientWrapper

@pytest.fixture
def mock_client():
    client = MagicMock(spec=ClientWrapper)
    client._active_username = "testuser"
    client.login_from_session.return_value = True
    
    # Mock data
    client.get_feed_web.return_value = [
        {"pk": f"m_{i}", "image_url": "mock.jpg", "username": f"user_{i}"} 
        for i in range(20)
    ]
    client.get_stories_tray_web.return_value = [
        {"username": "testuser", "profile_pic_url": "mock_pfp.jpg", "has_unseen": True},
        {"username": "friend1", "profile_pic_url": "friend1.jpg", "has_unseen": False},
    ]
    
    return client

@pytest.fixture
def app(qtbot, mock_client):
    from ui.main_window import MainWindow
    window = MainWindow(client=mock_client)
    
    # Mock show_feed to be synchronous and not trigger background threads
    def mock_show_feed():
        window._set_login_state(True)
        window.toolbar.setVisible(True)
        window.feed_page.set_client(window.client)
        window._history_stack.clear()
        window._set_dm_open(False, add_history=False)
        window._navigate_to("Feed", add_history=False)
        # Manually trigger the callbacks that the thread would usually trigger
        window._on_feed_loaded(mock_client.get_feed_web())
        window._on_stories_loaded(mock_client.get_stories_tray_web())

    window.show_feed = mock_show_feed
    window.show() # Ensure window is shown so isVisible() works correctly
    qtbot.add_widget(window)
    return window
