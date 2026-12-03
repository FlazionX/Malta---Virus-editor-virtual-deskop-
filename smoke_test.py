"""Headless regression checks for Malta's GUI, timeline and project handling."""
import json
import os
import tempfile
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from main import MaltaWindow

app = QApplication.instance() or QApplication([])
window = MaltaWindow()
window.show()
app.processEvents()

assert window.desktop is not None, "Virtual desktop was not created"
assert window.timeline_list is not None, "Timeline was not created"

# Language switching must preserve both translations and tool navigation.
window.change_language("English")
assert window.select_tool("Процесс"), "Process page navigation failed in English"
window.change_language("Русский")
assert window.select_tool("Процесс"), "Process page navigation failed in Russian"

desktop = window.desktop
frame = desktop.add_frame_object(
    "Smoke test",
    {
        "font_family": "Segoe UI",
        "font_size": 14,
        "text_color": "#202020",
        "background_color": "#eeeeee",
        "border_color": "#777777",
        "border_width": 1,
        "padding": 12,
        "radius": 3,
        "alignment": "left",
        "bold": True,
        "italic": False,
    },
    [30, 30, 320, 120],
)
window._refresh_frame_object_list(desktop.frame_objects.index(frame))
window.add_frame_object_to_timeline()

snapshot = window._timeline_snapshot()
assert len(snapshot) == 1, "Frame event was not added"
assert snapshot[0].get("frame_event") is True, "Frame event metadata was lost"
assert snapshot[0].get("frame_style", {}).get("radius") == 3, "Frame style was not preserved"

# Check timeline snapshot/undo/redo contracts.
window.add_event("Smoke effect")
assert window.timeline_list.count() == 2, "Timeline event was not added"
window.undo_timeline()
assert window.timeline_list.count() == 1, "Timeline undo failed"
window.redo_timeline()
assert window.timeline_list.count() == 2, "Timeline redo failed"

# Exercise the full text-clip style contract.
desktop.show_text_clip("Malta smoke test", **window._text_clip_style())
app.processEvents()

window.play_timeline()
app.processEvents()
assert window.timeline_playing, "Timeline did not enter playback"
window.stop_timeline()
assert not window.timeline_playing, "Timeline did not stop"

# Verify project save/load and rejection of malformed project structures.
with tempfile.TemporaryDirectory() as temp_dir:
    project_path = os.path.join(temp_dir, "smoke.vlp")
    with patch.object(QFileDialog, "getSaveFileName", return_value=(project_path, "Malta Project (*.vlp)")):
        window.save_project()
    assert os.path.isfile(project_path), "Project file was not saved"
    with patch.object(QFileDialog, "getOpenFileName", return_value=(project_path, "Malta Project (*.vlp)")):
        window.open_project()
    assert window.project_name == "Untitled project", "Project round-trip changed project name"

    bad_path = os.path.join(temp_dir, "broken.vlp")
    with open(bad_path, "w", encoding="utf-8") as file:
        json.dump({"app": "Malta", "timeline": {}, "audio": []}, file)
    with patch.object(QFileDialog, "getOpenFileName", return_value=(bad_path, "Malta Project (*.vlp)")), \
         patch.object(QMessageBox, "critical", return_value=None):
        window.open_project()
    assert window.timeline_list.count() == 2, "Malformed project altered the current timeline"

window.reset_desktop()
app.processEvents()
assert not desktop.frame_objects, "Desktop reset left frame objects behind"

window.close()
app.processEvents()
print("Malta regression smoke test: PASS")
