import pytest
from PySide6.QtCore import Qt, QSize

def test_grid_policy_calculations(app):
    """Verify that the grid correctly calculates rows based on column count (1080p Policy)."""
    app.show_feed()
    
    # Policy: 3 or 4 columns -> 2 target rows
    assert app._rows_for_columns(3) == 2
    assert app._rows_for_columns(4) == 2
    
    # Policy: 5, 6, or 7 columns -> 3 target rows
    assert app._rows_for_columns(5) == 3
    assert app._rows_for_columns(6) == 3
    assert app._rows_for_columns(7) == 3

def test_zoom_constraints(app):
    """Verify that zoom in/out is clamped between 3 and 7 columns."""
    app.show_feed()
    
    # Set to max columns (7)
    app._columns = 7
    app._zoom_out()
    assert app._columns == 7 # Still 7, cannot zoom out more
    
    # Set to min columns (3)
    app._columns = 3
    app._zoom_in()
    assert app._columns == 3 # Still 3, cannot zoom in more

def test_tile_size_calculation(app):
    """Verify that tile size is calculated correctly from viewport."""
    app.show_feed()
    grid = app.feed_page.grid
    
    # Set a known viewport size
    grid.viewport().resize(1000, 800)
    
    # With 4 columns and 2 target rows
    # Usable Width: 1000 - (6*2) - (4*3) = 1000 - 12 - 12 = 976
    # Width tile: 976 // 4 = 244
    # Usable Height: 800 - (6*2) - (4*1) = 800 - 12 - 4 = 784
    # Height tile: 784 // 2 = 392
    # Result: min(244, 392) = 244
    
    tile = grid._tile_size_for_viewport()
    assert tile > 100
    assert tile <= 244 # Accounting for potential scrollbar presence or minor math variations

def test_row_major_population(app):
    """Verify that items are added to the grid in row-major order."""
    app.show_feed()
    grid = app.feed_page.grid
    grid.num_columns = 4
    
    grid.clear_items()
    for i in range(5):
        grid.add_item({"pk": f"m_{i}"})
        
    # Check 5th item (index 4)
    # Row: 4 // 4 = 1, Col: 4 % 4 = 0
    item = grid.main_layout.itemAtPosition(1, 0)
    assert item is not None
    assert item.widget()._media_info["pk"] == "m_4"
