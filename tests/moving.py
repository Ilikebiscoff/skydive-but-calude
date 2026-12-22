"""A pretend game whose background never stops moving, also behind its see-through buttons. For speed.py."""
import random, sys, time, tkinter as tk
root = tk.Tk(); root.title("Moving game"); root.geometry("1200x700+40+20"); c = tk.Canvas(root, bg="#28402c", highlightthickness=0); c.pack(fill="both", expand=True)
dots = [c.create_oval(x, y, x + 9, y + 9, fill="#2f4a34", outline="") for x, y in ((random.randrange(1200), random.randrange(700)) for _ in range(500))]
page = 0
def draw():
    c.delete("page"); names = (("Singleplayer", "Multiplayer", "Options", "Quit Game"), ("Play Selected World", "Create New World", "Edit", "Back"))[page]
    c.create_text(600, 60, text=("Main Menu", "Select World")[page], fill="white", font=("Consolas", 30), tags="page")
    for i, n in enumerate(names):
        c.create_rectangle(400, 160 + i * 90, 800, 215 + i * 90, outline="#aaaaaa", width=2, tags="page"); c.create_text(600, 187 + i * 90, text=n, fill="white", font=("Consolas", 18), tags="page")
def click(e):
    global page
    if 400 < e.x < 800 and (page == 0 and 160 < e.y < 215 or page == 1 and 430 < e.y < 485): page = 1 - page; draw()
def move():
    for d in dots: c.move(d, 3, 0); c.coords(d)[0] > 1200 and c.move(d, -1200, 0)
    c.tag_raise("page"); root.after(30, move)
c.bind("<Button-1>", click); draw(); move(); root.after(120000, root.destroy); root.mainloop()
