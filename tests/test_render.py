"""PDF rendering gates: technical notes, page count, write safety, artefacts, check_report.py detectors."""
import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pypdf import PdfReader

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "jyotish-horoscope"
RENDER = SKILL / "scripts" / "render_report.mjs"
CHECK = SKILL / "scripts" / "check_report.py"
BRAND = SKILL / "config" / "brand_profile.example.json"
CHART = REPO / "examples" / "sample_chart.json"
CONTENT = REPO / "examples" / "sample_report_content.json"

BROWSERS = [
    os.environ.get("CHROME_PATH"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
]
BROWSER = next((b for b in BROWSERS if b and Path(b).exists()), None)
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node не найден")
needs_browser = pytest.mark.skipif(BROWSER is None or shutil.which("node") is None, reason="нет node или Chrome/Edge")


def content_json():
    return json.loads(CONTENT.read_text(encoding="utf-8"))


def content_without_notes():
    """The sample carries explicit technical_notes; drop them to exercise the automatic block."""
    c = content_json()
    c.pop("technical_notes", None)
    return c


def write_json(path: Path, data) -> Path:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def tiers_file(tmp: Path, target: str, tier_id: str = "full_natal") -> Path:
    return write_json(tmp / f"tiers_{target}.json", {"tiers": [{"id": tier_id, "target_pages": target}]})


def render(tmp: Path, content: Path = CONTENT, pdf: bool = True, extra=()):
    cmd = ["node", str(RENDER), str(CHART), str(content), str(BRAND), str(tmp / "r.html")]
    if pdf:
        cmd += ["--pdf", str(tmp / "r.pdf")]
    return subprocess.run(cmd + list(extra), capture_output=True, text=True, encoding="utf-8", timeout=180)


def run_check(pdf: Path, content: Path, *extra):
    r = subprocess.run([sys.executable, "-I", str(CHECK), str(pdf), str(content), "--json", *extra],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    return r.returncode, json.loads(r.stdout)


@pytest.fixture(scope="module")
def sample_pdf(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("sample")
    if BROWSER is None or shutil.which("node") is None:
        pytest.skip("нет node или Chrome/Edge")
    r = render(tmp, extra=["--tiers", str(tiers_file(tmp, "1-99"))])
    assert r.returncode == 0, r.stderr
    return tmp, r


# ---------- technical notes ----------

@needs_node
def test_auto_technical_notes_between_plan_and_glossary(tmp_path):
    r = render(tmp_path, write_json(tmp_path / "c.json", content_without_notes()), pdf=False)
    assert r.returncode == 0, r.stderr
    html = (tmp_path / "r.html").read_text(encoding="utf-8")
    plan, notes, gloss = (html.index(s) for s in ("План гармоничных шагов", "Технические примечания", "Краткий глоссарий"))
    assert plan < notes < gloss
    block = html[notes:gloss]
    for s in ("Время рождения", "18 июня 1991", "Лахири", "Whole Sign", "истинные", "Swiss Ephemeris",
              "6 декабря 2026", "Не рассчитано", "Шадбала"):
        assert s in block, s


@needs_node
@pytest.mark.parametrize("notes", [
    {"title": "Как считалась карта", "items": [{"heading": "Устойчивость Лагны", "text": "Лев при 14:20 и 14:30."}]},
    ["Устойчивость Лагны проверена: Лев при 14:20 и 14:30."],
])
def test_explicit_technical_notes(tmp_path, notes):
    c = content_json()
    c["technical_notes"] = notes
    r = render(tmp_path, write_json(tmp_path / "c.json", c), pdf=False)
    assert r.returncode == 0, r.stderr
    html = (tmp_path / "r.html").read_text(encoding="utf-8")
    assert "Устойчивость Лагны" in html and "14:30" in html
    assert "Swiss Ephemeris" not in html  # explicit notes replace the automatic block
    if isinstance(notes, dict):
        assert "Как считалась карта" in html


def test_python_renderer_has_same_technical_notes():
    import generate_pdf
    chart = json.loads(CHART.read_text(encoding="utf-8"))
    html = generate_pdf.render_html(chart, content_without_notes(), {}, "")
    notes = html.index("Технические примечания")
    assert html.index("План гармоничных шагов") < notes < html.index("Краткий глоссарий")
    assert "Swiss Ephemeris" in html[notes:html.index("Краткий глоссарий")]
    auto = generate_pdf.technical_notes(chart, content_without_notes())
    assert [i["heading"] for i in auto["items"]] == ["Время рождения", "Параметры расчёта", "Дата отсчёта", "Не рассчитано"]
    explicit = generate_pdf.technical_notes(chart, {"technical_notes": ["Одна строка"]})
    assert explicit["items"] == [{"heading": "", "text": "Одна строка"}]
    for empty in ({"items": []}, [{"heading": "Пусто", "text": ""}]):  # never a titled block with no rows
        assert generate_pdf.technical_notes(chart, {"technical_notes": empty})["auto"] is True


@needs_node
def test_empty_explicit_technical_notes_fall_back_to_auto(tmp_path):
    c = content_json()
    c["technical_notes"] = {"title": "Технические примечания", "items": [{"heading": "Пусто", "text": ""}]}
    r = render(tmp_path, write_json(tmp_path / "c.json", c), pdf=False)
    assert r.returncode == 0, r.stderr
    html = (tmp_path / "r.html").read_text(encoding="utf-8")
    assert "Swiss Ephemeris" in html and "Пусто" not in html


def test_python_page_gate(tmp_path, capsys):
    import generate_pdf
    tiers = tiers_file(tmp_path, "18-25")
    assert generate_pdf.page_gate(20, tiers, "full_natal", False) == 0
    assert generate_pdf.page_gate(15, tiers, "full_natal", False) == 3
    assert generate_pdf.page_gate(15, tiers, "full_natal", True) == 0
    assert generate_pdf.page_gate(15, tiers, "unknown", False) == 3
    assert generate_pdf.page_gate(15, tiers, None, False) == 3
    assert generate_pdf.page_gate(15, tiers, "unknown", True) == 0
    err = capsys.readouterr().err
    assert "ОШИБКА: страниц меньше нормы" in err and "не найден" in err and "нет tier_id" in err


# ---------- page-count gate and write safety ----------

@needs_browser
def test_page_count_matches_pypdf(sample_pdf):
    tmp, r = sample_pdf
    n = len(PdfReader(str(tmp / "r.pdf")).pages)
    assert f"Страниц: {n} (норма тарифа 1–99)" in r.stdout


@needs_browser
def test_page_gate_fails_outside_range_and_keeps_pdf(tmp_path):
    r = render(tmp_path, extra=["--tiers", str(tiers_file(tmp_path, "1-2"))])
    assert r.returncode == 3, r.stdout + r.stderr
    assert "ОШИБКА: страниц больше нормы" in r.stderr
    assert (tmp_path / "r.pdf").exists()


@needs_browser
def test_allow_page_count_downgrades_to_warning(tmp_path):
    r = render(tmp_path, extra=["--tiers", str(tiers_file(tmp_path, "1-2")), "--allow-page-count"])
    assert r.returncode == 0, r.stderr
    assert "ПРЕДУПРЕЖДЕНИЕ" in r.stderr


@needs_browser
def test_unknown_or_missing_tier_stops_the_build(tmp_path):
    tiers = str(tiers_file(tmp_path, "1-99", tier_id="other"))
    r = render(tmp_path, extra=["--tiers", tiers])
    assert r.returncode == 3 and "не найден" in r.stderr, r.stdout + r.stderr
    c = content_json()
    del c["tier_id"]
    r = render(tmp_path, write_json(tmp_path / "c.json", c), extra=["--tiers", tiers])
    assert r.returncode == 3 and "нет tier_id" in r.stderr, r.stdout + r.stderr
    r = render(tmp_path, extra=["--tiers", tiers, "--allow-page-count"])
    assert r.returncode == 0 and "ПРЕДУПРЕЖДЕНИЕ" in r.stderr, r.stderr


@needs_browser
@pytest.mark.skipif(os.name != "nt", reason="блокировка открытого файла воспроизводится только в Windows")
def test_locked_pdf_fails_with_exit_4(tmp_path):
    pdf = tmp_path / "r.pdf"
    pdf.write_bytes(b"%PDF-stale")
    with open(pdf, "rb"):  # an open handle blocks deletion on Windows, like a PDF viewer
        r = render(tmp_path, extra=["--tiers", str(tiers_file(tmp_path, "1-99"))])
    assert r.returncode == 4, r.stdout + r.stderr
    assert "открыт в программе просмотра" in r.stderr
    assert "PDF отчёт сохранён" not in r.stdout


# ---------- rendered-text artefact gate ----------

@needs_node
@pytest.mark.parametrize("bad", ["Ваш период undefined", "Сумма NaN баллов", "Итог: $1", "Значение null здесь", "Заполните текущие транзиты"])
def test_artefact_gate(tmp_path, bad):
    c = content_json()
    c["chapters"][0]["sections"][0]["paragraphs"].append(bad)
    (tmp_path / "r.pdf").write_bytes(b"%PDF-stale")
    r = render(tmp_path, write_json(tmp_path / "c.json", c))
    assert r.returncode == 5, r.stdout + r.stderr
    assert "служебные фрагменты" in r.stderr
    assert not (tmp_path / "r.pdf").exists()  # a stale PDF must not survive a failed build


@needs_node
def test_artefact_gate_ignores_words_containing_null(tmp_path):
    c = content_json()
    c["chapters"][0]["sections"][0]["paragraphs"].append(
        "Обнуление счёта, nullify и annulled — не артефакты. Расчётная дата близко. Заполните дневник расходов.")
    r = render(tmp_path, write_json(tmp_path / "c.json", c), pdf=False)
    assert r.returncode == 0, r.stderr


# ---------- check_report.py ----------

def print_html(html: str, pdf: Path):
    src = pdf.with_suffix(".html")
    src.write_text(html, encoding="utf-8")
    subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", src.resolve().as_uri()], capture_output=True, timeout=120)
    assert pdf.exists()


@needs_browser
def test_check_report_detectors_fire_on_crafted_pdf(tmp_path):
    filler = " ".join(["Обычный абзац текста отчёта для заполнения страницы."] * 12)
    html = f"""<!DOCTYPE html><html lang="ru"><meta charset="utf-8"><body>
      <h1>Обложка</h1>
      <div style="break-before: page"><p>{filler}</p><h3>Висячий тестовый заголовок</h3></div>
      <div style="break-before: page"><p>{filler}</p><p>Здесь осталось undefined и $1.</p></div>
      <div style="break-before: page"><p>Пусто.</p></div></body></html>"""
    pdf = tmp_path / "bad.pdf"
    print_html(html, pdf)
    c = {"tier_id": "full_natal", "chapters": [{"title": "Глава", "sections": [{"heading": "Висячий тестовый заголовок", "paragraphs": ["x"]}]}]}
    code, res = run_check(pdf, write_json(tmp_path / "c.json", c), "--tiers", str(tiers_file(tmp_path, "18-25")))
    assert code == 1
    assert res["pages"] == 4 and any("норма тарифа" in e for e in res["errors"])
    assert res["orphans"] == [{"page": 2, "heading": "Висячий тестовый заголовок"}]
    assert {a["token"] for a in res["artefacts"]} == {"undefined", "$1"}
    assert [s["page"] for s in res["sparse"]] == [4]
    assert [(f["page"], f["level"]) for f in res["fill"]] == [(2, "error"), (3, "error"), (4, "error")]
    assert res["tech_notes"] is False


@needs_browser
def test_check_report_tier_errors(tmp_path):
    filler = " ".join(["Обычный абзац текста отчёта для заполнения страницы."] * 12)
    pdf = tmp_path / "t.pdf"
    print_html(f'<!DOCTYPE html><html lang="ru"><meta charset="utf-8"><body><p>{filler}</p></body></html>', pdf)
    tiers = str(tiers_file(tmp_path, "1-99"))
    for c in ({"chapters": []}, {"tier_id": "nope", "chapters": []}):
        code, res = run_check(pdf, write_json(tmp_path / "c.json", c), "--tiers", tiers)
        assert code == 1 and any("не с чем сравнить" in e for e in res["errors"]), res
        code, res = run_check(pdf, write_json(tmp_path / "c.json", c), "--tiers", tiers, "--allow-page-count")
        assert any("не с чем сравнить" in w for w in res["warnings"]), res
        assert not any("не с чем сравнить" in e for e in res["errors"]), res


@needs_browser
def test_check_report_passes_clean_sample(sample_pdf, tmp_path):
    tmp, _ = sample_pdf
    code, res = run_check(tmp / "r.pdf", CONTENT, "--chart", str(CHART), "--tiers", str(tiers_file(tmp_path, "1-99")))
    assert res["orphans"] == [] and res["artefacts"] == [] and res["sparse"] == [], res["errors"]
    assert [f for f in res["fill"] if f["level"] == "error"] == [], res["fill"]
    assert res["tech_notes"] is True
    assert code == 0, res["errors"]


# ---------- content schema ----------

@pytest.fixture(scope="module")
def content_validator():
    schema = json.loads((SKILL / "schemas" / "report_content.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def test_schema_accepts_example_content(content_validator):
    errors = list(content_validator.iter_errors(content_json()))
    assert not errors, [e.message for e in errors]


@pytest.mark.parametrize("notes, ok", [
    ({"items": [{"heading": "Время", "text": "14:25"}]}, True),
    (["Строка"], True),
    ({"items": [{"heading": "Без текста"}]}, False),
    ({"title": "Пусто", "items": []}, False),
])
def test_schema_technical_notes(content_validator, notes, ok):
    c = copy.deepcopy(content_json())
    c["technical_notes"] = notes
    assert content_validator.is_valid(c) is ok


def test_schema_requires_tier_id(content_validator):
    c = copy.deepcopy(content_json())
    del c["tier_id"]
    assert not content_validator.is_valid(c)
