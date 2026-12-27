# Council

**I asked two AIs whether a hot dog is a sandwich. Then I made them vote.**

Council is a Mac app that puts Claude, ChatGPT, Gemini and Hermes around one table. Each answers your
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
- **Quotes are checked.** If you attach files, Council flags quotes that do not appear in them.

You can attach PDF, Word and text files, pick 1 to 3 rounds or a quick two-model debate, and add a new
fact to continue a finished one.

## Install

You need a Mac with Python 3.9 or later, and at least two of these command-line tools, installed and signed in:

| Seat | Command | Tool |
|---|---|---|
| Claude | `claude` | [Claude Code](https://code.claude.com/docs) |
| ChatGPT | `codex` | [Codex CLI](https://github.com/openai/codex) |
| Gemini | `agy` | [Antigravity](https://antigravity.google) |
| Hermes | `hermes` | [Hermes Agent](https://github.com/NousResearch/hermes-agent), using whichever model you set in it |

Then, in this folder:

```bash
python3 council_app.py
```

This builds `Council.app`, puts it in the Applications folder inside your home folder, and opens it. The
app window needs Apple's command line tools (`xcode-select --install`). Without them, Council opens in
your browser instead.

To try it without installing:

```bash
python3 council_app.py --browser
```

There are no Python packages to install and no API keys to enter.

## Good to know

- **It uses your plan limits.** Four models over two rounds take up to 14 messages. The app shows the count before you start.
- **Your question goes to every model you seat**, along with any attached files. Leave out personal data, and check each provider's terms.
- **Debates are saved on your Mac**, in the `Council` folder inside your home folder.
- **Models are told not to use tools**, and each runs in an empty temporary folder. Only the Codex command also runs
  in a read-only sandbox, so for the others this is an instruction and not a guarantee.
- **Agreement is not proof.** Models can share the same mistake. They also cannot look things up, so questions about
  current events can end in a split over what can be verified.

## For developers

| Path | What it is |
|---|---|
| `council_app.py` | The whole app: debate engine, local server, interface and Mac window |
| `tools/build_demo.py` | Builds the replay page from the app's interface and the saved debates |
| `sample-runs/` | Real debates, used by the demo and the tests |
| `tests/` | Tests that run on fake models, so they are free |
| `legacy/council.py` | The command-line script it started as |

```bash
python3 -m unittest discover tests
```

To change a model's command or add a seat, edit the `MEMBERS` table at the top of `council_app.py`. The
table layout has room for four.

## Credits

Andrej Karpathy's [llm-council](https://github.com/karpathy/llm-council) is an earlier take on the same idea: models
review and rank each other's answers, and a chairman writes the final one. Council differs in that models vote on a
shared draft and their objections force a new one.

Built with help from Claude. The interface uses the [Inter](https://github.com/rsms/inter) typeface under the
[SIL Open Font License](assets/Inter-LICENSE.txt).

Council is an independent project, not affiliated with or endorsed by the companies whose models it uses.

## Licence

[MIT](LICENSE)
