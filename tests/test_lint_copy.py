"""lint_copy.py: падает на нарочно плохом тексте, проходит на чистом."""

import json
import subprocess
import sys

from conftest import SKILL
from lint_copy import lint

SCRIPT = SKILL / "scripts" / "lint_copy.py"


def doc(paragraphs, heading="Луна в Весах", **extra):
    return {
        "tier_id": "express",
        "generated_date": "2026-12-06",
        "chapters": [{"id": "chapter_1", "number": "01", "title": "Ядро личности",
                      "sections": [{"heading": heading, "paragraphs": paragraphs}]}],
        **extra,
    }


CLEAN = doc([
    "Луна стоит в Весах в 3-м доме, рядом с экзальтированным Сатурном. Вы держите слово и долго взвешиваете решения.",
    "Махадаша Меркурия идёт с 22.10.2024 по 22.10.2041, подпериод Венеры длится с 17 марта 2028 – 16 января 2031.",
    "Ось Раху–Кету проходит через 5-й и 11-й дома: рост идёт через сообщества, а не через уединённое мастерство.",
], plan_90_days=[{"phase": "Дни 1–30 · Порядок", "actions": ["Свести доходы и расходы в одну таблицу."]}])

BAD = doc([
    "Данная карта играет ключевую роль в вашей жизни — это не просто судьба, а путь к себе.",
    "Стоит отметить, что Луна вдохновляет вас на гармонию и помогает раскрыть ваш потенциал.",
    "Вы добрый человек, но иногда сомневаетесь в себе. Вселенная ведёт вас, всё в ваших руках.",
    "Практически: делайте зарядку.", "Практически: пейте воду.", "Практически: спите больше.",
    "Значение $1 равно undefined.",
], heading="Ваша Карта На Ближайший Год")


def rules(result, bucket):
    return {x["rule"] for x in result[bucket]}


def test_bad_content_fails_with_every_rule():
    r = lint(BAD)
    assert not r["ok"]
    assert {"dannyj", "klyuchevaya-rol", "ne-prosto", "put-k-sebe", "stoit-otmetit", "vdohnovlyaet",
            "garmoniya", "potencial", "artefact", "dash"} <= rules(r, "hard")
    assert {"barnum", "opener", "title-case", "vselennaya", "motivaciya"} <= rules(r, "warnings")
    hit = next(h for h in r["hard"] if h["rule"] == "dannyj")
    assert hit["path"] == "$.chapters[0].sections[0].paragraphs[0]" and "Данная" in hit["quote"]


def test_clean_content_passes():
    r = lint(CLEAN)
    assert r["ok"], r["hard"]
    assert r["dashes"] == 0  # диапазоны дат, чисел и слитное «Раху–Кету» не считаются
    assert "barnum" not in rules(r, "warnings")


def test_ids_and_dates_are_skipped():
    r = lint(doc(["Луна в Весах."], **{"id": "данный—id", "generated_date": "2026-12-06"}))
    assert r["ok"]


def test_dash_allowance():
    text = ["Луна в Весах — знак равновесия, и это видно по 3-му дому. " + "Сатурн стоит рядом. " * 60]
    assert not lint(doc(text))["ok"]
    assert lint(doc(text), max_dashes_per_1000=10)["ok"]


def test_yavlyaetsya_density():
    assert lint(doc(["Луна является управителем 12-го дома."]))["ok"]  # одно на короткий текст допустимо
    assert not lint(doc(["Луна является управителем, Сатурн является йогакаракой в 5-м доме."]))["ok"]


def test_cli_exit_codes(tmp_path):
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    good.write_text(json.dumps(CLEAN, ensure_ascii=False), encoding="utf-8")
    bad.write_text(json.dumps(BAD, ensure_ascii=False), encoding="utf-8")
    run = lambda *a: subprocess.run([sys.executable, str(SCRIPT), *a], capture_output=True, text=True,
                                    encoding="utf-8")
    assert run(str(good)).returncode == 0
    res = run(str(bad), "--json")
    assert res.returncode == 1
    assert json.loads(res.stdout)["ok"] is False
    assert run(str(tmp_path / "missing.json")).returncode == 2
