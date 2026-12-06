"""Тесты калькулятора карты Джйотиш (Swiss Ephemeris, Лахири, Whole Sign).

Запуск из корня репозитория:
  uv run -q --no-project --python 3.11 --with pyswisseph --with tzdata --with pytest \
    --with jsonschema python -I -m pytest tests
"""

import json
import subprocess
import sys
from datetime import date, datetime, timezone

import jsonschema
import pytest

import calculate_chart_swisseph as calc
from conftest import make_args

# ---------------------------------------------------------------- карта Елены


def planet(chart, code):
    return next(p for p in chart["planets"] if p["code"] == code)


def yoga_names(chart_or_list):
    ys = chart_or_list["yogas"] if isinstance(chart_or_list, dict) else chart_or_list
    return [y["name"] for y in ys]


def test_elena_lagna(elena):
    lg = elena["lagna"]
    assert (lg["sign_ru"], lg["degree_formatted"]) == ("Дева", "22°55'50\"")
    assert (lg["nakshatra"], lg["pada"]) == ("Хаста", 4)
    assert lg["d9_lagna_sign_ru"] == "Рак"
    assert lg["lord"] == "Mercury"


@pytest.mark.parametrize("code,sign,deg_prefix,house,nak,pada,dignity,combust,retro", [
    ("Sun", "Близнецы", "03°00'", 10, "Мригашира", 3, "neutral", False, False),
    ("Moon", "Лев", "24°15'", 12, "Пурва Пхалгуни", 4, "neutral", False, False),
    ("Mars", "Рак", "19°51'", 11, "Ашлеша", 1, "debilitated", False, False),
    ("Mercury", "Близнецы", "04°35'", 10, "Мригашира", 4, "own_sign", True, False),
    ("Jupiter", "Рак", "18°14'", 11, "Ашлеша", 1, "exalted", False, False),
    ("Venus", "Рак", "18°16'", 11, "Ашлеша", 1, "neutral", False, False),
    ("Saturn", "Козерог", "12°17'", 5, "Шравана", 1, "own_sign", False, True),
    ("Rahu", "Стрелец", "25°23'", 4, "Пурва Ашадха", 4, "neutral", False, True),
    ("Ketu", "Близнецы", "25°23'", 10, "Пунарвасу", 2, "neutral", False, True),
])
def test_elena_planets(elena, code, sign, deg_prefix, house, nak, pada, dignity, combust, retro):
    p = planet(elena, code)
    assert p["sign_ru"] == sign
    assert p["degree_formatted"].startswith(deg_prefix)
    assert p["house"] == house
    assert (p["nakshatra"], p["pada"]) == (nak, pada)
    assert p["dignity"] == dignity
    assert p["combust"] is combust
    assert p["retrograde"] is retro


def test_elena_karakas(elena):
    k = {p["chara_karaka"]: p["code"] for p in elena["planets"] if p["chara_karaka"]}
    assert k["AK"] == "Moon" and k["DK"] == "Sun"
    assert len(k) == 7


def test_elena_panchanga(elena):
    pc = elena["panchanga"]
    # Луна − Солнце = 144.25° − 63.00° = 81.25° -> k = floor(81.25 / 6) = 13 -> movable[(13 - 1) % 7] = Ваниджа
    assert pc["karana"] == "Ваниджа"
    assert pc["nakshatra"] == "Пурва Пхалгуни" and pc["pada"] == 4
    assert pc["tithi"] == "Шукла Саптами"  # 81.25 / 12 -> 7-я титхи
    assert pc["vara"] == "Вторник (Марс)"  # 18.06.1991 — вторник, рождение днём
    assert pc["sunrise_local"] == "03:52"
    assert "vara_note" not in pc


def test_elena_subject(elena):
    s = elena["subject"]
    assert s["utc_offset"] == "+03:00"
    assert "id" not in s and s["current_city"] is None


def test_elena_dasha(elena):
    vd = elena["vimshottari_dasha"]
    assert vd["current_mahadasha"] == {"lord": "Rahu", "lord_ru": "Раху", "start": "2018-01-29", "end": "2036-01-29"}
    assert vd["current_antardasha"] == {"lord": "Mercury", "lord_ru": "Меркурий",
                                        "start": "2026-01-11", "end": "2028-07-30"}
    tl = vd["timeline_3_5_years"]
    assert tl[0]["antardasha"] == "Меркурий" and tl[-1]["start"] <= "2031-12-06"
    cyc = vd["mahadasha_cycle"]
    assert [c["lord"] for c in cyc] == ["Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu"]
    assert [c["lord"] for c in cyc if c["is_current"]] == ["Rahu"]
    assert (cyc[4]["start_year"], cyc[4]["end_year"]) == (2018, 2036)
    assert vd["birth_balance"]["lord"] == "Venus"


def test_ref_date_moves_dasha():
    other = calc.calculate_chart(make_args(ref_date="2040-01-01"))
    assert other["vimshottari_dasha"]["current_mahadasha"]["lord"] == "Jupiter"
    assert other["transits"]["reference_date"] == "2040-01-01"


def test_ref_date_default_is_today_utc():
    assert calc.parse_ref_date(None) == datetime.now(timezone.utc).date()
    assert calc.parse_ref_date(date(2020, 1, 2)) == date(2020, 1, 2)


def test_elena_transits(elena):
    t = elena["transits"]
    assert t["reference_date"] == "2026-12-06"
    assert (t["saturn_sign_ru"], t["saturn_house_from_moon"], t["saturn_retrograde"]) == ("Рыбы", 8, True)
    assert abs(t["saturn_degree"] - 13.7) < 0.1
    assert t["sade_sati_status"] == "dhaiya_8"
    assert t["saturn_house_from_lagna"] == 7
    assert (t["jupiter_sign_ru"], t["jupiter_house_from_moon"], t["jupiter_house_from_lagna"]) == ("Лев", 1, 12)
    assert abs(t["jupiter_degree"] - 2.7) < 0.1
    assert (t["rahu_sign_ru"], t["ketu_sign_ru"], t["rahu_ketu_axis"]) == ("Козерог", "Рак", "Козерог / Рак")
    assert "8-й от натальной Луны" in t["notes"] and "во Льве" in t["notes"]


@pytest.mark.parametrize("ref,moon_sign,phase", [
    ("2026-12-06", 1, "rising_12"),   # Сатурн в Рыбах, Луна в Овне
    ("2026-12-06", 12, "peak_1"),
    ("2026-12-06", 11, "setting_2"),
    ("2026-12-06", 9, "dhaiya_4"),
    ("2026-12-06", 5, "dhaiya_8"),
    ("2026-12-06", 6, "kantaka"),     # 7-й
    ("2026-12-06", 3, "kantaka"),     # 10-й
    ("2026-12-06", 4, "none"),        # 9-й
])
def test_sade_sati_phases(ref, moon_sign, phase):
    assert calc.compute_transits(date.fromisoformat(ref), moon_sign, None)["sade_sati_status"] == phase


def test_elena_ashtakavarga(elena):
    av = elena["ashtakavarga"]
    assert av["total"] == 337 == sum(r["bindus"] for r in av["sarvashtakavarga"])
    totals = {k: v["total"] for k, v in av["bhinnashtakavarga"].items()}
    assert totals == {"Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54, "Jupiter": 56, "Venus": 52, "Saturn": 39}
    rows = av["sarvashtakavarga"]
    assert [r["symbol"] for r in rows][:2] == ["♈", "♉"] and rows[5]["house"] == 1  # Дева = 1-й дом
    # Ручная проверка одной клетки: BAV Солнца в Близнецах (знак 3).
    # Солнце(3): 1-й ✓; Луна(5): 11-й ✓; Марс(4): 12-й ✗; Меркурий(3): 1-й ✗; Юпитер(4): 12-й ✗;
    # Венера(4): 12-й ✓; Сатурн(10): 6-й ✗; Лагна(6): 10-й ✓ -> 4 бинду.
    assert av["bhinnashtakavarga"]["Sun"]["bindus"][2] == 4


def test_bav_table_guard(monkeypatch):
    broken = {k: dict(v) for k, v in calc.BAV_TABLE.items()}
    broken["Sun"]["Sun"] = broken["Sun"]["Sun"][:-1]
    monkeypatch.setattr(calc, "BAV_TABLE", broken)
    with pytest.raises(ValueError, match="BAV Sun"):
        calc._check_bav_table()


def test_elena_yogas(elena):
    ys = {y["name"]: y for y in elena["yogas"]}
    assert ys["Бхадра-йога"]["strength"] == "moderate" and "сожжена" in ys["Бхадра-йога"]["summary"]
    assert ys["Будха-Адитья-йога"]["strength"] == "subtle"
    assert ys["Гуру-Мангала-йога"]["strength"] == "moderate"
    assert "Анапха-йога" in ys and "Веси-йога" in ys
    assert "Гаджа-Кесари-йога" not in ys and "Кемадрума-йога" not in ys
    raja = [y for y in elena["yogas"] if y["name"] == "Раджа-йога"]
    assert sorted(tuple(y["planets"]) for y in raja) == [("Юпитер", "Венера"), ("Юпитер", "Сатурн")]
    dhana = [y for y in elena["yogas"] if y["name"] == "Дхана-йога"]
    assert [y["planets"] for y in dhana] == [["Венера", "Сатурн"]]
    nb = ys["Нича-бханга Раджа-йога"]
    assert nb["strength"] == "subtle" and nb["planets"] == ["Марс", "Луна"]
    assert "Марс в падении в Раке" in nb["summary"] and "вырожденное" in nb["summary"]
    assert all(y["category"] != "viparita" for y in elena["yogas"])
    assert not any(n.startswith("Йогакарака") for n in ys)


def test_elena_doshas(elena):
    d = {x["name"]: x for x in elena["doshas"]}
    kuja = d["Куджа-доша (Мангала-доша)"]
    assert kuja["status"] == "absent" and "11-м доме от Лагны" in kuja["note"]
    assert "от Луны: 12-й (входит" in kuja["note"] and "от Венеры: 1-й (входит" in kuja["note"]
    assert d["Кала-Сарпа-доша"]["status"] == "absent"
    assert d["Саде-Сати"]["status"] == "absent" and "аштама" in d["Саде-Сати"]["note"]


def test_no_shadbala_and_no_placeholders(elena):
    assert "shadbala" not in elena
    text = json.dumps(elena, ensure_ascii=False)
    for bad in ("Расчётная", "Заполните", "TODO", "None", "nan"):
        assert bad not in text


# ----------------------------------------------------------- схема и уровень C


def validator(skill_root):
    schema = json.loads((skill_root / "schemas" / "jyotish_chart.schema.json").read_text(encoding="utf-8"))
    return jsonschema.Draft202012Validator(schema)


def test_schema_valid(elena, elena_c, skill_root):
    v = validator(skill_root)
    for chart in (elena, elena_c):
        errors = list(v.iter_errors(chart))
        assert not errors, [e.message for e in errors]


def test_schema_catches_bad_output(elena, skill_root):
    bad = json.loads(json.dumps(elena))
    bad["transits"]["sade_sati_status"] = "ashtama"
    assert list(validator(skill_root).iter_errors(bad))


def test_confidence_c(elena_c):
    assert all(p["house"] is None for p in elena_c["planets"])
    assert "ashtakavarga" not in elena_c
    assert elena_c["subject"]["birth_time"] is None
    cats = {y["category"] for y in elena_c["yogas"]}
    assert not cats & {"pancha_mahapurusha", "raja", "dhana", "viparita"}
    assert "Анапха-йога" in yoga_names(elena_c)  # лунные йоги остаются
    t = elena_c["transits"]
    assert t["saturn_house_from_lagna"] is None and t["jupiter_house_from_lagna"] is None
    assert t["saturn_house_from_moon"] == 8
    pc = elena_c["panchanga"]
    assert pc["vara"] == "Вторник (Марс)" and "уровень C" in pc["vara_note"]
    kuja = next(d for d in elena_c["doshas"] if d["name"].startswith("Куджа"))
    assert "от Луны" in kuja["note"] and "уровень C" in kuja["note"] and kuja["status"] == "present"


# --------------------------------------------------------------------- вара


def test_birth_before_sunrise_takes_previous_vara():
    early = calc.calculate_chart(make_args(time="03:30"))["panchanga"]  # восход 03:52
    assert early["vara"] == "Понедельник (Луна)"
    assert "до восхода" in early["vara_note"] and "Вторник" in early["vara_note"]
    after = calc.calculate_chart(make_args(time="04:10"))["panchanga"]
    assert after["vara"] == "Вторник (Марс)" and "vara_note" not in after


def test_polar_day_has_no_sunrise():
    pc = calc.calculate_chart(make_args(tz="Arctic/Longyearbyen", lat=78.22, lon=15.65))["panchanga"]
    assert pc["sunrise_local"] is None
    assert pc["vara"] == "Вторник (Марс)" and "не найден" in pc["vara_note"]


# ---------------------------------------------------------- формулы и правила


@pytest.mark.parametrize("diff,name", [
    (3.0, "Кимстугхна"), (6.5, "Бава"), (7 * 6 + 1, "Вишти (Бхадра)"), (8 * 6 + 1, "Бава"),
    (13 * 6 + 1, "Ваниджа"), (56 * 6 + 1, "Вишти (Бхадра)"),
    (57 * 6 + 1, "Шакуни"), (58 * 6 + 1, "Чатушпада"), (59 * 6 + 1, "Нага"),
])
def test_karana_rule(diff, name):
    assert calc.karana_name(100.0, (100.0 + diff) % 360) == name


@pytest.mark.parametrize("code,sep,retro,expected", [
    ("Mercury", 13.0, False, True), ("Mercury", 13.0, True, False),
    ("Venus", 9.0, False, True), ("Venus", 9.0, True, False),
    ("Mars", 16.0, False, True), ("Saturn", 16.0, False, False),
    ("Rahu", 0.5, True, False), ("Ketu", 0.5, True, False),
])
def test_combustion_orbs(code, sep, retro, expected):
    assert calc.is_combust(code, 50.0 + sep, 50.0, retro) is expected


def test_astronomical_anchors(elena):
    # Лахири в середине 1991 г. ≈ 23°44' (23.73–23.74°).
    assert 23.72 < elena["meta"]["ayanamsa_value_deg"] < 23.76
    # Июнь 1991: Венера, Марс и Юпитер собрались в одном узком скоплении в сидерическом Раке.
    lons = [planet(elena, c)["full_longitude"] for c in ("Venus", "Mars", "Jupiter")]
    assert all(90 <= x < 120 for x in lons) and max(lons) - min(lons) < 2.0
    # Тропическое Солнце 18 июня ≈ 87°; сидерическое = тропическое − аянамша.
    assert abs(planet(elena, "Sun")["full_longitude"] + elena["meta"]["ayanamsa_value_deg"] - 87.0) < 0.5


BASE = {"Sun": 3, "Moon": 1, "Mars": 6, "Mercury": 3, "Jupiter": 9, "Venus": 3, "Saturn": 8}


def signs(**kw):
    return {**BASE, **kw}


def find(ys, name):
    return [y for y in ys if y["name"] == name]


def test_kemadruma_present_and_cancelled():
    (y,) = find(calc.detect_yogas(signs(), None), "Кемадрума-йога")
    assert y["strength"] == "moderate" and y["category"] == "challenging"
    (y,) = find(calc.detect_yogas(signs(), 3), "Кемадрума-йога")  # Лагна Близнецы: Солнце в 1-м
    assert y["strength"] == "cancelled" and "кендре от Лагны или Луны" in y["summary"]
    (y,) = find(calc.detect_yogas(signs(Jupiter=7), None), "Кемадрума-йога")  # Юпитер в 7-м от Луны
    assert y["strength"] == "cancelled" and "Юпитер" in y["summary"]


def test_sunapha_anapha_durudhara():
    assert find(calc.detect_yogas(signs(Mars=2), None), "Сунапха-йога")
    assert find(calc.detect_yogas(signs(Saturn=12), None), "Анапха-йога")
    ys = calc.detect_yogas(signs(Mars=2, Saturn=12), None)
    assert find(ys, "Дурудхара-йога") and not find(ys, "Сунапха-йога") and not find(ys, "Кемадрума-йога")


def test_vesi_vasi_ubhayachari():
    assert find(calc.detect_yogas(signs(Mars=4), None), "Веси-йога")
    assert find(calc.detect_yogas(signs(Saturn=2), None), "Васи-йога")
    assert find(calc.detect_yogas(signs(Mars=4, Saturn=2), None), "Убхаячари-йога")
    assert not {"Веси-йога", "Васи-йога", "Убхаячари-йога"} & set(yoga_names(calc.detect_yogas(signs(), None)))


def test_gaja_kesari_and_chandra_mangala():
    (gk,) = find(calc.detect_yogas(signs(Jupiter=4), None), "Гаджа-Кесари-йога")
    assert gk["strength"] == "strong"  # Юпитер в экзальтации
    (gk,) = find(calc.detect_yogas(signs(Jupiter=10), None), "Гаджа-Кесари-йога")
    assert gk["strength"] == "subtle"  # Юпитер в падении
    (cm,) = find(calc.detect_yogas(signs(Mars=7), None), "Чандра-Мангала-йога")
    assert cm["strength"] == "moderate" and "взаимном аспекте" in cm["summary"]
    assert not find(calc.detect_yogas(signs(), None), "Чандра-Мангала-йога")


def test_budha_aditya_strength_rule():
    s = signs(Sun=2, Mercury=2)
    (deep,) = find(calc.detect_yogas(s, None, longitudes={"Sun": 40.0, "Mercury": 43.0}), "Будха-Адитья-йога")
    (far,) = find(calc.detect_yogas(s, None, longitudes={"Sun": 40.0, "Mercury": 55.0}), "Будха-Адитья-йога")
    assert (deep["strength"], far["strength"]) == ("subtle", "moderate")


def test_pancha_mahapurusha_and_kuja():
    ys = calc.detect_yogas(signs(Mars=1), 1)
    (r,) = find(ys, "Ручака-йога")
    assert r["strength"] == "strong" and "1-м доме от Лагны" in r["summary"]
    assert not find(calc.detect_yogas(signs(Mars=1), None), "Ручака-йога")
    lon = {c: (s - 1) * 30 + 10.0 for c, s in signs().items()} | {"Rahu": 200.0}
    tr = {"sade_sati_status": "none", "saturn_house_from_moon": 3, "reference_date": "2026-12-06"}
    kuja = calc.detect_doshas(signs(Mars=1), lon, 1, tr)[0]
    assert kuja["status"] == "cancelled" and "своём знаке" in kuja["note"]
    kuja = calc.detect_doshas(signs(Mars=7), lon, 1, tr)[0]
    assert kuja["status"] == "present" and kuja["status_ru"] == "Присутствует"


def test_kala_sarpa_present():
    lon = {c: 30.0 + 20 * i for i, c in enumerate(calc.SEVEN)} | {"Rahu": 0.0}
    tr = {"sade_sati_status": "peak_1", "saturn_house_from_moon": 1, "reference_date": "2026-12-06"}
    d = {x["name"]: x for x in calc.detect_doshas(BASE, lon, 1, tr)}
    assert d["Кала-Сарпа-доша"]["status"] == "present"
    assert d["Саде-Сати"]["status"] == "present" and "peak_1" in d["Саде-Сати"]["note"]


def test_parivartana_viparita_yogakaraka():
    assert find(calc.detect_yogas(signs(Mars=2, Venus=1), None), "Паривартана-йога")
    (v,) = find(calc.detect_yogas(signs(Mercury=8), 1), "Випарита Раджа-йога (Харша)")
    assert "управитель 6-го дома, в 8-м" in v["summary"]
    (yk,) = find(calc.detect_yogas(signs(), 2), "Йогакарака")  # Телец: Сатурн — 9-й и 10-й
    assert yk["planets"] == ["Сатурн"]


def test_raja_and_dhana_conjunction():
    # Лагна Овен: Луна (4) + Юпитер (9) вместе -> Раджа; Солнце (5) + Юпитер (9) -> Дхана.
    ys = calc.detect_yogas(signs(Moon=5, Sun=5, Jupiter=5, Mercury=4), 1)
    assert any(y["planets"] == ["Луна", "Юпитер"] and y["strength"] == "strong" for y in find(ys, "Раджа-йога"))
    assert any(set(y["planets"]) == {"Солнце", "Юпитер"} for y in find(ys, "Дхана-йога"))


def test_neecha_bhanga_real_conditions():
    # Марс в Раке; Лагна Овен; диспозитор Луна в Весах (7-й от Лагны); Юпитер (экзальт. в Раке) в 4-м.
    (nb,) = find(calc.detect_yogas(signs(Mars=4, Moon=7, Jupiter=4), 1), "Нича-бханга Раджа-йога")
    assert nb["strength"] == "strong"
    assert "диспозитор Луна в кендре от Лагны" in nb["summary"]
    assert "экзальтирующий в Раке Юпитер в кендре от Лагны" in nb["summary"]
    assert "вырожденное" not in nb["summary"]
    # Обмен с диспозитором: Марс в Раке, Луна в Овне (знак Марса), без Лагны.
    (nb,) = find(calc.detect_yogas(signs(Mars=4, Moon=1, Jupiter=9), None), "Нича-бханга Раджа-йога")
    assert "обменивается знаками" in nb["summary"]


def test_cli_writes_json(tmp_path, skill_root):
    out = tmp_path / "chart.json"
    script = skill_root / "scripts" / "calculate_chart_swisseph.py"
    subprocess.run([sys.executable, "-I", str(script), "--name", "Тест", "--date", "1991-06-18", "--time", "14:25",
                    "--tz", "Europe/Moscow", "--lat", "55.7558", "--lon", "37.6173", "--place", "Москва",
                    "--ref-date", "2026-12-06", "--id", "client-7", "--current-city", "Казань",
                    "--output", str(out)], check=True, capture_output=True)
    chart = json.loads(out.read_text(encoding="utf-8"))
    assert chart["subject"]["id"] == "client-7" and chart["subject"]["current_city"] == "Казань"
    assert chart["transits"]["reference_date"] == "2026-12-06"


def test_neecha_bhanga_one_planet_in_two_roles_counts_once():
    # Венера в Деве: Меркурий и диспозитор, и экзальтирующий в Деве — один факт, а не два условия.
    s = dict(Sun=5, Moon=1, Mars=2, Mercury=3, Jupiter=8, Venus=6, Saturn=11, Rahu=7, Ketu=1)
    (nb,) = find(calc.detect_yogas(s, 12), "Нича-бханга Раджа-йога")
    assert nb["strength"] == "moderate"
    assert nb["summary"].count("Меркурий в кендре") == 1


def test_neecha_bhanga_self_exalt_lord_is_degenerate():
    # Меркурий в Рыбах: управитель знака его экзальтации (Девы) — сам Меркурий.
    s = dict(Sun=5, Moon=1, Mars=2, Mercury=12, Jupiter=8, Venus=2, Saturn=11, Rahu=7, Ketu=1)
    (nb,) = find(calc.detect_yogas(s, 3), "Нича-бханга Раджа-йога")
    assert "сам Меркурий: условие вырожденное" in nb["summary"]
    assert nb["strength"] == "moderate"  # засчитан только аспект диспозитора Юпитера


def test_confidence_c_flags_time_dependent_values(elena_c):
    lg = elena_c["lagna"]
    assert lg["d9_lagna_sign_num"] is None and lg["d10_lagna_sign_num"] is None and "уровень C" in lg["note"]
    u = elena_c["vimshottari_dasha"]["uncertainty"]
    assert u["moon_changes_nakshatra"] is True and not u["moon_changes_sign"]
    assert u["moon_nakshatras"] == ["Пурва Пхалгуни", "Уттара Пхалгуни"]
    assert "Марс / Меркурий" in u["possible_periods"] and "Раху / Венера" in u["possible_periods"]


def test_dasha_strings_use_genitive(elena):
    v = elena["vimshottari_dasha"]
    assert v["birth_balance"]["description"].startswith("Остаток стартовой Махадаши Венеры")
    assert v["timeline_3_5_years"][0]["theme"] == "Период Раху — подпериод Меркурия"
