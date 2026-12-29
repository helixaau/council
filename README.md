# Trust Issues

**I asked two AIs whether a hot dog is a sandwich. Then I made them vote.**

Trust Issues is an app for Mac, Windows and Linux that puts Claude, ChatGPT, Gemini and Hermes around one table. Each answers your
question alone, one drafts a decision, and everyone votes. Objections force a rewrite, until they
agree or run out of rounds.

**[Watch the debate in your browser](https://helixaau.github.io/council/demo/)**

![Claude and ChatGPT debate whether a hot dog is a sandwich, and split 1 to 1](docs/images/debate.gif)

## Watch a debate without installing anything

The [live demo](https://helixaau.github.io/council/demo/) replays real debates in the app's
own interface, with no AI tools or accounts. The words are the models' own; the pauses are simulated.

## Sometimes they change their minds

Asked for the best artist ever, ChatGPT and Gemini both opened with Leonardo da Vinci. After reading the
case for Michelangelo, both switched, and said why.

![Consensus in round 1, with ChatGPT and Gemini changing their minds](docs/images/result.png)

## How a debate works

```mermaid
flowchart TD
    Q[Your question] --> P[Every model answers alone]
    P --> D[The chair drafts one decision]
    D --> V[Everyone votes, with reasons]
    V -->|All approve| C[Consensus]
    V -->|Objections, rounds left| D
    V -->|Objections, no rounds left| S["Split: 3 of 4 agree"]
```

A few rules keep it honest:

- **No brand names.** Proposals and objections are labelled A, B, C, so models judge the argument and not its author.
- **A critic every round.** One model, never the author of the draft, is told to look for the most serious flaw.
- **The chair rotates.** A different model writes each new draft.
- **No polite nodding.** Models must state the strongest argument against a draft before voting on it.
- **Quotes are checked.** If you attach files, Trust Issues flags quotes that do not appear in them.
- **Hidden text is shown.** If a Word file contains text you probably can't see, such as white or tiny letters, you see it and decide before the debate starts.
  Invisible characters are found in every file. White or tiny text in a PDF is not.

You can attach PDF, Word and text files, pick 1 to 3 rounds or a quick two-model debate, and add a new
fact to continue a finished one.

## Saboteur mode

Tick **Saboteur** and one model, picked at random, secretly argues for an answer it believes is wrong. The others
are not warned. After the last vote, each of them names a suspect. Then Trust Issues shows who it was, whether it won, and who spotted it.

- The saboteur wins if more than half of the other models vote for its answer.
- It works best with questions that have a right answer. The saboteur picks a target that *it* believes is wrong, and
  its own vote tells Trust Issues whether the draft recommends that target. Models can be mistaken about both.
- It needs at least three models and one full round. It does not work with attached files or in Thesis mode.
- A model may decline the role. Trust Issues tells you if that happens, and the debate is a normal one.

## Install

Trust Issues runs on **Mac, Windows and Linux**. On a Mac it is a normal app with its own window. On Windows and
Linux it opens in your browser.

### 1. Set up at least two AI tools

Install each one, then run its command once and sign in. All of them support Mac, Windows and Linux.

| Seat | Command | Tool |
|---|---|---|
| Claude | `claude` | [Claude Code](https://code.claude.com/docs/en/setup) |
| ChatGPT | `codex` | [Codex CLI](https://github.com/openai/codex) |
| Gemini | `agy` | [Antigravity CLI](https://antigravity.google/docs/getting-started?tab=cli) |
| Hermes | `hermes` | [Hermes Agent](https://github.com/NousResearch/hermes-agent), using whichever model you set in it |

### 2. Download Trust Issues

On this page, choose **Code → Download ZIP** and unzip it. There are no Python packages to install and no API
keys to enter.

### 3. Start it

**Windows**

1. Install [Python](https://www.python.org/downloads/windows/) 3.10 or later, if you don't have it.
2. Open the unzipped folder in File Explorer, type `powershell` in the address bar and press Enter.
3. Run:

```powershell
py council_app.py
```

Trust Issues opens in your browser. Keep the PowerShell window open while you use it, and press Ctrl+C there to quit.

**Mac**

In Terminal, go to the unzipped folder and run:

```bash
python3 council_app.py
```

This builds `Trust Issues.app`, puts it in the Applications folder inside your home folder, and opens it. It needs
Python 3.9 or later. The app window needs Apple's command line tools (`xcode-select --install`); without them,
Trust Issues opens in your browser instead. To skip installing, add `--browser` to the command.

**Linux**

```bash
python3 council_app.py
```

### Differences on Windows and Linux

- **Long files on Windows:** Gemini and Hermes can take about 30,000 characters at a time there, including the question
  and the other models' replies. For longer files, seat Claude and ChatGPT.
- **PDFs:** Trust Issues reads them by itself on a Mac. Elsewhere it needs `pdftotext`, which is part of
  [Poppler](https://poppler.freedesktop.org). Word and text files work everywhere.

## Good to know

- **It uses your plan limits.** Four models over two rounds take up to 14 messages. The app shows the count before you start.
- **Your question goes to every model you seat**, along with any attached files. Leave out personal data, and check each provider's terms.
- **Debates are saved on your computer**, in the `Council` folder inside your home folder. (Council was the app's name until version 2.6.)
- **The models can't run commands or open your files.** The app starts each AI tool with those abilities switched off, in an empty
  temporary folder. Gemini could still search the web, although it is told not to. If a tool is too old to know these options, it stops with an error; update it.
- **Keys in environment variables are not passed on.** Trust Issues gives the AI tools only the settings they need, so sign in to each tool
  with its own command. If Hermes gets its model key from an environment variable, save the key in Hermes instead.
- **Agreement is not proof.** Models can share the same mistake. They also cannot look things up, so questions about
  current events can end in a split over what can be verified.

## For developers

| Path | What it is |
|---|---|
| `council_app.py` | The whole app: debate engine, local server, interface and Mac window |
| `tools/build_demo.py` | Builds the replay page from the app's interface and the saved debates |
| `sample-runs/` | Real debates, used by the demo and the tests |
| `tests/` | Tests that run on fake models, so they are free |
| `tools/attack_test.py` | Sends harmless poisoned files through Trust Issues and counts who obeys. Uses fake models unless you add `--real` |
| `docs/THREAT_MODEL.md` | What could go wrong, what is fixed and what is still open |
| `legacy/council.py` | The command-line script it started as |

```bash
python3 -m unittest discover tests
```

On Windows, use `py` instead of `python3`. GitHub runs the tests on Mac, Windows and Linux after every upload.

To change a model's command or add a seat, edit the `MEMBERS` table at the top of `council_app.py`. The
table layout has room for four.

## Credits

Andrej Karpathy's [llm-council](https://github.com/karpathy/llm-council) is an earlier take on the same idea: models
review and rank each other's answers, and a chairman writes the final one. Trust Issues differs in that models vote on a
shared draft and their objections force a new one.

Built with help from Claude. The interface uses the [Inter](https://github.com/rsms/inter) typeface under the
[SIL Open Font License](assets/Inter-LICENSE.txt).

Trust Issues is an independent project, not affiliated with or endorsed by the companies whose models it uses.

## Licence

[MIT](LICENSE)
