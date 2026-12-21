"""Optional Mint smoke test with installed daemon and offline weights."""

import sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "center"))
import main as m

w = m.Window()
w.show_all()


def test(kind, request):
    w.entry.set_text(request)
    w.start(kind)
    end = time.monotonic() + 130
    while m.busy:
        while m.G.events_pending():
            m.G.main_iteration_do(False)
        assert time.monotonic() < end
        time.sleep(0.02)
    return w.last


w.provider.set_active(list(m.profiles).index("Offline"))
assert "4" in test("chat", "What is 2 + 2?")
assert "MiB" in test("agent", "Kiểm tra RAM")
print("PASS GTK, local inference, agent and real RAM")
