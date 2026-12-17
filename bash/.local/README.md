# Diabetes Meal Plan & Daily Log Tools

Simple, plain-text tools for tracking type 2 diabetes (and heart-friendly
habits) in Markdown files you own:

- A meal-plan and daily-log **template** you copy each day.
- A small Python script that **prompts you through the daily log** in
  the terminal, filling in blanks and check boxes.
- A small Python script that turns a month of daily logs into a
  **one-page summary** you can print for your doctor.

No accounts, no uploads, no extra installs — just Python 3 and text
files on your own computer. Your logs are only read by the summary
script; they are never changed or sent anywhere.

> **Not medical advice.** These tools only record and summarize what
> you log. The example meals, targets, medicine lines, and questions
> are starting points to customize with your doctor or dietitian.
> If your doctor gives you a different limit, target, or dose, use
> theirs — doctor limits win over anything in this repository.

## Where the files live in this repo

These tools are part of a dotfiles repo, so they are not all in one
folder. Paths below are from the root of the cloned repo:

| File | What it is |
|---|---|
| `bash/.local/share/mealplan/diabetes_meal_plan_template.example.md` | Example meal plan, grocery list, heart plan, doctor questions, and the daily log section. Copy it, make it yours, then copy your version each day. |
| `bash/.local/share/mealplan/example_diabetes_log_2026-01-15.md` | A filled-in daily log with fictional data, showing the format. |
| `bash/.local/bin/update_mealplan.py` | Prompts through the Daily Log section of one log file, filling blanks (`____`) and check boxes (`[ ]`). |
| `bash/diabetes-log-summary.py` | Reads a folder of daily logs and writes one summary page per month. |
| `bash/.local/README.md` | This file. |
| `bash/.local/LICENSE` | MIT license. |

If you use GNU Stow on the `bash` package the way this repo is set up,
those land at `~/.local/share/mealplan/…`, `~/.local/bin/update_mealplan.py`,
and `~/diabetes-log-summary.py`. You do not need Stow to try the tools —
the commands below work straight from a clone.

## How the daily flow works

Run these from the root of the cloned repo.

1. **Make your own template once.** Copy the example somewhere of your
   own and edit that copy — your medicines and doses, any limits your
   doctor set, foods you must avoid, and your own doctor questions.
   Keep the `- **Name Dose:**` wording on medicine lines so the
   summary script can find them. Do not edit the `.example.md` file
   in the repo; your filled-in template is personal and should stay
   out of Git.

   ```sh
   mkdir -p ~/Documents/log/glusecose
   cp bash/.local/share/mealplan/diabetes_meal_plan_template.example.md ~/diabetes_meal_plan_template.md
   ```

   Then edit `~/diabetes_meal_plan_template.md` to fit you.

2. **Each day, copy your template to a dated log file**, for example:

   ```sh
   cp ~/diabetes_meal_plan_template.md ~/Documents/log/glusecose/diabetes_log_2026-01-15.md
   ```

3. **Fill it in with prompts:**

   ```sh
   python3 bash/.local/bin/update_mealplan.py ~/Documents/log/glusecose/diabetes_log_2026-01-15.md 2026-01-15
   ```

   The script stamps the date on the Daily Log heading, then asks
   about each blank and check box in the Daily Log section. Press
   Enter with no answer to skip the rest of a line; answer `y` to
   tick a check box. The meal plan at the top is never touched.
   Afterwards, open the log in your editor to add meals or notes.

   Many people wrap steps 2–3 in a small shell function (for example
   `mealplan()`) that copies the template, runs the prompt script,
   and opens the log in their editor.

4. **Once a month, make the doctor summary:**

   ```sh
   python3 bash/diabetes-log-summary.py ~/Documents/log/glusecose
   ```

   This writes `summaries/diabetes_summary_YYYY-MM.md` inside your
   log folder: glucose averages and ranges, a daily readings table,
   medicines taken, heart-check totals, walks, water, and meals
   logged. Print that one page (or export it as a PDF) for your
   appointment.

   Options: `--month 2026-01` for a single month, `--output-dir` to
   write summaries somewhere else, `--help` for all options. If you
   run it with no folder, it looks in `~/Documents/log/glusecose`;
   edit `DEFAULT_LOG_DIR` at the top of the script to change that.

## Customizing the medicine list

`bash/diabetes-log-summary.py` counts how many days each medicine was
ticked as taken. The `OTHER_MEDICINES` list near the top of the
script holds example names — replace them with your own, spelled the
same way as the `- **Name Dose:**` lines in your template.
Metformin is handled separately because it records separate AM and
PM doses:

```markdown
- **Metformin Dose:** AM ____mg [ ] / PM ____mg [ ]
```

## Privacy

Your real daily logs and summaries are personal health records. The
included `bash/.local/.gitignore` keeps `diabetes_log_*.md`,
`summaries/`, and a personal `diabetes_meal_plan_template.md` (the
name without `.example`) out of Git — keep it that way if you fork
this repository, and check before committing that no filled-in log
or filled-in template is included.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 dwwob.
