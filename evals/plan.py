"""Prepare an operator schedule and a separate, shuffled sheet for scoring."""
import argparse
import csv
from pathlib import Path
from secrets import SystemRandom

CASES = {"chat": (1, 2, 3, 4, 6, 12), "project": (5, 7, 8, 9, 10, 11)}
CONDITIONS = ("usual", "sentence", "preview", "current")
TASK = ("language", "route", "case", "situation")
OPERATOR = (
    "repeat", "condition", "environment", "model_version", "tools", "time_limit",
    "instructions_skills_memory", "status", "evidence", "setup_actions",
    "decision_questions", "repeated_questions", "corrections", "rechecks",
    "reversals", "seconds", "cost_currency", "tool_calls", "notes",
)
SCORER = ("first_result", "after_correction", "reason", "uncertainty")


def schedule(language):
    for route, cases in CASES.items():
        situations = [(case, side) for case in cases for side in "AB"]
        for repeat in (1, 2):
            for index, (case, side) in enumerate(situations):
                start = index % len(CONDITIONS)
                order = CONDITIONS[start:] + CONDITIONS[:start]
                for condition in order if repeat == 1 else reversed(order):
                    yield dict(language=language, route=route, case=case, situation=side,
                               repeat=repeat, condition=condition)


def prepare(language, directory):
    rows = list(schedule(language))
    shuffled = rows.copy()
    SystemRandom().shuffle(shuffled)
    for number, row in enumerate(shuffled, 1):
        row["id"] = f"R{number:03d}"

    directory.mkdir(parents=True, exist_ok=False)
    for name, records, fields in (("runs", rows, OPERATOR), ("scores", shuffled, SCORER)):
        with (directory / f"{name}.csv").open("x", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, ("id", *TASK, *fields), extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("language", choices=("en", "ko"))
    parser.add_argument("directory", type=Path, help="new, private output directory")
    args = parser.parse_args()
    try:
        prepare(args.language, args.directory)
    except OSError as error:
        parser.error(str(error))
