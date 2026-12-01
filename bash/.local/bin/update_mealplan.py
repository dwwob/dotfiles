#!/usr/bin/env python3
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
today = sys.argv[2]
lines = path.read_text().splitlines(keepends=True)

in_daily_log = False

with open("/dev/tty") as terminal:
    for i, line in enumerate(lines):
        if line.startswith("## 📅 DAILY LOG:"):
            lines[i] = f"## 📅 DAILY LOG: {today}\n"
            in_daily_log = True
            continue

        # Only fill in blanks and check boxes in the Daily Log and below,
        # never in the meal plan at the top of the page.
        if not in_daily_log:
            continue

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

            line = re.sub(r"_{3,}", lambda _: answer, line, count=1)
            lines[i] = line

        # Check boxes [ ] in the Daily Log only: ask if it was taken/done.
        # Split on "[ ]" so a "no" answer still moves on to the next box.
        if "[ ]" in line:
            label = re.sub(r"^[\s-]*", "", line).split(":", 1)[0]
            parts = line.split("[ ]")
            rebuilt = parts[0]
            for check_number in range(1, len(parts)):
                print(f"{label} (check {check_number}) taken? y/n: ", end="", flush=True)
                answer = terminal.readline().rstrip("\n").strip().lower()
                rebuilt += "[x]" if answer.startswith("y") else "[ ]"
                rebuilt += parts[check_number]
            line = rebuilt
            lines[i] = line

path.write_text("".join(lines))
