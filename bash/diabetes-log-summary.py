#!/usr/bin/env python3
"""
Diabetes Log Summary — one page per month for your doctor.

WHAT IT DOES
    Reads your daily logs (diabetes_log_YYYY-MM-DD.md) and makes one
    short summary file for each month, instead of printing every day.
    It skips the repeated meal plan / grocery list at the top of each
    file and only uses the DAILY LOG section at the bottom.

HOW TO RUN IT (on your laptop)
    1. Save this file somewhere easy, for example your home folder.
    2. Open a terminal and run:

        python3 diabetes-log-summary.py

    That looks in ~/Documents/log/glusecose by default — the folder
    you gave — and writes the summaries to a new "summaries" folder
    inside it, for example:
        ~/Documents/log/glusecose/summaries/diabetes_summary_2026-11.md

    3. Open a summary file and print that one page for the doctor.
       In most editors you can also export / print it as a PDF.

OPTIONS
    Only one month:
        python3 diabetes-log-summary.py --month 2026-11

    A different log folder:
        python3 diabetes-log-summary.py ~/Documents/log/glusecose

    See all options:
        python3 diabetes-log-summary.py --help

METFORMIN LINE IN YOUR DAILY LOGS / TEMPLATE
    Record a separate dose for AM and for PM, like this:

        - **Metformin Dose:** AM ____mg [ ] / PM ____mg [ ]

    Fill in each blank with that dose's amount, for example
    'AM 1000mg [x] / PM 1000mg [x]', 'AM 500mg / PM 1000mg', or
    just one side, e.g. 'AM 1000mg'. In the monthly summary that
    shows as 'AM 1000mg + PM 1000mg', or just the side filled in.
    Leave a blank as ____mg if there is no dose to record there.

    To use it in new logs, change that one line in your template
    (~/.local/share/mealplan/diabetes_meal_plan_template.md) to the
    line above. Old logs with the old single-dose line, e.g.
    '1000mg [x] AM / [x] PM', still read fine.

Notes: Python 3 only, no extra installs needed. Your log files are
only read — they are never changed or uploaded anywhere.
"""

import argparse
import calendar
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

DEFAULT_LOG_DIR = Path.home() / "Documents" / "log" / "glusecose"
ALT_LOG_DIR = Path.home() / "Documents" / "log" / "glucose"


def first_number(text):
    """Return the first number in text as int/float, or None."""
    if not text:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", text)
    if not m:
        return None
    value = float(m.group(1))
    return int(value) if value == int(value) else value


def glucose_value(section, label_pattern):
    """Find a labelled glucose line and return its mg/dL value, or None.

    Blank lines in the logs look like '_____ mg/dL' — they have no
    number before 'mg/dL', so they correctly return None.
    """
    for line in section.splitlines():
        if re.search(label_pattern, line, re.IGNORECASE):
            # Drop the target note first, e.g. '_(Target: Under 180 mg/dL)_',
            # otherwise a blank '_____ mg/dL' line looks like a 180 reading.
            line = re.sub(r"_\(.*?\)_", "", line)
            line = re.sub(r"\(Target:.*?\)", "", line, flags=re.I)
            m = re.search(r"(\d+(?:\.\d+)?)\s*mg/dL", line)
            return first_number(m.group(0)) if m else None
    return None


def checked_option(line, options):
    """Return which option has [x] next to it, or '' if none."""
    for opt in options:
        # Matches '[x] AM' and 'AM [x]' style, case-insensitive.
        if re.search(r"\[\s*x\s*\]\s*" + re.escape(opt) + r"\b", line, re.I):
            return opt
        if re.search(re.escape(opt) + r"\s*\[\s*x\s*\]", line, re.I):
            return opt
    return ""


def line_for(section, label_pattern):
    for line in section.splitlines():
        if re.search(label_pattern, line, re.IGNORECASE):
            return line
    return ""


def filled_text(line):
    """Text after the label colon, or '' if it is blank/underlines."""
    if ":" not in line:
        return ""
    # Take everything after the closing ** of the label if present.
    text = line.split("**", 2)[-1] if "**" in line else line.split(":", 1)[-1]
    text = text.strip(" :\t")
    text = re.sub(r"\*\(.*?\)\*|_\(.*?\)_", "", text)  # drop target notes
    text = text.strip()
    if not text or set(text) <= set("_- "):
        return ""
    # A meal that is just a long underline is blank.
    if re.fullmatch(r"_+", text):
        return ""
    return text


def _dose_after(line, label):
    """Dose in mg written after AM/PM in the new format, or ''.

    Matches 'AM 1000mg' / 'PM 500 mg'. The search does not cross '/'
    for AM, so the AM dose can never pick up the PM dose. A blank
    'AM ____mg' has no number and returns ''.
    """
    m = re.search(r"\b" + label + r"\b[^/]*?(\d+(?:\.\d+)?)\s*mg\b",
                  line, re.I)
    if m:
        return m.group(1)
    # Same, but the 'mg' was left off: 'AM 1000 [x]'.
    m = re.search(r"\b" + label + r"\b\s*:?\s*(\d+(?:\.\d+)?)\b(?!\s*%)",
                  line, re.I)
    return m.group(1) if m else ""


def parse_metformin(med_line):
    """Return the Metformin entry for the summary table, or ''.

    New format — a separate dose for each time:
        AM 1000mg [x] / PM 1000mg [x]   -> 'AM 1000mg + PM 1000mg'
        AM 500mg / PM 1000mg            -> 'AM 500mg + PM 1000mg'
        AM 1000mg                       -> 'AM 1000mg'
        AM ____mg [ ] / PM ____mg [ ]   -> '' (nothing filled in)
    A filled-in dose counts on its own; the [x] is optional. If a
    side is ticked but its dose is blank, that side shows as plain
    'AM' / 'PM'.

    Old format still works:
        100mg [x] AM / [x] PM           -> 'AM 100mg + PM 100mg'
        1000mg [x] AM / [x] PM          -> 'AM 1000mg + PM 1000mg'
    """
    if not med_line:
        return ""

    am_dose = _dose_after(med_line, "AM")
    pm_dose = _dose_after(med_line, "PM")
    # A tick counts in either position: 'AM ... [x]' or '[x] AM'.
    am_checked = bool(re.search(
        r"(?:\bAM\b[^/]*?\[\s*x\s*\]|\[\s*x\s*\]\s*AM\b)", med_line, re.I))
    pm_checked = bool(re.search(
        r"(?:\bPM\b[^/]*?\[\s*x\s*\]|\[\s*x\s*\]\s*PM\b)", med_line, re.I))

    if am_dose or pm_dose:
        parts = []
        if am_dose:
            parts.append(f"AM {am_dose}mg")
        elif am_checked:
            parts.append("AM")
        if pm_dose:
            parts.append(f"PM {pm_dose}mg")
        elif pm_checked:
            parts.append("PM")
        return " + ".join(parts)

    # It looks like the new format (AM/PM written before a blank
    # '____mg') but nothing was filled in or ticked.
    if re.search(r"\bAM\b[^/]*_{3,}\s*mg", med_line, re.I) or \
            re.search(r"\bPM\b.*_{3,}\s*mg", med_line, re.I):
        parts = []
        if am_checked:
            parts.append("AM")
        if pm_checked:
            parts.append("PM")
        return " + ".join(parts)

    # Old format: one dose written before the AM / PM ticks.
    md = re.search(r"(\d+(?:\.\d+)?)\s*mg", med_line, re.I)
    old_dose = md.group(1) if md else ""
    med_am = bool(re.search(r"\[\s*x\s*\]\s*AM", med_line, re.I))
    med_pm = bool(re.search(r"\[\s*x\s*\]\s*PM", med_line, re.I))
    parts = []
    if med_am:
        parts.append(f"AM {old_dose}mg" if old_dose else "AM")
    if med_pm:
        parts.append(f"PM {old_dose}mg" if old_dose else "PM")
    return " + ".join(parts)


def section_after(text, header_pattern):
    """Return the text from a header to the next ### header."""
    m = re.search(header_pattern, text, re.IGNORECASE)
    if not m:
        return ""
    rest = text[m.start():]
    parts = re.split(r"\n###\s", rest, maxsplit=1)
    return parts[0]


def parse_file(path):
    text = path.read_text(encoding="utf-8", errors="replace")

    m = re.search(r"diabetes_log_(\d{4}-\d{2}-\d{2})", path.name)
    if m:
        day = m.group(1)
    else:
        m2 = re.search(r"DAILY LOG:\s*(\d{4}-\d{2}-\d{2})", text)
        day = m2.group(1) if m2 else path.stem

    # Only the daily log matters; ignore the repeated plan above it.
    daily = text.split("DAILY LOG", 1)[-1] if "DAILY LOG" in text else text

    hba1c = None
    hba1c_line = line_for(daily, r"HbA1c")
    if hba1c_line:
        mh = re.search(r"(\d+(?:\.\d+)?)\s*%", hba1c_line)
        hba1c = first_number(mh.group(0)) if mh else None

    med_line = line_for(daily, r"Metformin Dose")
    metformin = parse_metformin(med_line)

    # Other medicines: a [x] on the dose line means it was taken.
    other_meds = {}
    for med_name in ["Atorvastatin", "Metoprolol", "Losartan",
                     "Aspirin", "Dapagliflozin", "Albuterol"]:
        med_row = line_for(daily, med_name + r" Dose")
        other_meds[med_name] = bool(med_row and "[x]" in med_row.lower())

    # Heart Check (from the merged heart-plan template).
    heart = {}
    sodium_line = line_for(daily, r"Sodium today")
    heart["sodium"] = first_number(sodium_line) if sodium_line else None
    satfat_line = line_for(daily, r"Saturated fat today")
    heart["satfat"] = first_number(satfat_line) if satfat_line else None
    bp_line = line_for(daily, r"Blood pressure")
    bp_text = filled_text(bp_line) if bp_line else ""
    # Only count it if a number was actually written in.
    heart["bp"] = bp_text if re.search(r"\d", bp_text) else ""
    lean_line = line_for(daily, r"Lean protein or fish today")
    heart["lean"] = bool(lean_line and "[x]" in lean_line.lower())
    hf_line = line_for(daily, r"Heart-friendly meals today")
    heart["hf_meals"] = hf_line.lower().count("[x]") if hf_line else 0
    pm_line = line_for(daily, r"Processed meat today")
    heart["no_processed"] = bool(pm_line and "[x]" in pm_line.lower())
    butter_line = line_for(daily, r"Butter / lard")
    heart["no_butter"] = bool(butter_line and "[x]" in butter_line.lower())

    urine = checked_option(line_for(daily, r"Frequent Urination"),
                           ["None", "Mild", "Active"])

    water = ""
    water_line = line_for(daily, r"Water Intake")
    if water_line:
        mw = re.search(r":\**\s*(\d+(?:\.\d+)?)\s*/\s*8", water_line)
        water = mw.group(1) if mw else ""

    nutrition = section_after(daily, r"NUTRITION")
    meals = {}
    for key, label in [("Breakfast", r"\*\*Breakfast:\*\*"),
                       ("Lunch", r"\*\*Lunch:\*\*"),
                       ("Dinner", r"\*\*Dinner:\*\*"),
                       ("Snacks", r"\*\*Snacks:\*\*")]:
        meals[key] = filled_text(line_for(nutrition, label))

    walk_line = line_for(daily, r"Post-Dinner.*Walk")
    walk = checked_option(walk_line, ["Completed", "Missed"])

    return {
        "date": day,
        "hba1c": hba1c,
        "fasting": glucose_value(daily, r"Fasting"),
        "post_breakfast": glucose_value(daily, r"Post-Breakfast"),
        "post_lunch": glucose_value(daily, r"Post-Lunch"),
        "post_dinner": glucose_value(daily, r"Post-Dinner"),
        "bedtime": glucose_value(daily, r"Bedtime"),
        "metformin": metformin,
        "other_meds": other_meds,
        "heart": heart,
        "urination": urine,
        "water": water,
        "meals": meals,
        "walk": walk,
    }


def fmt(value):
    return str(value) if value not in (None, "") else "—"


def stats(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return "no readings logged"
    avg = sum(vals) / len(vals)
    return f"average {avg:.0f} mg/dL, range {min(vals)}–{max(vals)}, {len(vals)} reading(s)"


def missing_days(month, logged_dates):
    year, mon = (int(x) for x in month.split("-"))
    last_day = calendar.monthrange(year, mon)[1]
    end = date(year, mon, last_day)
    # For the current month, only count up to today.
    today = date.today()
    if (year, mon) == (today.year, today.month):
        end = today
    missing = []
    for d in range(1, end.day + 1):
        ds = f"{year:04d}-{mon:02d}-{d:02d}"
        if ds not in logged_dates:
            missing.append(ds)
    return missing


def build_summary(month, rows):
    rows = sorted(rows, key=lambda r: r["date"])
    logged = [r["date"] for r in rows]
    missing = missing_days(month, set(logged))
    hba1c_vals = [r["hba1c"] for r in rows if r["hba1c"] is not None]
    walks_done = sum(1 for r in rows if r["walk"] == "Completed")
    walks_missed = sum(1 for r in rows if r["walk"] == "Missed")
    walks_marked = walks_done + walks_missed

    month_name = date.fromisoformat(rows[0]["date"]).strftime("%B %Y")
    lines = [
        f"# Diabetes Log Summary — {month_name}",
        "",
        f"One-page monthly summary made from the daily logs in this month.",
        f"Days logged: {len(rows)}"
        + (f"  |  Days with no log file: {', '.join(missing)}" if missing else ""),
    ]
    if hba1c_vals:
        lines.append(f"HbA1c in these logs: {hba1c_vals[-1]} %")
    lines += [
        "",
        "## At a glance",
        "",
        f"- **Fasting:** {stats([r['fasting'] for r in rows])}",
        f"- **Post-breakfast (2hr):** {stats([r['post_breakfast'] for r in rows])}",
        f"- **Post-lunch (2hr):** {stats([r['post_lunch'] for r in rows])}",
        f"- **Post-dinner (2hr):** {stats([r['post_dinner'] for r in rows])}",
        f"- **Bedtime:** {stats([r['bedtime'] for r in rows])}",
    ]
    if walks_marked:
        lines.append(f"- **Post-dinner walk:** completed {walks_done} of {walks_marked} marked days")
    # Heart Check and other medicines, for the heart doctor.
    sodium_vals = [r["heart"]["sodium"] for r in rows if r["heart"]["sodium"] is not None]
    satfat_vals = [r["heart"]["satfat"] for r in rows if r["heart"]["satfat"] is not None]
    bp_vals = [r["heart"]["bp"] for r in rows if r["heart"]["bp"]]
    lean_days = sum(1 for r in rows if r["heart"]["lean"])
    hf_total = sum(r["heart"]["hf_meals"] for r in rows)
    no_proc_days = sum(1 for r in rows if r["heart"]["no_processed"])
    no_butter_days = sum(1 for r in rows if r["heart"]["no_butter"])
    med_counts = {}
    for med_name in ["Atorvastatin", "Metoprolol", "Losartan",
                     "Aspirin", "Dapagliflozin", "Albuterol"]:
        med_counts[med_name] = sum(1 for r in rows if r["other_meds"].get(med_name))
    lines += [
        "",
        "## Heart",
        "",
    ]
    if sodium_vals:
        lines.append(f"- **Sodium:** average {sum(sodium_vals) / len(sodium_vals):.0f} mg/day, range {min(sodium_vals):.0f}–{max(sodium_vals):.0f}, {len(sodium_vals)} day(s) logged")
    if satfat_vals:
        lines.append(f"- **Saturated fat:** average {sum(satfat_vals) / len(satfat_vals):.0f} g/day, {len(satfat_vals)} day(s) logged")
    if bp_vals:
        lines.append(f"- **Blood pressure readings:** " + "; ".join(f"{r['date']}: {r['heart']['bp']}" for r in rows if r['heart']['bp']))
    lines.append(f"- **Lean protein or fish:** {lean_days} of {len(rows)} day(s)")
    lines.append(f"- **Heart-friendly meals ticked:** {hf_total}")
    lines.append(f"- **No processed meat:** {no_proc_days} of {len(rows)} day(s)")
    lines.append(f"- **No butter / lard / heavy cream / mayo:** {no_butter_days} of {len(rows)} day(s)")
    lines += ["", "## Medicines taken (days ticked)", ""]
    for med_name, count in med_counts.items():
        lines.append(f"- **{med_name}:** {count} of {len(rows)} day(s)")
    lines += [
        "",
        "## Daily readings (mg/dL)",
        "",
        "| Date | Fasting | After breakfast | After lunch | After dinner | Bedtime | Metformin | Walk | Water | Frequent urination |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            "| " + " | ".join([
                r["date"], fmt(r["fasting"]), fmt(r["post_breakfast"]),
                fmt(r["post_lunch"]), fmt(r["post_dinner"]), fmt(r["bedtime"]),
                fmt(r["metformin"]), fmt(r["walk"]),
                (f"{r['water']}/8" if r["water"] else "—"), fmt(r["urination"]),
            ]) + " |"
        )
    meal_rows = [(r["date"], r["meals"]) for r in rows
                 if any(r["meals"].values())]
    lines += ["", "## Meals logged", ""]
    if not meal_rows:
        lines.append("No meals were filled in this month — the meal lines in the daily logs were blank.")
    else:
        for day, meals in meal_rows:
            filled = [f"{k}: {v}" for k, v in meals.items() if v]
            lines.append(f"- **{day}** — " + "; ".join(filled))
    lines += ["", "_Blank cells (—) mean that item was not filled in on that day's log._", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Make one summary page per month from daily diabetes logs.")
    parser.add_argument("log_dir", nargs="?", default=None,
                        help=f"log folder (default: {DEFAULT_LOG_DIR})")
    parser.add_argument("--output-dir", default=None,
                        help="where to write summaries (default: <log folder>/summaries)")
    parser.add_argument("--month", default=None,
                        help="only this month, e.g. 2026-11")
    args = parser.parse_args()

    log_dir = Path(args.log_dir).expanduser() if args.log_dir else DEFAULT_LOG_DIR
    if not log_dir.exists() and log_dir == DEFAULT_LOG_DIR and ALT_LOG_DIR.exists():
        log_dir = ALT_LOG_DIR
    if not log_dir.exists():
        print(f"Log folder not found: {log_dir}")
        print("Check the spelling, or pass your folder, e.g.:")
        print(f"  python3 diabetes-log-summary.py ~/Documents/log/glusecose")
        return 1

    files = sorted(log_dir.glob("diabetes_log_*.md"))
    if not files:
        print(f"No diabetes_log_*.md files found in {log_dir}")
        return 1

    by_month = defaultdict(list)
    for path in files:
        try:
            row = parse_file(path)
        except Exception as exc:  # keep going past one bad file
            print(f"Skipped {path.name}: {exc}")
            continue
        month = row["date"][:7]
        if args.month and month != args.month:
            continue
        by_month[month].append(row)

    if not by_month:
        print("No logs matched. Check the --month value (YYYY-MM).")
        return 1

    output_dir = Path(args.output_dir).expanduser() if args.output_dir else log_dir / "summaries"
    output_dir.mkdir(parents=True, exist_ok=True)

    for month in sorted(by_month):
        out = output_dir / f"diabetes_summary_{month}.md"
        out.write_text(build_summary(month, by_month[month]), encoding="utf-8")
        print(f"{month}: {len(by_month[month])} day(s) logged -> {out}")

    print("\nDone. Open a summary file and print that page for your doctor.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
