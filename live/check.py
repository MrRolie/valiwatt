"""The daily check on the live record (docs/plan-live.md, Conditions): silent when every day since the last check was
issued in full with its hash on the public branch before the deadline, when the day before it has all its hourly
updates, and when the page is fresh. Exit 0: all well. 1: a problem, one line each. 2: it could not check. A day is
reported once (data/live/checked.txt)."""
from __future__ import annotations

import json
import subprocess
import sys

import pandas as pd

from valiwatt.forecast.features import day_origin
from valiwatt.paths import REPO_ROOT

LIVE = REPO_ROOT / "data" / "live"
CHECKED = LIVE / "checked.txt"
PAGE = REPO_ROOT / "live" / "site" / "data.json"
SETTLED = pd.Timedelta(hours=3)  # after D 03:00 the issue, its hash and the first updates are due
PAGE_MAX = pd.Timedelta(hours=1)


def day_problems(day: str, issues: list[dict], hashes: str, pushes: list[dict]) -> list[str]:
    body = next((x for x in issues if x["day"] == day), None)
    if body is None:
        return [f"{day}: no line in issues.jsonl"]
    if body.get("missed"):
        return [f"{day}: missed: {body['reason']}"]
    out = []
    blank = [h["hour"] for h in body["hours"] if h["official"] is None]
    if blank or len(body["hours"]) != 24:
        out.append(f"{day}: {len(body['hours'])} hours, no forecast for the hours starting {blank}")
    if f"{day} {body['sha256']} " not in hashes:
        out.append(f"{day}: its hash is not on origin/live-hashes")
    # update 0's push carries the issue's commit, so its time bounds the issue hash's
    end = day_origin(pd.Timestamp(day)) + pd.Timedelta(hours=1)
    if not any(x["day"] == day and x["k"] == 0 and pd.Timestamp(x["pushed_at"]) < end for x in pushes):
        out.append(f"{day}: no push recorded before the deadline")
    if not any(x["day"] == day and x["k"] >= 1 for x in pushes):
        out.append(f"{day}: no hourly update pushed")
    return out


def update_problems(day: str, issues: list[dict], pushes: list[dict]) -> list[str]:
    """A finished day's hourly updates that were not pushed (a day without an issue has none to miss)."""
    if not any(x["day"] == day and not x.get("missed") for x in issues):
        return []
    lost = sorted(set(range(1, 24)) - {x["k"] for x in pushes if x["day"] == day})
    return [f"{day}: hourly updates missing: {lost}"] if lost else []


def page_problems(generated_at: str, now: pd.Timestamp) -> list[str]:
    age = now - pd.Timestamp(generated_at)
    return [f"page data is {age.total_seconds() / 60:.0f} min old"] if age > PAGE_MAX else []


def days_due(last: str, now: pd.Timestamp) -> list[str]:
    """The days after `last` whose record is settled."""
    from live.daily import lst_today
    return [str(d.date()) for d in pd.date_range(pd.Timestamp(last) + pd.Timedelta(days=1), lst_today(now - SETTLED))]


def _lines(path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x]


def main() -> int:
    try:
        now = pd.Timestamp.now(tz="UTC")
        due = days_due(CHECKED.read_text().strip(), now)
        git = lambda *a: subprocess.run(["git", *a], cwd=REPO_ROOT, capture_output=True, text=True, check=True,  # noqa: E731
                                        timeout=90).stdout
        git("fetch", "-q", "origin", "live-hashes")
        hashes = git("show", "FETCH_HEAD:hashes.txt")
        issues, pushes = _lines(LIVE / "issues.jsonl"), _lines(LIVE / "updates-pushes.jsonl")
        found = [p for d in due for p in day_problems(d, issues, hashes, pushes)]
        found += [p for d in due for p in update_problems(str((pd.Timestamp(d) - pd.Timedelta(days=1)).date()), issues, pushes)]
        found += page_problems(json.loads(PAGE.read_text())["generated_at"], now)
    except Exception as e:  # noqa: BLE001  a check that could not run is never a pass
        print(f"could not check: {type(e).__name__}: {e}")
        return 2
    for line in found:
        print(line)
    if due:
        CHECKED.write_text(due[-1] + "\n")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
