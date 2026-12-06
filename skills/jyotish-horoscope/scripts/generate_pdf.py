#!/usr/bin/env python3
"""
Jyotish Horoscope Skill — Universal PDF Report Generator (Python 3)
Uses WeasyPrint when available, falls back to ReportLab (with Cyrillic TTF detection),
and always writes a print-ready HTML file alongside the PDF.

Usage:
  python scripts/generate_pdf.py <chart.json> <content.json> <brand.json> <output.pdf> [--html <output.html>]
"""

import argparse
import base64
import html as html_lib
import json
import math
import os
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Optional embedded fallbacks injected by scripts/build_dist.mjs for standalone distribution
EMBEDDED_CSS_B64 = None
EMBEDDED_BRAND_B64 = None

SIGN_NAMES_RU = {
    1: "Овен", 2: "Телец", 3: "Близнецы", 4: "Рак",
    5: "Лев", 6: "Дева", 7: "Весы", 8: "Скорпион",
    9: "Стрелец", 10: "Козерог", 11: "Водолей", 12: "Рыбы",
}

SIGN_SHORT_RU = {
    1: "Овн", 2: "Тел", 3: "Блз", 4: "Рак",
    5: "Лев", 6: "Дев", 7: "Вес", 8: "Скр",
    9: "Стр", 10: "Коз", 11: "Вод", 12: "Рыб",
}

SIGN_SYMBOLS = {
    1: "♈", 2: "♉", 3: "♊", 4: "♋",
    5: "♌", 6: "♍", 7: "♎", 8: "♏",
    9: "♐", 10: "♑", 11: "♒", 12: "♓",
}

SHORT_PLANET_RU = {
    "Sun": "Сл", "Moon": "Лн", "Mars": "Мр", "Mercury": "Мк",
    "Jupiter": "Юп", "Venus": "Вн", "Saturn": "Ст", "Rahu": "Ра", "Ketu": "Ке",
}

DIGNITY_RU_MAP = {
    "exalted": "Экзальтация",
    "moolatrikona": "Мулатрикона",
    "own_sign": "Собств. знак",
    "great_friend": "Большой друг",
    "friend": "Друг",
    "neutral": "Нейтрально",
    "enemy": "Враг",
    "great_enemy": "Сильн. враг",
    "debilitated": "Падение",
}

HOUSE_COORDS = {
    1:  {"signX": 200, "signY": 74,  "textX": 200, "textY": 122, "maxPerRow": 2},
    2:  {"signX": 105, "signY": 84,  "textX": 105, "textY": 42,  "maxPerRow": 2},
    3:  {"signX": 84,  "signY": 106, "textX": 44,  "textY": 100, "maxPerRow": 1},
    4:  {"signX": 152, "signY": 204, "textX": 86,  "textY": 196, "maxPerRow": 2},
    5:  {"signX": 84,  "signY": 296, "textX": 44,  "textY": 292, "maxPerRow": 1},
    6:  {"signX": 105, "signY": 318, "textX": 105, "textY": 356, "maxPerRow": 2},
    7:  {"signX": 200, "signY": 230, "textX": 200, "textY": 304, "maxPerRow": 2},
    8:  {"signX": 295, "signY": 318, "textX": 295, "textY": 356, "maxPerRow": 2},
    9:  {"signX": 316, "signY": 296, "textX": 356, "textY": 292, "maxPerRow": 1},
    10: {"signX": 248, "signY": 204, "textX": 314, "textY": 196, "maxPerRow": 2},
    11: {"signX": 316, "signY": 106, "textX": 356, "textY": 100, "maxPerRow": 1},
    12: {"signX": 295, "signY": 84,  "textX": 295, "textY": 42,  "maxPerRow": 2},
}


def esc(value) -> str:
    if value is None:
        return ""
    return html_lib.escape(str(value), quote=True)


def validate_inputs(chart: dict, content: dict) -> None:
    missing = [k for k in ("lagna", "planets", "panchanga", "vimshottari_dasha") if k not in chart]
    if missing:
        raise ValueError(f"В chart.json отсутствуют обязательные поля: {', '.join(missing)}")
    if not isinstance(chart.get("planets"), list) or len(chart["planets"]) != 9:
        raise ValueError("В chart.json поле planets должно содержать ровно 9 планет.")
    if not isinstance(content.get("chapters"), list):
        raise ValueError("В content.json отсутствует список chapters.")


def format_planet_tag(planet: dict, is_d9: bool = False) -> str:
    label = planet.get("short_ru") or SHORT_PLANET_RU.get(planet.get("code", ""), "??")
    if is_d9:
        r_flag = "ʳ" if planet.get("retrograde") and planet.get("code") not in ("Rahu", "Ketu") else ""
        return f"{label}{r_flag}"
    deg_int = round(float(planet.get("degree", 0)))
    suffix = f" {deg_int}°"
    if planet.get("retrograde") and planet.get("code") not in ("Rahu", "Ketu"):
        suffix += "ʳ"
    if planet.get("dignity") == "exalted":
        suffix += "↑"
    elif planet.get("dignity") == "debilitated":
        suffix += "↓"
    if planet.get("combust"):
        suffix += "*"
    return f"{label}{suffix}"


def build_north_indian_svg(asc_sign_num: int, planets: list, is_d9: bool = False, center_label: str = "D1 Раши") -> str:
    houses = {}
    for h in range(1, 13):
        sign_num = ((asc_sign_num - 1 + (h - 1)) % 12) + 1
        houses[h] = {"sign_num": sign_num, "items": []}

    for p in planets:
        p_sign = p.get("d9_sign_num") if is_d9 else p.get("sign_num")
        if not p_sign:
            continue
        house_num = ((p_sign - asc_sign_num + 12) % 12) + 1
        houses[house_num]["items"].append(format_planet_tag(p, is_d9))

    lines = [
        '<svg class="chart-svg" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg" role="img">',
        '  <rect x="10" y="10" width="380" height="380" rx="4" fill="var(--chart-fill)" stroke="var(--chart-stroke)" stroke-width="1.4"/>',
        '  <line x1="10" y1="10" x2="390" y2="390" stroke="var(--chart-stroke)" stroke-width="1.1"/>',
        '  <line x1="390" y1="10" x2="10" y2="390" stroke="var(--chart-stroke)" stroke-width="1.1"/>',
        '  <polygon points="200,10 10,200 200,390 390,200" fill="none" stroke="var(--chart-stroke)" stroke-width="1.2"/>',
    ]

    for h in range(1, 13):
        cfg = HOUSE_COORDS[h]
        h_data = houses[h]
        if h == 1:
            lines.append(
                '  <text x="200" y="57" text-anchor="middle" font-size="8.5" font-weight="700" '
                'letter-spacing="0.8" fill="var(--accent)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">ЛАГНА</text>'
            )
            lines.append(
                f'  <text x="200" y="{cfg["signY"]}" text-anchor="middle" font-size="12" font-weight="700" '
                f'fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{h_data["sign_num"]} · {esc(SIGN_SHORT_RU.get(h_data["sign_num"], ""))}</text>'
            )
        else:
            lines.append(
                f'  <text x="{cfg["signX"]}" y="{cfg["signY"]}" text-anchor="middle" font-size="12" '
                f'font-weight="700" fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{h_data["sign_num"]}</text>'
            )
        items = h_data["items"]
        if items:
            max_r = cfg["maxPerRow"]
            rows = ["  ".join(items[i : i + max_r]) for i in range(0, len(items), max_r)]
            line_h = 15.5  # labels print at ~7 pt on a 71 mm chart box
            start_y = cfg["textY"] - ((len(rows) - 1) * line_h) / 2.0
            for idx, row_text in enumerate(rows):
                y_pos = round(start_y + idx * line_h)
                lines.append(
                    f'  <text x="{cfg["textX"]}" y="{y_pos}" text-anchor="middle" font-size="13" '
                    f'font-weight="700" fill="var(--text-main)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{esc(row_text)}</text>'
                )

    lines.append('  <rect x="164" y="191" width="72" height="18" rx="4" fill="var(--chart-fill)" stroke="var(--border)" stroke-width="0.8"/>')
    lines.append(
        f'  <text x="200" y="203.5" text-anchor="middle" font-size="9.5" font-weight="700" '
        f'fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">{esc(center_label)}</text>'
    )
    lines.append("</svg>")
    return "\n".join(lines)


def render_dasha_timeline(chart: dict) -> str:
    dashas = chart.get("vimshottari_dasha") or {}
    cycle = dashas.get("mahadasha_cycle")
    desc = (dashas.get("birth_balance") or {}).get("description")
    balance_note = f'<div class="dasha-balance-note">{esc(desc)}</div>' if desc else ""

    rows_html = []
    if isinstance(cycle, list) and cycle:
        cur_lord = (dashas.get("current_mahadasha") or {}).get("lord")
        for item in cycle:
            active = item.get("is_current") or item.get("lord") == cur_lord
            pct = min(100, max(12, round((float(item.get("years", 6)) / 20.0) * 100)))
            rows_html.append(
                f'<div class="dt-row {"active" if active else ""}">'
                f'<div class="dt-lord">{esc(item.get("lord_ru"))}</div>'
                f'<div class="dt-track"><div class="dt-fill" style="width: {pct}%;"></div></div>'
                f'<div class="dt-dates">{esc(item.get("start_year"))} – {esc(item.get("end_year"))}</div></div>'
            )
    else:
        tl = dashas.get("timeline_3_5_years") or []
        if not tl:
            return ""
        for idx, item in enumerate(tl):
            rows_html.append(
                f'<div class="dt-row {"active" if idx == 0 else ""}">'
                f'<div class="dt-lord">{esc(item.get("mahadasha"))}/{esc(item.get("antardasha"))}</div>'
                f'<div class="dt-track"><div class="dt-fill" style="width: {78 if idx == 0 else 55}%;"></div></div>'
                f'<div class="dt-dates">{esc(str(item.get("start", ""))[:4])} – {esc(str(item.get("end", ""))[:4])}</div></div>'
            )

    panch = chart.get("panchanga") or {}
    return (
        f'<div class="infographic-card">'
        f'<div class="infographic-card-head"><h3 class="infographic-card-title">Таймлайн периодов Вимшоттари Даша</h3>'
        f'<span class="infographic-card-meta">Накшатра Луны: {esc(panch.get("nakshatra", ""))} ({esc(panch.get("nakshatra_lord", ""))})</span></div>'
        f'{balance_note}<div class="dasha-timeline">{"".join(rows_html)}</div></div>'
    )


def render_ashtakavarga_heatmap(chart: dict) -> str:
    av = chart.get("ashtakavarga") or {}
    rows = av.get("sarvashtakavarga")
    if not isinstance(rows, list) or len(rows) != 12:
        return ""
    rows_html = []
    for row in rows:
        b = int(row.get("bindus", 0))
        alpha = min(0.66, max(0.10, (b - 17) / 24.0))
        sym = row.get("symbol") or SIGN_SYMBOLS.get(row.get("sign_num"), "")
        house_lbl = f'<span class="av-house-muted">{esc(row.get("house"))} дом</span>' if row.get("house") else ""
        rows_html.append(
            f'<tr><td><div class="av-sign-cell"><span><span class="av-sign-glyph">{esc(sym)}&#xFE0E;</span>{esc(row.get("sign_ru"))}</span>{house_lbl}</div></td>'
            f'<td><div class="av-heat-cell" style="background: rgba(154, 114, 40, {alpha:.2f}); background: color-mix(in srgb, var(--accent) {round(alpha * 100)}%, transparent);">{esc(b)}</div></td></tr>'
        )
    total = av.get("total") or sum(int(r.get("bindus", 0)) for r in rows)
    return (
        f'<div class="infographic-card"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Сарваштакаварга</h3>'
        f'<span class="infographic-card-meta">12 знаков · Бинду</span></div>'
        f'<table class="av-table"><thead><tr><th>Знак</th><th>Бинду</th></tr></thead>'
        f'<tbody>{"".join(rows_html)}<tr class="av-total-row"><td>Итого по карте</td><td style="text-align: center;">{esc(total)}</td></tr></tbody></table></div>'
    )


def render_shadbala_chart(chart: dict) -> str:
    sb = chart.get("shadbala")
    if not isinstance(sb, list) or not sb:
        return ""
    max_rupas = max([10.0] + [float(s.get("total_rupas", 0)) for s in sb])
    rows_html = []
    for item in sb:
        c = item.get("components") or {}
        seg = lambda v: f"{max(0.0, (float(v or 0) / max_rupas) * 100.0):.2f}"
        st = item.get("status", "adequate")
        st_cls = "status-strong" if st == "strong" else ("status-low" if st == "low" else "status-adequate")
        st_lbl = item.get("status_ru") or ("сильная" if st == "strong" else ("ниже нормы" if st == "low" else "достаточно"))
        rows_html.append(
            f'<div class="sb-row"><div class="sb-planet">{esc(item.get("symbol", ""))} {esc(item.get("code_ru"))} '
            f'<span class="sb-rank">#{esc(item.get("rank", ""))}</span></div>'
            f'<div class="sb-track">'
            f'<div class="sb-bar sb-seg-sthana" style="width:{seg(c.get("sthana"))}%"></div>'
            f'<div class="sb-bar sb-seg-dig" style="width:{seg(c.get("dig"))}%"></div>'
            f'<div class="sb-bar sb-seg-kala" style="width:{seg(c.get("kala"))}%"></div>'
            f'<div class="sb-bar sb-seg-chesta" style="width:{seg(c.get("chesta"))}%"></div>'
            f'<div class="sb-bar sb-seg-naisargika" style="width:{seg(c.get("naisargika"))}%"></div>'
            f'<div class="sb-bar sb-seg-drik" style="width:{seg(c.get("drik"))}%"></div>'
            f'</div><div class="sb-score"><span>{float(item.get("total_rupas", 0)):.2f} / {float(item.get("required_rupas", 0)):.1f}</span>'
            f'<span class="status-pill {st_cls}">{esc(st_lbl)}</span></div></div>'
        )
    return (
        f'<div class="infographic-card"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Шадбала (сила планет)</h3>'
        f'<span class="infographic-card-meta">6 компонент · Рупы</span></div>'
        f'<div class="shadbala-list">{"".join(rows_html)}</div>'
        f'<div class="sb-legend">'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-sthana"></span>Стхана (место)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-dig"></span>Диг (направление)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-kala"></span>Кала (время)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-chesta"></span>Чешта (движение)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-naisargika"></span>Найсаргика (природная)</span>'
        f'<span class="sb-legend-item"><span class="sb-dot sb-seg-drik"></span>Дрик (аспекты)</span>'
        f'</div></div>'
    )


def render_elements_and_transits_widget(chart: dict) -> str:
    counts = {"Огонь": 0, "Земля": 0, "Воздух": 0, "Вода": 0}
    for p in chart.get("planets", []):
        s = int(p.get("sign_num", 0))
        if s in (1, 5, 9):
            counts["Огонь"] += 1
        elif s in (2, 6, 10):
            counts["Земля"] += 1
        elif s in (3, 7, 11):
            counts["Воздух"] += 1
        elif s in (4, 8, 12):
            counts["Вода"] += 1

    palette = [
        ("Огонь", "#dc6832", counts["Огонь"]),
        ("Земля", "#8a6b3e", counts["Земля"]),
        ("Воздух", "#3b73b9", counts["Воздух"]),
        ("Вода", "#2b8a78", counts["Вода"]),
    ]
    r = 34
    circ = 2 * math.pi * r
    offset = 0.0
    arcs = []
    bars = []
    for name, color, cnt in palette:
        if cnt > 0:
            seg_len = (cnt / 9.0) * circ
            arcs.append(
                f'<circle cx="48" cy="48" r="{r}" fill="none" stroke="{color}" stroke-width="11" '
                f'stroke-dasharray="{seg_len:.2f} {(circ - seg_len):.2f}" stroke-dashoffset="{(-offset):.2f}" transform="rotate(-90 48 48)"/>'
            )
            offset += seg_len
        pct = round((cnt / 9.0) * 100)
        bars.append(
            f'<div class="el-row"><div class="el-row-top"><span>{name}</span><span><strong>{cnt}</strong> ({pct}%)</span></div>'
            f'<div class="el-track"><div class="el-fill" style="width:{pct}%; background:{color};"></div></div></div>'
        )

    tr = chart.get("transits") or {}
    tr_items = []
    if tr.get("saturn_sign_ru"):
        h_l = f" · {esc(tr['saturn_house_from_lagna'])}-й от Лагны" if tr.get("saturn_house_from_lagna") else ""
        h_m = f" / {esc(tr['saturn_house_from_moon'])}-й от Луны" if tr.get("saturn_house_from_moon") else ""
        tr_items.append(f'<div class="transit-item"><span class="planet-pill">Сатурн</span><span>{esc(tr["saturn_sign_ru"])}{h_l}{h_m}</span></div>')
    if tr.get("jupiter_sign_ru"):
        h_m = f" · {esc(tr['jupiter_house_from_moon'])}-й от Луны" if tr.get("jupiter_house_from_moon") else ""
        tr_items.append(f'<div class="transit-item"><span class="planet-pill">Юпитер</span><span>{esc(tr["jupiter_sign_ru"])}{h_m}</span></div>')
    if tr.get("rahu_ketu_axis"):
        tr_items.append(f'<div class="transit-item"><span class="planet-pill">Раху / Кету</span><span>Ось {esc(tr["rahu_ketu_axis"])}</span></div>')

    dosha_html = ""
    if chart.get("doshas"):
        chips = []
        for d in chart["doshas"]:
            st = d.get("status", "absent")
            cls = "status-present" if st == "present" else ("status-cancelled" if st == "cancelled" else "status-absent")
            chips.append(f'<div class="dosha-chip"><span>{esc(d.get("name"))}</span><span class="status-pill {cls}">{esc(d.get("status_ru"))}</span></div>')
        dosha_html = f'<div class="dosha-pills">{"".join(chips)}</div>'

    return (
        f'<div class="infographic-duo">'
        f'<div class="infographic-card" style="margin-bottom:0;"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Баланс стихий (Таттвы)</h3><span class="infographic-card-meta">9 планет D1</span></div>'
        f'<div class="elements-wrap"><svg width="96" height="96" viewBox="0 0 96 96" xmlns="http://www.w3.org/2000/svg">'
        f'<circle cx="48" cy="48" r="{r}" fill="none" stroke="#eceae4" stroke-width="11"/>{"".join(arcs)}'
        f'<text x="48" y="46" text-anchor="middle" font-size="13" font-weight="700" fill="var(--text-main)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">9</text>'
        f'<text x="48" y="58" text-anchor="middle" font-size="8" fill="var(--text-muted)" font-family="DejaVu Sans, Segoe UI, Arial, sans-serif">грах</text></svg>'
        f'<div class="el-bars">{"".join(bars)}</div></div></div>'
        f'<div class="infographic-card" style="margin-bottom:0;"><div class="infographic-card-head">'
        f'<h3 class="infographic-card-title">Транзиты (Гочара) и Доши</h3><span class="infographic-card-meta">{esc(tr.get("reference_date", ""))}</span></div>'
        f'<div class="transit-pills">{"".join(tr_items)}</div>{dosha_html}</div></div>'
    )


TECH_NOTES_TITLE = "Технические примечания"
MONTHS_RU = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
AYANAMSA_RU = {"Lahiri": "Лахири", "Raman": "Раман", "KP": "Кришнамурти (KP)", "Krishnamurti": "Кришнамурти (KP)"}
HOUSES_RU = {"WholeSign": "целыми знаками (Whole Sign): знак и дом совпадают", "Placidus": "Плацидус", "Equal": "равнодомная"}
NODES_RU = {"True": "истинные (True Node)", "Mean": "средние (Mean Node)"}
SOURCES_RU = {"swisseph": "Swiss Ephemeris", "swiss ephemeris": "Swiss Ephemeris"}
CONFIDENCE_NOTES_RU = {
    "A": "категория A: время известно с точностью до минут, поэтому используются Лагна, Навамша (D9) и карта профессии (D10).",
    "B": "категория B: время приблизительное, поэтому выводы по Лагне и дробным картам даны с оговорками.",
    "C": "категория C: время неизвестно, поэтому разбор построен от Луны (Чандра-Лагна), а дома от Асцендента и D9 не используются.",
}


def format_date_ru(iso) -> str:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    return f"{int(m.group(3))} {MONTHS_RU[int(m.group(2)) - 1]} {m.group(1)}" if m else str(iso or "")


def technical_notes(chart: dict, content: dict) -> dict:
    """Same contract as technicalNotes() in render_report.mjs: explicit content.technical_notes or an automatic minimal block."""
    raw = content.get("technical_notes")
    if isinstance(raw, list) or (isinstance(raw, dict) and isinstance(raw.get("items"), list)):
        src = raw if isinstance(raw, list) else raw["items"]
        items = [{"heading": "", "text": it} if isinstance(it, str) else {"heading": it.get("heading") or "", "text": it.get("text") or ""} for it in src]
        title = (raw.get("title") if isinstance(raw, dict) else None) or TECH_NOTES_TITLE
        items = [it for it in items if it["text"]]
        if items:  # an explicit but empty list falls back to the automatic block
            return {"title": title, "items": items, "auto": False}

    meta = chart.get("meta") or {}
    subject = chart.get("subject") or {}
    conf = subject.get("time_confidence") or "A"
    if subject.get("birth_time"):
        time_part = subject["birth_time"] + (f" (UTC{subject['utc_offset']})" if subject.get("utc_offset") else "")
    else:
        time_part = "время не указано"
    when = ", ".join(x for x in [format_date_ru(subject.get("birth_date")), time_part, subject.get("birth_place")] if x)
    items = [{"heading": "Время рождения", "text": f"{when}; {CONFIDENCE_NOTES_RU.get(conf, f'категория {conf}.')}"}]
    params = []
    if meta.get("ayanamsa"):
        val = f" ({float(meta['ayanamsa_value_deg']):.4f}°)" if meta.get("ayanamsa_value_deg") else ""
        params.append(f"аянамша {AYANAMSA_RU.get(meta['ayanamsa'], meta['ayanamsa'])}{val}")
    if meta.get("house_system"):
        params.append(f"дома {HOUSES_RU.get(meta['house_system'], meta['house_system'])}")
    if meta.get("node_type"):
        params.append(f"лунные узлы {NODES_RU.get(meta['node_type'], meta['node_type'])}")
    if meta.get("source"):
        params.append(f"эфемериды {SOURCES_RU.get(str(meta['source']).lower(), meta['source'])}")
    items.append({
        "heading": "Параметры расчёта",
        "text": f"Сидерический зодиак; {'; '.join(params)}." if params else "Параметры расчёта не переданы вместе с картой.",
    })
    ref = meta.get("reference_date") or (chart.get("transits") or {}).get("reference_date")
    if ref:
        items.append({"heading": "Дата отсчёта", "text": f"Транзиты и текущие периоды даш рассчитаны на {format_date_ru(ref)}."})
    missing = []
    if not (isinstance(chart.get("shadbala"), list) and chart["shadbala"]):
        missing.append("Шадбала (сила планет в рупах)")
    if not chart.get("ashtakavarga"):
        missing.append("Аштакаварга (баллы поддержки по знакам)")
    if missing:
        items.append({"heading": "Не рассчитано", "text": f"{'; '.join(missing)}: этих показателей нет в проверенном расчёте, и в отчёте они не приводятся."})
    return {"title": TECH_NOTES_TITLE, "items": items, "auto": True}


def render_tech_notes(chart: dict, content: dict) -> str:
    tn = technical_notes(chart, content)
    rows = "".join(
        f'<div class="tech-note"><div class="tech-note-heading">{esc(it["heading"])}</div><p class="tech-note-text">{esc(it["text"])}</p></div>'
        for it in tn["items"]
    )
    return (
        f'<section class="chapter tech-notes"><div class="chapter-header"><div class="chapter-num">Приложение</div>'
        f'<h2 class="chapter-title">{esc(tn["title"])}</h2></div><div class="tech-notes-list">{rows}</div></section>'
    )


def tier_range(tiers_path: Path, tier_id):
    """Return (min, max) of target_pages for tier_id, or a Russian warning string."""
    if not tier_id:
        return "В content.json нет tier_id: число страниц не с чем сравнить."
    tiers = json.loads(Path(tiers_path).read_text(encoding="utf-8")).get("tiers", [])
    tier = next((t for t in tiers if t.get("id") == tier_id), None)
    if not tier:
        return f"Тариф «{tier_id}» не найден в {tiers_path}: число страниц не с чем сравнить."
    m = re.match(r"^\s*(\d+)\s*[-–]\s*(\d+)\s*$", str(tier.get("target_pages", "")))
    if not m:
        return f"У тарифа «{tier_id}» нет понятного target_pages («{tier.get('target_pages')}»)."
    return int(m.group(1)), int(m.group(2))


def page_gate(pages, tiers_path: Path, tier_id, allow: bool) -> int:
    """Print the page-count verdict; return the exit code (0 or 3)."""
    rng = tier_range(tiers_path, tier_id)
    if isinstance(rng, str):
        print(f"Страниц: {pages}")
        if allow:
            print(f"ПРЕДУПРЕЖДЕНИЕ: {rng} Флаг --allow-page-count: сборка не остановлена.", file=sys.stderr)
            return 0
        print(f"ОШИБКА: {rng} Без нормы тарифа объём не проверен: укажите tier_id из config/product_tiers.json "
              "или запустите с --allow-page-count.", file=sys.stderr)
        return 3
    lo, hi = rng
    print(f"Страниц: {pages} (норма тарифа {lo}–{hi})")
    if lo <= pages <= hi:
        return 0
    msg = f"{'меньше' if pages < lo else 'больше'} нормы тарифа «{tier_id}» ({lo}–{hi}): в PDF {pages} стр."
    if allow:
        print(f"ПРЕДУПРЕЖДЕНИЕ: страниц {msg} Флаг --allow-page-count: сборка не остановлена.", file=sys.stderr)
        return 0
    print(
        f"ОШИБКА: страниц {msg} PDF записан, но отдавать его клиенту нельзя: доработайте объём текста "
        "или запустите с --allow-page-count, если отклонение согласовано.",
        file=sys.stderr,
    )
    return 3


def render_html(chart: dict, content: dict, brand: dict, css_text: str) -> str:
    theme = brand.get("theme", "ivory_gold")
    subject = chart.get("subject", {})
    lagna = chart.get("lagna", {})
    panchanga = chart.get("panchanga", {})
    dashas = chart.get("vimshottari_dasha", {})
    confidence = subject.get("time_confidence", "A")
    is_chandra_mode = confidence == "C"

    conf_labels = {
        "A": "Высокая точность (A): D1 + D9 + D10",
        "B": "Приблизительное время (B): требуется учёт границ",
        "C": "Время неизвестно (C): разбор от Луны и Солнца",
    }

    moon_planet = next((p for p in chart["planets"] if p.get("code") == "Moon"), None)
    d1_asc = (moon_planet["sign_num"] if moon_planet else 1) if is_chandra_mode else lagna["sign_num"]
    d1_title = "Лунная карта (Чандра-Лагна)" if is_chandra_mode else "Карта рождения D1 (Раши)"
    d1_sub = (
        f"Отсчёт от знака Луны: {SIGN_NAMES_RU.get(d1_asc, '')}"
        if is_chandra_mode
        else f"Восходящий знак: {lagna.get('sign_ru', '')} ({lagna.get('degree_formatted') or str(lagna.get('degree', '')) + '°'})"
    )
    d1_svg = build_north_indian_svg(d1_asc, chart["planets"], is_d9=False, center_label="Чандра" if is_chandra_mode else "D1 Раши")

    if not is_chandra_mode and lagna.get("d9_lagna_sign_num"):
        d9_asc = lagna["d9_lagna_sign_num"]
        d9_svg = build_north_indian_svg(d9_asc, chart["planets"], is_d9=True, center_label="D9 Навамша")
        d9_block = f"""
        <div class="chart-box">
          <div class="chart-box-title">Карта зрелости и брака D9 (Навамша)</div>
          <div class="chart-box-subtitle">Лагна D9: {esc(lagna.get('d9_lagna_sign_ru') or SIGN_NAMES_RU.get(d9_asc, ''))}</div>
          {d9_svg}
        </div>"""
    else:
        d9_block = """
        <div class="chart-box">
          <div class="chart-box-title">Режим без времени рождения</div>
          <div class="chart-box-subtitle">Карта D9 (Навамша) не строится</div>
          <div style="padding: 48px 14px; font-size: 9pt; color: var(--text-muted); text-align: left;">
            Для построения дробных карт D9 и сетки домов от Асцендента необходимо точное время рождения.
            В этом отчёте аналитика опирается на ритмы дня рождения, Чандра-Лагну и положение планет в знаках.
          </div>
        </div>"""

    planet_rows = []
    for p in chart["planets"]:
        flags = []
        if p.get("retrograde") and p.get("code") not in ("Rahu", "Ketu"):
            flags.append("R")
        if p.get("combust"):
            flags.append("Сожж.")
        if p.get("vargottama"):
            flags.append("Варготтама")
        if p.get("chara_karaka"):
            flags.append(p["chara_karaka"])
        dig_ru = p.get("dignity_ru") or DIGNITY_RU_MAP.get(p.get("dignity", ""), p.get("dignity", ""))
        tag_html = f' <span class="tag">{esc(" · ".join(flags))}</span>' if flags else ""
        deg_str = p.get("degree_formatted") or f"{float(p.get('degree', 0)):.2f}°"
        d9_str = "—" if is_chandra_mode or not p.get("d9_sign_num") else esc(p.get("d9_sign_ru") or SIGN_NAMES_RU.get(p["d9_sign_num"], ""))
        planet_rows.append(
            f"<tr><td><strong>{esc(p.get('code_ru'))}</strong>{tag_html}</td>"
            f"<td>{esc(p.get('sign_ru'))}</td><td>{esc(deg_str)}</td>"
            f"<td>{'—' if is_chandra_mode else esc(p.get('house'))}</td>"
            f"<td>{esc(p.get('nakshatra'))} ({esc(p.get('pada'))})</td>"
            f"<td>{esc(dig_ru)}</td><td>{d9_str}</td></tr>"
        )

    subperiods = dashas.get("timeline_3_5_years", [])
    # The calculator's default theme only repeats the row label; print the column only when a real theme is given.
    show_theme = any(d.get("theme") and not re.match(r"^Период \S+ — подпериод \S+$", d["theme"]) for d in subperiods)
    dasha_rows = [
        f"<tr><td><strong>{esc(d.get('mahadasha'))} / {esc(d.get('antardasha'))}</strong></td>"
        f"<td>{esc(d.get('start'))} — {esc(d.get('end'))}</td>" + (f"<td>{esc(d.get('theme'))}</td>" if show_theme else "") + "</tr>"
        for d in subperiods
    ]

    yogas = chart.get("yogas") or []
    yogas_html = ""
    if yogas:
        items = "".join(
            f"<li><strong>{esc(y.get('name'))}</strong> ({esc(', '.join(y.get('planets') or []))}): {esc(y.get('summary'))}</li>"
            for y in yogas
        )
        yogas_html = f'<div class="summary-box" style="margin-top: 12px;"><div class="section-eyebrow">Ключевые комбинации (Йоги карты)</div><ul class="bullet-list">{items}</ul></div>'

    qs = content.get("quick_summary", {})
    qs_bullets = "".join(f"<li>{esc(b)}</li>" for b in qs.get("key_bullets", []))

    chapters_html = []
    for ch in content.get("chapters", []):
        secs_html = []
        for sec in ch.get("sections", []):
            paras = "".join(f"<p>{esc(p)}</p>" for p in sec.get("paragraphs", []))
            callout_html = ""
            if sec.get("callout"):
                c = sec["callout"]
                c_cls = "warning" if c.get("type") == "warning" else ""
                callout_html = f'<div class="callout {c_cls}"><div class="callout-title">{esc(c.get("title"))}</div><p>{esc(c.get("text"))}</p></div>'
            badge = f'<div class="indicator-pill">{esc(sec["indicator_badge"])}</div>' if sec.get("indicator_badge") else ""
            secs_html.append(f'<div class="topic-block"><h3 class="topic-heading">{esc(sec.get("heading"))}</h3>{badge}{paras}{callout_html}</div>')
        lead = f'<p class="chapter-lead">{esc(ch["lead"])}</p>' if ch.get("lead") else ""
        chapters_html.append(
            f'<section class="chapter"><div class="chapter-header"><div class="chapter-num">Глава {esc(ch.get("number", ""))}</div>'
            f'<h2 class="chapter-title">{esc(ch.get("title"))}</h2></div>{lead}{"".join(secs_html)}</section>'
        )

    plan_html = ""
    if content.get("plan_90_days"):
        cards = "".join(
            f'<div class="plan-card"><div class="plan-card-title">{esc(ph.get("phase"))}</div>'
            f'<ul>{"".join(f"<li>{esc(a)}</li>" for a in ph.get("actions", []))}</ul></div>'
            for ph in content["plan_90_days"]
        )
        plan_html = f'<section class="chapter"><div class="chapter-header"><div class="chapter-num">Практикум</div><h2 class="chapter-title">План гармоничных шагов на 90 дней</h2></div><div class="plan-grid">{cards}</div></section>'

    glossary_html = ""
    if content.get("glossary"):
        g_items = "".join(
            f'<div class="glossary-item"><span class="glossary-term">{esc(g.get("term"))}:</span> {esc(g.get("meaning"))}</div>'
            for g in content["glossary"]
        )
        glossary_html = f'<section class="chapter glossary-section"><div class="chapter-header"><div class="chapter-num">Справочник</div><h2 class="chapter-title">Краткий глоссарий терминов</h2></div><div class="glossary-grid">{g_items}</div></section>'

    upsell = brand.get("upsell_offer") or {}
    upsell_html = ""
    if upsell.get("title"):
        opts = "".join(
            f'<div class="upsell-item"><strong>{esc(o.get("name"))}</strong><span>{esc(o.get("summary"))}</span></div>'
            for o in upsell.get("options", [])
        )
        upsell_html = (
            f'<div class="upsell-box"><div class="section-eyebrow">Продолжение работы</div>'
            f'<h3 style="margin-bottom: 4px;">{esc(upsell.get("title"))}</h3>'
            f'<p style="margin: 0 0 8px 0; font-size: 9.2pt;">{esc(upsell.get("description"))}</p>'
            f'<div class="upsell-options">{opts}</div>'
            f'<div style="font-size: 9pt; font-weight: 600; color: var(--accent-strong);">{esc(upsell.get("cta_text", ""))} {esc(brand.get("contact_telegram", ""))}</div></div>'
        )

    banner = f'<div class="accuracy-banner">{esc(content["time_accuracy_banner"])}</div>' if content.get("time_accuracy_banner") else ""
    time_str = f", {subject['birth_time']}" if subject.get("birth_time") else " (время не указано)"
    dasha_table = (
        '<div class="subperiods"><div class="section-eyebrow">Подпериоды текущей Махадаши</div>'
        '<table class="data-table"><thead><tr><th>Период (Махадаша / Антардаша)</th><th>Даты</th>'
        + ("<th>Ключевая тема периода</th>" if show_theme else "")
        + f'</tr></thead><tbody>{"".join(dasha_rows)}</tbody></table></div>'
        if dasha_rows else ""
    )

    return f"""<!DOCTYPE html>
<html lang="ru" data-theme="{esc(theme)}" data-footer="{esc(brand.get('footer_note') or brand.get('brand_name', ''))}">
<head>
  <meta charset="UTF-8">
  <title>{esc(content.get('report_title', 'Гороскоп Джйотиш'))} — {esc(subject.get('name', ''))}</title>
  <style>{css_text}</style>
</head>
<body>
  <section class="cover-page">
    <div>
      <div class="cover-brand">{esc(brand.get('brand_name', 'Джйотиш Студия'))}</div>
      <div class="cover-tagline">{esc(brand.get('tagline', ''))}</div>
    </div>
    <div class="cover-hero">
      <div class="cover-kicker">{esc(brand.get('author_title', 'Ведическая астрология Джйотиш'))}</div>
      <h1 class="cover-title">{esc(content.get('report_title', 'Персональный гороскоп Джйотиш'))}</h1>
      <div class="cover-client-name">{esc(subject.get('name', 'Клиент'))}</div>
      <p class="cover-subtitle">{esc(content.get('report_subtitle', ''))}</p>
    </div>
    <div>
      <div class="cover-card">
        <div class="cover-meta-grid">
          <div><div class="cover-meta-label">Дата и время рождения</div><div class="cover-meta-value">{esc(subject.get('birth_date', ''))}{esc(time_str)}</div></div>
          <div><div class="cover-meta-label">Место рождения</div><div class="cover-meta-value">{esc(subject.get('birth_place', ''))}</div></div>
          <div><div class="cover-meta-label">Система расчёта</div><div class="cover-meta-value">Сидерический зодиак · Лахири · Whole Sign</div></div>
          <div><div class="cover-meta-label">Точность исходных данных</div><div class="cover-meta-value">{esc(conf_labels.get(confidence, confidence))}</div></div>
        </div>
      </div>
      <div class="cover-footer" style="margin-top: 14px;">
        <span>{esc(brand.get('contact_website', ''))} {esc(brand.get('contact_telegram', ''))}</span>
        <span>Дата выпуска: {esc(content.get('generated_date', ''))}</span>
      </div>
    </div>
  </section>
  <main class="content-wrap">
    {banner}
    <section class="summary-box">
      <div class="section-eyebrow">Ваша карта за 2 минуты</div>
      <h2 class="summary-headline">{esc(qs.get('headline', ''))}</h2>
      <div class="summary-cards">
        <div class="mini-card"><div class="mini-card-title">Главная опора</div><p>{esc(qs.get('superpower', ''))}</p></div>
        <div class="mini-card"><div class="mini-card-title">Зона роста</div><p>{esc(qs.get('growth_zone', ''))}</p></div>
        <div class="mini-card"><div class="mini-card-title">Вектор периода</div><p>{esc(qs.get('year_focus', ''))}</p></div>
      </div>
      {f'<ul class="bullet-list">{qs_bullets}</ul>' if qs_bullets else ''}
    </section>
    <section class="charts-section">
      <div class="section-eyebrow">Астрологический паспорт</div>
      <h2 style="font-size: 15pt; margin-bottom: 10px;">Натальная геометрия и положение планет</h2>
      <div class="panchanga-bar">
        <div class="panchanga-cell"><div class="panchanga-label">День (Вара)</div><div class="panchanga-val">{esc(panchanga.get('vara'))}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Лунные сутки</div><div class="panchanga-val">{esc(panchanga.get('tithi'))}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Накшатра Луны</div><div class="panchanga-val">{esc(panchanga.get('nakshatra'))} ({esc(panchanga.get('pada'))})</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Йога</div><div class="panchanga-val">{esc(panchanga.get('yoga') or '—')}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Текущая Даша</div><div class="panchanga-val">{esc(dashas.get('current_mahadasha', {}).get('lord_ru', ''))} / {esc(dashas.get('current_antardasha', {}).get('lord_ru', ''))}</div></div>
      </div>
      <div class="charts-grid">
        <div class="chart-box"><div class="chart-box-title">{esc(d1_title)}</div><div class="chart-box-subtitle">{esc(d1_sub)}</div>{d1_svg}</div>
        {d9_block}
      </div>
      <table class="data-table">
        <thead><tr><th>Планета</th><th>Знак (D1)</th><th>Градус</th><th>Дом</th><th>Накшатра (Пада)</th><th>Состояние</th><th>Знак (D9)</th></tr></thead>
        <tbody>{''.join(planet_rows)}</tbody>
      </table>
    </section>
    <section class="infographic-page">
      <div class="section-eyebrow">Визуальная аналитика карты</div>
      <h2 style="font-size: 15pt; margin-bottom: 10px;">Сила планет, домов и ритмы времени</h2>
      {render_elements_and_transits_widget(chart)}
      {render_dasha_timeline(chart)}
      {dasha_table}
      {yogas_html}
      {f'<div class="infographic-duo" style="grid-template-columns: 0.85fr 1.15fr;">{render_ashtakavarga_heatmap(chart)}{render_shadbala_chart(chart)}</div>' if (chart.get("ashtakavarga") and chart.get("shadbala")) else (render_ashtakavarga_heatmap(chart) + render_shadbala_chart(chart))}
    </section>
    {''.join(chapters_html)}
    {plan_html}
    {render_tech_notes(chart, content)}
    {glossary_html}
    <div class="closing-block">{upsell_html}<div class="disclaimer-box"><strong>Важное примечание:</strong> {esc(brand.get('disclaimer_text', ''))}</div></div>
  </main>
</body>
</html>"""


def find_cyrillic_ttf() -> str | None:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\segoeui.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for path_str in candidates:
        if os.path.exists(path_str):
            return path_str
    return None


def render_with_reportlab(chart: dict, content: dict, brand: dict, output_pdf: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.lib import colors

    font_path = find_cyrillic_ttf()
    if not font_path:
        raise RuntimeError("Не найден системный TTF-шрифт с поддержкой кириллицы для ReportLab.")
    pdfmetrics.registerFont(TTFont("CyrSans", font_path))

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CyrTitle", parent=styles["Title"], fontName="CyrSans", fontSize=20, leading=26, spaceAfter=10)
    h1_style = ParagraphStyle("CyrH1", parent=styles["Heading1"], fontName="CyrSans", fontSize=14, leading=19, spaceBefore=12, spaceAfter=6)
    h2_style = ParagraphStyle("CyrH2", parent=styles["Heading2"], fontName="CyrSans", fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4)
    body_style = ParagraphStyle("CyrBody", parent=styles["Normal"], fontName="CyrSans", fontSize=9.8, leading=14.5, spaceAfter=6)

    doc = SimpleDocTemplate(str(output_pdf), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm)
    story = []
    subj = chart.get("subject", {})

    story.append(Paragraph(esc(brand.get("brand_name", "Джйотиш Студия")), body_style))
    story.append(Paragraph(esc(content.get("report_title", "Персональный гороскоп Джйотиш")), title_style))
    story.append(Paragraph(f"{esc(subj.get('name', ''))} · {esc(subj.get('birth_date', ''))} · {esc(subj.get('birth_place', ''))}", body_style))
    story.append(Spacer(1, 10))

    rows = [["Планета", "Знак", "Градус", "Дом", "Накшатра"]]
    for p in chart["planets"]:
        rows.append([p.get("code_ru", ""), p.get("sign_ru", ""), p.get("degree_formatted", ""), str(p.get("house", "—")), p.get("nakshatra", "")])
    tbl = Table(rows, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "CyrSans"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2EADF")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DFD4C3")),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))

    for ch in content.get("chapters", []):
        story.append(Paragraph(f"Глава {esc(ch.get('number', ''))}. {esc(ch.get('title', ''))}", h1_style))
        if ch.get("lead"):
            story.append(Paragraph(esc(ch["lead"]), body_style))
        for sec in ch.get("sections", []):
            story.append(Paragraph(esc(sec.get("heading", "")), h2_style))
            for para in sec.get("paragraphs", []):
                story.append(Paragraph(esc(para), body_style))

    tn = technical_notes(chart, content)
    story.append(Paragraph(esc(tn["title"]), h1_style))
    for it in tn["items"]:
        story.append(Paragraph((f"{esc(it['heading'])}. " if it["heading"] else "") + esc(it["text"]), body_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph(esc(brand.get("disclaimer_text", "")), body_style))
    doc.build(story)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Сборка коммерческого PDF-отчёта Джйотиш. Поддерживает 3 аргумента (chart content output.pdf) или 4 (chart content brand.json output.pdf)."
    )
    parser.add_argument("chart", help="Путь к chart.json")
    parser.add_argument("content", help="Путь к content.json")
    parser.add_argument("third", help="Путь к brand_profile.json (или к output.pdf, если brand опущен)")
    parser.add_argument("fourth", nargs="?", help="Путь к итоговому PDF (при передаче brand_profile.json)")
    parser.add_argument("--html", help="Дополнительный путь для сохранения HTML")
    parser.add_argument("--tiers", help="Путь к product_tiers.json (по умолчанию config/product_tiers.json)")
    parser.add_argument("--allow-page-count", action="store_true", help="Число страниц вне нормы тарифа: предупреждение вместо ошибки (код 3)")
    args = parser.parse_args()

    if args.fourth is None:
        brand_arg = None
        out_pdf_arg = args.third
    else:
        brand_arg = args.third
        out_pdf_arg = args.fourth

    chart = json.loads(Path(args.chart).read_text(encoding="utf-8"))
    content = json.loads(Path(args.content).read_text(encoding="utf-8"))

    if brand_arg and brand_arg.lower() != "default" and Path(brand_arg).exists():
        brand = json.loads(Path(brand_arg).read_text(encoding="utf-8"))
    elif EMBEDDED_BRAND_B64:
        brand = json.loads(base64.b64decode(EMBEDDED_BRAND_B64).decode("utf-8"))
    else:
        default_brand = ROOT_DIR / "config" / "brand_profile.example.json"
        brand = json.loads(default_brand.read_text(encoding="utf-8")) if default_brand.exists() else {}

    validate_inputs(chart, content)

    css_path = ROOT_DIR / "templates" / "report-styles.css"
    if not css_path.exists():
        css_path = Path("report-styles.css")
    if css_path.exists():
        css_text = css_path.read_text(encoding="utf-8")
    elif EMBEDDED_CSS_B64:
        css_text = base64.b64decode(EMBEDDED_CSS_B64).decode("utf-8")
    else:
        css_text = ""

    html_str = render_html(chart, content, brand, css_text)
    out_pdf = Path(out_pdf_arg).resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_html = Path(args.html).resolve() if args.html else out_pdf.with_suffix(".html")
    out_html.write_text(html_str, encoding="utf-8")
    tiers_path = Path(args.tiers) if args.tiers else ROOT_DIR / "config" / "product_tiers.json"

    try:
        out_pdf.unlink(missing_ok=True)
    except OSError as exc:
        print(f"Не удалось удалить старый PDF {out_pdf} ({exc}). Скорее всего, он открыт в программе просмотра: закройте его и запустите сборку снова.", file=sys.stderr)
        sys.exit(4)

    try:
        from weasyprint import HTML  # type: ignore
    except (ImportError, OSError) as exc:  # OSError: WeasyPrint installed without its GTK/Pango libraries
        print(f"WeasyPrint недоступен ({type(exc).__name__}), пробую ReportLab.", file=sys.stderr)
        HTML = None
    if HTML is not None:
        document = HTML(string=html_str, base_url=str(ROOT_DIR)).render()
        document.write_pdf(str(out_pdf))
        print(f"PDF успешно создан через WeasyPrint: {out_pdf}")
        sys.exit(page_gate(len(document.pages), tiers_path, content.get("tier_id"), args.allow_page_count))

    try:
        render_with_reportlab(chart, content, brand, out_pdf)
        print(f"PDF создан через ReportLab fallback: {out_pdf} (полный HTML с SVG-картами: {out_html})")
        print("Число страниц не проверено: упрощённая вёрстка ReportLab не совпадает с итоговой. Соберите PDF из HTML и проверьте его scripts/check_report.py.")
        return
    except Exception as exc:
        print(
            f"Не удалось сгенерировать PDF напрямую ({exc}). Print-ready HTML сохранён: {out_html}. "
            "Откройте HTML в браузере и выберите «Печать -> Сохранить как PDF». Число страниц не проверено.",
            file=sys.stderr,
        )
        sys.exit(0)


if __name__ == "__main__":
    main()
