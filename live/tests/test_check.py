"""Tests of the daily check (live/check.py): silent on a full day, and each fault it must report, injected."""

import pandas as pd
import pytest

import live.check as check

DAY, SHA = "2026-12-22", "a" * 64
ISSUE = {"day": DAY, "sha256": SHA, "hours": [{"hour": h, "official": 1.0} for h in range(1, 25)]}
HASHES = f"{DAY} {SHA} issued_at=x\n"
PUSHES = [{"day": DAY, "k": k, "pushed_at": f"2026-12-22T{5 + k:02d}:35:00+00:00"} for k in range(2)]
LATE = [{**PUSHES[0], "pushed_at": "2026-12-22T06:00:00+00:00"}, PUSHES[1]]


def test_a_full_day_is_silent():
    assert check.day_problems(DAY, [ISSUE], HASHES, PUSHES) == []


@pytest.mark.parametrize("issues, hashes, pushes, said", [
    ([], HASHES, PUSHES, "no line"),
    ([{"day": DAY, "missed": True, "reason": "feed"}], HASHES, PUSHES, "missed: feed"),
    ([{**ISSUE, "hours": ISSUE["hours"][:23] + [{"hour": 24, "official": None}]}], HASHES, PUSHES, "starting [24]"),
    ([ISSUE], HASHES.replace("a", "b"), PUSHES, "hash is not on"),
    ([ISSUE], HASHES, PUSHES[:1], "no hourly update"),
    ([ISSUE], HASHES, LATE, "before the deadline"),
])
def test_each_fault_is_reported(issues, hashes, pushes, said):
    found = check.day_problems(DAY, issues, hashes, pushes)
    assert len(found) == 1 and said in found[0]


def test_a_finished_day_reports_each_missing_update():
    full = [{"day": DAY, "k": k} for k in range(24)]
    assert check.update_problems(DAY, [ISSUE], full) == []
    assert "[12]" in check.update_problems(DAY, [ISSUE], [x for x in full if x["k"] != 12])[0]
    assert check.update_problems(DAY, [{"day": DAY, "missed": True}], []) == []


def test_every_day_since_the_last_check_is_due_once_settled():
    assert check.days_due("2026-12-19", pd.Timestamp("2026-12-22T13:05Z")) == ["2026-12-20", "2026-12-21", DAY]
    assert check.days_due("2026-12-21", pd.Timestamp("2026-12-22T06:30Z")) == []  # 01:30 EST: not settled yet
    assert check.days_due(DAY, pd.Timestamp("2026-12-22T13:05Z")) == []


def test_a_stale_page_is_reported():
    now = pd.Timestamp("2026-12-22T13:05Z")
    assert check.page_problems("2026-12-22T12:50:00+00:00", now) == []
    assert "min old" in check.page_problems("2026-12-22T11:50:00+00:00", now)[0]


def test_a_check_that_cannot_run_is_not_a_pass(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(check, "CHECKED", tmp_path / "none.txt")
    assert check.main() == 2 and "could not check" in capsys.readouterr().out
