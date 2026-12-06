#!/usr/bin/env python3
"""
Jyotish Horoscope Skill — Exact Sidereal Chart Calculator (Swiss Ephemeris / Lahiri)
Outputs canonical JSON conforming to schemas/jyotish_chart.schema.json.

Dependencies:
  pip install pyswisseph

Usage:
  python scripts/calculate_chart_swisseph.py \
    --name "Елена" --date 1991-06-18 --time 14:25 \
    --tz "Europe/Moscow" --lat 55.7558 --lon 37.6173 \
    --place "Москва, Россия" --confidence A --output chart.json
"""

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import swisseph as swe  # type: ignore

SIGN_RU = [
    "Овен", "Телец", "Близнецы", "Рак", "Лев", "Дева",
    "Весы", "Скорпион", "Стрелец", "Козерог", "Водолей", "Рыбы",
]
SIGN_SANSKRIT = [
    "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
    "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena",
]
SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
]

NAKSHATRAS = [
    ("Ашвини", "Ketu"), ("Бхарани", "Venus"), ("Криттика", "Sun"),
    ("Рохини", "Moon"), ("Мригашира", "Mars"), ("Ардра", "Rahu"),
    ("Пунарвасу", "Jupiter"), ("Пушья", "Saturn"), ("Ашлеша", "Mercury"),
    ("Магха", "Ketu"), ("Пурва Пхалгуни", "Venus"), ("Уттара Пхалгуни", "Sun"),
    ("Хаста", "Moon"), ("Читра", "Mars"), ("Свати", "Rahu"),
    ("Вишакха", "Jupiter"), ("Анурадха", "Saturn"), ("Джьештха", "Mercury"),
    ("Мула", "Ketu"), ("Пурва Ашадха", "Venus"), ("Уттара Ашадха", "Sun"),
    ("Шравана", "Moon"), ("Дхаништха", "Mars"), ("Шатабхиша", "Rahu"),
    ("Пурва Бхадрапада", "Jupiter"), ("Уттара Бхадрапада", "Saturn"), ("Ревати", "Mercury"),
]

VARA_RU = [
    "Понедельник (Луна)", "Вторник (Марс)", "Среда (Меркурий)",
    "Четверг (Юпитер)", "Пятница (Венера)", "Суббота (Сатурн)", "Воскресенье (Солнце)",
]

TITHI_NAMES = [
    "Пратипада", "Двитья", "Тритья", "Чатуртхи", "Панчами",
    "Шаштхи", "Саптами", "Аштами", "Навами", "Дашами",
    "Экадаши", "Двадаши", "Трайодаши", "Чатурдаши", "Пурнима",
    "Пратипада", "Двитья", "Тритья", "Чатуртхи", "Панчами",
    "Шаштхи", "Саптами", "Аштами", "Навами", "Дашами",
    "Экадаши", "Двадаши", "Трайодаши", "Чатурдаши", "Амавасья",
]

YOGA_NAMES = [
    "Вишкумбха", "Прити", "Аюшман", "Саубхагья", "Шобхана", "Атиганда", "Сукарма",
    "Дхрити", "Шула", "Ганда", "Вриддхи", "Дхрува", "Вьягхата", "Харшана",
    "Ваджра", "Сиддхи", "Вьятипата", "Вариян", "Паригха", "Шива", "Сиддха",
    "Садхья", "Шубха", "Шукла", "Брахма", "Индра", "Вайдхрити",
]

PLANET_META = [
    ("Sun", "Солнце", "Сл", swe.SUN),
    ("Moon", "Луна", "Лн", swe.MOON),
    ("Mars", "Марс", "Мр", swe.MARS),
    ("Mercury", "Меркурий", "Мк", swe.MERCURY),
    ("Jupiter", "Юпитер", "Юп", swe.JUPITER),
    ("Venus", "Венера", "Вн", swe.VENUS),
    ("Saturn", "Сатурн", "Ст", swe.SATURN),
    ("Rahu", "Раху", "Ра", swe.TRUE_NODE),
]

PLANET_RU_BY_CODE = {
    "Sun": "Солнце", "Moon": "Луна", "Mars": "Марс", "Mercury": "Меркурий",
    "Jupiter": "Юпитер", "Venus": "Венера", "Saturn": "Сатурн", "Rahu": "Раху", "Ketu": "Кету",
}

DASHA_SEQUENCE = [
    ("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7),
    ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17),
]

EXALT_SIGN = {"Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6, "Jupiter": 4, "Venus": 12, "Saturn": 7}
DEBIL_SIGN = {"Sun": 7, "Moon": 8, "Mars": 4, "Mercury": 12, "Jupiter": 10, "Venus": 6, "Saturn": 1}
OWN_SIGNS = {
    "Sun": [5], "Moon": [4], "Mars": [1, 8], "Mercury": [3, 6],
    "Jupiter": [9, 12], "Venus": [2, 7], "Saturn": [10, 11],
}
COMBUST_ORBS = {"Moon": 12.0, "Mars": 17.0, "Mercury": 14.0, "Jupiter": 11.0, "Venus": 10.0, "Saturn": 15.0}


def fmt_deg(deg: float) -> str:
    d = int(deg)
    m_full = (deg - d) * 60.0
    m = int(m_full)
    s = int(round((m_full - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def angular_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return 360.0 - d if d > 180.0 else d


def get_nakshatra(lon: float) -> tuple[str, int, str]:
    span = 360.0 / 27.0
    pada_span = span / 4.0
    idx = int(lon // span) % 27
    pada = int((lon % span) // pada_span) + 1
    name, lord = NAKSHATRAS[idx]
    return name, pada, lord


def get_d9_sign(lon: float) -> int:
    return (int(lon // (10.0 / 3.0)) % 12) + 1


def get_d10_sign(lon: float) -> int:
    sign_idx = int(lon // 30.0)
    part = int((lon % 30.0) // 3.0)
    if sign_idx % 2 == 0:
        return ((sign_idx + part) % 12) + 1
    return ((sign_idx + 8 + part) % 12) + 1


def compute_dignity(code: str, sign_num: int) -> str:
    if code in ("Rahu", "Ketu"):
        return "neutral"
    if EXALT_SIGN.get(code) == sign_num:
        return "exalted"
    if DEBIL_SIGN.get(code) == sign_num:
        return "debilitated"
    if sign_num in OWN_SIGNS.get(code, []):
        return "own_sign"
    return "neutral"


def build_vimshottari(moon_lon: float, birth_dt_utc: datetime) -> dict:
    span = 360.0 / 27.0
    nak_idx = int(moon_lon // span) % 27
    frac_elapsed = (moon_lon % span) / span
    start_seq_idx = nak_idx % 9
    first_lord, first_years = DASHA_SEQUENCE[start_seq_idx]
    remaining_years = first_years * (1.0 - frac_elapsed)

    # Start of the active Maha Dasha at birth
    year_days = 365.2425
    elapsed_days = (first_years - remaining_years) * year_days
    cursor = birth_dt_utc - timedelta(days=elapsed_days)

    mahas = []
    for i in range(9):
        lord, yrs = DASHA_SEQUENCE[(start_seq_idx + i) % 9]
        m_start = cursor
        m_end = m_start + timedelta(days=yrs * year_days)
        antars = []
        a_cursor = m_start
        lord_pos = next(idx for idx, item in enumerate(DASHA_SEQUENCE) if item[0] == lord)
        for j in range(9):
            a_lord, a_yrs = DASHA_SEQUENCE[(lord_pos + j) % 9]
            dur_days = (yrs * a_yrs / 120.0) * year_days
            a_end = a_cursor + timedelta(days=dur_days)
            antars.append((a_lord, a_cursor, a_end))
            a_cursor = a_end
        mahas.append((lord, m_start, m_end, antars))
        cursor = m_end

    now = datetime.now(timezone.utc)
    cur_maha = next((m for m in mahas if m[1] <= now < m[2]), mahas[0])
    cur_antar = next((a for a in cur_maha[3] if a[1] <= now < a[2]), cur_maha[3][0])

    horizon_end = now + timedelta(days=5 * year_days)
    timeline = []
    for m_lord, _, _, antars in mahas:
        for a_lord, a_start, a_end in antars:
            if a_end >= now and a_start <= horizon_end:
                timeline.append({
                    "mahadasha": PLANET_RU_BY_CODE[m_lord],
                    "antardasha": PLANET_RU_BY_CODE[a_lord],
                    "start": a_start.strftime("%Y-%m-%d"),
                    "end": a_end.strftime("%Y-%m-%d"),
                    "theme": f"Период {PLANET_RU_BY_CODE[m_lord]} — подпериод {PLANET_RU_BY_CODE[a_lord]}",
                })

    return {
        "birth_balance": {
            "lord": first_lord,
            "lord_ru": PLANET_RU_BY_CODE[first_lord],
            "remaining_years": round(remaining_years, 2),
            "description": f"Остаток стартовой Махадаши {PLANET_RU_BY_CODE[first_lord]} при рождении: {remaining_years:.2f} г.",
        },
        "current_mahadasha": {
            "lord": cur_maha[0],
            "lord_ru": PLANET_RU_BY_CODE[cur_maha[0]],
            "start": cur_maha[1].strftime("%Y-%m-%d"),
            "end": cur_maha[2].strftime("%Y-%m-%d"),
        },
        "current_antardasha": {
            "lord": cur_antar[0],
            "lord_ru": PLANET_RU_BY_CODE[cur_antar[0]],
            "start": cur_antar[1].strftime("%Y-%m-%d"),
            "end": cur_antar[2].strftime("%Y-%m-%d"),
        },
        "timeline_3_5_years": timeline[:8],
    }


def calculate_chart(args: argparse.Namespace) -> dict:
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    time_str = args.time or "12:00"
    local_dt = datetime.strptime(f"{args.date} {time_str}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(args.tz))
    utc_dt = local_dt.astimezone(timezone.utc)
    ut_hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0
    jd_ut = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, ut_hour)

    ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)
    _, ascmc = swe.houses(jd_ut, args.lat, args.lon, b"W")
    lagna_lon = (ascmc[0] - ayanamsa_val) % 360.0
    lagna_sign = int(lagna_lon // 30.0) + 1
    lagna_deg = lagna_lon % 30.0
    lagna_nak, lagna_pada, _ = get_nakshatra(lagna_lon)
    d9_lagna = get_d9_sign(lagna_lon)
    d10_lagna = get_d10_sign(lagna_lon)

    planets_out = []
    sun_lon = 0.0
    moon_lon = 0.0
    rahu_lon = 0.0

    for code, code_ru, short_ru, swe_id in PLANET_META:
        xx, _ = swe.calc_ut(jd_ut, swe_id, flags)
        lon = xx[0] % 360.0
        speed = xx[3]
        if code == "Sun":
            sun_lon = lon
        elif code == "Moon":
            moon_lon = lon
        elif code == "Rahu":
            rahu_lon = lon

        sign_num = int(lon // 30.0) + 1
        deg = lon % 30.0
        nak, pada, nak_lord = get_nakshatra(lon)
        d9_sign = get_d9_sign(lon)
        d10_sign = get_d10_sign(lon)
        retro = True if code in ("Rahu", "Ketu") else (speed < 0)

        planets_out.append({
            "code": code,
            "code_ru": code_ru,
            "short_ru": short_ru,
            "sign_num": sign_num,
            "sign_ru": SIGN_RU[sign_num - 1],
            "degree": round(deg, 4),
            "degree_formatted": fmt_deg(deg),
            "full_longitude": round(lon, 4),
            "house": None if args.confidence == "C" else ((sign_num - lagna_sign + 12) % 12) + 1,
            "nakshatra": nak,
            "pada": pada,
            "nakshatra_lord": PLANET_RU_BY_CODE[nak_lord],
            "retrograde": retro,
            "combust": False,
            "dignity": compute_dignity(code, sign_num),
            "vargottama": sign_num == d9_sign,
            "d9_sign_num": d9_sign,
            "d9_sign_ru": SIGN_RU[d9_sign - 1],
            "d10_sign_num": d10_sign,
            "chara_karaka": None,
        })

    ketu_lon = (rahu_lon + 180.0) % 360.0
    k_sign = int(ketu_lon // 30.0) + 1
    k_deg = ketu_lon % 30.0
    k_nak, k_pada, k_lord = get_nakshatra(ketu_lon)
    k_d9 = get_d9_sign(ketu_lon)
    planets_out.append({
        "code": "Ketu",
        "code_ru": "Кету",
        "short_ru": "Ке",
        "sign_num": k_sign,
        "sign_ru": SIGN_RU[k_sign - 1],
        "degree": round(k_deg, 4),
        "degree_formatted": fmt_deg(k_deg),
        "full_longitude": round(ketu_lon, 4),
        "house": None if args.confidence == "C" else ((k_sign - lagna_sign + 12) % 12) + 1,
        "nakshatra": k_nak,
        "pada": k_pada,
        "nakshatra_lord": PLANET_RU_BY_CODE[k_lord],
        "retrograde": True,
        "combust": False,
        "dignity": "neutral",
        "vargottama": k_sign == k_d9,
        "d9_sign_num": k_d9,
        "d9_sign_ru": SIGN_RU[k_d9 - 1],
        "d10_sign_num": get_d10_sign(ketu_lon),
        "chara_karaka": None,
    })

    for p in planets_out:
        orb = COMBUST_ORBS.get(p["code"])
        if orb:
            p["combust"] = angular_diff(p["full_longitude"], sun_lon) <= orb

    seven = [p for p in planets_out if p["code"] not in ("Rahu", "Ketu")]
    seven_sorted = sorted(seven, key=lambda x: x["degree"], reverse=True)
    for idx, p in enumerate(seven_sorted):
        p["chara_karaka"] = ["AK", "AmK", "BK", "MK", "PK", "GK", "DK"][idx]

    diff_moon_sun = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff_moon_sun // 12.0)
    paksha = "Шукла" if tithi_idx < 15 else "Кришна"
    yoga_idx = int(((sun_lon + moon_lon) % 360.0) * 27.0 / 360.0) % 27
    m_nak, m_pada, m_lord = get_nakshatra(moon_lon)

    return {
        "meta": {
            "ayanamsa": "Lahiri",
            "ayanamsa_value_deg": round(ayanamsa_val, 4),
            "house_system": "WholeSign",
            "node_type": "True",
            "source": "swisseph",
            "calculated_at": datetime.now(timezone.utc).isoformat(),
        },
        "subject": {
            "name": args.name,
            "gender": args.gender,
            "birth_date": args.date,
            "birth_time": None if args.confidence == "C" else args.time,
            "time_confidence": args.confidence,
            "birth_place": args.place,
            "latitude": args.lat,
            "longitude": args.lon,
            "utc_offset": local_dt.strftime("%z"),
        },
        "panchanga": {
            "vara": VARA_RU[local_dt.weekday()],
            "tithi": f"{paksha} {TITHI_NAMES[tithi_idx]}",
            "nakshatra": m_nak,
            "pada": m_pada,
            "nakshatra_lord": PLANET_RU_BY_CODE[m_lord],
            "yoga": YOGA_NAMES[yoga_idx],
            "karana": "Расчётная",
        },
        "lagna": {
            "sign_num": lagna_sign,
            "sign_ru": SIGN_RU[lagna_sign - 1],
            "sign_sanskrit": SIGN_SANSKRIT[lagna_sign - 1],
            "degree": round(lagna_deg, 4),
            "degree_formatted": fmt_deg(lagna_deg),
            "nakshatra": lagna_nak,
            "pada": lagna_pada,
            "lord": SIGN_LORDS[lagna_sign - 1],
            "d9_lagna_sign_num": d9_lagna,
            "d9_lagna_sign_ru": SIGN_RU[d9_lagna - 1],
            "d10_lagna_sign_num": d10_lagna,
            "sandhi_warning": lagna_deg < 1.0 or lagna_deg > 29.0,
        },
        "planets": planets_out,
        "yogas": [],
        "vimshottari_dasha": build_vimshottari(moon_lon, utc_dt),
        "transits": {
            "reference_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "sade_sati_status": "none",
            "notes": "Заполните текущие транзиты Сатурна и Юпитера для финального отчёта.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Расчёт верифицированной карты Джйотиш (Swiss Ephemeris)")
    parser.add_argument("--name", required=True)
    parser.add_argument("--gender", default="unspecified", choices=["female", "male", "unspecified"])
    parser.add_argument("--date", required=True, help="YYYY-MM-DD")
    parser.add_argument("--time", default="12:00", help="HH:MM")
    parser.add_argument("--tz", required=True, help="IANA timezone, e.g. Europe/Moscow")
    parser.add_argument("--lat", type=float, required=True)
    parser.add_argument("--lon", type=float, required=True)
    parser.add_argument("--place", required=True)
    parser.add_argument("--confidence", default="A", choices=["A", "B", "C"])
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    chart = calculate_chart(args)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(chart, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Карта сохранена: {out}")


if __name__ == "__main__":
    main()
