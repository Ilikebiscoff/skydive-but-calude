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
print([a for a in apps if 'claude' in a.lower()] or f'not among {len(apps)} apps')
name = h.match_app("claude", apps)
print("in the Start menu as:", name)
if name:
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + apps[name]])
else:
    ps = ("Get-AppxPackage *claude* | Format-List Name,InstallLocation,Status; "
          "Get-ChildItem \"$env:LOCALAPPDATA\",\"$env:ProgramFiles\" -Recurse -Depth 4 -Filter claude.exe -EA 0 | % FullName; "
          "Get-ChildItem \"$env:APPDATA\\Microsoft\\Windows\\Start Menu\",\"$env:ProgramData\\Microsoft\\Windows\\Start Menu\" "
          "-Recurse -Filter *claude* | % FullName; Get-StartApps | ? Name -like '*claude*'")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    print(out)
    exes = [x.strip() for x in out.splitlines() if x.strip().lower().endswith("claude.exe") and ":\\" in x[:4]]
    where = [x.split(":", 1)[1].strip() for x in out.splitlines() if x.startswith("InstallLocation")]
    exes += [str(p) for d in where if d for p in Path(d).rglob("claude.exe")]
    print("starting:", exes[:1])
    if exes:
        subprocess.Popen([exes[0]])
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
print("in the Start menu now as:", h.match_app("claude", h.start_apps()))
pc.shot()[0].save("results/real_claude.png")
