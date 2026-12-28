"""The window to paste a key. Runs with the Python of the system (GTK 3). It shows only the number of characters.
The key goes through a pipe to "mfs key keep", which checks it and stores it. It is never an argument, a file or a log line."""
import os
import subprocess
import sys

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

name, what, python = sys.argv[1:4]
stored = []
w = Gtk.Window(title="Key for Maltego for Space", default_width=560, border_width=18)
w.set_keep_above(True)
w.set_position(Gtk.WindowPosition.CENTER)
b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
w.add(b)
label = Gtk.Label(label=f"{what}\nPaste the key here (Ctrl+V). Then click Check and Save.", xalign=0, wrap=True)
field = Gtk.Entry(visibility=False, activates_default=True)
text = Gtk.Label(label="0 characters", xalign=0, wrap=True)
row = Gtk.Box(spacing=12)
save, end = Gtk.Button(label="Check and Save"), Gtk.Button(label="Close")
row.pack_end(save, False, False, 0)
row.pack_end(end, False, False, 0)
for x in (label, field, text, row):
    b.pack_start(x, False, False, 0)
field.connect("changed", lambda _: text.set_text(f"{len(''.join(field.get_text().split()))} characters"))


def go():
    app = os.environ["MFS_APP"]
    p = subprocess.run([python, "-W", "ignore", "-m", "mfs", "key", "keep", name], input=field.get_text(), text=True, capture_output=True,
                       cwd=app, env=dict(os.environ, PYTHONPATH=app))
    out = (p.stdout.strip().splitlines() or ["The program gave no answer."])[-1]
    save.set_sensitive(True)
    if out == "ok":
        stored.append(1)
        field.set_text("")
        text.set_text("The key works. It is stored in the system key store. You can close this window.")
        end.grab_focus()
    else:
        text.set_text(out)
    return False


def start(*_):
    if save.get_sensitive():
        save.set_sensitive(False)
        text.set_text("Checking the key.")
        GLib.timeout_add(50, go)


save.connect("clicked", start)
field.connect("activate", start)
end.connect("clicked", lambda _: w.destroy())
w.connect("destroy", Gtk.main_quit)
w.show_all()
Gtk.main()
sys.exit(0 if stored else 3)      # 3: closed, and nothing was stored
