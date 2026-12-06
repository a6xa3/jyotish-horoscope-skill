#!/usr/bin/env python3
"""
Jyotish Horoscope Skill — Exact Sidereal Chart Calculator (Swiss Ephemeris / Lahiri)
Outputs canonical JSON conforming to schemas/jyotish_chart.schema.json.

Зависимости и проверенный запуск:
  pyswisseph собирается из колёс только под Python 3.11 (на 3.12/3.13 под Windows
  нужен MSVC Build Tools); на Windows нужен ещё пакет tzdata для zoneinfo.
  Голый "python" на Windows может отсутствовать в PATH, поэтому запускайте через uv:

  uv run -q --no-project --python 3.11 --with pyswisseph --with tzdata python -I \
    scripts/calculate_chart_swisseph.py \
    --name "Елена" --date 1991-06-18 --time 14:25 \
    --tz "Europe/Moscow" --lat 55.7558 --lon 37.6173 \
    --place "Москва, Россия" --confidence A --ref-date 2026-12-06 --output chart.json

  Тесты (из корня репозитория):
  uv run -q --no-project --python 3.11 --with pyswisseph --with tzdata --with pytest \
    --with jsonschema python -I -m pytest tests

Что считается: D1/D9/D10, панчанга (вара по восходу Солнца, титхи, йога, карана),
Вимшоттари на --ref-date, транзиты на --ref-date 12:00 UTC, йоги и доши по
детерминированным правилам (Whole Sign, аспекты Парашары), Бхинна- и Сарваштакаварга
(таблицы BPHS). Шадбала НЕ считается и не выводится: её можно брать только из
верифицированного внешнего экспорта.
"""

import argparse
import json
from datetime import date, datetime, timedelta, timezone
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
SIGN_SYMBOLS = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"]
SIGN_LORDS = [
    "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
    "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
]
# Предложный падеж с предлогом: «в Раке», «во Льве».
SIGN_RU_LOC = [
    "в Овне", "в Тельце", "в Близнецах", "в Раке", "во Льве", "в Деве",
    "в Весах", "в Скорпионе", "в Стрельце", "в Козероге", "в Водолее", "в Рыбах",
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

MOVABLE_KARANAS = ["Бава", "Балава", "Каулава", "Тайтила", "Гараджа", "Ваниджа", "Вишти (Бхадра)"]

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
# Родительный падеж: «подпериод Меркурия», «Махадаши Венеры».
PLANET_RU_GEN = {
    "Sun": "Солнца", "Moon": "Луны", "Mars": "Марса", "Mercury": "Меркурия",
    "Jupiter": "Юпитера", "Venus": "Венеры", "Saturn": "Сатурна", "Rahu": "Раху", "Ketu": "Кету",
}
SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]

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
# Орбы сожжения (BPHS / Сурья-сиддханта); у ретроградных Меркурия и Венеры они меньше.
COMBUST_ORBS = {"Moon": 12.0, "Mars": 17.0, "Mercury": 14.0, "Jupiter": 11.0, "Venus": 10.0, "Saturn": 15.0}
COMBUST_ORBS_RETRO = {"Mercury": 12.0, "Venus": 8.0}

# Особые аспекты Парашары (дом от планеты); 7-й есть у всех семи грах. Раху/Кету здесь без аспектов.
SPECIAL_ASPECTS = {"Mars": [4, 8], "Jupiter": [5, 9], "Saturn": [3, 10]}
KENDRA = {1, 4, 7, 10}
TRIKONA = {1, 5, 9}

# Бхиннаштакаварга по BPHS: планета -> вкладчик -> дома (от вкладчика), где ставится бинду.
BAV_TABLE = {
    "Sun": {
        "Sun": [1, 2, 4, 7, 8, 9, 10, 11], "Moon": [3, 6, 10, 11], "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [3, 5, 6, 9, 10, 11, 12], "Jupiter": [5, 6, 9, 11], "Venus": [6, 7, 12],
        "Saturn": [1, 2, 4, 7, 8, 9, 10, 11], "Lagna": [3, 4, 6, 10, 11, 12],
    },
    "Moon": {
        "Sun": [3, 6, 7, 8, 10, 11], "Moon": [1, 3, 6, 7, 10, 11], "Mars": [2, 3, 5, 6, 9, 10, 11],
        "Mercury": [1, 3, 4, 5, 7, 8, 10, 11], "Jupiter": [1, 4, 7, 8, 10, 11, 12],
        "Venus": [3, 4, 5, 7, 9, 10, 11], "Saturn": [3, 5, 6, 11], "Lagna": [3, 6, 10, 11],
    },
    "Mars": {
        "Sun": [3, 5, 6, 10, 11], "Moon": [3, 6, 11], "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [3, 5, 6, 11], "Jupiter": [6, 10, 11, 12], "Venus": [6, 8, 11, 12],
        "Saturn": [1, 4, 7, 8, 9, 10, 11], "Lagna": [1, 3, 6, 10, 11],
    },
    "Mercury": {
        "Sun": [5, 6, 9, 11, 12], "Moon": [2, 4, 6, 8, 10, 11], "Mars": [1, 2, 4, 7, 8, 9, 10, 11],
        "Mercury": [1, 3, 5, 6, 9, 10, 11, 12], "Jupiter": [6, 8, 11, 12],
        "Venus": [1, 2, 3, 4, 5, 8, 9, 11], "Saturn": [1, 2, 4, 7, 8, 9, 10, 11],
        "Lagna": [1, 2, 4, 6, 8, 10, 11],
    },
    "Jupiter": {
        "Sun": [1, 2, 3, 4, 7, 8, 9, 10, 11], "Moon": [2, 5, 7, 9, 11], "Mars": [1, 2, 4, 7, 8, 10, 11],
        "Mercury": [1, 2, 4, 5, 6, 9, 10, 11], "Jupiter": [1, 2, 3, 4, 7, 8, 10, 11],
        "Venus": [2, 5, 6, 9, 10, 11], "Saturn": [3, 5, 6, 12], "Lagna": [1, 2, 4, 5, 6, 7, 9, 10, 11],
    },
    "Venus": {
        "Sun": [8, 11, 12], "Moon": [1, 2, 3, 4, 5, 8, 9, 11, 12], "Mars": [3, 5, 6, 9, 11, 12],
        "Mercury": [3, 5, 6, 9, 11], "Jupiter": [5, 8, 9, 10, 11], "Venus": [1, 2, 3, 4, 5, 8, 9, 10, 11],
        "Saturn": [3, 4, 5, 8, 9, 10, 11], "Lagna": [1, 2, 3, 4, 5, 8, 9, 11],
    },
    "Saturn": {
        "Sun": [1, 2, 4, 7, 8, 10, 11], "Moon": [3, 6, 11], "Mars": [3, 5, 6, 10, 11, 12],
        "Mercury": [6, 8, 9, 10, 11, 12], "Jupiter": [5, 6, 11, 12], "Venus": [6, 11, 12],
        "Saturn": [3, 5, 6, 11], "Lagna": [1, 3, 4, 6, 10, 11],
    },
}
BAV_EXPECTED_TOTALS = {"Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54, "Jupiter": 56, "Venus": 52, "Saturn": 39}
SAV_EXPECTED_TOTAL = 337


def _check_bav_table() -> None:
    for planet, expected in BAV_EXPECTED_TOTALS.items():
        got = sum(len(h) for h in BAV_TABLE[planet].values())
        if got != expected:
            raise ValueError(f"Таблица BAV {planet}: {got} бинду вместо {expected}")
    if sum(BAV_EXPECTED_TOTALS.values()) != SAV_EXPECTED_TOTAL:
        raise ValueError("Сумма BAV не равна 337")


_check_bav_table()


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


def house_from(ref_sign: int, sign: int) -> int:
    return ((sign - ref_sign) % 12) + 1


def sign_at(ref_sign: int, house: int) -> int:
    return ((ref_sign - 1 + house - 1) % 12) + 1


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


def karana_name(sun_lon: float, moon_lon: float) -> str:
    k = int(((moon_lon - sun_lon) % 360.0) // 6.0)
    if k == 0:
        return "Кимстугхна"
    if k == 57:
        return "Шакуни"
    if k == 58:
        return "Чатушпада"
    if k == 59:
        return "Нага"
    return MOVABLE_KARANAS[(k - 1) % 7]


def is_combust(code: str, lon: float, sun_lon: float, retrograde: bool) -> bool:
    orb = (COMBUST_ORBS_RETRO if retrograde else {}).get(code, COMBUST_ORBS.get(code))
    return orb is not None and angular_diff(lon, sun_lon) <= orb


def parse_ref_date(value) -> date:
    if value is None:
        return datetime.now(timezone.utc).date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value), "%Y-%m-%d").date()


def to_jd(dt_utc: datetime) -> float:
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day,
                      dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0)


def jd_to_utc(jd: float) -> datetime:
    y, m, d, h = swe.revjul(jd)
    return datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)


def sunrise_local(local_dt: datetime, lat: float, lon: float) -> datetime | None:
    """Восход на гражданскую дату рождения: центр диска, без рефракции (swe.BIT_HINDU_RISING)."""
    midnight = local_dt.replace(hour=0, minute=0, second=0, microsecond=0)
    res, tret = swe.rise_trans(to_jd(midnight.astimezone(timezone.utc)), swe.SUN,
                               swe.CALC_RISE | swe.BIT_HINDU_RISING, (lon, lat, 0.0))
    if res != 0:
        return None  # полярный день/ночь: восхода в эти сутки нет
    rise = jd_to_utc(tret[0]).astimezone(local_dt.tzinfo)
    return rise if rise.date() == local_dt.date() else None


def build_vimshottari(moon_lon: float, birth_dt_utc: datetime, ref: date) -> dict:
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

    now = datetime(ref.year, ref.month, ref.day, 12, tzinfo=timezone.utc)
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
                    "theme": f"Период {PLANET_RU_GEN[m_lord]} — подпериод {PLANET_RU_GEN[a_lord]}",
                })

    cycle = [{
        "lord": lord,
        "lord_ru": PLANET_RU_BY_CODE[lord],
        "years": next(y for l, y in DASHA_SEQUENCE if l == lord),
        "start_year": start.year,
        "end_year": end.year,
        "is_current": lord == cur_maha[0] and start == cur_maha[1],
    } for lord, start, end, _ in mahas]

    return {
        "birth_balance": {
            "lord": first_lord,
            "lord_ru": PLANET_RU_BY_CODE[first_lord],
            "remaining_years": round(remaining_years, 2),
            "description": f"Остаток стартовой Махадаши {PLANET_RU_GEN[first_lord]} при рождении: {remaining_years:.2f} г.",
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
        "mahadasha_cycle": cycle,
    }


# ---------------------------------------------------------------------------
# Йоги, доши, аштакаварга. Работают на простом словаре знаков {код: знак 1..12},
# чтобы правила можно было проверить и на синтетических картах.
# ---------------------------------------------------------------------------

def ru(code: str) -> str:
    return PLANET_RU_BY_CODE[code]


def aspected_signs(code: str, sign: int) -> set[int]:
    if code not in SEVEN:
        return set()
    return {sign_at(sign, h) for h in [7] + SPECIAL_ASPECTS.get(code, [])}


def aspects(a: str, b: str, signs: dict) -> bool:
    return signs[b] in aspected_signs(a, signs[a])


def association(a: str, b: str, signs: dict) -> str | None:
    """Связь двух грах: 'conjunction' | 'exchange' | 'mutual_aspect' | None."""
    if signs[a] == signs[b]:
        return "conjunction"
    if SIGN_LORDS[signs[a] - 1] == b and SIGN_LORDS[signs[b] - 1] == a:
        return "exchange"
    if aspects(a, b, signs) and aspects(b, a, signs):
        return "mutual_aspect"
    return None


def describe_association(kind: str, a: str, b: str, signs: dict) -> str:
    if kind == "conjunction":
        return f"{ru(a)} и {ru(b)} в соединении {SIGN_RU_LOC[signs[a] - 1]}"
    if kind == "exchange":
        return f"{ru(a)} ({SIGN_RU[signs[a] - 1]}) и {ru(b)} ({SIGN_RU[signs[b] - 1]}) обмениваются знаками"
    return f"{ru(a)} ({SIGN_RU[signs[a] - 1]}) и {ru(b)} ({SIGN_RU[signs[b] - 1]}) во взаимном аспекте"


def weaken(strength: str) -> str:
    return {"strong": "moderate", "moderate": "subtle"}.get(strength, strength)


def lords_of(lagna_sign: int, houses) -> dict:
    """{планета: [дома]} для заданных домов от Лагны."""
    out: dict = {}
    for h in houses:
        out.setdefault(SIGN_LORDS[sign_at(lagna_sign, h) - 1], []).append(h)
    return out


def detect_yogas(signs: dict, lagna_sign: int | None,
                 combust: dict | None = None, longitudes: dict | None = None) -> list[dict]:
    """Детерминированный поиск йог. lagna_sign=None (уровень C) — йоги от Лагны пропускаются."""
    combust = combust or {}
    longitudes = longitudes or {}
    dign = {c: compute_dignity(c, signs[c]) for c in SEVEN}
    moon = signs["Moon"]
    yogas = []

    def add(name, category, strength, planets, summary):
        yogas.append({"name": name, "category": category, "strength": strength,
                      "planets": [ru(p) for p in planets], "summary": summary})

    # Панча Махапуруша: своя/экзальтация И кендра от Лагны.
    if lagna_sign is not None:
        for code, name in [("Mars", "Ручака-йога"), ("Mercury", "Бхадра-йога"), ("Jupiter", "Хамса-йога"),
                           ("Venus", "Малавья-йога"), ("Saturn", "Шаша-йога")]:
            h = house_from(lagna_sign, signs[code])
            if dign[code] in ("own_sign", "exalted") and h in KENDRA:
                state = "экзальтации" if dign[code] == "exalted" else "своём знаке"
                summary = f"{ru(code)} в {state} ({SIGN_RU[signs[code] - 1]}) в {h}-м доме от Лагны (кендра)"
                strength = "strong"
                if combust.get(code):
                    strength = "moderate"
                    summary += "; планета сожжена Солнцем, сила йоги снижена"
                add(name, "pancha_mahapurusha", strength, [code], summary)

    # Гаджа-Кесари: Юпитер в кендре от Луны.
    hj = house_from(moon, signs["Jupiter"])
    if hj in KENDRA:
        strength = "strong" if dign["Jupiter"] in ("own_sign", "exalted") else "moderate"
        if dign["Jupiter"] == "debilitated" or combust.get("Jupiter"):
            strength = "subtle"
        add("Гаджа-Кесари-йога", "lunar", strength, ["Jupiter", "Moon"],
            f"Юпитер в {hj}-м доме от Луны (кендра)")

    # Будха-Адитья: Солнце и Меркурий в одном знаке.
    # Правило силы: при разнице меньше 5° Меркурий глубоко сожжён -> subtle, иначе moderate
    # (strong не ставим: Меркурий никогда не отходит от Солнца дальше ~28°, соединение рядовое).
    if signs["Sun"] == signs["Mercury"]:
        sep = angular_diff(longitudes["Sun"], longitudes["Mercury"]) if longitudes else None
        deep = sep is not None and sep < 5.0
        summary = f"Солнце и Меркурий {SIGN_RU_LOC[signs['Sun'] - 1]}"
        if sep is not None:
            summary += f", расхождение {sep:.1f}°"
        if deep:
            summary += " (меньше 5°: Меркурий глубоко сожжён)"
        add("Будха-Адитья-йога", "solar", "subtle" if deep else "moderate", ["Sun", "Mercury"], summary)

    # Чандра-Мангала и Гуру-Мангала: соединение или взаимный аспект.
    for other, name in [("Moon", "Чандра-Мангала-йога"), ("Jupiter", "Гуру-Мангала-йога")]:
        kind = association("Mars", other, signs)
        if kind in ("conjunction", "mutual_aspect"):
            strength = "strong" if kind == "conjunction" else "moderate"
            note = ""
            if "debilitated" in (dign["Mars"], dign[other]):
                strength = weaken(strength)
                note = "; одна из планет в падении, сила снижена"
            add(name, "other", strength, ["Mars", other], describe_association(kind, "Mars", other, signs) + note)

    # Сунапха / Анапха / Дурудхара / Кемадрума (от Луны; без Солнца, Раху, Кету).
    around = [c for c in SEVEN if c not in ("Sun", "Moon")]
    second = [c for c in around if signs[c] == sign_at(moon, 2)]
    twelfth = [c for c in around if signs[c] == sign_at(moon, 12)]
    names = lambda cs: ", ".join(ru(c) for c in cs)  # noqa: E731
    if second and twelfth:
        add("Дурудхара-йога", "lunar", "moderate", second + twelfth + ["Moon"],
            f"Во 2-м от Луны: {names(second)}; в 12-м от Луны: {names(twelfth)}")
    elif second:
        add("Сунапха-йога", "lunar", "moderate", second + ["Moon"], f"Во 2-м от Луны: {names(second)}")
    elif twelfth:
        add("Анапха-йога", "lunar", "moderate", twelfth + ["Moon"], f"В 12-м от Луны: {names(twelfth)}")
    else:
        cancel = [c for c in SEVEN if c != "Moon" and house_from(moon, signs[c]) in KENDRA]
        refs = "Луны"
        if lagna_sign is not None:
            cancel += [c for c in SEVEN if house_from(lagna_sign, signs[c]) in KENDRA and c not in cancel]
            refs = "Лагны или Луны"
        summary = "Во 2-м и 12-м от Луны нет планет (без Солнца и узлов)"
        if cancel:
            summary += f"; отменяется: {names(cancel)} в кендре от {refs}"
        add("Кемадрума-йога", "challenging", "cancelled" if cancel else "moderate", ["Moon"], summary)

    # Веси / Васи / Убхаячари (от Солнца; без Луны, Раху, Кету).
    around_sun = [c for c in SEVEN if c not in ("Sun", "Moon")]
    s2 = [c for c in around_sun if signs[c] == sign_at(signs["Sun"], 2)]
    s12 = [c for c in around_sun if signs[c] == sign_at(signs["Sun"], 12)]
    if s2 and s12:
        add("Убхаячари-йога", "solar", "moderate", s2 + s12 + ["Sun"],
            f"Во 2-м от Солнца: {names(s2)}; в 12-м от Солнца: {names(s12)}")
    elif s2:
        add("Веси-йога", "solar", "moderate", s2 + ["Sun"], f"Во 2-м от Солнца: {names(s2)}")
    elif s12:
        add("Васи-йога", "solar", "moderate", s12 + ["Sun"], f"В 12-м от Солнца: {names(s12)}")

    # Парివартана: обмен знаками любых двух из семи грах.
    for i, a in enumerate(SEVEN):
        for b in SEVEN[i + 1:]:
            if association(a, b, signs) == "exchange":
                add("Паривартана-йога", "other", "moderate", [a, b], describe_association("exchange", a, b, signs))

    if lagna_sign is not None:
        kendra_l = lords_of(lagna_sign, [1, 4, 7, 10])
        trikona_l = lords_of(lagna_sign, [1, 5, 9])

        def hs(code, table):
            return ", ".join(str(h) for h in table[code])

        # Йогакарака: одна планета управляет кендрой (4/7/10) и триконой (5/9).
        for code in SEVEN:
            ks = [h for h in (4, 7, 10) if SIGN_LORDS[sign_at(lagna_sign, h) - 1] == code]
            ts = [h for h in (5, 9) if SIGN_LORDS[sign_at(lagna_sign, h) - 1] == code]
            if ks and ts:
                add("Йогакарака", "raja", "moderate" if dign[code] == "debilitated" else "strong", [code],
                    f"{ru(code)} управляет кендрой ({', '.join(map(str, ks))}) и триконой "
                    f"({', '.join(map(str, ts))}) от Лагны")

        # Раджа-йога: управитель кендры + управитель триконы (разные планеты).
        seen = set()
        for k in kendra_l:
            for t in trikona_l:
                pair = frozenset((k, t))
                if k == t or pair in seen:
                    continue
                seen.add(pair)
                kind = association(k, t, signs)
                if not kind:
                    continue
                strength = "moderate" if kind == "mutual_aspect" else "strong"
                if any(dign[c] == "debilitated" or combust.get(c) for c in (k, t)):
                    strength = weaken(strength)
                add("Раджа-йога", "raja", strength, [k, t],
                    f"{ru(k)} (управитель {hs(k, kendra_l)}) и {ru(t)} (управитель {hs(t, trikona_l)}): "
                    + describe_association(kind, k, t, signs))

        # Дхана-йога: связь управителей 2, 5, 9, 11.
        dhana_l = lords_of(lagna_sign, [2, 5, 9, 11])
        codes = list(dhana_l)
        for i, a in enumerate(codes):
            for b in codes[i + 1:]:
                kind = association(a, b, signs)
                if kind:
                    add("Дхана-йога", "dhana", "moderate" if kind == "mutual_aspect" else "strong", [a, b],
                        f"{ru(a)} (управитель {', '.join(map(str, dhana_l[a]))}) и {ru(b)} "
                        f"(управитель {', '.join(map(str, dhana_l[b]))}): " + describe_association(kind, a, b, signs))

        # Випарита Раджа-йога: управитель 6/8/12 в 6/8/12.
        for h, name in [(6, "Харша"), (8, "Сарала"), (12, "Вимала")]:
            lord = SIGN_LORDS[sign_at(lagna_sign, h) - 1]
            at = house_from(lagna_sign, signs[lord])
            if at in (6, 8, 12):
                add(f"Випарита Раджа-йога ({name})", "viparita", "moderate", [lord],
                    f"{ru(lord)}, управитель {h}-го дома, в {at}-м доме от Лагны")

    # Нича-бханга: классические условия; каждое условие названо в summary.
    for code in SEVEN:
        if dign[code] != "debilitated":
            continue
        deb = signs[code]
        dispositor = SIGN_LORDS[deb - 1]
        exalt_lord = SIGN_LORDS[EXALT_SIGN[code] - 1]
        exalted_here = next((c for c, s in EXALT_SIGN.items() if s == deb), None)
        fired, degenerate, involved = [], [], [code]

        def hit(bucket, who, text):
            bucket.append(text)
            if who not in involved:
                involved.append(who)

        def kendra_check(who, label):
            if lagna_sign is not None and house_from(lagna_sign, signs[who]) in KENDRA:
                hit(fired, who, f"{label} {ru(who)} в кендре от Лагны")
            elif house_from(moon, signs[who]) in KENDRA:
                if who == "Moon":
                    hit(degenerate, who, f"{label} {ru(who)} в кендре от Луны — условие вырожденное: "
                                         f"это сама Луна, от себя она всегда в 1-м доме")
                else:
                    hit(fired, who, f"{label} {ru(who)} в кендре от Луны")

        # Одна планета в нескольких ролях (Меркурий — и диспозитор, и экзальтирующий в Деве) —
        # это один факт, а не два условия.
        roles = {}
        for who, label in ((dispositor, "диспозитор"), (exalt_lord, "управитель знака экзальтации"),
                           (exalted_here, f"экзальтирующий {SIGN_RU_LOC[deb - 1]}")):
            if who:
                roles.setdefault(who, []).append(label)
        for who, labels in roles.items():
            label = " и ".join(labels)
            if who == code:
                hit(degenerate, who, f"{label} — сам {ru(code)}: условие вырожденное, не считается")
            else:
                kendra_check(who, label)
        if aspects(dispositor, code, signs):
            hit(fired, dispositor, f"диспозитор {ru(dispositor)} аспектирует {ru(code)}")
        if association(code, dispositor, signs) == "exchange":
            hit(fired, dispositor, f"{ru(code)} обменивается знаками с диспозитором {ru(dispositor)}")
        if not fired and not degenerate:
            continue
        # Вырожденное условие не считается: только оно -> subtle.
        strength = "strong" if len(fired) >= 2 else "moderate" if fired else "subtle"
        add("Нича-бханга Раджа-йога", "neecha_bhanga", strength, involved,
            f"{ru(code)} в падении {SIGN_RU_LOC[deb - 1]}; " + "; ".join(fired + degenerate))

    return yogas


def detect_doshas(signs: dict, longitudes: dict, lagna_sign: int | None, transits: dict) -> list[dict]:
    doshas = []
    status_ru = {"present": "Присутствует", "cancelled": "Отменена", "absent": "Отсутствует"}
    kuja_houses = {1, 2, 4, 7, 8, 12}
    mars = signs["Mars"]

    # Куджа-доша: от Лагны (для уровня C — от Луны), с пояснением от Луны и Венеры.
    ref_sign, ref_label = (lagna_sign, "Лагны") if lagna_sign is not None else (signs["Moon"], "Луны")
    h = house_from(ref_sign, mars)
    parts = [f"Марс в {h}-м доме от {ref_label}"]
    if lagna_sign is None:
        parts.append("время рождения неизвестно (уровень C), отсчёт от Луны")
    for who, label in [("Moon", "Луны"), ("Venus", "Венеры")]:
        if lagna_sign is not None or who != "Moon":
            hh = house_from(signs[who], mars)
            parts.append(f"от {label}: {hh}-й ({'входит' if hh in kuja_houses else 'не входит'} в 1, 2, 4, 7, 8, 12)")
    if h not in kuja_houses:
        status = "absent"
    elif compute_dignity("Mars", mars) in ("own_sign", "exalted"):
        status = "cancelled"
        parts.append(f"отмена: Марс в {'экзальтации' if mars == 10 else 'своём знаке'} ({SIGN_RU[mars - 1]})")
    else:
        status = "present"
    doshas.append({"name": "Куджа-доша (Мангала-доша)", "status": status, "status_ru": status_ru[status],
                   "note": "; ".join(parts) + "."})

    # Кала-Сарпа: все семь грах по одну сторону оси Раху–Кету.
    rahu = longitudes["Rahu"]
    sides = {((longitudes[c] - rahu) % 360.0) < 180.0 for c in SEVEN}
    if len(sides) == 1:
        status, note = "present", "Все семь грах находятся по одну сторону оси Раху–Кету."
    else:
        status, note = "absent", "Грахи расположены по обе стороны оси Раху–Кету."
    doshas.append({"name": "Кала-Сарпа-доша", "status": status, "status_ru": status_ru[status], "note": note})

    # Саде-Сати: по транзиту Сатурна на дату отсчёта.
    phase = transits["sade_sati_status"]
    hm = transits["saturn_house_from_moon"]
    if phase in ("rising_12", "peak_1", "setting_2"):
        status = "present"
        note = f"На {transits['reference_date']} Сатурн в {hm}-м от натальной Луны (фаза {phase})."
    else:
        status = "absent"
        note = f"На {transits['reference_date']} Сатурн в {hm}-м от натальной Луны"
        note += {"dhaiya_4": " — дхайя (4-й), не Саде-Сати.", "dhaiya_8": " — дхайя, аштама-Шани (8-й), не Саде-Сати.",
                 "kantaka": " — кантака-Шани, не Саде-Сати."}.get(phase, ".")
    doshas.append({"name": "Саде-Сати", "status": status, "status_ru": status_ru[status], "note": note})
    return doshas


def compute_ashtakavarga(signs: dict, lagna_sign: int) -> dict:
    pos = dict(signs, Lagna=lagna_sign)
    bav = {}
    for planet, table in BAV_TABLE.items():
        bindus = [0] * 12
        for contributor, houses in table.items():
            for h in houses:
                bindus[sign_at(pos[contributor], h) - 1] += 1
        if sum(bindus) != BAV_EXPECTED_TOTALS[planet]:
            raise ValueError(f"BAV {planet}: {sum(bindus)} бинду вместо {BAV_EXPECTED_TOTALS[planet]}")
        bav[planet] = {"code_ru": ru(planet), "bindus": bindus, "total": sum(bindus)}
    sav = [sum(bav[p]["bindus"][i] for p in bav) for i in range(12)]
    if sum(sav) != SAV_EXPECTED_TOTAL:
        raise ValueError(f"SAV: {sum(sav)} вместо {SAV_EXPECTED_TOTAL}")
    return {
        "total": sum(sav),
        "sarvashtakavarga": [{
            "sign_num": i + 1, "sign_ru": SIGN_RU[i], "symbol": SIGN_SYMBOLS[i],
            "house": house_from(lagna_sign, i + 1), "bindus": sav[i],
        } for i in range(12)],
        "bhinnashtakavarga": bav,
        "method": "Парашара (BPHS), Лагна как вкладчик; бинду по знакам 1..12 (Овен..Рыбы)",
    }


def compute_transits(ref: date, moon_sign: int, lagna_sign: int | None) -> dict:
    jd = swe.julday(ref.year, ref.month, ref.day, 12.0)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    pos = {}
    for code, swe_id in [("Saturn", swe.SATURN), ("Jupiter", swe.JUPITER), ("Rahu", swe.TRUE_NODE)]:
        xx, _ = swe.calc_ut(jd, swe_id, flags)
        pos[code] = (xx[0] % 360.0, xx[3] < 0)
    sat_sign = int(pos["Saturn"][0] // 30) + 1
    jup_sign = int(pos["Jupiter"][0] // 30) + 1
    rahu_sign = int(pos["Rahu"][0] // 30) + 1
    ketu_sign = sign_at(rahu_sign, 7)
    sat_m = house_from(moon_sign, sat_sign)
    phase = {12: "rising_12", 1: "peak_1", 2: "setting_2", 4: "dhaiya_4", 8: "dhaiya_8",
             7: "kantaka", 10: "kantaka"}.get(sat_m, "none")
    jup_m = house_from(moon_sign, jup_sign)
    sat_r = " (ретроградный)" if pos["Saturn"][1] else ""
    jup_r = " (ретроградный)" if pos["Jupiter"][1] else ""
    return {
        "reference_date": ref.isoformat(),
        "saturn_sign_num": sat_sign,
        "saturn_sign_ru": SIGN_RU[sat_sign - 1],
        "saturn_degree": round(pos["Saturn"][0] % 30, 2),
        "saturn_retrograde": pos["Saturn"][1],
        "saturn_house_from_moon": sat_m,
        "saturn_house_from_lagna": None if lagna_sign is None else house_from(lagna_sign, sat_sign),
        "sade_sati_status": phase,
        "jupiter_sign_num": jup_sign,
        "jupiter_sign_ru": SIGN_RU[jup_sign - 1],
        "jupiter_degree": round(pos["Jupiter"][0] % 30, 2),
        "jupiter_retrograde": pos["Jupiter"][1],
        "jupiter_house_from_moon": jup_m,
        "jupiter_house_from_lagna": None if lagna_sign is None else house_from(lagna_sign, jup_sign),
        "rahu_sign_ru": SIGN_RU[rahu_sign - 1],
        "ketu_sign_ru": SIGN_RU[ketu_sign - 1],
        "rahu_ketu_axis": f"{SIGN_RU[rahu_sign - 1]} / {SIGN_RU[ketu_sign - 1]}",
        "notes": (f"На {ref.isoformat()} (12:00 UTC, Лахири): Сатурн{sat_r} {SIGN_RU_LOC[sat_sign - 1]}, "
                  f"{sat_m}-й от натальной Луны; Юпитер{jup_r} {SIGN_RU_LOC[jup_sign - 1]}, "
                  f"{jup_m}-й от Луны; Раху {SIGN_RU_LOC[rahu_sign - 1]}, Кету {SIGN_RU_LOC[ketu_sign - 1]}."),
    }


def calculate_chart(args: argparse.Namespace) -> dict:
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    conf = args.confidence
    ref = parse_ref_date(getattr(args, "ref_date", None))

    time_str = args.time or "12:00"
    local_dt = datetime.strptime(f"{args.date} {time_str}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(args.tz))
    utc_dt = local_dt.astimezone(timezone.utc)
    jd_ut = to_jd(utc_dt)

    ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)
    _, ascmc = swe.houses(jd_ut, args.lat, args.lon, b"W")
    lagna_lon = (ascmc[0] - ayanamsa_val) % 360.0
    lagna_sign = int(lagna_lon // 30.0) + 1
    lagna_deg = lagna_lon % 30.0
    lagna_nak, lagna_pada, _ = get_nakshatra(lagna_lon)
    d9_lagna = get_d9_sign(lagna_lon)
    d10_lagna = get_d10_sign(lagna_lon)

    planets_out = []
    lons = {}
    for code, code_ru, short_ru, swe_id in PLANET_META:
        xx, _ = swe.calc_ut(jd_ut, swe_id, flags)
        lons[code] = (xx[0] % 360.0, xx[3])
    lons["Ketu"] = ((lons["Rahu"][0] + 180.0) % 360.0, lons["Rahu"][1])
    sun_lon = lons["Sun"][0]
    moon_lon = lons["Moon"][0]

    short = {c: s for c, _, s, _ in PLANET_META} | {"Ketu": "Ке"}
    for code in SEVEN + ["Rahu", "Ketu"]:
        lon, speed = lons[code]
        sign_num = int(lon // 30.0) + 1
        deg = lon % 30.0
        nak, pada, nak_lord = get_nakshatra(lon)
        d9_sign = get_d9_sign(lon)
        retro = True if code in ("Rahu", "Ketu") else (speed < 0)
        planets_out.append({
            "code": code,
            "code_ru": ru(code),
            "short_ru": short[code],
            "sign_num": sign_num,
            "sign_ru": SIGN_RU[sign_num - 1],
            "degree": round(deg, 4),
            "degree_formatted": fmt_deg(deg),
            "full_longitude": round(lon, 4),
            "house": None if conf == "C" else house_from(lagna_sign, sign_num),
            "nakshatra": nak,
            "pada": pada,
            "nakshatra_lord": ru(nak_lord),
            "retrograde": retro,
            "combust": is_combust(code, lon, sun_lon, retro),
            "dignity": compute_dignity(code, sign_num),
            "vargottama": sign_num == d9_sign,
            "d9_sign_num": d9_sign,
            "d9_sign_ru": SIGN_RU[d9_sign - 1],
            "d10_sign_num": get_d10_sign(lon),
            "chara_karaka": None,
        })

    seven = [p for p in planets_out if p["code"] in SEVEN]
    for idx, p in enumerate(sorted(seven, key=lambda x: x["degree"], reverse=True)):
        p["chara_karaka"] = ["AK", "AmK", "BK", "MK", "PK", "GK", "DK"][idx]

    diff_moon_sun = (moon_lon - sun_lon) % 360.0
    tithi_idx = int(diff_moon_sun // 12.0)
    paksha = "Шукла" if tithi_idx < 15 else "Кришна"
    yoga_idx = int(((sun_lon + moon_lon) % 360.0) * 27.0 / 360.0) % 27
    m_nak, m_pada, m_lord = get_nakshatra(moon_lon)

    # Вара: ведические сутки начинаются с восхода Солнца в месте рождения.
    civil_wd = local_dt.weekday()
    rise = sunrise_local(local_dt, args.lat, args.lon)
    vara_note = None
    if conf == "C":
        vara_wd = civil_wd
        vara_note = "Время рождения неизвестно (уровень C): вара указана по гражданскому дню недели, без учёта восхода."
    elif rise is None:
        vara_wd = civil_wd
        vara_note = "Восход Солнца в эту дату в месте рождения не найден (полярный день/ночь): вара по гражданскому дню."
    elif local_dt < rise:
        vara_wd = (civil_wd - 1) % 7
        vara_note = (f"Рождение до восхода Солнца ({rise:%H:%M} местного времени): по ведическому счёту ещё "
                     f"продолжаются сутки предыдущего дня, поэтому вара — {VARA_RU[vara_wd]}, "
                     f"а не гражданский {VARA_RU[civil_wd]}.")
    else:
        vara_wd = civil_wd

    panchanga = {
        "vara": VARA_RU[vara_wd],
        "tithi": f"{paksha} {TITHI_NAMES[tithi_idx]}",
        "nakshatra": m_nak,
        "pada": m_pada,
        "nakshatra_lord": ru(m_lord),
        "yoga": YOGA_NAMES[yoga_idx],
        "karana": karana_name(sun_lon, moon_lon),
        "sunrise_local": None if rise is None else rise.strftime("%H:%M"),
        "sunrise_method": "swe.rise_trans, центр диска без рефракции (BIT_HINDU_RISING)",
    }
    if vara_note:
        panchanga["vara_note"] = vara_note

    off = local_dt.strftime("%z")
    natal_lagna = None if conf == "C" else lagna_sign
    signs = {c: int(lons[c][0] // 30) + 1 for c in SEVEN + ["Rahu", "Ketu"]}
    longitudes = {c: lons[c][0] for c in lons}
    combust = {p["code"]: p["combust"] for p in planets_out}
    transits = compute_transits(ref, signs["Moon"], natal_lagna)

    chart = {
        "meta": {
            "ayanamsa": "Lahiri",
            "ayanamsa_value_deg": round(ayanamsa_val, 4),
            "house_system": "WholeSign",
            "node_type": "True",
            "source": "swisseph",
            "calculated_at": datetime.now(timezone.utc).isoformat(),
            "reference_date": ref.isoformat(),
        },
        "subject": {
            "id": getattr(args, "id", None),
            "name": args.name,
            "gender": args.gender,
            "birth_date": args.date,
            "birth_time": None if conf == "C" else args.time,
            "time_confidence": conf,
            "birth_place": args.place,
            "latitude": args.lat,
            "longitude": args.lon,
            "utc_offset": f"{off[:3]}:{off[3:]}",
            "current_city": getattr(args, "current_city", None),
        },
        "panchanga": panchanga,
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
        "yogas": detect_yogas(signs, natal_lagna, combust, longitudes),
        "vimshottari_dasha": build_vimshottari(moon_lon, utc_dt, ref),
        "transits": transits,
        "doshas": detect_doshas(signs, longitudes, natal_lagna, transits),
    }
    if chart["subject"]["id"] is None:
        del chart["subject"]["id"]  # схема: id — строка, null не допускается
    if natal_lagna is not None:
        chart["ashtakavarga"] = compute_ashtakavarga(signs, lagna_sign)
    else:
        chart["lagna"].update(d9_lagna_sign_num=None, d9_lagna_sign_ru=None, d10_lagna_sign_num=None,
                              note="Лагна на условное время (по умолчанию 12:00), не использовать (уровень C): время рождения неизвестно.")
        chart["vimshottari_dasha"]["uncertainty"] = day_dasha_uncertainty(local_dt, ref, flags)
    return chart


def day_dasha_uncertainty(local_dt: datetime, ref: date, flags: int) -> dict:
    """Уровень C: Луна за сутки проходит ~13°, поэтому даша считается для каждого часа дня."""
    day0 = local_dt.replace(hour=0, minute=0)
    moments = [day0 + timedelta(hours=h) for h in range(24)] + [day0.replace(hour=23, minute=59)]
    naks, moon_signs, periods = [], [], []
    for m in moments:
        utc = m.astimezone(timezone.utc)
        moon_lon = swe.calc_ut(to_jd(utc), swe.MOON, flags)[0][0] % 360.0
        v = build_vimshottari(moon_lon, utc, ref)
        for bucket, item in ((naks, get_nakshatra(moon_lon)[0]), (moon_signs, SIGN_RU[int(moon_lon // 30)]),
                             (periods, f"{v['current_mahadasha']['lord_ru']} / {v['current_antardasha']['lord_ru']}")):
            if item not in bucket:
                bucket.append(item)
    changes = len(naks) > 1 or len(moon_signs) > 1
    return {
        "moon_changes_sign": len(moon_signs) > 1,
        "moon_changes_nakshatra": len(naks) > 1,
        "moon_signs": moon_signs,
        "moon_nakshatras": naks,
        "possible_periods": periods,
        "note": (f"Время рождения неизвестно (уровень C): даты даш даны для условного времени (по умолчанию 12:00) и не точны. "
                 f"За сутки рождения возможны периоды на {ref.isoformat()}: {', '.join(periods)}."
                 + (" Луна меняет знак или накшатру в этот день — даши для прогноза не использовать."
                    if changes else "")),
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
    parser.add_argument("--ref-date", default=None,
                        help="Дата отсчёта для текущей даши и транзитов, YYYY-MM-DD (по умолчанию сегодня, UTC)")
    parser.add_argument("--current-city", default=None, help="Текущий город проживания (subject.current_city)")
    parser.add_argument("--id", default=None, help="Идентификатор клиента (subject.id)")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    chart = calculate_chart(args)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(chart, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Карта сохранена: {out}")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
