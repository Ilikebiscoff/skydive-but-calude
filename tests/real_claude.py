"""The real Claude app, signed out: does Hands find its window and read it? Never put a login here."""
import ctypes, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
sys.path.insert(0, "src")
import subprocess
import hands as h

pc = h.PC(h.Shared())
apps = h.start_apps()
name = h.match_app("claude", apps)
print("in the Start menu as:", name)
if name:
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + apps[name]])
end, w = time.time() + 60, None
while not w and time.time() < end:
    time.sleep(1)
    w = h.claude_window(pc)
print("Hands finds its window:", bool(w))
time.sleep(12)
for x in pc.all():
    print("window:", pc.info(x), pc.rect(x))
w = h.claude_window(pc)
if w:
    for i in pc.scan(w)[:60]:
        print("  ", i.kind, repr(i.name[:90]))
    print("message box:", h.message_box(pc, w), " busy:", h.claude_busy(pc))
pc.shot()[0].save("results/real_claude.png")
