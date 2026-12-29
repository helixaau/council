# Trust Issues (called Council until 2.6)

An app (Mac window; browser on Windows and Linux) in which several AI models debate a question: each proposes independently, a rotating
chair drafts a decision, everyone votes, and objections feed the next draft. Version 2.8 (build 12).

## Layout
- `council_app.py`: the whole app in one file. Edit this.
- `legacy/council.py`: the earlier command-line version. Reference only.
- `assets/`: icon and Inter licence, extracted from the installed app. The app does not read these;
  it uses the base64 copies inside `council_app.py` (`ICON`, `FONT`, `FONT_LICENSE`).
- `sample-runs/`: copies of real debates, useful as test data.
- `demo/`: replay page for the public. Generated, so never edit it by hand.
- `tools/build_demo.py`: builds the demo from `PAGE` in `council_app.py` and the debates in `sample-runs/`.
- `tools/attack_test.py`: measures prompt injection (T1, T2). Fake models by default. `--real` uses quota: 46 messages per repeat with
  four members, and it lets Hermes act on the attack in a temporary folder. Ask the user before every real run. Keep thesis prompts and data out of it.
- `docs/THREAT_MODEL.md`: security review. Update a weakness there when you fix it.
- `docs/images/`: README images, captured from the demo.
- `private/` and `CLAUDE.local.md`: ignored by Git. Never commit them or quote them in public files.

## Commands
- Browser mode, without installing: `python3 council_app.py --browser`
- Build and install on a Mac: `python3 council_app.py`. This REPLACES `~/Applications/Trust Issues.app`, removes the old
  `Council.app` if it is this app, and opens the new one.
- Rebuild the demo: `python3 tools/build_demo.py`. Do this after changing `PAGE`. It stops if a piece it patches has changed.
- Syntax check: `python3 -m py_compile council_app.py`

- Tests: `python3 -m unittest discover tests`. They use fake model tools, so they cost nothing.

Standard library only, plus `xcrun swiftc` for the window.

## How it works
- `SWIFT` holds a small Cocoa/WKWebView wrapper. It starts `council_app.py --serve`, reads the URL from
  stdout and loads it. The server exits when the wrapper's stdin pipe closes. If Swift cannot
  build, the app falls back to opening in the browser.
- `Server`/`Handler`: HTTP on 127.0.0.1, random port, per-launch token and Host check.
- `PAGE`: the HTML, CSS and JS for the interface.
- `MEMBERS`: the command-line tool for each seat (`claude`, `codex`, `agy` for Gemini, `hermes`).
  If a tool changes its flags, edit this table.
- `Job`: one debate. Rounds are 1 to 3 (default 2), or 0 for Quick: two models first, the rest only if they disagree.
- Above 60,000 characters of attachments, models read parts and debate from notes. The limit is 600,000.
- `verdict` words a debate without consensus from the last round's votes ("3 of 4 agree", "Split 2 to 2").
- `mind_shift` marks votes: `changed` (differs from its original position), `won` or `lost` (vote flipped between rounds).
  Models state the first on a `MIND:` line. Do not loosen the fallback for old debates: models also write
  "I changed my mind" about side points while still objecting.
- Saboteur mode (`Job.saboteur`, `decide`): one random member gets the `SABOTEUR_*` prompts and picks a `TARGET:`.
  Who it is and its target must not appear in the events before `final`, because the window shows events as they
  arrive. Tests check this. After the last vote the others answer `ACCUSE` (messages of kind `accuse`).
  A win means more than half of the other voters approved a draft that the saboteur approved too.
- `refresh` upgrades debates saved before 2.2 as they are read. It never rewrites the files.
- `read_file(name, data, hidden)` also lists text a reader would probably not see (`word_hidden`, `invisible`). The window makes the user keep or remove
  the file before a debate can start. The warning never changes what the models read. PDFs are checked only for invisible characters.
- `check_quotes` flags quotes in a decision that do not appear in the attached files.

## Keep these behaviours
- The model tools receive only the variables in `KEEP_ENV`. Never add an API key or token: keys would switch the tools to paid API billing.
- Each model runs in an empty temporary folder, is told not to use tools, and has its tools switched off by the options in `MEMBERS`
  (`CODEX_OFF`, `AGY_OFF`). Never drop an option to make a tool work: an unknown option must stop that member.
- Proposals and objections are lettered, not named, so models judge arguments and not brands.
- Every text from a file or another member goes through `block`, which puts it between markers with a secret code. `seal` picks a new
  code for each message. Tests fail if such text appears outside a block.
- The critic is never the author of the draft. An unclear vote counts as an objection.
- Only the visible name changed in 2.6. Keep `council_app.py`, `~/Council`, the bundle identifier `local.council.app`, `COUNCIL_HELPER` and the
  GitHub repository `helixaau/council`: saved debates, window settings and the demo address depend on them. "The council" still means the group of models.
- Debates save to `~/Council`. That is live app data, separate from this project; do not move it.

## Gotchas
- Windows: `agy` and `hermes` get the prompt as an argument, which Windows caps (`WINDOWS_ARGS`). `Job.ask` refuses
  `.cmd`/`.bat` tools for these, because Windows would run parts of the question as commands. Keep that check.
- `.github/workflows/tests.yml` is the only test on real Windows. Keep the tests free of shell scripts and Mac paths.
- The demo contains the full text of every debate in `DEBATES`. Check a debate for private content before adding it.
  Debates with attached files are refused.
- `council_app.py` has very long base64 lines. Search with `grep -n` and read line ranges.
- Changes here do not reach the installed app until the installer is run again.
- Every debate, and "Test connections", uses quota on each seated model's subscription.
