#!/usr/bin/env python3
"""
Jyotish Horoscope Skill — сверка присланной карты (Path B) с расчётом Swiss Ephemeris.

Пересчитывает карту по subject.birth_date / birth_time / latitude / longitude
через calculate_chart_swisseph.calculate_chart (Lahiri, Whole Sign) и сравнивает
лагну (знак, градус, D9), знаки/градусы/дома/D9 9 грахов, накшатру и паду Луны
и текущую Вимшоттари-дашу.

Запуск (Windows: pyswisseph собирается только под Python 3.11):
  uv run -q --no-project --python 3.11 --with pyswisseph --with tzdata python -I \
    scripts/verify_chart.py chart.json [--tz Europe/Moscow] [--ref-date 2026-12-06] [--json]

Коды выхода: 0 — совпадает (предупреждения допустимы), 1 — есть расхождения (FAIL),
2 — проверить нельзя (нет или испорчены данные, не хватает граха/лагны, не установлен pyswisseph).
"""

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SCRIPT_DIR = Path(__file__).resolve().parent
INSTALL_HINT = (
    "Не удалось импортировать pyswisseph. Запустите так:\n"
    "  uv run -q --no-project --python 3.11 --with pyswisseph --with tzdata "
    "python -I scripts/verify_chart.py <chart.json>"
)
VERDICT = {0: "СОВПАДАЕТ", 1: "ЕСТЬ РАСХОЖДЕНИЯ", 2: "НЕ ПРОВЕРЕНО"}
GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SIGN_RU = ["Овен", "Телец", "Близнецы", "Рак", "Лев", "Дева",
           "Весы", "Скорпион", "Стрелец", "Козерог", "Водолей", "Рыбы"]
RU = {"Sun": "Солнце", "Moon": "Луна", "Mars": "Марс", "Mercury": "Меркурий", "Jupiter": "Юпитер",
      "Venus": "Венера", "Saturn": "Сатурн", "Rahu": "Раху", "Ketu": "Кету"}
STATUS_RU = {"OK": "OK", "WARN": "ВНИМАНИЕ", "FAIL": "РАСХОЖДЕНИЕ", "SKIP": "ПРОПУЩЕНО"}
NAVAMSA = 10.0 / 3.0  # граница пады = граница навамши (3°20')
HARD = 3.0  # во сколько раз больше допуска расхождение градуса — уже не округление, а ошибка


class BadInput(ValueError):
    """Карту нельзя проверить: поле отсутствует или в неверном формате."""


def parse_offset(s):
    """«+03:00», «+0300», «+3», «UTC+03:00», «GMT-5:30» -> timezone; иначе None."""
    m = re.fullmatch(r"(?:UTC|GMT)?\s*([+-])(\d{1,2})(?::?(\d{2}))?", str(s or "").strip(), re.I)
    if not m or int(m[2]) > 14 or int(m[3] or 0) > 59:
        return None
    delta = timedelta(hours=int(m[2]), minutes=int(m[3] or 0))
    return timezone(delta if m[1] == "+" else -delta)


def sign_num_of(obj: dict, where: str) -> int:
    v = obj.get("sign_num")
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 12:
        raise BadInput(f"{where}.sign_num = {v!r}: ожидается целое число 1–12")
    return v


def degree_of(obj: dict, where: str) -> float:
    v = obj.get("degree", 0)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 30:
        raise BadInput(f"{where}.degree = {v!r}: ожидается число 0–30 (градус внутри знака)")
    return float(v)


def lon_of(sign_num, degree) -> float:
    return (int(sign_num) - 1) * 30.0 + float(degree)


def arc(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return 360.0 - d if d > 180.0 else d


def near_navamsa_edge(lon: float, tol: float) -> bool:
    x = lon % NAVAMSA
    return min(x, NAVAMSA - x) <= tol


def fmt(sign_num, degree) -> str:
    d = float(degree)
    return f"{SIGN_RU[int(sign_num) - 1]} {int(d):02d}°{int((d % 1) * 60):02d}'"


def in_period(period: dict, ref: str) -> bool:
    return bool(period) and period.get("start", "") <= ref < period.get("end", "")


def compute(calc, subject: dict, utc_dt: datetime, ref_date: str, confidence: str) -> dict:
    # Время передаётся уже в UTC: так работает и фиксированное смещение вроде "+03:00", и сдвиги ±N ч.
    args = argparse.Namespace(
        name=subject.get("name", ""), gender=subject.get("gender", "unspecified"),
        date=utc_dt.strftime("%Y-%m-%d"), time=utc_dt.strftime("%H:%M"), tz="UTC",
        lat=float(subject["latitude"]), lon=float(subject["longitude"]),
        place=subject.get("birth_place", ""), confidence=confidence, ref_date=ref_date,
    )
    return calc(args)


def moon_day_range(lo: float, hi: float, nak_of) -> tuple[float, set, set]:
    """Дуга Луны за сутки (lo -> hi по ходу) и знаки/накшатры, которые она проходит."""
    span = (hi - lo) % 360.0
    pts = [(lo + span * i / 100) % 360.0 for i in range(101)]
    return span, {int(p // 30) + 1 for p in pts}, {nak_of(p)[0] for p in pts}


def compare(sup: dict, comp: dict, tol: float, ref: str, day=None, nak_of=None) -> tuple[list, list]:
    """day = (lon Луны в 00:00, lon в 23:59) — только для уровня C. Возвращает (checks, missing)."""
    checks, missing = [], []

    def add(field, supplied, computed, status):
        checks.append({"field": field, "supplied": supplied, "computed": computed, "status": status})

    meta = sup.get("meta") or {}
    for key, want in (("ayanamsa", "Lahiri"), ("house_system", "WholeSign")):
        got = meta.get(key)
        add(f"meta.{key}", got, want, "OK" if got == want else "WARN")

    conf = (sup.get("subject") or {}).get("time_confidence", "A")
    timed = conf in ("A", "B")
    exact = conf == "A"
    sl, cl = sup.get("lagna") or {}, comp["lagna"]
    if not timed:
        add("Лагна", None, None, "SKIP")
    elif sl.get("sign_num") is None:
        add("Лагна", None, fmt(cl["sign_num"], cl["degree"]), "SKIP")
        missing.append("лагна (lagna.sign_num)")
    else:
        sn, sd = sign_num_of(sl, "lagna"), degree_of(sl, "lagna")
        add("Лагна: знак", SIGN_RU[sn - 1], cl["sign_ru"], "OK" if sn == cl["sign_num"] else "FAIL")
        d = arc(lon_of(sn, sd), lon_of(cl["sign_num"], cl["degree"]))
        # A: время точное, лагна (~1° за 4 мин) обязана совпасть; B: допускаем больше, но не бесконечно.
        hard = tol if exact else tol * HARD
        add("Лагна: градус", fmt(sn, sd), fmt(cl["sign_num"], cl["degree"]),
            "OK" if d <= tol else "FAIL" if d > hard else "WARN")
        if sl.get("d9_lagna_sign_num") is not None and cl.get("d9_lagna_sign_num"):
            ok = sl["d9_lagna_sign_num"] == cl["d9_lagna_sign_num"]
            edge = d <= tol and near_navamsa_edge(lon_of(cl["sign_num"], cl["degree"]), tol)
            add("Лагна D9", sl.get("d9_lagna_sign_ru") or sl["d9_lagna_sign_num"], cl["d9_lagna_sign_ru"],
                "OK" if ok else "FAIL" if exact and not edge else "WARN")

    planets = sup.get("planets") or []
    if not isinstance(planets, list) or not all(isinstance(p, dict) for p in planets):
        raise BadInput("planets: ожидается список объектов")
    sp = {p.get("code"): p for p in planets}
    cp = {p["code"]: p for p in comp["planets"]}
    for code in GRAHAS:
        s, c, name = sp.get(code), cp[code], RU[code]
        if not s:
            add(name, None, fmt(c["sign_num"], c["degree"]), "SKIP")
            missing.append(f"{name} ({code})")
            continue
        sn, sd = sign_num_of(s, f"planets[{code}]"), degree_of(s, f"planets[{code}]")
        slon = lon_of(sn, sd)
        if code == "Moon" and day:
            # Уровень C: Луна за сутки проходит ~13°; всё вне суточной дуги невозможно.
            lo, hi = day
            span, day_signs, day_naks = moon_day_range(lo, hi, nak_of)
            t = tol * 2
            inside = (slon - lo) % 360.0 <= span + t or (lo - slon) % 360.0 <= t
            rng = f"{fmt(int(lo // 30) + 1, lo % 30)} … {fmt(int(hi // 30) + 1, hi % 30)}"
            add("Луна: знак", SIGN_RU[sn - 1], " / ".join(SIGN_RU[x - 1] for x in sorted(day_signs)),
                "OK" if sn in day_signs else "FAIL")
            add("Луна: градус (за сутки)", fmt(sn, sd), rng, "OK" if inside else "FAIL")
            add("Луна: накшатра", s.get("nakshatra"), " / ".join(sorted(day_naks)),
                "OK" if s.get("nakshatra") in day_naks else "FAIL")
            continue
        add(f"{name}: знак", SIGN_RU[sn - 1], c["sign_ru"],
            "OK" if sn == c["sign_num"] else ("WARN" if code == "Moon" and not timed else "FAIL"))
        # Луна движется ~13°/сут (0,5°/ч): округление времени и ΔT в разных программах дают больше;
        # узлы: истинный и средний узел расходятся до ~1,7°.
        t = tol * 2 if code in ("Moon", "Rahu", "Ketu") else tol
        d = arc(slon, c["full_longitude"])
        add(f"{name}: градус", fmt(sn, sd), fmt(c["sign_num"], c["degree"]),
            "OK" if d <= t else "FAIL" if d > t * HARD else "WARN")
        if timed and s.get("house") is not None and c.get("house") is not None:
            add(f"{name}: дом", s["house"], c["house"], "OK" if s["house"] == c["house"] else "FAIL")
        if "retrograde" in s:
            add(f"{name}: ретроградность", s["retrograde"], c["retrograde"],
                "OK" if bool(s["retrograde"]) == bool(c["retrograde"]) else "WARN")
        # D9/пада меняются каждые 3°20': у самой границы (и при совпавшем градусе) расхождение программ допустимо.
        edge = d <= t and near_navamsa_edge(c["full_longitude"], t)
        edge_status = "FAIL" if exact and not edge else "WARN"
        if s.get("d9_sign_num") is not None:
            add(f"{name}: D9", SIGN_RU[s["d9_sign_num"] - 1] if s["d9_sign_num"] in range(1, 13)
                else s["d9_sign_num"], c["d9_sign_ru"],
                "OK" if s["d9_sign_num"] == c["d9_sign_num"] else edge_status)
        if code == "Moon":
            add("Луна: накшатра", s.get("nakshatra"), c["nakshatra"],
                "OK" if s.get("nakshatra") == c["nakshatra"] else "FAIL" if timed else "WARN")
            add("Луна: пада", s.get("pada"), c["pada"], "OK" if s.get("pada") == c["pada"] else edge_status)

    sdash, cdash = sup.get("vimshottari_dasha") or {}, comp.get("vimshottari_dasha") or {}
    for key, label in (("current_mahadasha", "Махадаша"), ("current_antardasha", "Антардаша")):
        s, c = sdash.get(key), cdash.get(key)
        if not s:
            continue
        if not (in_period(s, ref) and in_period(c, ref)):
            # Присланная или рассчитанная «текущая» даша относится к другой дате — сравнивать нечестно.
            add(f"{label} на {ref}", s.get("lord_ru"), (c or {}).get("lord_ru"), "SKIP")
            continue
        add(f"{label} на {ref}", f"{s.get('lord_ru')} {s['start']}..{s['end']}",
            f"{c['lord_ru']} {c['start']}..{c['end']}",
            "OK" if s.get("lord") == c["lord"] else "FAIL" if timed else "WARN")
    return checks, missing


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Сверка присланной карты Джйотиш с расчётом Swiss Ephemeris")
    ap.add_argument("chart", help="JSON карты (schemas/jyotish_chart.schema.json)")
    ap.add_argument("--tz", help="IANA-зона места рождения, напр. Europe/Moscow")
    ap.add_argument("--ref-date", default=date.today().isoformat(), help="дата для текущей даши, YYYY-MM-DD")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--deg-tolerance", type=float, default=1.0, help="допуск по градусу (для Луны и узлов ×2)")
    return ap.parse_args(argv)


def cannot(msg: str) -> dict:
    return {"code": 2, "checks": [], "hints": [msg]}


def run(a: argparse.Namespace) -> dict:
    try:
        sup = json.loads(Path(a.chart).read_text(encoding="utf-8"))
    except OSError as e:
        return cannot(f"Не удалось прочитать файл карты {a.chart}: {e.strerror or e}")
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return cannot(f"Файл карты не является корректным JSON (UTF-8): {e}")
    if not isinstance(sup, dict) or not isinstance(sup.get("subject", {}), dict):
        return cannot("Корень JSON и subject должны быть объектами (см. schemas/jyotish_chart.schema.json).")
    try:
        return _run(a, sup)
    except BadInput as e:
        return cannot(f"Карту нельзя проверить: {e}")


def _run(a: argparse.Namespace, sup: dict) -> dict:
    subj = sup.get("subject", {})
    conf = subj.get("time_confidence", "A")
    birth_time = subj.get("birth_time") or ("12:00" if conf == "C" else None)

    tz, missing = None, []
    if a.tz:
        try:
            tz = ZoneInfo(a.tz)
        except (ZoneInfoNotFoundError, ValueError):
            missing.append(f"часовой пояс (--tz {a.tz} не найден)")
    elif subj.get("utc_offset") in (None, ""):
        missing.append("часовой пояс (--tz или subject.utc_offset)")
    else:
        tz = parse_offset(subj["utc_offset"])
        if tz is None:
            raise BadInput(f"subject.utc_offset = {subj['utc_offset']!r} не распознан, ожидается ±HH:MM "
                           "(или передайте --tz)")
    for key, label in (("birth_date", "дата рождения (subject.birth_date)"),
                       ("latitude", "широта (subject.latitude)"), ("longitude", "долгота (subject.longitude)")):
        if subj.get(key) in (None, ""):
            missing.append(label)
    if not birth_time:
        missing.append("время рождения (subject.birth_time)")
    if missing:
        return cannot("Нельзя пересчитать карту, не хватает: " + "; ".join(missing))

    for key in ("latitude", "longitude"):
        v = subj[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise BadInput(f"subject.{key} = {v!r}: ожидается число в градусах (юг и запад — со знаком минус)")
    local = None
    for f in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            local = datetime.strptime(f"{subj['birth_date']} {birth_time}", f).replace(tzinfo=tz)
            break
        except (ValueError, TypeError):
            pass
    if local is None:
        raise BadInput(f"subject.birth_date = {subj['birth_date']!r} / birth_time = {birth_time!r}: "
                       "ожидается YYYY-MM-DD и HH:MM (или HH:MM:SS)")

    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        from calculate_chart_swisseph import calculate_chart, get_nakshatra  # noqa: PLC0415
    except ImportError:
        return cannot(INSTALL_HINT)

    utc = local.astimezone(timezone.utc)
    comp = compute(calculate_chart, subj, utc, a.ref_date, conf)
    day = None
    if conf == "C":
        day = tuple(next(p["full_longitude"] for p in compute(
            calculate_chart, subj, local.replace(hour=h, minute=m).astimezone(timezone.utc), a.ref_date, conf
        )["planets"] if p["code"] == "Moon") for h, m in ((0, 0), (23, 59)))
    checks, absent = compare(sup, comp, a.deg_tolerance, a.ref_date, day, get_nakshatra)
    hints = []

    # Сдвиг на 1–2 ч почти не двигает грахи, поэтому гипотеза о смещении UTC имеет смысл,
    # только если знаки грахов и накшатра Луны совпали, а расходится лагна.
    grahas_ok = not any(c["status"] == "FAIL" and not c["field"].startswith("Лагна")
                        and c["field"].endswith(("знак", "накшатра")) for c in checks)
    if grahas_ok and any(c["field"].startswith("Лагна") and c["status"] == "FAIL" for c in checks):
        sl = sup["lagna"]
        for h in (-2, -1, 1, 2):
            alt = compute(calculate_chart, subj, utc + timedelta(hours=h), a.ref_date, conf)["lagna"]
            if alt["sign_num"] == sl["sign_num"] and arc(
                    lon_of(alt["sign_num"], alt["degree"]), lon_of(sl["sign_num"], sl.get("degree", 0))
            ) <= a.deg_tolerance:
                hints.append(
                    f"Присланная лагна ({fmt(sl['sign_num'], sl.get('degree', 0))}) получается при сдвиге времени "
                    f"на {h:+d} ч. Вероятно, карту строили с неверным смещением UTC или летним временем. "
                    "Проверьте историю перевода часов: например, Москва летом 1991 г. была в UTC+3, "
                    "а летом 1981–1990 и 1992–2010 гг. — в UTC+4.")
                break
    if a.tz is None:
        hints.append(f"Часовой пояс взят из subject.utc_offset ({subj.get('utc_offset')}) как фиксированное "
                     "смещение; для проверки по истории зоны передайте --tz.")
    if conf == "C":
        hints.append("time_confidence = C: лагна и дома не проверялись; Луна сверена с её дугой за сутки рождения.")
    if absent:
        hints.append("В карте нет данных для обязательной сверки: " + "; ".join(absent) + ".")

    code = 1 if any(c["status"] == "FAIL" for c in checks) else 2 if absent else 0
    return {"code": code, "checks": checks, "hints": hints}


def main(argv=None) -> int:
    a = parse_args(argv)
    res = run(a)
    out = {"verdict": VERDICT[res["code"]], "checks": res["checks"], "hints": res["hints"]}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return res["code"]
    if res["checks"]:
        w = max(len(c["field"]) for c in res["checks"])
        print(f"{'Поле':<{w}}  {'В карте':<28}  {'Расчёт':<28}  Статус")
        for c in res["checks"]:
            sup_v = "—" if c["supplied"] is None else str(c["supplied"])
            comp_v = "—" if c["computed"] is None else str(c["computed"])
            print(f"{c['field']:<{w}}  {sup_v:<28}  {comp_v:<28}  {STATUS_RU[c['status']]}")
        print()
    for h in res["hints"]:
        print(f"Подсказка: {h}")
    print(f"Вердикт: {out['verdict']}")
    return res["code"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
