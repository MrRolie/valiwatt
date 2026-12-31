"""Tests of the live freeze's pre-declared rule and of the issue log's order guard (docs/plan-live.md).
Run: uv run pytest live/tests (outside tests/, so v2's code hash is unchanged)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from live.freeze import LABELS, MIN_N, bin_of, experimental_rule, groups_of
from live.issue import append_log
from valiwatt.forecast.freeze import FrozenModelError


def test_merge_rule_coldest_first_into_warmer_neighbour():
    m = groups_of({"<-20": 30, "-20..-11": 600, "-11..0": 1900, "0..10": 2000, ">10": 4000})
    assert m["<-20"] == m["-20..-11"] == "<-20+-20..-11"
    assert m["-11..0"] == "-11..0" and m[">10"] == ">10"


def test_merge_rule_warm_leftover_joins_previous_group():
    m = groups_of({"<-20": 0, "-20..-11": 0, "-11..0": 500, "0..10": 500, ">10": MIN_N - 1})
    assert m[">10"] == m["0..10"] == "0..10+>10"
    assert set(m) == set(LABELS)


def test_merge_rule_refuses_when_nothing_reaches_min_n():
    with pytest.raises(FrozenModelError):
        groups_of({lab: 1 for lab in LABELS})


def test_bins_are_left_closed_on_hourly_temperature():
    assert list(bin_of([-20.0, -11.0, 0.0, 10.0, -11.01])) == ["-20..-11", "-11..0", "0..10", ">10", "-20..-11"]


def test_rule_quantiles_and_median_per_group():
    rng = np.random.default_rng(0)
    n = 4000
    temp = np.where(np.arange(n) < 2000, -15.0, 15.0)
    e = np.where(temp < 0, rng.normal(0.03, 0.03, n), rng.normal(0.01, 0.02, n))
    pred = np.full(n, 30000.0)
    cal = pd.DataFrame({"target": pred * (1 + e), "pred": pred, "temp": temp})
    rule = experimental_rule(cal, "x" * 64)
    cold = rule["groups"][rule["bin_to_group"]["-20..-11"]]
    assert abs(cold["median"] - 0.03) < 0.005 and cold["lo"] < cold["median"] < cold["hi"]
    assert cold["hi"] - cold["median"] > 0.04  # ~1.645 sd


def _body(origin=pd.Timestamp("2026-12-01T05:00Z"), issued_at=None):
    import hashlib
    import json
    body = {"day": "2026-12-01", "issued_at": (issued_at or origin).isoformat(), "origin": origin.isoformat(),
            "official_sha256": "a", "experimental_sha256": "b",
            "hours": [{"hour_ending_utc": (origin + pd.Timedelta(hours=h)).isoformat(), "official": 30000.0}
                      for h in range(1, 25)]}
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()
    return body


ORIGIN = pd.Timestamp("2026-12-01T05:00Z")


def test_log_refuses_at_or_after_first_hour_end(tmp_path):
    with pytest.raises(RuntimeError):
        append_log(_body(), ORIGIN + pd.Timedelta(hours=1), log=tmp_path / "l.jsonl")
    assert append_log(_body(), ORIGIN + pd.Timedelta(minutes=20), log=tmp_path / "l.jsonl")
    assert (tmp_path / "l.jsonl").read_text().count("\n") == 1


def test_log_keeps_the_first_issue_of_a_day(tmp_path):
    log = tmp_path / "l.jsonl"
    assert append_log(_body(), ORIGIN, log=log)
    assert not append_log(_body(issued_at=ORIGIN + pd.Timedelta(minutes=5)), ORIGIN + pd.Timedelta(minutes=10), log=log)
    assert log.read_text().count("\n") == 1


def test_log_refuses_tampered_incomplete_or_future_issues(tmp_path):
    log = tmp_path / "l.jsonl"
    b = _body()
    b["hours"][3]["official"] = 1.0
    with pytest.raises(RuntimeError):
        append_log(b, ORIGIN, log=log)
    b = _body()
    b["hours"] = b["hours"][:23]
    with pytest.raises(RuntimeError):
        append_log(b, ORIGIN, log=log)
    with pytest.raises(RuntimeError):
        append_log(_body(issued_at=ORIGIN + pd.Timedelta(minutes=30)), ORIGIN, log=log)
    assert not log.exists()


def test_apply_rule_uses_stored_edges_and_official_forecast():
    from live.issue import apply_rule
    rule = {"edges_c": [None, 0.0, None], "labels": ["cold", "warm"], "bin_to_group": {"cold": "cold", "warm": "warm"},
            "groups": {"cold": {"lo": -0.03, "hi": 0.1, "median": 0.03}, "warm": {"lo": -0.02, "hi": 0.05, "median": 0.01}}}
    out = apply_rule([30000.0, 20000.0, 25000.0], [-5.0, 12.0, np.nan], rule)
    assert out["experimental"].round(6).tolist()[:2] == [30900.0, 20200.0]
    assert out["experimental_lower"].round(6).tolist()[:2] == [29100.0, 19600.0]
    assert out["experimental_upper"].round(6).tolist()[:2] == [33000.0, 21000.0]
    assert np.isnan(out["experimental"].iloc[2])


def test_rule_refuses_nonfinite_calibration():
    cal = pd.DataFrame({"target": [1.0] * 300, "pred": [1.0] * 299 + [0.0], "temp": [5.0] * 300})
    with pytest.raises(FrozenModelError):
        experimental_rule(cal, "x" * 64)


def test_log_refuses_an_origin_other_than_the_days():
    b = _body()
    b["origin"] = (ORIGIN + pd.Timedelta(hours=12)).isoformat()
    with pytest.raises(RuntimeError):
        append_log(b, ORIGIN, log=Path("/nonexistent/never-written.jsonl"))


def test_live_log_refuses_a_supplied_clock():
    from live.issue import LOG
    with pytest.raises(RuntimeError):
        append_log(_body(), ORIGIN, log=LOG)


def test_load_frozen_refuses_files_not_in_the_record(tmp_path, monkeypatch):
    import json as _json
    import live.issue as iss
    monkeypatch.setattr(iss, "tagged_record", lambda: {"official": {"sha256": "f" * 64}, "experimental": {"sha256": "e" * 64}})
    with pytest.raises(FrozenModelError):
        iss.load_frozen(tagged=True)


@pytest.mark.parametrize("col", ["target", "temp"])
def test_rule_refuses_nonfinite_target_or_temperature(col):
    cal = pd.DataFrame({"target": [1.0] * 300, "pred": [1.0] * 300, "temp": [5.0] * 300})
    cal.loc[7, col] = np.nan
    with pytest.raises(FrozenModelError):
        experimental_rule(cal, "x" * 64)


def test_flat_runs_are_fills_and_short_hours_are_missing():
    from live.daily import hourly
    ts = pd.date_range("2026-11-13T14:15Z", periods=16, freq="15min")
    mw = [100.0, 101, 102, 103] + [24034.0] * 7 + [200.0, 201, 202, 203, 204]
    h = hourly(pd.DataFrame({"ts_utc": ts, "mw": mw}))
    assert h["ts_utc"].tolist() == [pd.Timestamp("2026-11-13T15:00Z"), pd.Timestamp("2026-11-13T18:00Z")]
    assert h["mw"].tolist() == [101.5, 202.5]


def test_three_equal_readings_are_kept():
    from live.daily import hourly
    ts = pd.date_range("2026-11-13T14:15Z", periods=4, freq="15min")
    h = hourly(pd.DataFrame({"ts_utc": ts, "mw": [5.0, 5.0, 5.0, 6.0]}))
    assert h["mw"].tolist() == [5.25]


def test_a_capture_gzipped_twice_reads_like_one_gzipped_once(tmp_path, monkeypatch):
    """Since 2026-12-01 the API sometimes sends a gzipped body without saying so; the capture stored it inside its own
    gzip. Both shapes read the same readings, and the raw files are left as captured."""
    import gzip
    import json

    import live.daily as daily

    monkeypatch.setattr(daily, "CAPTURE", tmp_path)
    once = json.dumps([{"date": "2026-11-17T14:00:00+00:00", "valeurs_demandetotal": 24000.0}]).encode()
    twice = json.dumps([{"date": "2026-11-17T14:15:00+00:00", "valeurs_demandetotal": 24507.0}]).encode()
    (tmp_path / "20261117T141001Z.json.gz").write_bytes(gzip.compress(once))
    (tmp_path / "20261117T142501Z.json.gz").write_bytes(gzip.compress(gzip.compress(twice)))
    r = daily.captured_readings()
    assert r["mw"].tolist() == [24000.0, 24507.0]
    assert gzip.decompress((tmp_path / "20261117T142501Z.json.gz").read_bytes())[:2] == b"\x1f\x8b"


def test_a_stray_stamp_off_the_quarter_hour_does_not_drop_its_hour(tmp_path, monkeypatch):
    import gzip
    import json

    import live.daily as daily

    monkeypatch.setattr(daily, "CAPTURE", tmp_path)
    rows = [("05:15", 10.0), ("05:30", 20.0), ("05:45", 30.0), ("05:50", 999.0), ("06:00", 40.0)]
    (tmp_path / "20261217T061001Z.json.gz").write_bytes(gzip.compress(json.dumps(
        [{"date": f"2026-12-17T{t}:00+00:00", "valeurs_demandetotal": v} for t, v in rows]).encode()))
    h = daily.hourly(daily.captured_readings())
    assert h["ts_utc"].tolist() == [pd.Timestamp("2026-12-17T06:00Z")] and h["mw"].tolist() == [25.0]


def test_stray_stamps_are_kept_in_an_hour_without_its_four_quarter_hours(tmp_path, monkeypatch):
    import gzip
    import json

    import live.daily as daily

    monkeypatch.setattr(daily, "CAPTURE", tmp_path)
    rows = [("05:05", 10.0), ("05:15", None), ("05:20", 20.0), ("05:30", None), ("05:35", 30.0), ("05:50", 40.0)]
    (tmp_path / "20261217T061001Z.json.gz").write_bytes(gzip.compress(json.dumps(
        [{"date": f"2026-12-17T{t}:00+00:00", "valeurs_demandetotal": v} for t, v in rows]).encode()))
    assert daily.hourly(daily.captured_readings())["mw"].tolist() == [25.0]


def test_the_issue_waits_for_the_last_hour_but_never_past_the_last_attempt():
    from live.daily import last_hour_pending
    o = pd.Timestamp("2026-12-22T05:00Z")
    without = pd.DataFrame({"ts_utc": [o - pd.Timedelta(hours=1)]})
    with_it = pd.DataFrame({"ts_utc": [o - pd.Timedelta(hours=1), o]})
    at = lambda m: o + pd.Timedelta(minutes=m)  # noqa: E731
    assert last_hour_pending(without, o, at(30)) and last_hour_pending(without, o, at(40))
    assert not last_hour_pending(without, o, at(50))  # the last cron attempt before the 01:00 deadline
    assert not last_hour_pending(with_it, o, at(30))


def test_a_capture_cut_short_is_skipped_but_never_all_of_them(tmp_path, monkeypatch, capsys):
    import gzip
    import json

    import live.daily as daily

    monkeypatch.setattr(daily, "CAPTURE", tmp_path)
    whole = gzip.compress(json.dumps([{"date": "2026-12-31T04:30:00+00:00", "valeurs_demandetotal": 28000.0}]).encode())
    (tmp_path / "20261231T045001Z.json.gz").write_bytes(b"")
    (tmp_path / "20261231T045501Z.json.gz").write_bytes(whole[:30])
    with pytest.raises(RuntimeError, match="no capture is readable"):
        daily.captured_readings()
    (tmp_path / "20261231T044001Z.json.gz").write_bytes(whole)
    assert daily.captured_readings()["mw"].tolist() == [28000.0]
    assert "20261231T045001Z" in capsys.readouterr().err
