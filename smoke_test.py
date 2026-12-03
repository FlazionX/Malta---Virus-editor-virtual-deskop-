"""Headless smoke checks for the Malta desktop and timeline."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from main import MaltaWindow

app = QApplication.instance() or QApplication([])
window = MaltaWindow()
window.show()
app.processEvents()

assert window.desktop is not None, "Virtual desktop was not created"
assert window.timeline_list is not None, "Timeline was not created"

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

# Exercise the full text-clip style contract, including newer formatting options.
window.desktop.show_text_clip("Malta smoke test", **window._text_clip_style())
app.processEvents()

window.play_timeline()
app.processEvents()
assert window.timeline_playing, "Timeline did not enter playback"
window.stop_timeline()
assert not window.timeline_playing, "Timeline did not stop"

window.reset_desktop()
app.processEvents()
assert not desktop.frame_objects, "Desktop reset left frame objects behind"

window.close()
app.processEvents()
print("Malta smoke test: PASS")
