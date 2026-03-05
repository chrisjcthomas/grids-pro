import pytest
from PySide6.QtCore import Qt

def test_dm_panel_visibility_toggle(app, qtbot):
    """Verify that clicking the DM toolbar button toggles the DM panel visibility."""
    app.show_feed()
    qtbot.waitUntil(lambda: app.toolbar.isVisible(), timeout=5000)
    
    # Initially hidden
    assert not app.dm_panel.isVisible()
    
    # Click to show
    qtbot.waitUntil(lambda: app._tb_dm.isEnabled(), timeout=5000)
    qtbot.mouseClick(app._tb_dm, Qt.LeftButton)
    assert app.dm_panel.isVisible()
    assert app._dm_open is True
    
    # Click again to hide
    qtbot.mouseClick(app._tb_dm, Qt.LeftButton)
    assert not app.dm_panel.isVisible()
    assert app._dm_open is False

def test_dm_panel_content(app):
    """Verify that the DM panel correctly populates the realistic static conversation list."""
    # Note: dm_panel is already initialized in MainWindow constructor
    dm_panel = app.dm_panel
    
    # Check width (Policy: 360px)
    assert dm_panel.width() == 360
    
    # Check if we have the expected number of conversation rows (10 from _SAMPLE_CONVERSATIONS)
    # The layout will have 10 rows plus one stretch (at least 10 items)
    assert dm_panel._list_layout.count() >= 10
    
    # Verify the first row content
    first_row = dm_panel._list_layout.itemAt(0).widget()
    assert first_row.objectName() == "DmRow"
    
    # Find the name label (the first QLabel in the text_col QVBoxLayout)
    # Row structure: QHBoxLayout [QLabel(avatar), QVBoxLayout(text_col), QVBoxLayout(tail)]
    text_col = first_row.layout().itemAt(1).layout()
    name_lbl = text_col.itemAt(0).widget()
    assert name_lbl.text() == "cobe JM | outdoorsy travel"

def test_dm_panel_tabs(app):
    """Verify that the DM panel has the correct UI tabs."""
    dm_panel = app.dm_panel
    assert dm_panel.primary_lbl.text() == "Primary"
    assert dm_panel.general_lbl.text() == "General"
    assert dm_panel.primary_lbl.objectName() == "DmTabActive"
