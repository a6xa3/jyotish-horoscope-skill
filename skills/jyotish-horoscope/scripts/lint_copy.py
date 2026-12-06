#!/usr/bin/env python3
"""Линтер клиентского текста отчёта Джйотиш (content.json) на нейросетевую манеру.

Использование:
    python scripts/lint_copy.py content.json [--json] [--max-dashes-per-1000 N]

Проходит по всем клиентским строкам content.json (служебные id, number,
tier_id, generated_date, type и даты ISO пропускает) и ищет:
  * жёсткие запреты из references/06-russian-copy-style.md (цитата + JSON-путь);
  * тире «—» и «–» как знак препинания (числовые и датные диапазоны вроде
    «2026–2031», «22.10.2024 – 22.10.2041», «16 января – 22 ноября 2031» и
    слитные пары «Раху–Кету» не считаются); спаренный дефис « - » тоже тире;
  * технические артефакты подстановки: $1, undefined, null, NaN, [object, {{;
  * плотность «является» (больше 1 на 500 слов это запрет);
предупреждения (на код выхода не влияют):
  * повтор зачина абзаца (первые 2 слова или метка с двоеточием) 3+ раз;
  * номинализации на глагол: слова на -ание/-ение/-ость/-ция против
    глаголоподобных словоформ. Это грубая эвристика по окончаниям, без
    морфологического словаря: считает приблизительно, сравнивайте отчёты
    между собой, а не с абсолютной нормой;
  * заголовки в Title Case;
  * абзацы глав без единого показателя карты (планета, дом, знак, накшатра,
    даша, йога и т. п.): кандидаты в «эффект Барнума»;
  * жанровые штампы (энергии планет, вселенная, мотивационные концовки);
  * однообразный ритм: малый разброс длины предложений.

Код выхода: 1 при любом жёстком запрете, 0 иначе, 2 при ошибке входа.
Только стандартная библиотека.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

SKIP_KEYS = {"id", "number", "tier_id", "generated_date", "type"}
HEADING_KEYS = {"heading", "title", "report_title", "report_subtitle", "headline"}
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ][\d:]+)?$")

F = re.IGNORECASE | re.UNICODE

# (id, человекочитаемое название, regex)
HARD_BANS = [
    ("ne-prosto", "«не просто X, а Y»", re.compile(r"\bне просто\b[^.!?;]{0,100}?,\s*а\b", F)),
    ("ne-tolko", "«не только…, но и»", re.compile(r"\bне только\b[^.!?]{0,160}?\bно и\b", F)),
    ("stoit-otmetit", "подводка «стоит отметить / важно понимать»",
     re.compile(r"\b(стоит|следует|нельзя не|важно) (отметить|подчеркнуть|понимать|помнить|учитывать|сказать)\b", F)),
    # «данные/данных» (сведения) не ловим: это существительное, а не канцелярское местоимение.
    ("dannyj", "«данный» вместо «этот»", re.compile(r"\bданн(ый|ая|ое|ого|ой|ому|ом|ую)\b", F)),
    ("klyuchevaya-rol", "«играет важную/ключевую роль»",
     re.compile(r"\bигра\w* (важн|ключев|огромн|значительн|решающ|особ)\w* рол\w*", F)),
    ("potencial", "«раскрыть потенциал»", re.compile(r"\bраскр\w* (\w+ ){0,2}потенциал\w*", F)),
    ("novyj-uroven", "«новый уровень»", re.compile(r"\bнов(ый|ого|ом|ому) уров\w+", F)),
    ("gorizonty", "«новые горизонты / перспективы / возможности»",
     re.compile(r"\b(нов\w+ горизонт\w*|откр\w+ нов\w+ (перспектив|возможност)\w*)", F)),
    # «гармонизация» оставлена: это русская пара к термину «Упайи».
    ("garmoniya", "«гармония / гармоничный»", re.compile(r"\bгармони(я|и|ю|ей|чн\w*)\b", F)),
    ("vdohnovlyaet", "«вдохновляет»", re.compile(r"\bвдохнов(ля\w*|ит\w*|ят)\b", F)),
    ("put-k-sebe", "«путь к себе / истинное я»", re.compile(r"\b(пут\w+ к (себе|самому себе|истинному)|истинн\w+ я)\b", F)),
    ("sovremennyj-mir", "«в современном мире»", re.compile(r"\bв современном мире\b", F)),
    ("podvodya-itog", "«подводя итог / таким образом,»",
     re.compile(r"(\bподводя итог\w*|(^|[.!?]\s+)таким образом,)", F)),
    ("s-uverennostyu", "«можно с уверенностью сказать»", re.compile(r"\bс уверенностью (сказать|утверждать)\b", F)),
    ("pogruzimsya", "анонс «погрузимся / давайте»", re.compile(r"\b(погрузимся|давайте (посмотрим|разберём|разберемся|рассмотрим))\b", F)),
    ("kompleksnyj", "«комплексный подход»", re.compile(r"\bкомплексн\w+ (подход|решени)\w*", F)),
    ("v-svyazi", "«в связи с этим»", re.compile(r"\bв связи с этим\b", F)),
    ("artefact", "артефакт подстановки", re.compile(r"(\$\d|\bundefined\b|\bnull\b|\bNaN\b|\[object|\{\{|\}\}|\bTODO\b|\[Имя\])")),
]

SOFT_MARKERS = [
    ("energii", "«энергии планет / космоса» без показателя",
     re.compile(r"\bэнерги\w* (планет|космос|вселенн|звёзд|звезд)\w*", F)),
    ("vselennaya", "«вселенная / космос подсказывает»", re.compile(r"\b(вселенн\w+|космическ\w+|вибраци\w+)\b", F)),
    ("motivaciya", "мотивационная концовка",
     re.compile(r"(всё в ваших руках|у вас всё получится|верьте в себя|звёзды (на вашей стороне|благосклонны)|вы справитесь)", F)),
    ("vdohnovenie", "«вдохновение»", re.compile(r"\bвдохновени\w*", F)),
    ("unikalnyj", "«уникальный»", re.compile(r"\bуникальн\w*", F)),
]

DASH = re.compile(r"\s[—–-]\s|—|–")
MONTH = r"(январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|ноябр|декабр)\w*"
RANGE_LEFT = re.compile(r"(\d|\b" + MONTH + r")[\s ]*$", F)
RANGE_RIGHT = re.compile(r"^[\s ]*(\d|" + MONTH + r"\b)", F)
YAVLYAETSYA = re.compile(r"\bявля(ет|ют)ся\b", F)

# Показатели карты для проверки на Барнума: основы слов, не точная морфология.
INDICATORS = re.compile(
    r"(солн|лун[аыеуо]|луной|марс|меркури|юпитер|венер|сатурн|раху|кету|лагн|дом[аеуо]?\b|домов|домам|"
    r"знак|накшатр|навамш|дашамш|\bd\d+\b|даш[аиуеой]\b|махадаш|антардаш|подпериод|период|йог[аиуе]\b|йогакарак|"
    r"транзит|гочар|саде-сати|дхай|аштакаварг|атмакарак|даракарак|аматьякарак|панчанг|титхи|карана|"
    r"экзальтац|падени|ретроград|сожж|аспект|\bовн|\bовен|тельц|телец|близнец|\bрак[аеу]?\b|\bлев\b|\bльв|"
    r"\bдев[аыеу]\b|\bвес(ы|ах|ов|ам)\b|скорпион|стрел(ец|ьц)|козерог|водоле|\bрыб|упай|граха|\d+-[мйго]{1,2}\b)", F)

NOMINAL = re.compile(r"\w+(ани[еяюий]|ени[еяюий]|ость|ости|остью|ци[яиюей])\b", F)
VERBISH = re.compile(
    r"\w+(ть|ться|ет|ют|ут|ит|ят|ешь|ите|ете|ется|ются|ится|ятся|ал|ял|ил|ел|ала|ила|ели|али|или|ался|ился|"
    r"айте|ите|йте|ем|им)\b", F)
WORD = re.compile(r"[А-Яа-яЁёA-Za-z]+(?:-[А-Яа-яЁёA-Za-z]+)*")
SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")


def walk(node, path="$"):
    """Отдаёт (json_path, ключ, строка) для всех клиентских строк."""
    if isinstance(node, str):
        yield path, None, node
    elif isinstance(node, list):
        for i, x in enumerate(node):
            for p, _k, s in walk(x, f"{path}[{i}]"):
                yield p, _k, s
    elif isinstance(node, dict):
        for k, v in node.items():
            if k in SKIP_KEYS:
                continue
            if isinstance(v, str):
                if ISO_DATE.match(v.strip()):
                    continue
                yield f"{path}.{k}", k, v
            else:
                yield from walk(v, f"{path}.{k}")


def quote(text: str, start: int, end: int, pad: int = 30) -> str:
    a, b = max(0, start - pad), min(len(text), end + pad)
    return ("…" if a else "") + text[a:b].replace("\n", " ") + ("…" if b < len(text) else "")


def dash_hits(text: str):
    for m in DASH.finditer(text):
        ch = m.group().strip()
        if ch == "–" and m.group() == "–":
            # Слитное «–» между буквами (ось Раху–Кету) это составное имя, не пауза.
            left, right = text[m.start() - 1:m.start()], text[m.end():m.end() + 1]
            if left.isalpha() and right.isalpha():
                continue
        if RANGE_LEFT.search(text[:m.start()]) and RANGE_RIGHT.search(text[m.end():]):
            continue
        yield m


def is_title_case(s: str) -> bool:
    words = [w for w in WORD.findall(s)[1:] if len(w) >= 4]
    if len(words) < 2:
        return False
    caps = [w for w in words if w[0].isupper()]
    non_terms = [w for w in caps if not INDICATORS.search(w)]
    return len(caps) == len(words) and bool(non_terms)


def opener(s: str) -> str | None:
    s = s.strip()
    m = re.match(r"^([^\s:]{1,30}):", s)
    if m:
        return m.group(1).lower() + ":"
    words = WORD.findall(s)
    return " ".join(w.lower() for w in words[:2]) if len(words) >= 2 else None


def lint(content: dict, max_dashes_per_1000: float = 0.0) -> dict:
    strings = list(walk(content))
    hard, warn = [], []
    words_total = 0
    dashes = []
    yav = []
    nominal = verbish = 0
    sent_lens = []
    openers: dict[str, list[str]] = {}

    for path, key, text in strings:
        words = WORD.findall(text)
        words_total += len(words)
        for rid, name, rx in HARD_BANS:
            for m in rx.finditer(text):
                hard.append({"rule": rid, "name": name, "path": path, "quote": quote(text, m.start(), m.end())})
        for rid, name, rx in SOFT_MARKERS:
            for m in rx.finditer(text):
                warn.append({"rule": rid, "name": name, "path": path, "quote": quote(text, m.start(), m.end())})
        for m in dash_hits(text):
            dashes.append({"rule": "dash", "name": "тире вне диапазона", "path": path,
                           "quote": quote(text, m.start(), m.end())})
        for m in YAVLYAETSYA.finditer(text):
            yav.append({"path": path, "quote": quote(text, m.start(), m.end())})
        if key in HEADING_KEYS and is_title_case(text):
            warn.append({"rule": "title-case", "name": "заголовок в Title Case", "path": path, "quote": text})
        is_par = bool(re.search(r"\.paragraphs\[\d+\]$", path))
        if is_par or key in {"lead", "text"}:
            op = opener(text)
            if op:
                openers.setdefault(op, []).append(path)
        if is_par and not INDICATORS.search(text):
            warn.append({"rule": "barnum", "name": "абзац без показателя карты", "path": path,
                         "quote": quote(text, 0, 0, 90)})
        if key not in HEADING_KEYS:
            nominal += len(NOMINAL.findall(text))
            verbish += len(VERBISH.findall(text))
            for sent in SENT_SPLIT.split(text):
                n = len(WORD.findall(sent))
                if n >= 3:
                    sent_lens.append(n)

    dash_limit = max_dashes_per_1000 * words_total / 1000
    if len(dashes) > dash_limit:
        hard.extend(dashes)  # общее число и допуск печатаются в строке ОЦЕНКА

    yav_limit = max(1, words_total // 500)
    if len(yav) > yav_limit:
        for y in yav:
            hard.append({"rule": "yavlyaetsya", "name": f"«является» {len(yav)} раз при допуске {yav_limit}", **y})

    for op, paths in openers.items():
        if len(paths) >= 3:
            warn.append({"rule": "opener", "name": f"повтор зачина «{op}» ×{len(paths)}",
                         "path": ", ".join(paths[:6]) + (" …" if len(paths) > 6 else ""), "quote": op})

    nom_ratio = round(nominal / verbish, 2) if verbish else None
    if nom_ratio is not None and nom_ratio > 0.6:
        warn.append({"rule": "nominal", "name": f"номинальный стиль: {nominal} отглагольных/абстрактных "
                     f"на {verbish} глаголоподобных (≈{nom_ratio}, порог 0.6, эвристика)", "path": "$", "quote": ""})
    cv = None
    if len(sent_lens) >= 10:
        cv = round(statistics.pstdev(sent_lens) / statistics.mean(sent_lens), 2)
        if cv < 0.35:
            warn.append({"rule": "rhythm", "name": f"однообразная длина предложений (CV {cv} < 0.35)",
                         "path": "$", "quote": ""})

    # Оценка для сравнения версий одного отчёта: правило весит больше, чем число его повторов.
    hard_rules = {h["rule"] for h in hard}
    warn_rules = {w["rule"] for w in warn}
    score = max(0, 100 - 8 * len(hard_rules) - min(30, len(hard)) - 2 * len(warn_rules) - min(10, len(warn) // 2))
    return {
        "ok": not hard,
        "score": score,
        "words": words_total,
        "strings": len(strings),
        "dashes": len(dashes),
        "dash_limit": round(dash_limit, 1),
        "yavlyaetsya": len(yav),
        "nominal_per_verb": nom_ratio,
        "sentence_cv": cv,
        "hard": hard,
        "warnings": warn,
    }


def print_report(r: dict, src: str) -> None:
    print(f"=== lint_copy: {src} ===")
    print(f"ОЦЕНКА: {r['score']}/100 · слов {r['words']} · строк {r['strings']} · тире {r['dashes']} "
          f"(допуск {r['dash_limit']}) · «является» {r['yavlyaetsya']} · номинализации/глагол "
          f"{r['nominal_per_verb']} · CV предложений {r['sentence_cv']}")
    print(f"\nЖЁСТКИЕ ЗАПРЕТЫ: {len(r['hard'])}")
    for h in r["hard"]:
        print(f"  ✗ [{h['rule']}] {h['name']}\n      {h['path']}\n      «{h['quote']}»")
    print(f"\nПРЕДУПРЕЖДЕНИЯ: {len(r['warnings'])}")
    for w in r["warnings"]:
        q = f"\n      «{w['quote']}»" if w["quote"] else ""
        print(f"  • [{w['rule']}] {w['name']}\n      {w['path']}{q}")
    print("\nИТОГ: " + ("чисто, жёстких запретов нет" if r["ok"] else "есть жёсткие запреты, правьте и запустите снова"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Линтер клиентского текста content.json")
    ap.add_argument("content")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--max-dashes-per-1000", type=float, default=0.0, metavar="N",
                    help="допуск тире вне диапазонов на 1000 слов (по умолчанию 0)")
    a = ap.parse_args(argv)
    try:
        content = json.loads(Path(a.content).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"[ошибка] не могу прочитать {a.content}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(content, dict):
        print("[ошибка] content.json должен быть объектом", file=sys.stderr)
        return 2
    r = lint(content, a.max_dashes_per_1000)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print_report(r, a.content)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
