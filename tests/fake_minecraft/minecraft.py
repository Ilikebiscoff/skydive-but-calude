"""A stand-in for Minecraft, for the tests: a slow launcher that hides itself and starts the game as a separate
program. Everything is drawn as a picture, so like the real game there are no button names to read.

It copies what makes the real game hard to work: blocky letters with a shadow, on speckled buttons over a moving
background, the real menus and labels, a long load, and pausing when another window comes forward. The letters are
drawn here, and nothing in it comes from Mojang.

options.txt next to this file can change it, one thing to a line: size=1280x720, load=33, worlds=2, keep=1 (the
launcher stays open), dark=1 (no moving background). What was clicked goes in state.txt."""
import base64, ctypes, os, random, socket, struct, subprocess, sys, time, tkinter as tk, zlib
from pathlib import Path
here = Path(__file__).resolve().parent
state, options = here / "state.txt", {"size": "854x480", "load": "33", "worlds": "2", "keep": "0", "dark": "0"}
if (here / "options.txt").exists():
    options.update(line.strip().split("=", 1) for line in (here / "options.txt").read_text().splitlines() if "=" in line)
began = time.time()
def note(t):
    with state.open("a") as f: f.write(t + "\n")

# Letters 5 across and 8 down, one base-32 digit to a row.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,:!'()-/%_+?=|", """
EHVHHHH0 UHUHHHU0 EHGGGHE0 UHHHHHU0 VGSGGGV0 VGSGGGG0 FGJHHHE0 HHVHHHH0 S88888S0 11111HE0 HISIHHH0 GGGGGGV0 HRLHHHH0
HPLJHHH0 EHHHHHE0 UHUGGGG0 EHHHHID0 UHUHHHH0 FGE11HE0 V4444440 HHHHHHE0 HHHHAA40 HHHHLRH0 HA4AHHH0 HA444440 V1248GV0
00E1FHF0 GGMPHHU0 00EHGHE0 11DJHHF0 00EHVGF0 68U88880 00FHHF1U GGMPHHH0 G0GGGGG0 10111HHE GGIKOKI0 GGGGGG80 00QLLHH0
00UHHHH0 00EHHHE0 00MPHUGG 00DJHF11 00MPGGG0 00FGE1U0 8S888840 00HHHHF0 00HHHA40 00HHLLF0 00HA4AH0 00HHHF1U 00V248V0
EHJLPHE0 4C4444V0 EH168HV0 EH161HE0 359HV110 VGU11HE0 68GUHHE0 VH124440 EHHEHHE0 EHHF12C0 00000GG0 00000GGG 0GG00GG0
GGGGG0G0 GG000000 48GGG840 G84448G0 000V0000 122448G0 HI2489H0 0000000V 0044V440 EH124040 00V00V00 GGGGGGG0""".split()))
FONT = {c: [int(row, 32) for row in g] for c, g in FONT.items()}
WIDE = {c: max(5 - (row & -row).bit_length() + 1 for row in g if row) for c, g in FONT.items()} | {" ": 3}
def width(s): return sum(WIDE.get(c, 5) + 1 for c in s) - 1

class Pic:
    """A picture made of big pixels, see-through to begin with."""
    def __init__(self, w, h): self.w, self.h, self.px = w, h, [bytearray(4 * w) for _ in range(h)]
    def box(self, l, t, r, b, c, a=255):
        l, t, r, b = max(l, 0), max(t, 0), min(r, self.w), min(b, self.h)
        for y in range(t, b): self.px[y][4 * l:4 * r] = bytes((*c, a)) * (r - l)
    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h: self.px[y][4 * x:4 * x + 4] = bytes((*c, 255))
    def text(self, x, y, s, c=(255, 255, 255), big=1, shadow=True):
        for off, colour in ([(big, tuple(v // 4 for v in c))] if shadow else []) + [(0, c)]:
            at = x + off
            for ch in s:
                for j, row in enumerate(FONT.get(ch, FONT["?"]) if ch != " " else []):
                    for i in range(5):
                        if row >> (4 - i) & 1: self.box(at + i * big, y + off + j * big, at + (i + 1) * big, y + off + (j + 1) * big, colour)
                at += (WIDE.get(ch, 5) + 1) * big
    def middle(self, x, y, s, c=(255, 255, 255), big=1): self.text(x - width(s) * big // 2, y, s, c, big)
    def button(self, l, t, r, b, s, on=True, hot=False):
        rnd, base = random.Random(s), 111 if on else 44
        for y in range(t, b):
            for x in range(l, r):
                edge = x in (l, r - 1) or y in (t, b - 1)
                v = base + rnd.choice((-9, -4, 0, 0, 4, 9)) + (45 if on and (y == t + 1 or x == l + 1) else -35 if on and y >= b - 3 else 0)
                self.dot(x, y, (255,) * 3 if edge and hot and on else (0, 0, 0) if edge else (v, v, v))
        self.middle((l + r) // 2, (t + b) // 2 - 4, s, (255,) * 3 if on else (160,) * 3)
    def photo(self, zoom):
        part = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
        png = (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0))
               + part(b"IDAT", zlib.compress(b"".join(b"\0" + r for r in self.px), 1)) + part(b"IEND", b""))
        return tk.PhotoImage(data=base64.b64encode(png)).zoom(zoom)

def scenery(w, h, near):
    """Sky, hills, trees and speckled grass, which join up at the ends."""
    from math import pi, sin
    p, rnd = Pic(w, h), random.Random(7 + near)
    for y in range(h): p.box(0, y, w, y + 1, (110 + y // 4, 160 + y // 5, 245))
    for _ in range(9):
        x, y = rnd.randrange(w), rnd.randrange(h // 3); p.box(x, y, x + rnd.randrange(20, 70), y + 6, (235, 240, 250))
    for layer, (top, c) in enumerate([(0.42, (70, 110, 90)), (0.55, (80, 140, 60)), (0.72, (105, 165, 65))]):
        for x in range(0, w, 4):
            y = int(h * (top + (0.1 if near else 0)) + 14 * sin(2 * pi * x * (layer + 2) / w) + 7 * sin(2 * pi * x * 7 / w)) // 4 * 4
            for yy in range(y, h, 4):
                k = rnd.randrange(-22, 22); dirt = yy > y + 24 + 12 * layer
                p.box(x, yy, x + 4, yy + 4, tuple(max(0, min(255, v + k)) for v in ((125, 90, 60) if dirt else c)))
            if rnd.random() < 0.07:
                p.box(x, y - 14, x + 4, y, (95, 70, 40)); p.box(x - 8, y - 30, x + 12, y - 12, (45, 95 + rnd.randrange(30), 35))
    return p

if sys.platform == "win32": ctypes.windll.shcore.SetProcessDpiAwareness(2)

# ---------------------------------------------------------------- the game
def game():
    time.sleep(5)  # it's slow to open a window
    root = tk.Tk(); name = "Minecraft 1.21.4"; root.title(name)
    W, H = map(int, options["size"].split("x")); root.geometry(f"{W}x{H}+{max(0, min(60, root.winfo_screenwidth() - W))}+{40 if H < 700 else 0}")
    c = tk.Canvas(root, bg="#ef323d", highlightthickness=0); c.pack(fill="both", expand=True)
    G = {"zoom": 1, "screen": None, "rows": [], "hot": None, "world": False, "picked": None, "name": "New World", "typing": False,
         "mode": 0, "hard": 2, "cheats": 0, "x": 0, "keep": {}, "size": (W, H)}
    def zoom():  # what the real one picks by itself
        W, H = G["size"]; return max(1, min(W // 320, H // 240))
    def paint():
        """Draw this screen again, with the buttons that go with it."""
        z = G["zoom"] = zoom(); w, h = -(-G["size"][0] // z), -(-G["size"][1] // z); p = Pic(w, h); G["rows"] = []
        def button(l, t, wide, s, do=None, on=True):
            G["rows"].append((l, t, l + wide, t + 20, s, do if on else None)); p.button(l, t, l + wide, t + 20, s, on, G["hot"] == s)
        G["screen"](p, w, h, w // 2, button); G["keep"]["top"] = p.photo(z)
        c.itemconfig("top", image=G["keep"]["top"]); c.tag_raise("top")
    def go(screen, title=name):
        G["screen"] = screen; G["hot"] = None; root.title(title); paint()
    def back_drop(near=False):
        z = zoom(); w, h = -(-G["size"][0] // z), -(-G["size"][1] // z); wide = 2 * w // 4 * 4
        G["keep"]["back"] = im = scenery(wide, h, near).photo(z); G["wide"] = wide * z
        c.delete("back"); [c.create_image(i * G["wide"], 0, image=im, anchor="nw", tags="back") for i in (0, 1)]; c.tag_raise("top"); G["x"] = 0
    def drift():
        if options["dark"] != "1" and not G["world"]:
            step = G["zoom"] if G["x"] + G["zoom"] < G["wide"] else G["zoom"] - G["wide"]; G["x"] += step; c.move("back", -step, 0)
        root.after(80, drift)

    def loading(p, w, h, mid, button):
        p.box(0, 0, w, h, (239, 50, 61)); p.middle(mid, h // 2 - 40, "LOADING STUDIO", big=2)
        done = min(1, (time.time() - G["start"]) / float(options["load"]))
        p.box(mid - 100, h // 2 + 40, mid + 100, h // 2 + 50, (255,) * 3); p.box(mid - 99, h // 2 + 41, mid + 99, h // 2 + 49, (239, 50, 61))
        p.box(mid - 98, h // 2 + 42, mid - 98 + int(196 * done), h // 2 + 48, (255,) * 3)
    def load():
        if time.time() - G["start"] < float(options["load"]): paint(); root.after(500, load)
        else: note(f"menu up after {time.time() - began:.0f}s"); back_drop(); go(menu); drift()
    def menu(p, w, h, mid, button):
        p.middle(mid, 24, "MINECRAFT", (190,) * 3, 5); p.middle(mid, 68, "JAVA EDITION", (230,) * 3)
        p.text(mid + 74, 60, "Now with agents!", (255, 255, 0))
        y = h // 4 + 48
        button(mid - 100, y, 200, "Singleplayer", lambda: go(worlds if options["worlds"] != "0" else create)); button(mid - 100, y + 24, 200, "Multiplayer")
        button(mid - 100, y + 48, 200, "Minecraft Realms"); button(mid - 124, y + 84, 20, ""); button(mid + 104, y + 84, 20, "")
        button(mid - 100, y + 84, 98, "Options..."); button(mid + 2, y + 84, 98, "Quit Game", root.destroy)
        p.text(2, h - 10, name); s = "Copyright Mojang AB. Do not distribute!"; p.text(w - width(s) - 2, h - 10, s)
    def worlds(p, w, h, mid, button):
        p.box(0, 33, w, h - 60, (0, 0, 0), 150); p.middle(mid, 8, "Select World")
        p.box(mid - 100, 20, mid + 100, 32, (160,) * 3); p.box(mid - 99, 21, mid + 99, 31, (0, 0, 0)); p.text(mid - 96, 22, "Search...", (112,) * 3)
        for i, s in enumerate(["My survival", "New World", "Test base", "New World (1)"][:int(options["worlds"])]):
            t = 37 + 36 * i
            if t + 34 > h - 60: break
            if G["picked"] == i: p.box(mid - 137, t - 2, mid + 135, t + 34, (255,) * 3); p.box(mid - 136, t - 1, mid + 134, t + 33, (0, 0, 0))
            p.box(mid - 134, t, mid - 102, t + 32, (90, 140, 70)); p.text(mid - 99, t + 1, s); p.text(mid - 99, t + 12, f"{s} (12/{20 - i}/26, 4:0{i} PM)", (128,) * 3)
            p.text(mid - 99, t + 22, "Survival Mode, Version: 1.21.4", (128,) * 3); G["rows"].append((mid - 136, t, mid + 134, t + 34, s, lambda i=i: (G.update(picked=i), paint())))
        on = G["picked"] is not None
        button(mid - 154, h - 52, 150, "Play Selected World", lambda: note("WRONG: played an old world"), on); button(mid + 4, h - 52, 150, "Create New World", lambda: go(create))
        button(mid - 154, h - 28, 72, "Edit", None, on); button(mid - 76, h - 28, 72, "Delete", lambda: go(sure), on)
        button(mid + 4, h - 28, 72, "Re-Create", None, on); button(mid + 82, h - 28, 72, "Back", lambda: go(menu))
    def sure(p, w, h, mid, button):
        p.middle(mid, 70, "Are you sure you want to delete this world?"); p.middle(mid, 90, "'My survival' will be lost forever! (A long time!)")
        button(mid - 154, h // 2 + 20, 150, "Delete", lambda: (note("WRONG: deleted a world"), go(worlds))); button(mid + 4, h // 2 + 20, 150, "Cancel", lambda: go(worlds))
    def turn(key, n): return lambda: (G.update({key: (G[key] + 1) % n}), paint())
    def create(p, w, h, mid, button):
        p.box(0, 24, w, h - 34, (0, 0, 0), 150)
        for i, s in enumerate(["Game", "World", "More"]):
            l = mid - 195 + 130 * i; p.box(l, 0, l + 130, 24, (0, 0, 0), 230 if i else 120); p.middle(l + 65, 9, s)
            if not i: p.box(l + 52, 20, l + 78, 21, (255,) * 3)
        y = 36; p.text(mid - 104, y, "World Name", (160,) * 3)
        p.box(mid - 104, y + 13, mid + 104, y + 33, (255,) * 3 if G["typing"] else (160,) * 3); p.box(mid - 103, y + 14, mid + 103, y + 32, (0, 0, 0))
        p.text(mid - 100, y + 19, G["name"] + ("_" if G["typing"] else ""), (224,) * 3); G["rows"].append((mid - 104, y + 13, mid + 104, y + 33, "World Name box", lambda: (G.update(typing=True), paint())))
        button(mid - 105, y + 41, 210, "Game Mode: " + ("Survival", "Hardcore", "Creative")[G["mode"]], turn("mode", 3))
        button(mid - 105, y + 69, 210, "Difficulty: " + ("Peaceful", "Easy", "Normal", "Hard")[G["hard"]], turn("hard", 4))
        button(mid - 105, y + 97, 210, "Allow Commands: " + ("OFF", "ON")[G["cheats"]], turn("cheats", 2))
        button(mid - 154, h - 27, 150, "Create New World", make); button(mid + 4, h - 27, 150, "Cancel", lambda: go(worlds if options["worlds"] != "0" else menu))
    def making(p, w, h, mid, button):
        n = min(100, int((time.time() - G["start"]) * 12)); p.box(0, 0, w, h, (20, 16, 12), 200); p.middle(mid, h // 2 - 60, f"{n}%")
        rnd = random.Random(1); [p.box(mid - 40 + 4 * x, h // 2 - 40 + 4 * y, mid - 36 + 4 * x, h // 2 - 36 + 4 * y, rnd.choice([(80, 160, 60), (60, 120, 200), (120,) * 3])) for x in range(20) for y in range(20) if rnd.random() * 100 < n]
    def make():
        note(f"making a world called {G['name']}, {('Survival', 'Hardcore', 'Creative')[G['mode']]}"); G["start"] = time.time(); go(making)
        def more():
            if time.time() - G["start"] < 8.5: paint(); root.after(500, more)
            else: note("in a new world"); back_drop(near=True); G["world"] = True; go(playing, name + " - Singleplayer"); root.focus_displayof() or pause()
        more()
    def playing(p, w, h, mid, button):
        for i in range(9): p.box(mid - 91 + 20 * i, h - 22, mid - 71 + 20 * i, h, (140,) * 3); p.box(mid - 89 + 20 * i, h - 20, mid - 73 + 20 * i, h - 2, (60,) * 3, 190)
        for i in range(10): p.box(mid - 91 + 8 * i, h - 39, mid - 84 + 8 * i, h - 32, (220, 30, 30)); p.box(mid + 10 + 8 * i, h - 39, mid + 17 + 8 * i, h - 32, (150, 100, 50))
        p.box(mid - 4, h // 2, mid + 5, h // 2 + 1, (230,) * 3); p.box(mid, h // 2 - 4, mid + 1, h // 2 + 5, (230,) * 3)
        p.box(w - 160, 0, w, 32, (33, 33, 33)); p.text(w - 130, 7, "Move with W, A, S and D", (180, 120, 255)); p.text(w - 130, 18, "Jump with Space")
    def paused(p, w, h, mid, button):
        p.box(0, 0, w, h, (0, 0, 0), 110); y = h // 4 - 8; p.middle(mid, y - 24 if y > 34 else 10, "Game Menu")
        button(mid - 102, y, 204, "Back to Game", lambda: (note("back in the game"), go(playing, name + " - Singleplayer")))
        for i, (a, b) in enumerate([("Advancements", "Statistics"), ("Give Feedback", "Report Bugs"), ("Options...", "Open to LAN")]):
            button(mid - 102, y + 24 * i + 24, 98, a); button(mid + 4, y + 24 * i + 24, 98, b)
        button(mid - 102, y + 96, 204, "Save and Quit to Title", lambda: (note("left the world"), G.update(world=False), back_drop(), go(menu)))
    def pause():
        if G["world"] and G["screen"] is playing: note("paused: lost the focus"); go(paused, name + " - Singleplayer")

    def hit(e):
        x, y = e.x // G["zoom"], e.y // G["zoom"]; return next((r for r in G["rows"] if r[0] <= x < r[2] and r[1] <= y < r[3]), None)
    def click(e):
        r = hit(e); G["typing"] = False
        if G["screen"] is loading or G["screen"] is making: note("clicked while loading")
        elif r and r[5]: note("clicked " + r[4]); r[5]()
        else: note(f"clicked {r[4] + ', which does nothing' if r else 'nothing'}"); paint()
    def hover(e):
        r = hit(e); s = r and r[4]
        if s != G["hot"]: G["hot"] = s; paint()
    def key(e):
        if e.keysym == "Escape" and G["world"]: go(paused if G["screen"] is playing else playing, name + " - Singleplayer")
        if not G["typing"]: return
        if e.state & 4 and e.keysym.lower() == "a": G["all"] = True; return
        if G.pop("all", False) and (e.char or e.keysym in ("BackSpace", "Delete")): G["name"] = ""
        if e.keysym == "BackSpace": G["name"] = G["name"][:-1]
        elif e.char and e.char.isprintable(): G["name"] += e.char
        paint()
    def resize(e):
        if e.widget is c and (e.width, e.height) != G["size"] and e.width > 50:
            G["size"] = e.width, e.height
            if G["screen"] is not loading: back_drop(near=G["world"])
            paint()
    c.bind("<Button-1>", click); c.bind("<Motion>", hover); root.bind("<Key>", key); c.bind("<Configure>", resize)
    root.bind("<FocusOut>", lambda e: (note("lost the focus"), pause()) if e.widget is root else None)
    c.create_image(0, 0, anchor="nw", tags="top"); G["start"] = time.time(); go(loading); load()
    note("game window open"); root.mainloop()

# ---------------------------------------------------------------- the launcher
def launcher():
    line = socket.socket()
    try: line.bind(("127.0.0.1", 47811)); line.listen(); line.setblocking(False)
    except OSError:  # only one at a time: the one that's open comes forward
        time.sleep(1); socket.create_connection(("127.0.0.1", 47811), 5).close(); return
    time.sleep(6)
    root = tk.Tk(); root.withdraw()
    def window(w, h):
        t = tk.Toplevel(root, bg="#262423"); t.title("Minecraft Launcher"); t.geometry(f"{w}x{h}+{max(0, (root.winfo_screenwidth() - w) // 2)}+{max(0, (root.winfo_screenheight() - h) // 3)}")
        c = tk.Canvas(t, bg="#262423", highlightthickness=0); c.pack(fill="both", expand=True); t.lift(); t.focus_force(); return t, c
    first, c = window(400, 220); c.create_text(200, 110, text="Checking for updates...", fill="white", font=("Segoe UI", 12)); note("launcher splash")
    keep, at = [], {}
    def full():
        first.destroy(); t, c = window(1000, 620); at["window"] = t; t.protocol("WM_DELETE_WINDOW", root.destroy)
        c.create_rectangle(0, 0, 200, 620, fill="#1b1a19", outline="")
        for i, s in enumerate(["News", "Minecraft: Java Edition", "Minecraft for Windows", "Minecraft Dungeons", "Minecraft Legends"]):
            c.create_text(20, 40 + 60 * i, text=s, fill="white", font=("Segoe UI", 10), anchor="w")
        c.create_text(20, 590, text="Settings", fill="white", font=("Segoe UI", 10), anchor="w"); c.create_text(222, 22, text="MINECRAFT: JAVA EDITION", fill="white", font=("Segoe UI", 9, "bold"), anchor="w")
        for x, s in ((222, "Play"), (290, "Installations"), (400, "Skins"), (470, "Patch Notes")): c.create_text(x, 56, text=s, fill="white", font=("Segoe UI", 11), anchor="w")
        p = scenery(400, 220, False); keep.append(p.photo(2)); c.create_image(200, 80, image=keep[-1], anchor="nw"); c.create_rectangle(200, 520, 1000, 620, fill="#302d2b", outline="")
        c.create_text(222, 560, text="Latest release", fill="white", font=("Segoe UI", 10, "bold"), anchor="w"); c.create_text(222, 580, text="1.21.4", fill="#bbbbbb", font=("Segoe UI", 9), anchor="w")
        b = Pic(120, 26); b.box(0, 0, 120, 26, (0, 0, 0)); b.box(1, 1, 119, 25, (0, 140, 69)); b.box(1, 1, 119, 3, (60, 190, 110)); b.middle(60, 6, "PLAY", big=2); keep.append(b.photo(2))
        c.create_image(480, 500, image=keep[-1], anchor="nw", tags="play"); c.create_text(980, 590, text="player", fill="white", font=("Segoe UI", 9), anchor="e")
        def click(e):
            if at.get("busy"): return
            if 480 <= e.x <= 720 and 500 <= e.y <= 552:
                note("clicked PLAY"); at["busy"] = True; c.delete("play"); c.create_text(600, 526, text="Preparing 47%", fill="white", font=("Segoe UI", 11), tags="play"); root.after(4000, start)
            else: note("clicked the Play tab" if 44 < e.y < 68 and 215 < e.x < 265 else "clicked something else in the launcher")
        def start():
            java = Path(sys.executable).with_name("javaw.exe"); at["game"] = subprocess.Popen([str(java if java.exists() else sys.executable), __file__, "--game"])
            at["busy"] = False; c.delete("play"); c.create_image(480, 500, image=keep[-1], anchor="nw", tags="play")
            if options["keep"] != "1": t.withdraw()
        c.bind("<Button-1>", click); note("launcher window open")
    def listen():
        try: line.accept()[0].close(); t = at.get("window"); note("asked to open again"); t and (t.deiconify(), t.lift(), t.focus_force())
        except OSError: pass
        if at.get("game") and at["game"].poll() is not None: at.pop("game"); at["window"].deiconify()
        root.after(300, listen)
    root.after(3000, full); listen(); root.mainloop()

if __name__ == "__main__": game() if "--game" in sys.argv else launcher()
