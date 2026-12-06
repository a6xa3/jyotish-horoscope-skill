"""Тесты scripts/verify_chart.py (сверка присланной карты, Path B)."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "jyotish-horoscope" / "scripts"
FABRICATED = Path(__file__).parent / "fixtures" / "fabricated_elena_chart.json"
REF = "2026-12-06"
sys.path.insert(0, str(SCRIPTS))

import verify_chart  # noqa: E402
from calculate_chart_swisseph import calculate_chart  # noqa: E402


def chart_for(time="14:25", confidence="A"):
    return calculate_chart(argparse.Namespace(
        name="Елена Смирнова", gender="female", date="1991-06-18", time=time, tz="Europe/Moscow",
        lat=55.7558, lon=37.6173, place="Москва, Россия", confidence=confidence, ref_date=REF))


def verify(tmp_path, chart, *extra):
    p = tmp_path / "chart.json"
    p.write_text(json.dumps(chart, ensure_ascii=False), encoding="utf-8")
    res = verify_chart.run(verify_chart.parse_args([str(p), "--ref-date", REF, *extra]))
    return res, {c["field"]: c["status"] for c in res["checks"]}


def test_fabricated_fixture_fails_via_cli():
    proc = subprocess.run(
        [sys.executable, "-I", str(SCRIPTS / "verify_chart.py"), str(FABRICATED), "--ref-date", REF, "--json"],
        capture_output=True, encoding="utf-8")
    assert proc.returncode == 1, proc.stderr
    out = json.loads(proc.stdout)
    assert out["verdict"] == "ЕСТЬ РАСХОЖДЕНИЯ"
    by_field = {c["field"]: c for c in out["checks"]}
    assert by_field["Лагна: знак"] == {"field": "Лагна: знак", "supplied": "Весы", "computed": "Дева", "status": "FAIL"}
    assert by_field["Луна: знак"]["computed"] == "Лев" and by_field["Луна: знак"]["status"] == "FAIL"
    assert by_field["Луна: накшатра"]["status"] == "FAIL"
    assert by_field[f"Махадаша на {REF}"]["status"] == "FAIL"
    assert by_field[f"Махадаша на {REF}"]["computed"].startswith("Раху")
    assert by_field[f"Антардаша на {REF}"]["computed"].startswith("Меркурий")
    # грахи тоже не совпадают, поэтому гипотеза о неверном смещении UTC не выдвигается
    assert not any("смещением UTC" in h for h in out["hints"])


def test_fresh_chart_matches(tmp_path):
    res, st = verify(tmp_path, chart_for(), "--tz", "Europe/Moscow")
    assert res["code"] == 0
    assert set(st.values()) == {"OK"}
    assert st["Лагна: знак"] == "OK" and st["Луна: дом"] == "OK"


def test_fresh_chart_matches_via_utc_offset(tmp_path):
    res, st = verify(tmp_path, chart_for())  # без --tz: subject.utc_offset "+0300"
    assert res["code"] == 0 and st["Лагна: знак"] == "OK"


def test_lagna_one_hour_off_gives_timezone_hint(tmp_path):
    chart = chart_for()
    chart["lagna"] = chart_for("15:25")["lagna"]
    res, st = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert res["code"] == 1
    assert st["Лагна: знак"] == "FAIL"
    assert st["Луна: знак"] == "OK"
    assert any("+1 ч" in h and "UTC+4" in h for h in res["hints"])


def test_missing_coordinates_cannot_verify(tmp_path, capsys):
    chart = chart_for()
    del chart["subject"]["latitude"]
    chart["subject"]["longitude"] = None
    p = tmp_path / "chart.json"
    p.write_text(json.dumps(chart, ensure_ascii=False), encoding="utf-8")
    assert verify_chart.main([str(p)]) == 2
    out = capsys.readouterr().out
    assert "широта" in out and "долгота" in out and "НЕ ПРОВЕРЕНО" in out


def test_missing_timezone_cannot_verify(tmp_path):
    chart = chart_for()
    chart["subject"].pop("utc_offset")
    res, _ = verify(tmp_path, chart)
    assert res["code"] == 2 and "часовой пояс" in res["hints"][0]


def test_confidence_c_skips_lagna_and_houses(tmp_path):
    chart = chart_for(confidence="C")
    chart["lagna"]["sign_num"] = (chart["lagna"]["sign_num"] % 12) + 1  # неверная лагна не должна ловиться
    res, st = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert res["code"] == 0
    assert st["Лагна"] == "SKIP"
    assert "Лагна: знак" not in st and not any(f.endswith(": дом") for f in st)
    assert st["Луна: знак"] == "OK"
    assert "FAIL" not in st.values()  # даша по Луне без точного времени — только WARN


def test_wrong_moon_sign_fails(tmp_path):
    chart = chart_for()
    moon = next(p for p in chart["planets"] if p["code"] == "Moon")
    moon["sign_num"] = 4
    res, st = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert res["code"] == 1 and st["Луна: знак"] == "FAIL"


@pytest.mark.parametrize("offset", ["+03:00", "+0300", "-05:30"])
def test_parse_offset(offset):
    tz = verify_chart.parse_offset(offset)
    assert tz is not None and tz.utcoffset(None).total_seconds() / 60 in (180, -330)


def test_wrong_utc_offset_same_lagna_sign_fails_with_hint(tmp_path):
    # Карта построена с +04:00 вместо +03:00: лагна остаётся в Деве, но на 10° раньше.
    chart = calculate_chart(argparse.Namespace(
        name="Елена Смирнова", gender="female", date="1991-06-18", time="14:25", tz="Asia/Dubai",
        lat=55.7558, lon=37.6173, place="Москва, Россия", confidence="A", ref_date=REF))
    res, st = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert st["Лагна: знак"] == "OK" and st["Лагна: градус"] == "FAIL" and st["Лагна D9"] == "FAIL"
    assert res["code"] == 1 and any("-1 ч" in h for h in res["hints"])


def test_empty_chart_is_not_verified(tmp_path):
    chart = chart_for()
    chart.update(planets=[], lagna={}, vimshottari_dasha={})
    res, _ = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert res["code"] == 2 and any("Юпитер" in h and "лагна" in h for h in res["hints"])


def test_far_degree_and_d9_fail(tmp_path):
    chart = chart_for()
    jup = next(p for p in chart["planets"] if p["code"] == "Jupiter")
    jup["degree"], jup["d9_sign_num"] = 1.0, 10
    res, st = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert res["code"] == 1 and st["Юпитер: градус"] == "FAIL" and st["Юпитер: D9"] == "FAIL"


def test_confidence_c_impossible_moon_fails(tmp_path):
    chart = chart_for(confidence="C")
    next(p for p in chart["planets"] if p["code"] == "Moon")["sign_num"] = 4
    res, st = verify(tmp_path, chart, "--tz", "Europe/Moscow")
    assert res["code"] == 1 and st["Луна: знак"] == "FAIL" and st["Луна: градус (за сутки)"] == "FAIL"


@pytest.mark.parametrize("mutate", [
    lambda c: c["subject"].update(birth_date="18.06.1991"),
    lambda c: c["subject"].update(latitude="55.7558N"),
    lambda c: c["planets"][0].update(sign_num="4"),
    lambda c: c["planets"][0].update(sign_num=0),
    lambda c: c["planets"][0].pop("sign_num"),
    lambda c: c["subject"].update(utc_offset="три часа"),
])
def test_malformed_input_exit_2(tmp_path, mutate):
    chart = chart_for()
    mutate(chart)
    res, _ = verify(tmp_path, chart)
    assert res["code"] == 2 and res["hints"][0].startswith("Карту нельзя проверить")


@pytest.mark.parametrize("text", ["[1, 2]", "{не json"])
def test_bad_json_exit_2(tmp_path, text):
    p = tmp_path / "chart.json"
    p.write_text(text, encoding="utf-8")
    assert verify_chart.run(verify_chart.parse_args([str(p)]))["code"] == 2
    assert verify_chart.run(verify_chart.parse_args([str(tmp_path / "нет.json")]))["code"] == 2


def test_seconds_and_offset_forms_accepted(tmp_path):
    chart = chart_for()
    chart["subject"].update(birth_time="14:25:00", utc_offset="UTC+03:00")
    res, _ = verify(tmp_path, chart)
    assert res["code"] == 0
    assert verify_chart.parse_offset("+3").utcoffset(None).total_seconds() == 10800
