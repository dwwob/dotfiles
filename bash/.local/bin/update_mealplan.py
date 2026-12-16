#!/usr/bin/env python3
"""Fill in today's daily log by answering prompts in the terminal.

WHAT IT DOES
    Takes a copy of the meal-plan template (a Markdown file), stamps
    today's date on the "DAILY LOG" heading, then walks through the
    Daily Log section line by line:

    * Every blank made of three or more underscores (``____``) becomes
      a prompt. Type an answer and it replaces the blank. Press Enter
      with no answer to leave the rest of that line blank.
    * Every empty check box (``[ ]``) becomes a yes/no prompt. Answer
      ``y`` to tick it (``[x]``); anything else leaves it unticked.

    The meal plan at the top of the file is never touched — prompting
    only starts at the Daily Log heading.

HOW TO RUN IT
    python3 update_mealplan.py <log-file.md> <YYYY-MM-DD>

    For example, after copying the template to today's log file:

        cp diabetes_meal_plan_template.md diabetes_log_2026-01-15.md
        python3 update_mealplan.py diabetes_log_2026-01-15.md 2026-01-15

    A typical setup wraps those two steps in a small shell function
    (for example ``mealplan()``) that copies the template, runs this
    script, and then opens the filled-in log in your editor.

Notes: Python 3 only, no extra installs needed. Prompts are read from
the terminal (/dev/tty), so the script still works when its standard
input is redirected. The log file is rewritten in place.
"""

import re
import sys
from pathlib import Path


def fill_blanks(line: str, terminal) -> str:
    """Prompt for each ``____`` blank on one line and fill in answers.

    Blanks are handled left to right. The prompt is the text before
    the line's first colon (usually the field label, such as
    "Fasting (Morning)"), with "(blank 2)", "(blank 3)", ... added
    when a line has more than one blank. An empty answer stops
    prompting for this line and leaves the remaining blanks as they
    are.
    """
    blank_number = 0
    while re.search(r"_{3,}", line):
        blank_number += 1
        label = re.sub(r"^[\s-]*", "", line).split(":", 1)[0]
        prompt = f"{label}"
        if blank_number > 1:
            prompt += f" (blank {blank_number})"

        print(f"{prompt}: ", end="", flush=True)
        answer = terminal.readline().rstrip("\n")

        if not answer:
            break

        # Replace only the first remaining blank, then loop so the
        # next blank (if any) gets its own prompt. The lambda keeps
        # backslashes in the answer from being treated as escapes.
        line = re.sub(r"_{3,}", lambda _: answer, line, count=1)
    return line


def fill_checkboxes(line: str, terminal) -> str:
    """Prompt yes/no for each ``[ ]`` check box on one line.

    The line is split on "[ ]" so a "no" answer still moves on to
    the next box on the same line. Answering with anything starting
    with "y" ticks the box as "[x]"; anything else leaves "[ ]".
    """
    if "[ ]" not in line:
        return line

    label = re.sub(r"^[\s-]*", "", line).split(":", 1)[0]
    parts = line.split("[ ]")
    rebuilt = parts[0]
    for check_number in range(1, len(parts)):
        print(f"{label} (check {check_number}) taken? y/n: ", end="", flush=True)
        answer = terminal.readline().rstrip("\n").strip().lower()
        rebuilt += "[x]" if answer.startswith("y") else "[ ]"
        rebuilt += parts[check_number]
    return rebuilt


def main(argv: list[str]) -> int:
    """Stamp the date and prompt through the Daily Log section."""
    # --- Arguments: the log file to fill in, and today's date. ---
    path = Path(argv[1])
    today = argv[2]
    lines = path.read_text().splitlines(keepends=True)

    # --- Walk the file top to bottom. ---
    # Nothing is prompted for until the Daily Log heading is found,
    # so the meal plan and grocery list above it stay untouched.
    in_daily_log = False

    # Read answers from the terminal itself, not standard input.
    with open("/dev/tty") as terminal:
        for i, line in enumerate(lines):
            # --- The Daily Log heading: stamp today's date. ---
            if line.startswith("## 📅 DAILY LOG:"):
                lines[i] = f"## 📅 DAILY LOG: {today}\n"
                in_daily_log = True
                continue

            # Only fill in blanks and check boxes in the Daily Log
            # and below, never in the meal plan at the top.
            if not in_daily_log:
                continue

            # --- Fill this line's blanks, then its check boxes. ---
            line = fill_blanks(line, terminal)
            lines[i] = line

            line = fill_checkboxes(line, terminal)
            lines[i] = line

    # --- Save the filled-in log back over the same file. ---
    path.write_text("".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
