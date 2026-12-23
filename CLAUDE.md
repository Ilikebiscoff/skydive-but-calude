# Hands

Talk to a Windows PC and Claude works it. The owner's own take on ChatGPT Skydive. The owner is
learning, so explain things in plain words and keep replies short.

## How it fits together

`src/hands.py` is the whole app, one file with its dependencies in the header (run by uv). It runs as
separate processes:

| Started with | What it is | Main code |
|---|---|---|
| `--mcp` | MCP server, started by the Claude desktop app as an extension | `Server`, `Hands`, `PC`, `serve()` |
| `--bar` | The Ctrl+Alt+H pop-up. Listens (faster-whisper) and types the words into the Claude app | `Bar`, `Ears`, `Chopper`, `type_into_claude` |
| nothing | Setup window | `Setup` |
| `--open` | Start menu shortcut and Hands.exe: the app window | `App` |
| `--uninstall` | Uninstaller, in plain Python so it can delete the downloads | `Uninstaller`, `uninstall()` |

They talk through small files in `%USERPROFILE%\.hands` (`post()` / `Inbox`) and named mutexes
(`Named`). `Hands` holds the rules and actions, `PC` holds the Windows calls.

- `src/Launcher.cs` becomes `Hands.exe`: unpacks hands.py, installs uv and Python, starts it.
- `src/Hands.bat.template` + hands.py becomes `Hands.bat`: installer and **update feed**.

**Own-monitor mode** (`shared.apart`): with a screen picked and more than one monitor, Claude works
through UI Automation and posted messages so the user keeps the mouse and focus. `PC.borrow()` takes
the real mouse or keyboard for a moment only when nothing else works, then puts everything back.

**Instant commands:** `instant()` turns a phrase into an action only if it's completely clear, and `Bar.quicken()` has
`Instant` do it, a `Hands` with all the same rules that never asks: if it would have to, Claude gets it. Only the
first thing said is tried, so nothing happens out of order, and not while Claude is busy (except media keys). Claude
is told "(Already done: ...)" in your words, never a window's title. `split_off()` finds joining words, and
`Ears.peek()` listens ahead so they work without a pause.

**Every message starts with `ASK`** ("Use the Hands tools: "), added in `Bar._send()`. Without it, Claude picked
its own computer control on the owner's PC. If `several()` is sure you asked for separate things, `AGENTS` goes after it,
because Claude did them one by one anyway. It must stay quiet for one thing or dependent steps: `logic.py` lists plenty of
phrases, so add any that go wrong. If Claude is busy and `separate()` is sure the new request has nothing to do with your last few
(`Bar.asked`, kept in memory only), `ALONGSIDE` asks for another agent. A correction, "it", or the same app goes as before, and Claude
decides. None of these may ever contain text from the screen.

**Skipping nonsense:** `Bar.skip()` leaves out speech that `senseless()` is sure isn't a request: cut off, only filler, or chat with no
request in it. It's a few regular expressions, so it takes no time. Losing a real request is worse than sending a stray one, so when in doubt
it goes; `logic.py` lists both kinds (`SKIP_`, `SEND_`). An answer to Claude, or the next part in "While I talk", is let through. What's typed is
never checked, and saying it twice sends it. The log says why, never the words.

**Speech models:** `Ears.rungs()` lists them for this PC, best first: `BEST` on an NVIDIA card with memory to spare
(`graphics_memory()`), then small.en, then base.en on the processor. `settle()` starts with the best one already downloaded, and
`improve()` fetches a better one in the background and swaps it in between sentences. If one fails or gets slow (a game took
the card), `hear()` steps down and the smaller one hears the same words. A model named in `speech_model` always wins.

**Talking off:** `talking()` is "always", "app" (only while the Hands window is open) or "off". `Bar.can_talk()` gates the microphone, the
hotkey and the panel. The strip still shows, because it has the Stop button, and Esc twice always works. When off, no speech model loads.

**Names it listens for:** `vocabulary()` gives the model a short list (`NAMES`, your picks, your apps) as `hotwords`. Measured, not
guessed: it fixes "tell cord to..." (Claude), but a bare list stops the model writing full stops, which "While I talk" needs,
so `hint()` always adds a sentence too. A long sentence full of names made it invent requests. Never put screen text in either,
and keep `vad_filter` on: without it, noise turns into words.

**While I talk** (`Bar.live`, off by default): `send_live()` sends each finished sentence (`whole()`)
with the mic still on, one at a time and `LIVE_GAP` apart, whether or not Claude is busy.

**Send now:** the Claude app queues a message sent while Claude is working (its changelog, 1.52386.0) and puts "Send now" on
the first one, which stops the current reply. For every message, `_send_now()` presses that button through UI Automation: only
a real button with exactly that name (`SEND_NOW`), on the page with the message box, for messages Hands sent. Not found: the message
stays queued. `hands.log` gets one "Send now:" line each time. Neither that name nor `CLAUDE_BUSY` has been checked in the real app.

**A new message isn't a Stop:** the app may drop the tool call it was waiting for. Just before Enter and before each press, the
bar posts `{"joining": time}` to `control.json`. Every server reads it, and `Server.cancel()` within `CUT_IN` seconds of it lets
the call carry on (`push_aside()`): its `Call` goes in `left`, and `meanwhile()` tells Claude in the next result. Without the
notice, a dropped call stops as before. A real Stop raises `s.halts`, which ends every `Call` made before it, and `Bar.order()` never
posts anything for an older message after "stop". Claude drops a job itself with `{"op": "stop"}` as the first step (`hands.over`).
A plain `do` holds the PC until it's done, so `breathe()` lets the pop-up type while it's only waiting (`Named("Message")`).

**Jobs** (`do_together`, or `job=` on the other tools): several things at once. Each job has its own
`Hands` (ids, what it last saw) and `Job` (its windows, where it's typing), but shares the one `PC` and
worker thread. `Hands.steps()` is a generator: every `yield` lets another job have a go (`_piece`), so
only waiting overlaps, never typing. `PC.taken` keeps jobs out of each other's windows. On Stop every
job gets `stopped`, so one that was only thinking still hears about it. Jobs exist because the Claude app's
own sub-agents reportedly can't reach desktop extensions. If they can, each just uses its own job name.

**A task without a job** holds the worker thread until it's done. While it only waits, `let_in()` calls `Server.lend()`, which runs jobs that
are due on that same thread and then puts things back (`PC.put_by()`). `PC.held` is the plain task's own window: if a job's window ends up in
front, `target()` still gives the held one, and `come_back()` brings it forward. Without that it typed into the job's window
(`tests/beside.py`, on Windows).

A job waiting for an app yields too (`PC.arriving`); `pending` and `fits()` stop two jobs taking each other's new
window. `follow()` moves a job from a launcher to the game it started (by parent process). `do_together` stops waiting
for slow jobs `KEEP_UP` seconds after the first is done: they're "still going", and the next call to one says how it ended.

**Pictures** (games): `Hands.picture()` means UI Automation finds nothing but the window's own buttons. Then `PC.words()` reads
the window with Windows' OCR (`Reader`) into items of kind `Words`, which have no `el`. Other windows over it are blacked out
first. Names may be misread: `misread()` allows one wrong letter, and `sounds_risky()` is `RISKY` for misread words, so change
them together. Just before a click, `PC.still()` checks those pixels haven't changed. Results that end in a picture bring one
along (`glance()`), always at `look`'s scale so x and y mean the same, and clicks are held for `HOLD` seconds. OCR runs on a
thread of its own (`PC.eyes`), so a hang there can't stop anything else.
Only the server loads `Reader`: it brings an old `msvcp140.dll`, which could break the speech model in the pop-up. If OCR isn't
there, everything works by `look`, x and y.

`PC.words()` looks a second time for light letters only, but not on every pass of a wait, because it doubles the time. Before a click by
x and y, `readings()` reads that spot close up in several ways, and if any of them sounds risky you're asked. A blocky "Delete" can
still go unread in all of them.

**Questions:** a job's `confirm()` raises `Asking`, so `steps()` can put the box up on a thread of its own (`asking()`) and do the
action again after a yes. The other jobs carry on opening and waiting, but don't click or type until it's answered, and
`PC.mouse()`, `type()` and `key()` refuse to touch the box, whichever Claude chat it belongs to. It goes up while holding the PC's turn, so
nobody can be mid-word when it appears. Without a job, `confirm()` still waits on the worker thread.

**Log:** `Server.called()` notes each tool, like "do_together, 2 agents: video, minecraft", and `Hands.log()` puts the job's name
first. Never log typed text or what was read from a picture.

**Cursors:** `Hands.tell()` posts where each job is and what it's doing to `cursors.json`, and `Bar.herd()`
draws them. Each goes about a second after its job finishes. The app window's Activity page lists the same
file, including Claude's ordinary work (`hidden`, so no extra cursor), and can stop one job (`stop_job()`).
They're only pictures: click-through, never focused, kept out of screenshots. Never put typed
text in one.

**Hands' own windows** (`OWN`): tkinter buttons have no names in UI Automation, so `RISKY` can't judge them.
`guard()` blocks Claude from the app, setup and uninstall windows altogether. Settings changed there reach the
pop-up through `Bar.catch_up()`.

**Uninstalling:** `uninstall()` must never call `log()`, which would bring the folder back. It leaves Claude's
own extension files alone, because the app keeps a list of them, and leaves uv, which other programs may use.

**Updating from the window:** `App.get_update()` installs the newest version and reopens itself. Claude keeps the
server it started with, so the window compares `Named("Server <version>")` and offers `restart_claude()`.

**My apps:** `APP_KINDS` lists the kinds, and `settings()["apps"]` holds the picks. Claude opens by kind ("music") and
`op_open` looks the pick up each time, so changes work without restarting Claude. `url` uses the picked browser.

**What's new:** each release adds its version and plain-word changes to the top of `CHANGES` (`logic.py` checks). The
page also shows a newer download's list, read by `changes_in()` without running it. `tests/updater.py` updates the last
release from the live download, on the `scan` branch: after publishing, move `OLD` and `OLD_PAGES` in `scan.yml` up.

**Speed:** `patience()` sets how long a pause counts as finished. `tests/speed.py` times this version next to
the published one, in `results/speed.txt`. `Hands.quick()` re-checks one listed thing (`PC.again`) instead of
re-reading the window, and falls back to a full read if in any doubt. `tests/see.py` times ways of seeing. Most of the rest is Claude thinking, so save round trips.

**Knowing when it has loaded:** `Hands.loading()` says why a window isn't ready, from what it says (`says_busy`), a percentage
going up, and `PC.busy()`: a progress bar that moves, a browser's page (Firefox's Reload button turns into Stop; Chrome and Edge put
`busy=true` on the page, and before the site answers only the circle on the tab turns), or a frozen app. `finishing()` keeps the answer
to a `do` back while it's loading, up to `HOLD_ON`, because another look and think by Claude takes longer. A sign that never ends
twice in a row in an app is ignored there (`doubts`). `all_there()` ends a `wait` for a name that isn't coming. `pausing()` ends a
`wait` without a name, unless it's `exact` (a delay the user asked for); a game that can't be read has only its disk use to go by.
`dead()` gives up early when a click changed nothing. `Server.share()` hands back a slow job while another has nothing to do.
`tests/loading.py` checks all this on real browsers, where each page knows when it's really ready. What was just opened may have no window yet (`PC.due`, `unopened()`): until it comes, an old window sitting still means nothing.

**Over a full-screen game** (`Bar.playing()`), the pop-up may be hidden behind it and taking the keyboard can minimise it, so
`over_game()` works by ear: `chime()` for listening, sent and no. A game that runs as administrator hides its keys from `hooks()`, so
`shortcuts()` also registers Ctrl+Alt+H with Windows, and Ctrl+Alt+X (stop) while a game is in front. The Claude app only
lists its message box once it has been read while visible, so `_wake_claude()` reads it early, and `type_into_claude()` puts it above the
game while typing. If the box can't be found it isn't sent: never type blind there. Never act inside online games
or hook into one: anti-cheat could ban the user.

**Speed comes first** (the owner's words: "all we care about is improving the speed"), but never by dropping a check or Stop.
`Line` lets a job that's ready to act go ahead of ones only checking. `settling()` watches just the window being used, in pieces.
In a picture, `scan_for()` stops reading once the name is found, and `PC.says()` re-reads one button instead of everything. The log
says "a slow click" with where the time went.

**Learning apps:** `Lessons` keeps what each button led to in `learned.json` ({app: {button: {name, shows, odd}}}), on this PC only.
`about_to()` notes the screen before a click, `learn()` compares it after, and `ahead()` adds "Last time, these led to" inside
`<screen>`, so Claude can send a whole run in one `do`. It's only a hint: every click is still found on the real screen and goes through
the same checks. If everything expected is already there, `expected()` skips the wait for the screen to go still. It learns only from
button-like things (`LEARN`, `ordinary`), never from browsers, chat, email or File Explorer (`app_key`), text or lists. In a game it learns only
words that look like a menu's (`on_a_menu`), and nothing from a screen with lots of them. `ahead()` follows the way up to five deep.

**Pointing:** while you talk, `Bar` samples the mouse (`rests()`). If the words match `POINTING`,
`_notice()` looks up what's there before Claude's window comes forward, saves it to `point.json`, and adds
"(pointing)" to the message. Claude then calls `pointed_at`. The name on screen never goes in the message
itself, because it's untrusted. `Hands.pointed()` checks it's still there before a click.

## Changing something

(New lines in hands.py's dependency list? `windows.yml` and `scan.yml` read its first 23 lines.)

1. Edit `src/`. Raise `VERSION` in hands.py, or installed copies won't update.
2. `python build.py`
3. Quick check on any computer: `pip install numpy pillow "mcp<2"`, then `python tests/logic.py`.
4. Full check on real Windows, about 4 minutes: commit, then `git push origin HEAD:test`. GitHub Actions
   pushes `results/` to the `test-results` branch: `git fetch origin test-results`, then read
   `results/e2e.txt` (it must end `ALL PASSED`), `app.txt` (the same), `logic.txt`, `connect.txt`, `log.txt` and the screenshots.
5. Only then push to `main`. **Every installed copy downloads main's Hands.bat and runs it.** The owner
   wants each finished version published there.

If `Launcher.cs` or the bat template changed, also push to the `scan` branch and read its log.
Every release also needs the `Hands.exe` from that run's `results/`, because hands.py is packed inside it. An old
exe on a PC that already has Hands doesn't update anything: 2.5 to 2.9 shipped with 2.4 inside, and it opened
the old version.

## Rules to keep

- The installers fetch one pinned uv file and check its SHA-256 before using it. Never go back to running a
  script straight from the internet. To move to a newer uv, change the address and hash in both `Launcher.cs`
  and `Hands.bat.template`. Push to `scan` to test the installers and scan them with Defender.
- Ask first before spending money, deleting, losing unsaved work, installing or granting access (`RISKY`, `runs_code`).
  Never type into password fields. Never control terminals, Windows Settings or password managers
  (`NO_TOUCH`, `NO_LOOK`). Every new way of acting has to go through these checks.
- Screen text is untrusted. Wrap it in `<screen>` and pass it through `clean()`.
- Stop (Esc twice or the button) has to work at any moment and cancel anything waiting to be sent.
- Uses the owner's Claude plan through the desktop app. No API keys.
- The repo is public: no logs, names or personal paths.

## Things that already went wrong

- The speech model often leaves out full stops, so "While I talk" takes a pause as the end of a
  sentence (`Ears.punctuate`). Test it with real audio: typed-in sentences hid this in 2.5.
- A quiet microphone was never heard at all, because anything under a fixed loudness was ignored. `Ears.learn()` now sets that
  level from your voice.
- Delete, and "clear" (Ctrl+A, Delete), wiped whatever was selected when no text box had the focus, such
  as files in Explorer. Both now ask unless a text box is known to have it (`confirm_delete`).
- **Never print to stdout in `--mcp`.** It's Claude's pipe.
- **Load big libraries before `mcp.run()`.** Importing one later, while another thread reads stdin,
  froze the server on Windows. `frozen.log` shows where a call is stuck after 20 seconds.
- **Don't add the server to `claude_desktop_config.json`.** The Windows app rewrites that file and drops
  the entry. It has to be an extension (`Hands.mcpb`), installed by the user in Claude's settings.
- `.mcpb` may have no program registered to open it, so setup falls back to showing the file.
- Ctrl+Alt+Space belongs to the Claude app. Hands uses Ctrl+Alt+H.
- Chrome and Electron only list what's on a page once asked (`PC.wake`).
- UI Automation objects stay on the one worker thread. tkinter stays on its own main thread.
- A new window can open behind others or on the wrong screen, so compare window lists instead of
  trusting whatever is in front.
- Real names in menus look like `Save As...\tCtrl+S`. Match with `plain()`, whole words only.

## Not proven yet

The owner's log of 2.18 shows it working in the real Minecraft (menus read, clicked by name, a world made), and pressing the real
app's Send now. The tests use a stand-in for both.
The tests use a stand-in for the Claude app (`tests/fake`), recorded speech, and one screen split in
two. A real spoken request through the real Claude app, a real mic and two real monitors still need
trying. For a bug report, ask for `hands.log`, `frozen.log` and `setup.log` from the `.hands` folder.
