# Hands

Talk to your Windows PC and Claude works it. Inspired by ChatGPT Skydive.

Hands is an MCP server for the Claude desktop app, plus a small pop-up. Press Ctrl+Alt+H and talk,
and when you stop, it types everything you said into the Claude app. Claude then sees and controls the PC
through Hands, using the app's own sign-in, with no API key.

**Install:** sign in to the Claude desktop app, then download `Hands.exe` and open it. A setup window
shows its progress (about 2.5 GB the first time), then Claude asks to install the Hands extension.
Windows may warn about the app because it isn't signed. After that, `Hands.exe` or the Start menu
opens the pop-up.

`Hands.exe` is a small launcher built from `src` by `build.py`. `Hands.bat` does the same job without the app, and
is also where Hands looks for updates.

| Control | What it does |
|---|---|
| Ctrl+Alt+H | Open the pop-up and talk. Press again to send straight away |
| Esc | Hide the pop-up |
| Esc twice, or Stop | Stop what Claude is doing |
| Move the mouse | Take over; Claude waits |
| Screen button | Give Claude its own monitor and keep the rest, and the mouse, for yourself |

**Your own monitor:** with a screen picked, Claude presses buttons and fills in boxes in the
background. A few apps only respond to the real mouse or keyboard. For those it waits for you to
pause, borrows them for a moment, then puts everything back.

It asks before spending money, deleting or installing. It won't type passwords or control
terminals, Windows Settings or password managers. These checks go by button names, so they can
miss things: watch it while it works.

Settings and logs are in the `.hands` folder in your user folder. Hands checks this repo for a
newer version each time it starts.
