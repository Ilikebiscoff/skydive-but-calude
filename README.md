# Hands

Talk to your Windows PC and Claude works it. Inspired by ChatGPT Skydive.

Hands is an MCP server for the Claude desktop app, plus a small pop-up. Press Ctrl+Alt+H and talk,
and when you stop, it types everything you said into the Claude app. Claude then sees and controls the PC
through Hands, using the app's own sign-in, with no API key.

**[Step-by-step install guide](INSTALL.md)**

**Install:** sign in to the Claude desktop app, then download `Hands.exe` and open it. A setup window
shows its progress (about 2.5 GB the first time, and with an NVIDIA graphics card, 1.6 GB more later in the background), then Claude asks to install the Hands extension.
Windows may warn about the app because it isn't signed. After that, `Hands.exe` or the Start menu
opens the Hands window.

`Hands.exe` is a small launcher built from `src` by `build.py`. `Hands.bat` does the same job without the app, and
is also where Hands looks for updates.

| Control | What it does |
|---|---|
| Ctrl+Alt+H | Open the pop-up and talk. Press again to send straight away. Over a full-screen game the pop-up may be hidden, so listen for the sound: a rising one means it's listening, a short one means it's sent, and a low one means it couldn't. In Settings, **Talking** can be off, or work only while the Hands window is open |
| Ctrl+Alt+X | Stop, while a full-screen game is in front. (Esc twice works too, unless the game hides it) |
| While I talk | Turn on to have Claude start on each sentence while you're still talking |
| Esc | Hide the pop-up |
| Esc twice, or Stop | Stop what Claude is doing |
| Move the mouse | Take over; Claude waits |
| Screen button | Give Claude its own monitor and keep the rest, and the mouse, for yourself |

**The Hands window** shows whether Claude is connected and everything it's doing, with a Stop button for each
thing. It also has a button to install the newest version, a list of what changed in each one, the settings, repair, a problem
report to copy, and the uninstaller. Claude can't click or type in it.

**Learn my apps:** Hands remembers what each button in your apps opened last time, so Claude can plan several clicks at once. It
skips web pages, chats and email, and it stays on your PC. Turn it off, or make it forget, in My apps.

**My apps:** pick what Claude uses for music, notes, searching, email, messages, videos and writing. Then "play
some jazz" opens your music app, and searches open in your browser. Name another app and it uses that instead.

**Uninstall:** open Hands and choose Uninstall, or use Windows' list of installed apps. It asks first, then
removes Hands, its settings, its logs and (if you leave that ticked) its downloads (2.5 to 4 GB). You take the
extension out in the Claude app yourself, and the window tells you how. You never need to uninstall to
update.

**Instant commands:** Hands does simple things itself, without waiting for Claude: "open Spotify", "turn it
down", "next song", "scroll down", "google pancake recipes", "click Play". Anything unclear or risky goes to Claude as
usual. Turn them off in Settings.

**Speech:** your voice is turned into text on your own PC, for free, with [Whisper](https://github.com/SYSTRAN/faster-whisper).
With an NVIDIA graphics card that has memory to spare, Hands uses its large-v3-turbo model. It downloads that (1.6 GB) in the
background and listens with a smaller one until then. Other PCs use small models that are quick on a processor. It also listens out for the
names of your apps. In Settings, "Fast" keeps the small model and "Most accurate" uses the big one even when memory is tighter.

**While I talk:** say "and then", "then" or "after that" and the part before it is sent straight away. With this on, the mic stays on and each finished sentence goes to Claude straight
away, even if Claude is still busy. The mic turns off after 6 seconds
of quiet, or press Ctrl+Alt+H. It can also hear music and other people, so headphones help.

**Sending while Claude is busy:** the Claude app keeps a new message waiting until Claude has finished. Hands presses
the app's own "Send now" for you, and whatever Claude was doing on your PC carries on in the background. If you say "no, not
that one", Claude can stop just that. Stop still stops everything. This hasn't been tried with the real app yet: if it can't
find the button, the message waits as usual.

If the new thing is clearly separate, Hands asks Claude to put another agent on it, so both go on at once.

**Things that make no sense are skipped:** half a sentence, "um", or somebody else talking isn't sent, so it can't interrupt
what's going. The pop-up says what it skipped. Say it again to send it anyway, or turn this off in Settings.

**Several things at once:** ask for separate jobs in one go, like "put on some jazz, start a shopping list
and look up the weather". Each job gets its own window, up to five at a time, and they take turns, so one
waiting for a page to load doesn't hold up the rest. Stop stops them all. Claude does this for any list of
separate tasks; say "one at a time" if you'd rather it didn't. It works best with Claude on its
own monitor, because with a shared mouse you'll see the windows swap.

**Games:** a game is only a picture to Windows, so Hands reads the words in it with Windows' own text reading. Claude can
then click a button like "Singleplayer" by name, or wait for it to show up. Each result from a game comes with a small
picture too. It can't read every game's letters, and it hasn't been tried with the real Minecraft yet.

**Point and say "this":** rest your mouse on something and say "what's this?", "click this" or "move it over
here". Hands notes what the mouse was on, plus a small picture around it, and Claude can ask for them.
It ignores password managers. Turn it off in Settings, or by right-clicking the pop-up.

**Cursors:** each job has its own coloured cursor with a label, like "music: Clicking Play", and the pop-up
lists what they're all doing. On its own monitor, Claude gets one even when it's doing a single thing. You
can click straight through them. Right-click the pop-up to turn them off.

**Using Hands, not Claude's own computer control:** Claude has its own way to control a PC, and Hands' Stop
button, checks and cursors don't apply to it. So each message sent from the pop-up starts with "Use the Hands
tools:". To be sure, turn off computer use in the Claude app's settings.

**Your own monitor:** with a screen picked, Claude presses buttons and fills in boxes in the
background. A few apps only respond to the real mouse or keyboard. For those it waits for you to
pause, borrows them for a moment, then puts everything back.

It asks before spending money, deleting or installing. It won't type passwords or control
terminals, Windows Settings or password managers. These checks go by button names, so they can
miss things: watch it while it works.

Settings and logs are in the `.hands` folder in your user folder. Hands checks this repo for a
newer version each time it starts.
