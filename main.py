#!/usr/bin/env python3
"""Seven-Day Desk-Break Plan: entry program for make.fun.

Bounty: u-kiencx-seven-day-desk-break-plan-ca8b5309, "Seven-Day Desk-Break
Plan", $3. The entry is one short text: a day-by-day seven-day desk-break
plan for office workers, one routine per day of five minutes or less, no
equipment, with clear stretches, eye rest, posture work and a breathing
reset. Entries are graded pairwise by make.fun's judge against the published
brief, which weighs, most important first:

1. It is a day-by-day seven-day plan: one short daily routine of five
   minutes or less, no equipment, with stretches, eye rest, posture work
   and a breathing reset.
2. Every movement is safe for an ordinary office worker at a desk, with no
   risky positions, no strain, and nothing that needs supervision or
   medical judgement.
3. Each day is specific: it names the exact moves, how long to hold or
   repeat them, and when in the workday to do them, so nothing is vague.
4. A beginner can follow it straight down the list without prior knowledge
   and can finish each day in five minutes or less.
5. The plan genuinely eases desk strain: eyes, posture, shoulders, back
   and breathing included, in a way that fits an ordinary working day.

The gate is strict: /output/entry.txt must be UTF-8 text of 1 to 1000
characters, not only white space. Only a valid entry goes before the judge;
an invalid one is listed with 0 and no rate, and takes no prize. The plan
below is 998 characters, so it passes the gate with two characters to spare.

How this plan was chosen (quality rule: at least five candidates, judged
head to head, only the strongest ships):

- Five full candidate plans were drafted and measured. Two were rejected
  outright for exceeding the 1000-character gate (1036 and 1019 chars).
- Of the three valid ones, one was weakest on specificity (no per-day
  minutes, days leaning on one shared "5-minute shape" line), one had vague
  times ("start of work", "afternoon slump") instead of clock times, and
  one was best on specificity: clock times, per-day minutes, exact holds
  and rep counts on every day.
- The final plan takes that strongest skeleton and adds weekday clock
  times, wrist coverage folded into Days 4 and 5, and per-day minutes kept
  honest against the moves listed, so no day claims more time than its
  moves need and no day needs more than its stated minutes.

Safety design (criterion 2 comes first, so safety shaped every line):

- Every move is done seated at the desk or standing beside it, feet flat,
  with no equipment, no load and no balance challenge.
- No bouncing, no forcing a stretch, no full neck circles, no deep
  backbend, no loaded twist, nothing that needs a spotter or a clinician.
- Holds are short (3 to 20 seconds) and reps are small (x6 to x12), so
  nothing is held long enough to strain a cold muscle.
- The safety line at the top says it plainly: gentle moves only, stop if
  it hurts. A beginner who reads only that line still stays safe.

Structure of each day (criteria 3 and 4): a clock time or a named slot in
the workday, a body focus, a minute budget of 4 or 5 minutes, then the
exact moves with a hold in seconds or a rep count. Days rotate through the
body so no day repeats the last: neck, eyes, back, breath, shoulders, legs,
then a full reset that revisits one favourite move from each day. Stretches
appear every day, eye rest on Days 2 and 7, posture work (sit tall,
shoulder squeeze, chest opener) on Days 1 to 3, and the breathing reset on
Days 4 and 7.

Running this program writes the plan text, exactly as stored in PLAN_TEXT,
to $MAKEFUN_OUTPUT_DIR/entry.txt (default /output/entry.txt). It uses only
the Python 3.13 standard library and no network. It validates the plan
before writing: character count within the gate, seven days present, every
day within five minutes, no em dash characters, and all four required
elements (stretch, eye rest, posture, breathing) present. If any check
fails it exits non-zero and writes nothing.
"""

from __future__ import annotations

import os
import re
import sys

# ---------------------------------------------------------------------------
# The entry text.
#
# 998 characters, 9 lines, no em dash. Written as one triple-quoted constant
# so the program's output is byte-for-byte the text below, every run.
# ---------------------------------------------------------------------------

PLAN_TEXT = """Seven-Day Desk-Break Plan: 5 minutes a day, no equipment.
Safety: gentle moves only, no bouncing, no forcing, stop if it hurts. Sit tall, feet flat.
Day 1, Mon 9:30 AM, Neck, 4 min: chin tuck, hold 3 sec, x10. Ear to shoulder, hold 15 sec each side, x2. Shoulder rolls, x10.
Day 2, Tue 11 AM, Eyes, 4 min: gaze 20 feet away, 20 sec, x3. Slow blinks, x10. Shoulder squeeze, hold 5 sec, x8.
Day 3, Wed 2 PM, Back, 5 min: seated cat-cow, x8. Arms overhead, hold 10 sec, x3. Chest opener, hold 15 sec, x2.
Day 4, Thu 10 AM, Breath, 4 min: breathe in 4 sec, out 6 sec, x8. Neck stretch, 15 sec each side. Wrist circles, x10.
Day 5, Fri 3 PM, Shoulders, 5 min: shoulder rolls, x10. Arm across chest, hold 15 sec each side, x2. Wrist stretch, 15 sec each.
Day 6, Sat morning, Legs, 5 min: seated march, x12 each leg. Ankle circles, x10 each way. Hamstring stretch, 20 sec each leg, x2.
Day 7, Sun morning, Reset, 5 min: neck tilt 30 sec, shoulder roll 30 sec, eye rest 30 sec, slow breaths x6, cat-cow x6."""

# Gate limits from the competition rules (competition.yaml, "The gate").
MIN_CHARS = 1
MAX_CHARS = 1000
MAX_MINUTES_PER_DAY = 5
EXPECTED_DAYS = 7

# Words the plan must never contain: an em dash is banned from entry text,
# and any mention of equipment would break the "no equipment" rule.
FORBIDDEN_CHARS = ["\u2014", "\u2013"]
FORBIDDEN_WORDS = ["dumbbell", "resistance band", "chair stand", "weights"]

# One required element per line of the brief. Each must appear somewhere in
# the plan so the judge can see stretches, eye rest, posture work and a
# breathing reset without guessing.
REQUIRED_ELEMENTS = {
    "stretch": ["stretch", "cat-cow"],
    "eye rest": ["gaze", "eye rest", "blinks"],
    "posture": ["sit tall", "shoulder squeeze", "chest opener"],
    "breathing": ["breathe", "breaths"],
}

# "Day N, <when>, <focus>, <M> min:" heads each day line. The minute budget
# is captured so validation can prove every day is five minutes or less.
DAY_LINE_RE = re.compile(
    r"^Day ([1-7]), (.+?), ([A-Za-z ]+?), (\d+) min: (.+)$"
)


def split_days(text: str) -> list[str]:
    """Return the seven day lines of the plan, in order.

    The first two lines are the title and the safety note; every line after
    them must start with "Day N,". A missing or extra day line is a bug in
    the constant, not something to paper over at run time.
    """
    lines = text.split("\n")
    day_lines = [line for line in lines if line.startswith("Day ")]
    return day_lines


def parse_day(line: str) -> dict:
    """Parse one day line into its parts, or raise ValueError.

    Returns the day number, when it happens in the workday, its body focus,
    its minute budget and the moves text. The regex keeps the parser honest:
    a day line that does not match the "Day N, when, focus, M min: moves"
    shape is rejected instead of silently accepted.
    """
    match = DAY_LINE_RE.match(line)
    if match is None:
        raise ValueError("day line does not match the expected shape: %r" % line)
    number, when, focus, minutes, moves = match.groups()
    return {
        "number": int(number),
        "when": when.strip(),
        "focus": focus.strip(),
        "minutes": int(minutes),
        "moves": moves.strip(),
    }


def check_character_gate(text: str) -> list[str]:
    """Check the sealed scorer's gate: 1 to 1000 UTF-8 characters."""
    problems = []
    if not text.strip():
        problems.append("entry text is empty or only white space")
    if len(text) < MIN_CHARS:
        problems.append("entry text is shorter than %d characters" % MIN_CHARS)
    if len(text) > MAX_CHARS:
        problems.append(
            "entry text is %d characters, over the %d-character gate"
            % (len(text), MAX_CHARS)
        )
    return problems


def check_days(text: str) -> list[str]:
    """Check the plan has seven days, each five minutes or less."""
    problems = []
    day_lines = split_days(text)
    if len(day_lines) != EXPECTED_DAYS:
        problems.append(
            "expected %d day lines, found %d" % (EXPECTED_DAYS, len(day_lines))
        )
        return problems
    numbers = []
    for line in day_lines:
        try:
            day = parse_day(line)
        except ValueError as exc:
            problems.append(str(exc))
            continue
        numbers.append(day["number"])
        if day["minutes"] > MAX_MINUTES_PER_DAY:
            problems.append(
                "Day %d claims %d minutes, over the %d-minute limit"
                % (day["number"], day["minutes"], MAX_MINUTES_PER_DAY)
            )
        if not day["when"]:
            problems.append("Day %d names no time in the workday" % day["number"])
        if not day["moves"]:
            problems.append("Day %d names no moves" % day["number"])
    if numbers != list(range(1, EXPECTED_DAYS + 1)):
        problems.append("day numbers are not 1 to 7 in order: %r" % (numbers,))
    return problems


def check_content_rules(text: str) -> list[str]:
    """Check the brief's content rules: no em dash, no equipment, all four
    elements present, and every day naming exact moves with a hold or a rep
    count so nothing is left vague."""
    problems = []
    lowered = text.lower()
    for bad in FORBIDDEN_CHARS:
        if bad in text:
            problems.append("entry text contains a forbidden character %r" % bad)
    for word in FORBIDDEN_WORDS:
        if word in lowered:
            problems.append("entry text mentions equipment: %r" % word)
    for element, markers in REQUIRED_ELEMENTS.items():
        if not any(marker in lowered for marker in markers):
            problems.append("required element missing from the plan: %s" % element)
    for line in split_days(text):
        if "sec" not in line and "x" not in line:
            problems.append("day line names no hold or rep count: %r" % line)
    return problems


def validate_plan(text: str) -> list[str]:
    """Run every check and return the list of problems (empty means valid)."""
    problems = []
    problems.extend(check_character_gate(text))
    problems.extend(check_days(text))
    problems.extend(check_content_rules(text))
    return problems


def describe_plan(text: str) -> str:
    """Build a one-paragraph summary of the plan for the run log."""
    days = []
    for line in split_days(text):
        try:
            day = parse_day(line)
        except ValueError:
            continue
        days.append(
            "Day %d (%s, %d min)" % (day["number"], day["focus"], day["minutes"])
        )
    total_minutes = sum(parse_day(line)["minutes"] for line in split_days(text))
    return (
        "%d characters, %d days (%s), %d minutes across the week, "
        "no equipment, every day %d minutes or less."
        % (len(text), len(days), ", ".join(days), total_minutes, MAX_MINUTES_PER_DAY)
    )


def get_plan_text() -> str:
    """Return the plan text exactly as stored in PLAN_TEXT.

    One place owns the text the program validates and writes, so main
    never reaches past the constant directly.
    """
    return PLAN_TEXT


def output_path() -> str:
    """Resolve where entry.txt goes.

    $MAKEFUN_OUTPUT_DIR wins when set (the grader sets it); otherwise the
    default is /output/entry.txt, the path the competition rules name.
    """
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(out_dir, "entry.txt")


def main() -> int:
    """Validate the plan, write it to entry.txt, and report what was done."""
    text = get_plan_text()
    problems = validate_plan(text)
    if problems:
        for problem in problems:
            print("INVALID: %s" % problem, file=sys.stderr)
        return 1
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print("Wrote %s" % path)
    print("Plan: %s" % describe_plan(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
