#!/usr/bin/env python3
"""LLM council: propose -> synthesise -> vote with reasons -> revise until unanimous.

  python3 council.py --check                 test every member
  python3 council.py -m thesis "Your question"
  python3 council.py -m business -f brief.md --rounds 2
  python3 council.py "..." --only claude,chatgpt
"""
import argparse, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# {p} = prompt passed as an argument; without {p} the prompt goes to stdin.
# If a CLI changes its flags, edit only this table.
MEMBERS = {
    "claude":  ["claude", "-p"],
    "chatgpt": ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "-"],
    "gemini":  ["agy", "-p", "{p}"],
    "hermes":  ["hermes", "-z", "{p}"],
}
TIMEOUT = 600
# Removed so the CLIs use your subscriptions rather than pay-per-token API billing.
DROP_ENV = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "CODEX_API_KEY")

RULES = ("You are one member of a council of different AI models. Answer in text only: "
         "do not use tools, run commands or edit files. Be concise.\n\n")

PROPOSE = RULES + """TASK:
{task}

Working independently, give:
1. Your recommendation
2. The reasons, strongest first
3. Key assumptions, and what would change your mind
4. The biggest risk"""

SYNTH = RULES + """You are the chair this round. Write one decision the council can vote on.
Judge arguments on merit, not on how many members made them. Do not blend incompatible
options into a vague compromise: pick one and say why. Resolve every objection by changing
the decision or by rebutting it explicitly.

TASK:
{task}

{material}

Output: the decision, the justification, rejected alternatives with reasons, and open risks."""

VOTE = RULES + """TASK:
{task}

YOUR ORIGINAL POSITION:
{own}

DRAFT DECISION:
{draft}

First state the strongest argument against this draft. Then vote.
Approve only if you would defend this decision yourself. Do not approve to be agreeable, and
do not object over wording or style. If you changed your mind, name the argument that did it.
If you object, state the flaw and the exact change that would win your approval.

The last line must be exactly one of:
VOTE: APPROVE
VOTE: OBJECT"""


# Appended to the task, so every proposal, draft and vote is judged on the same points.
CRITERIA = {
    "thesis": """JUDGE EVERY OPTION ON:
- Validity: does the design answer the research question? Name confounders and missing controls.
- Statistics: is the test suitable, the sample large enough, and the claim no stronger than the data?
- Reproducibility: could another group repeat it from the description?
- Feasibility: time, compute and skills available to a student group.
- Defence: the hardest question an examiner would ask, and the answer to it.
Never invent citations, datasets or results. Mark anything from memory as UNVERIFIED.""",
    "business": """JUDGE EVERY OPTION ON:
- Money: cost, expected return and payback time. Show the arithmetic and label estimates.
- Cash flow and downside: what happens if it fails, and can it be reversed?
- Workload: owner and staff time to set up and to keep running.
- Clients and staff: effect on service quality and retention.
- Legal: flag tax, employment or GDPR points to check with a professional.
Compare against doing nothing. End with the first step and a measurable stop-or-continue test.
Never invent market figures. Mark anything from memory as UNVERIFIED.""",
}


def ask(name, prompt):
    """Return (text, error)."""
    template = MEMBERS[name]
    as_arg = "{p}" in template
    cmd = [prompt if part == "{p}" else part for part in template]
    env = {k: v for k, v in os.environ.items() if k not in DROP_ENV}
    try:
        with tempfile.TemporaryDirectory() as empty:  # keeps your files out of the working folder
            r = subprocess.run(cmd, input="" if as_arg else prompt, text=True,
                               capture_output=True, timeout=TIMEOUT, cwd=empty, env=env)
    except FileNotFoundError:
        return "", f"'{cmd[0]}' is not installed or not on PATH"
    except subprocess.TimeoutExpired:
        return "", f"timed out after {TIMEOUT}s"
    except OSError as e:
        return "", str(e)
    out = r.stdout.strip()
    if r.returncode or not out:
        return "", (r.stderr.strip() or out or "empty reply")[-300:]
    return out, None


def ask_all(prompts):
    with ThreadPoolExecutor(len(prompts)) as pool:
        jobs = {n: pool.submit(ask, n, p) for n, p in prompts.items()}
        return {n: j.result() for n, j in jobs.items()}


def approved(text):
    votes = re.findall(r"VOTE:\W*(APPROVE|OBJECT)", text.upper())
    return bool(votes) and votes[-1] == "APPROVE"  # an unclear vote counts as an objection


def main():
    ap = argparse.ArgumentParser(description="Run an LLM council.")
    ap.add_argument("task", nargs="?")
    ap.add_argument("-f", "--file", help="read the task from a file")
    ap.add_argument("-m", "--mode", choices=CRITERIA, help="voting criteria to apply")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--only", help="comma-separated members")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    names = a.only.split(",") if a.only else list(MEMBERS)
    if unknown := [n for n in names if n not in MEMBERS]:
        sys.exit(f"Unknown member: {', '.join(unknown)}. Choose from {', '.join(MEMBERS)}")

    if a.check:
        for n, (_, err) in ask_all({n: "Reply with only: OK" for n in names}).items():
            print(f"{'FAIL' if err else 'OK  '} {n}{': ' + err if err else ''}")
        return

    task = Path(a.file).read_text() if a.file else a.task
    if not task or a.rounds < 1:
        ap.error("give a task or -f FILE, and at least 1 round")

    if a.mode:
        task += "\n\n" + CRITERIA[a.mode]

    out = Path(f"council-{time.strftime('%Y%m%d-%H%M%S')}.md")
    def log(title, body):
        with out.open("a") as f:
            f.write(f"## {title}\n\n{body}\n\n")
    log("Task", task)

    print("Collecting independent proposals...")
    own = {}
    for n, (text, err) in ask_all({n: PROPOSE.format(task=task) for n in names}).items():
        log(f"Proposal: {n}", text or f"FAILED: {err}")
        if err:
            print(f"  {n} dropped: {err}")
        else:
            own[n] = text
    if len(own) < 2:
        sys.exit("Need at least 2 working members. Run --check.")

    # Letters instead of names, so members judge the argument and not the brand.
    material = "\n\n".join(f"PROPOSAL {chr(65 + i)}:\n{t}" for i, t in enumerate(own.values()))
    draft, status, objections = "", "", {}

    for rnd in range(1, a.rounds + 1):
        members = list(own)
        order = [members[(rnd - 1 + i) % len(members)] for i in range(len(members))]
        for chair in order:  # chair rotates; the next member steps in if one fails
            text, err = ask(chair, SYNTH.format(task=task, material=material))
            if not err:
                break
            print(f"  chair {chair} failed: {err}")
        else:
            sys.exit(f"No member could chair. Partial log: {out}")
        draft = text
        log(f"Round {rnd} draft (chair: {chair})", draft)

        votes = ask_all({n: VOTE.format(task=task, own=own[n], draft=draft) for n in own})
        objections, missing = {}, []
        for n, (text, err) in votes.items():
            log(f"Round {rnd} vote: {n}", text or f"FAILED: {err}")
            if err:
                missing.append(n)
            elif not approved(text):
                objections[n] = text
        yes = len(votes) - len(objections) - len(missing)
        print(f"Round {rnd}: {yes} approve, {len(objections)} object, {len(missing)} no vote")
        if not objections and yes >= 2:
            status = f"CONSENSUS in round {rnd}: {yes} of {len(names)} members approved"
            if yes < len(names):
                status += " (the others failed to respond)"
            break
        if not objections and missing:
            print("  too few votes to decide; retrying")
        material = f"PREVIOUS DRAFT:\n{draft}\n\n" + "\n\n".join(
            f"OBJECTION {chr(65 + i)}:\n{t}" for i, t in enumerate(objections.values()))
    else:
        status = f"NO CONSENSUS after {a.rounds} rounds. Still objecting: {', '.join(objections) or 'too few votes'}"

    final = f"{status}\n\n{draft}"
    if objections:
        final += "\n\n### Unresolved objections\n\n" + "\n\n".join(
            f"**{n}**\n\n{t}" for n, t in objections.items())
    log("FINAL", final)
    print(f"\n{final}\n\nFull debate: {out.resolve()}")


if __name__ == "__main__":
    main()
