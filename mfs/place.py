"""Puts the window of Maltego at the left and the copilot at the right. Runs with the Python of the system (GTK 3)."""
import sys

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Wnck  # noqa: E402


def turn():
    while Gtk.events_pending():
        Gtk.main_iteration()


def main(part: float) -> int:
    s = Wnck.Screen.get_default()
    s.force_update()
    turn()
    find = lambda f: next((w for w in reversed(s.get_windows_stacked()) if w.get_window_type() == Wnck.WindowType.NORMAL and f(w)), None)
    left = find(lambda w: w.get_name().startswith("Maltego "))
    right = find(lambda w: "maltego-for-space-copilot" in (w.get_class_group_name() or "").lower())
    if not left or not right:
        return 1
    from gi.repository import Gdk
    area = Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)
    a = area.get_workarea()
    wide = max(380, int(a.width * part))
    bits = Wnck.WindowMoveResizeMask
    for w, x, size in ((right, a.x + a.width - wide, wide), (left, a.x, a.width - wide)):
        if w.is_minimized():
            w.unminimize(Gtk.get_current_event_time())
        w.unmaximize()
        turn()
        w.set_geometry(Wnck.WindowGravity.STATIC, bits.X | bits.Y | bits.WIDTH | bits.HEIGHT, x, a.y, size, a.height)
        turn()
    return 0


sys.exit(main(float(sys.argv[1])))
