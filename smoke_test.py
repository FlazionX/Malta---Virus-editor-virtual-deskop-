"""Headless regression checks for Kran Generator."""
import json
import os
import tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel
import main
from main import MaltaWindow

class _DialogStub:
    save_path = ""
    open_path = ""

    @staticmethod
    def getSaveFileName(*args, **kwargs):
        return (_DialogStub.save_path, "Malta Project (*.vlp)")

    @staticmethod
    def getOpenFileName(*args, **kwargs):
        return (_DialogStub.open_path, "Malta Project (*.vlp)")


class _MessageBoxStub:
    @staticmethod
    def critical(*args, **kwargs):
        return None


main.QFileDialog = _DialogStub
main.QMessageBox = _MessageBoxStub

app = QApplication.instance() or QApplication([])
window = MaltaWindow()
window.show()
app.processEvents()

assert window.desktop is not None, "Virtual desktop was not created"
assert window.timeline_list is not None, "Timeline was not created"
assert window.pages["Dashboard"].scroll.widgetResizable(), "Dashboard page is not scrollable"
assert window.pages["Learning"].scroll.widgetResizable(), "Learning page is not scrollable"
assert window.pages["Scenario"].scroll.widgetResizable(), "Scenario builder page is not scrollable"
assert window.timeline.isHidden(), "Legacy timeline panel should be hidden"
assert any("Добро пожаловать" in label.text() for label in window.pages["Dashboard"].findChildren(QLabel)), "Russian dashboard intro is missing"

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

# The user-facing builder is a simple action-card list, not a visible timeline.
assert window.select_tool("Scenario"), "Scenario builder navigation failed"
window.add_scenario_card("Мем-уведомление", "Messages", 5)
assert window.timeline_list.count() == 2, "Scenario card was not added"
assert "Мем-уведомление" in window.timeline_list.item(1).text(), "Scenario card label missing"
window.timeline_list.setCurrentRow(1)
window.scenario_duration.setValue(9)
window._apply_scenario_duration()
assert (window.timeline_list.item(1).data(main.Qt.UserRole) or {}).get("duration") == 9, "Scenario duration editing failed"
window.remove_timeline_event()
assert window.timeline_list.count() == 1, "Scenario card removal failed"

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
    _DialogStub.save_path = project_path
    window.save_project()
    assert os.path.isfile(project_path), "Project file was not saved"
    _DialogStub.open_path = project_path
    window.open_project()
    assert window.project_name == "Untitled project", "Project round-trip changed project name"

    bad_path = os.path.join(temp_dir, "broken.vlp")
    with open(bad_path, "w", encoding="utf-8") as file:
        json.dump({"app": "Malta", "timeline": {}, "audio": []}, file)
    _DialogStub.open_path = bad_path
    window.open_project()
    assert window.timeline_list.count() == 2, "Malformed project altered the current timeline"

window.reset_desktop()
app.processEvents()
assert not desktop.frame_objects, "Desktop reset left frame objects behind"

# Kran Generator effect library must expose more than 250 individually checkable effects.
from effect_catalog import EFFECT_CATALOG, EFFECT_CATEGORIES
assert len(EFFECT_CATALOG) >= 250, "Kran effect catalogue must contain 250+ effects"
assert len({effect["id"] for effect in EFFECT_CATALOG}) == len(EFFECT_CATALOG), "Effect IDs must be unique"
assert len(EFFECT_CATEGORIES) >= 10, "Effect categories are missing"

# Emergency stop is a visible page with a configurable app-local shortcut.
assert window.select_tool("Emergency Stop"), "Emergency Stop page navigation failed"
assert window.emergency_shortcut.context() == main.Qt.WindowShortcut, "Emergency shortcut must stay inside the app window"
window.emergency_key_edit.setKeySequence(main.QKeySequence("Ctrl+Alt+F11"))
window.apply_emergency_shortcut()
assert window.emergency_shortcut.key().toString(main.QKeySequence.PortableText) == "Ctrl+Alt+F11", "Emergency shortcut was not applied"
window.emergency_hotkey_enabled.setChecked(False)
assert not window.emergency_shortcut.isEnabled(), "Emergency shortcut should be disabled when checkbox is off"
window.emergency_hotkey_enabled.setChecked(True)
assert window.emergency_shortcut.isEnabled(), "Emergency shortcut should re-enable when checkbox is on"
window.play_timeline()
window.emergency_stop_simulation()
assert not window.timeline_playing, "Emergency stop did not stop scenario playback"
assert window.desktop.effect_overlay.isHidden(), "Emergency stop left a visual effect active"
assert window.select_tool("Visual Effects"), "Visual Effects page navigation failed"
assert window.effect_catalog_list.count() == len(EFFECT_CATALOG), "Effect UI does not show the full catalogue"
first_effect = window.effect_catalog_list.item(0)
first_effect.setCheckState(main.Qt.Checked)
window.add_checked_catalog_effects()
assert any((window.timeline_list.item(i).data(main.Qt.UserRole) or {}).get("effect_id") == first_effect.data(main.Qt.UserRole)["id"]
           for i in range(window.timeline_list.count())), "Checked catalogue effect was not added to scenario"

window.close()
app.processEvents()
print("Kran Generator regression smoke test: PASS ({} effects)".format(len(EFFECT_CATALOG)))
