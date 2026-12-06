#!/usr/bin/env python3
"""
Проверка готового PDF-отчёта Джйотиш перед отправкой клиенту.

Usage:
  python scripts/check_report.py <report.pdf> <content.json> [--chart chart.json] [--tiers product_tiers.json] [--json]

Проверки (по извлечённому из PDF тексту, через pypdf):
  pages       число страниц против target_pages тарифа content.tier_id;
  orphans     страница заканчивается заголовком, а его текст ушёл на следующую;
  sparse      почти пустая страница (кроме обложки): меньше --min-chars знаков текста;
  fill        заполненность по нижней строке текста: средняя страница заполнена меньше чем на 50% (ошибка)
              или 70% (предупреждение), последняя меньше чем на 25% (ошибка);
  artefacts   служебные фрагменты в тексте: undefined, NaN, [object, $1, {{, null, «Заполните текущие»;
  tech_notes  в PDF есть блок технических примечаний (с --chart: и дата отсчёта из chart.meta).
Нет tier_id, тариф не найден или число страниц вне нормы: ошибка; с --allow-page-count только предупреждение.
Exit: 0 — всё чисто, 1 — есть ошибки, 2 — неверные аргументы.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TECH_NOTES_TITLE = "Технические примечания"
AUTO_TECH_HEADINGS = ["Время рождения", "Параметры расчёта", "Дата отсчёта", "Не рассчитано"]
# Standard row labels for explicit technical_notes (references/05, section 4); explicit headings are added from content too.
STANDARD_TECH_HEADINGS = ["Устойчивость к ошибке времени", "Карта профессии D10"]
# Fixed headings printed by the renderers themselves (render_report.mjs / generate_pdf.py).
RENDERER_HEADINGS = [
    "Натальная геометрия и положение планет",
    "Сила планет, домов и ритмы времени",
    "План гармоничных шагов на 90 дней",
    "Краткий глоссарий терминов",
    "Следующий шаг для углубления",
    TECH_NOTES_TITLE,
]
MONTHS_RU = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
ARTEFACTS = [
    ("undefined", re.compile(r"undefined")),
    ("NaN", re.compile(r"\bNaN\b")),
    ("[object", re.compile(r"\[object")),
    ("$1", re.compile(r"\$\d")),
    ("{{", re.compile(r"\{\{")),
    ("null", re.compile(r"(?<![\w])null(?![\w])")),
    # The old calculator placeholder («Заполните текущие транзиты…»); a bare «Заполните» or «Расчётная» is ordinary Russian.
    ("Заполните текущие", re.compile(r"Заполните текущие")),
]
MM = 72 / 25.4
PAGE_MARGIN_MM = 18  # @page margin in templates/report-styles.css
FILL_ERROR, FILL_WARN, LAST_FILL_ERROR = 0.5, 0.7, 0.25
FOOTER_LINE = re.compile(r"^Стр\.\s*\d+$")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().rstrip(":").strip()


def heading_set(content: dict) -> set:
    """Every text the renderers print as a heading-like line that must not end a page."""
    hs = list(RENDERER_HEADINGS) + AUTO_TECH_HEADINGS + STANDARD_TECH_HEADINGS
    for ch in content.get("chapters") or []:
        hs.append(ch.get("title"))
        if ch.get("number"):
            hs.append(f"Глава {ch['number']}")
        for sec in ch.get("sections") or []:
            hs += [sec.get("heading"), sec.get("indicator_badge")]
    hs += [ph.get("phase") for ph in content.get("plan_90_days") or []]
    tn = content.get("technical_notes")
    if isinstance(tn, dict):
        hs.append(tn.get("title"))
        tn = tn.get("items")
    for it in tn if isinstance(tn, list) else []:
        if isinstance(it, dict):
            hs.append(it.get("heading"))
    return {norm(h) for h in hs if norm(h)}


def tier_range(tiers_path: Path, tier_id):
    if not tier_id:
        return "в content.json нет tier_id"
    tiers = json.loads(Path(tiers_path).read_text(encoding="utf-8")).get("tiers", [])
    tier = next((t for t in tiers if t.get("id") == tier_id), None)
    if not tier:
        return f"тариф «{tier_id}» не найден в {tiers_path}"
    m = re.match(r"^\s*(\d+)\s*[-–]\s*(\d+)\s*$", str(tier.get("target_pages", "")))
    if not m:
        return f"у тарифа «{tier_id}» непонятный target_pages «{tier.get('target_pages')}»"
    return int(m.group(1)), int(m.group(2))


def page_fill(page) -> float:
    """Share of the body height (inside the @page margins) down to the lowest text line; 0 for a page with no text."""
    h = float(page.mediabox.height)
    ys = []

    def visit(text, cm, tm, _font, _size):
        y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
        if text.strip() and y > PAGE_MARGIN_MM * MM:  # below the margin is the running footer
            ys.append(y)

    page.extract_text(visitor_text=visit)
    if not ys:
        return 0.0
    return max(0.0, min(1.0, (h - PAGE_MARGIN_MM * MM - min(ys)) / (h - 2 * PAGE_MARGIN_MM * MM)))


def page_lines(text: str) -> list:
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip() and not FOOTER_LINE.match(ln.strip())]


def check(pdf_path: Path, content: dict, chart: dict | None, tiers_path: Path, min_chars: int,
          allow_page_count: bool = False) -> dict:
    from pypdf import PdfReader

    pages = PdfReader(str(pdf_path)).pages
    texts = [p.extract_text() or "" for p in pages]
    res = {"pdf": str(pdf_path), "pages": len(texts), "errors": [], "warnings": [],
           "orphans": [], "sparse": [], "fill": [], "artefacts": [], "tech_notes": True}
    page_problems = res["warnings"] if allow_page_count else res["errors"]

    rng = tier_range(tiers_path, content.get("tier_id"))
    if isinstance(rng, str):
        page_problems.append(f"Число страниц не с чем сравнить: {rng}.")
        res["tier_range"] = None
    else:
        res["tier_range"] = list(rng)
        if not rng[0] <= len(texts) <= rng[1]:
            page_problems.append(f"Страниц {len(texts)}, а норма тарифа «{content.get('tier_id')}» {rng[0]}–{rng[1]}.")

    heads = heading_set(content)
    for i, text in enumerate(texts[:-1], start=1):
        lines = page_lines(text)
        for k in (1, 2, 3):
            tail = norm(" ".join(lines[-k:]))
            if len(lines) >= k and tail in heads:
                res["orphans"].append({"page": i, "heading": tail})
                res["errors"].append(f"Стр. {i}: страница заканчивается заголовком «{tail}», его текст ушёл на стр. {i + 1}.")
                break

    for i, text in enumerate(texts[1:], start=2):
        n = len(norm(text))
        if n < min_chars:
            res["sparse"].append({"page": i, "chars": n})
            res["errors"].append(f"Стр. {i} почти пустая: {n} знаков текста (порог {min_chars}).")

    for i, page in enumerate(pages[1:], start=2):  # the cover is a full-bleed design page
        fill = round(page_fill(page), 2)
        last = i == len(pages)
        limit = LAST_FILL_ERROR if last else FILL_ERROR
        if fill < limit:
            res["fill"].append({"page": i, "fill": fill, "level": "error"})
            res["errors"].append(f"Стр. {i} заполнена на {fill:.0%} (порог {limit:.0%}): следующий блок не поместился "
                                 "и оставил пустоту, проверьте разрывы страниц.")
        elif not last and fill < FILL_WARN:
            res["fill"].append({"page": i, "fill": fill, "level": "warning"})
            res["warnings"].append(f"Стр. {i} заполнена на {fill:.0%}: посмотрите, не оторван ли следующий блок.")

    for i, text in enumerate(texts, start=1):
        flat = norm(text)
        for label, rx in ARTEFACTS:
            for m in rx.finditer(flat):
                ctx = flat[max(0, m.start() - 35): m.end() + 35]
                res["artefacts"].append({"page": i, "token": label, "context": ctx})
                res["errors"].append(f"Стр. {i}: служебный фрагмент «{label}»: …{ctx}…")

    full = norm(" ".join(texts))
    tn = content.get("technical_notes")
    title = norm(tn.get("title")) if isinstance(tn, dict) and tn.get("title") else TECH_NOTES_TITLE
    if title not in full:
        res["tech_notes"] = False
        res["errors"].append(f"В PDF нет блока «{title}».")
    if chart is not None:
        ref = (chart.get("meta") or {}).get("reference_date") or (chart.get("transits") or {}).get("reference_date")
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(ref or ""))
        if m:
            variants = [m.group(0), f"{int(m.group(3))} {MONTHS_RU[int(m.group(2)) - 1]} {m.group(1)}",
                        f"{m.group(3)}.{m.group(2)}.{m.group(1)}"]
            if not any(v in full for v in variants):
                res["errors"].append(f"В PDF не указана дата отсчёта расчёта ({ref}).")
    return res


def human(res: dict) -> str:
    out = [f"Проверка PDF: {res['pdf']}"]
    rng = res.get("tier_range")
    out.append(f"Страниц: {res['pages']}" + (f" (норма тарифа {rng[0]}–{rng[1]})" if rng else ""))
    out += [f"ПРЕДУПРЕЖДЕНИЕ: {w}" for w in res["warnings"]]
    if res["errors"]:
        out.append(f"Найдено ошибок: {len(res['errors'])}")
        out += [f"  - {e}" for e in res["errors"]]
        out.append("ИТОГ: PDF не готов к отправке.")
    else:
        out.append("Висячих заголовков, почти пустых страниц и служебных фрагментов нет; технические примечания на месте.")
        out.append("ИТОГ: проверка пройдена.")
    return "\n".join(out)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Проверка готового PDF-отчёта: страницы, висячие заголовки, пустые страницы, служебные фрагменты.")
    ap.add_argument("pdf")
    ap.add_argument("content")
    ap.add_argument("--chart", help="chart.json: дополнительно проверить, что в PDF есть дата отсчёта расчёта")
    ap.add_argument("--tiers", default=str(ROOT_DIR / "config" / "product_tiers.json"))
    ap.add_argument("--min-chars", type=int, default=200, help="Порог «почти пустой» страницы, знаков текста (по умолчанию 200)")
    ap.add_argument("--allow-page-count", action="store_true",
                    help="Страниц вне нормы или тариф не определён: предупреждение вместо ошибки (если отклонение согласовано)")
    ap.add_argument("--json", action="store_true", help="Вывести результат в JSON")
    args = ap.parse_args()

    content = json.loads(Path(args.content).read_text(encoding="utf-8"))
    chart = json.loads(Path(args.chart).read_text(encoding="utf-8")) if args.chart else None
    res = check(Path(args.pdf), content, chart, Path(args.tiers), args.min_chars, args.allow_page_count)
    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else human(res))
    sys.exit(1 if res["errors"] else 0)


if __name__ == "__main__":
    main()
