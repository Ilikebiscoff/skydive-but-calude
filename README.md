# Hands

Talk to your Windows PC and Claude works it. Inspired by ChatGPT Skydive.

Hands is an MCP server for the Claude desktop app, plus a small voice bar. You talk, and when you
stop, the bar types everything you said into the Claude app. Claude then sees and controls the PC
through Hands, using the app's own sign-in, with no API key.

**Install:** sign in to the Claude desktop app, then download `Hands.bat` and double-click it. The
first run downloads a speech model (a few GB). Quit Claude fully and open it again; the voice bar
opens with it.

| Control | What it does |
|---|---|
| Ctrl+Alt+Space | Mic on or off |
| Esc twice, or Stop | Stop |
| Move the mouse | Take over; Claude waits |
| Screen button | Keep Claude to one monitor |

It asks before spending money, deleting or installing. It won't type passwords or control
terminals, Windows Settings or password managers. These checks go by button names, so they can
miss things: watch it while it works.

Hands checks this repo for a newer version each time it starts.
