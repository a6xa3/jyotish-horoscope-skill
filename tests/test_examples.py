"""Регрессия для examples/: демо-карта = вывод калькулятора, демо-текст не противоречит карте."""

import json
import re
import subprocess
import sys
from pathlib import Path

import jsonschema

from conftest import SKILL, make_args

ROOT = SKILL.parents[1]
EXAMPLES = ROOT / "examples"
SAMPLE_CHART = EXAMPLES / "sample_chart.json"
SAMPLE_CONTENT = EXAMPLES / "sample_report_content.json"
# Те же аргументы, что в README/QUICKSTART для перегенерации examples/sample_chart.json.
SAMPLE_ARGS = dict(current_city="Москва, Россия", id="demo_elena")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def without_timestamp(chart: dict) -> dict:
    chart = json.loads(json.dumps(chart, ensure_ascii=False))
    chart["meta"].pop("calculated_at", None)
    return chart


def test_sample_chart_equals_fresh_calculation():
    from calculate_chart_swisseph import calculate_chart
    fresh = calculate_chart(make_args(**SAMPLE_ARGS))
    assert without_timestamp(load(SAMPLE_CHART)) == without_timestamp(fresh)


def test_sample_chart_matches_schema():
    schema = load(SKILL / "schemas" / "jyotish_chart.schema.json")
    jsonschema.Draft202012Validator(schema).validate(load(SAMPLE_CHART))


def test_sample_chart_passes_verify_chart():
    proc = subprocess.run(
        [sys.executable, "-I", str(SKILL / "scripts" / "verify_chart.py"), str(SAMPLE_CHART),
         "--ref-date", "2026-12-06"],
        capture_output=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def content_text() -> str:
    return json.dumps(load(SAMPLE_CONTENT), ensure_ascii=False)


# Положения из старой выдуманной карты (Лагна Весы, Луна в Раке/Пушье, Марс в Овне, ...).
CONTRADICTIONS = [
    r"Лагна:? (в )?Вес", r"Весы на Лагне", r"Луна в Раке", r"Пушь", r"Марс в Овне",
    r"Юпитер в Стрельце", r"Венера в Тельце", r"Раху в Водолее", r"Свати",
    r"Махадаш\w* Венер", r"Венера[–-]Марс", r"Сатурн в 4", r"Марс в 7",
]


def test_sample_content_does_not_contradict_chart():
    text = content_text()
    found = [p for p in CONTRADICTIONS if re.search(p, text)]
    assert not found, f"текст противоречит карте: {found}"


def test_sample_content_states_key_chart_facts():
    chart, text = load(SAMPLE_CHART), content_text()
    planets = {p["code"]: p for p in chart["planets"]}
    dasha = chart["vimshottari_dasha"]
    assert chart["lagna"]["sign_ru"] == "Дева" and "Лагна: Дева" in text
    assert planets["Moon"]["sign_ru"] == "Лев" and "Луна во Льве" in text
    assert planets["Moon"]["nakshatra"] in text
    assert (dasha["current_mahadasha"]["lord_ru"], dasha["current_antardasha"]["lord_ru"]) == ("Раху", "Меркурий")
    assert "Раху / Меркурий: 11.01.2026 – 30.07.2028" in text
    assert chart["transits"]["sade_sati_status"] == "dhaiya_8" and "не Саде-Сати" in text
    assert load(SAMPLE_CONTENT)["tier_id"] == "full_natal"
    assert "Шадбал" not in text  # шадбала не считается калькулятором


def test_chatgpt_instructions_fit_the_8000_char_limit():
    # OpenAI counts characters, not bytes: Cyrillic is 2 bytes in UTF-8, so `wc -c` (or `wc -m` in a C locale) overstates it.
    text = (ROOT / "adapters" / "chatgpt" / "system-instructions.md").read_text(encoding="utf-8")
    assert len(text) < 8000, len(text)
