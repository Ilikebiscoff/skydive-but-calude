"""A stand-in for Minecraft, for the tests: a slow launcher that hides itself and starts the game as a separate
program. Everything is drawn as a picture, so like the real game there are no button names to read."""
import os, subprocess, sys, time, tkinter as tk
from pathlib import Path
here = Path(__file__).resolve().parent
state = here / "state.txt"
def note(t):
    with state.open("a") as f: f.write(t + "\n")
game = "--game" in sys.argv
time.sleep(5 if game else 10)  # both are slow to open a window
root = tk.Tk(); root.title("Minecraft 1.21.4" if game else "Minecraft Launcher"); root.geometry("854x480+60+60")
c = tk.Canvas(root, bg="#3a2f25", highlightthickness=0); c.pack(fill="both", expand=True)
buttons = []
def screen(title, *rows):
    c.delete("all"); buttons.clear()
    c.create_text(427, 60, text=title, fill="white", font=("Consolas", 24))
    for i, (label, do) in enumerate(rows):
        box = (277, 130 + i * 60, 577, 170 + i * 60)
        c.create_rectangle(*box, fill="#777777", outline="black"); c.create_text(427, 150 + i * 60, text=label, fill="white", font=("Consolas", 14))
        buttons.append((box, label, do))
def click(e):
    for (l, t, r, b), label, do in list(buttons):
        if l <= e.x <= r and t <= e.y <= b: note("clicked " + label); do(); return
c.bind("<Button-1>", click)
def play():
    subprocess.Popen([str(Path(sys.executable).with_name("javaw.exe")), __file__, "--game"]); root.withdraw(); root.after(60000, root.destroy)
def world(): note("in a new world"); screen("(playing in the new world)"); root.title("Minecraft 1.21.4 - Singleplayer")
def making(): screen("Loading terrain..."); root.after(5000, world)
def create(): screen("Create New World", ("Create New World", making), ("Cancel", menu))
def worlds(): screen("Select World", ("Play Selected World", lambda: note("WRONG: played an old world")), ("Create New World", create), ("Back", menu))
def menu(): screen("Minecraft", ("Singleplayer", worlds), ("Multiplayer", lambda: None), ("Quit Game", root.destroy))
if game:
    screen("Mojang Studios"); root.after(5000, menu)
else:
    screen("Minecraft: Java Edition", ("PLAY", play))
note(("game" if game else "launcher") + " window open")
root.mainloop()
