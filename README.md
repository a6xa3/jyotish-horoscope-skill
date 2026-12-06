# Навык «Джйотиш: персональный гороскоп и PDF-отчёт»

## Установка в 1 команду (CLI-харнесы, плагины и IDE)

Репозиторий оформлен по единому мультихарнес-стандарту (`skills/jyotish-horoscope/` + нативные манифесты для **Codex**, **Claude Code**, **Gemini CLI**, **Cursor** и **Antigravity**):

| Харнес / Платформа | Команда установки |
| --- | --- |
| **Универсально (`skills.sh`)** *(Codex, Claude Code, Cursor, Gemini CLI, Antigravity, Copilot, Windsurf, Cline, OpenCode)* | `npx skills add a6xa3/jyotish-horoscope-skill` |
| **OpenAI Codex CLI (плагин)** | `codex plugin marketplace add a6xa3/jyotish-horoscope-skill` → затем в Codex: `/plugins` → `jyotish-horoscope` *(или `npx skills add a6xa3/jyotish-horoscope-skill -a codex`)* |
| **Claude Code (плагин)** | `/plugin marketplace add a6xa3/jyotish-horoscope-skill` и затем `/plugin install jyotish-horoscope@jyotish-horoscope-marketplace` |
| **Gemini CLI (расширение / навык)** | `gemini extensions install https://github.com/a6xa3/jyotish-horoscope-skill` *(или `gemini skills install https://github.com/a6xa3/jyotish-horoscope-skill.git`)* |
| **Cursor** | `npx skills add a6xa3/jyotish-horoscope-skill -a cursor` *(или через `.cursor-plugin/marketplace.json`)* |
| **Antigravity** | macOS/Linux: `git clone https://github.com/a6xa3/jyotish-horoscope-skill ~/.gemini/config/plugins/jyotish-horoscope` · Windows PowerShell: `git clone https://github.com/a6xa3/jyotish-horoscope-skill "$env:USERPROFILE\.gemini\config\plugins\jyotish-horoscope"` *(или `npx skills add a6xa3/jyotish-horoscope-skill -a antigravity`)* |

> **Веб-версии за 1 минуту (Claude.ai / ChatGPT / Gemini Gems):** подробная пошаговая инструкция в [`QUICKSTART.md`](QUICKSTART.md) и готовые файлы в [`dist/`](dist/) и [Releases](https://github.com/a6xa3/jyotish-horoscope-skill/releases):
> - **Claude.ai (Skills):** загрузите [`dist/jyotish-horoscope-claude-skill.zip`](dist/jyotish-horoscope-claude-skill.zip) в *Settings → Capabilities → Skills*.
> - **ChatGPT (Custom GPT / Projects):** вставьте [`adapters/chatgpt/system-instructions.md`](adapters/chatgpt/system-instructions.md) и прикрепите [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md) + [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py).
> - **Обычный чат:** скопируйте [`dist/jyotish-one-shot-prompt.md`](dist/jyotish-one-shot-prompt.md) и прикрепите 2 файла из `dist/` выше.

---

## Что умеет навык

Коммерчески готовый проект ИИ-навыка, который:
1. Запрашивает у клиента **минимально необходимые данные** за одно сообщение (с честной градацией точности времени рождения `A` / `B` / `C`).
2. Исключает астрологические галлюцинации через **Шлюз точности расчётов**: карта считается через Swiss Ephemeris (`pyswisseph`), а присланная готовой карта (Jagannatha Hora / AstroSage / VedAstro) обязательно пересчитывается и сверяется скриптом `verify_chart.py` — пометка «verified» сама по себе проверкой не считается.
3. Проводит **глубокий 10-слойный разбор Джйотиш** (Сидерический зодиак, Аянамша Лахири, дома «Знак = Дом» / Whole Sign).
4. Редактирует текст на **понятном русском языке** (без эффекта Барнума, без запугивания, с формулой *Показатель → Жизнь → Шаг*), вычищает нейросетевую манеру по правилам `references/06-russian-copy-style.md` с проверкой линтером `lint_copy.py` и прогоняет отчёт через **12-пунктовый коммерческий QA-чеклист**.
5. Автоматически собирает **эстетичный PDF-отчёт** с векторными Североиндийскими картами D1 и D9, таблицами планет и Даш, планом на 90 дней, глоссарием, дисклеймером и воронкой допродаж.
6. Изначально спроектирован с модульным заделом под **совместимость пары (синастрию)** и **семейный анализ**.

---

## Структура проекта

```text
jyotish-horoscope-skill/
├── plugin.json                            # Манифест плагина Antigravity
├── gemini-extension.json                  # Манифест расширения Gemini CLI
├── GEMINI.md                              # Контекстный указатель Gemini CLI
├── .claude-plugin/                        # Манифесты Claude Code (plugin.json + marketplace.json)
├── .codex-plugin/                         # Манифест OpenAI Codex CLI (plugin.json)
├── .agents/plugins/                       # Каталог маркетплейса OpenAI Codex CLI
├── .cursor-plugin/                        # Манифесты Cursor (plugin.json + marketplace.json)
├── skills/jyotish-horoscope/              # Единое ядро навыка (Agent Skills standard)
│   ├── SKILL.md                           # Точка входа навыка
│   ├── config/
│   │   ├── brand_profile.example.json     # White-label профиль студии/астролога
│   │   └── product_tiers.json             # Тарифы (express, full_natal, vip_deep + заделы)
│   ├── schemas/
│   │   ├── reading_request.schema.json    # Универсальный запрос (subjects[]: 1..N)
│   │   └── jyotish_chart.schema.json      # Каноническая схема верифицированной карты
│   ├── references/                        # Методика: опрос, 10 слоёв Джйотиш, стиль, QA, дизайн PDF
│   ├── templates/report-styles.css        # Печатные стили A4 (3 темы)
│   ├── scripts/                           # calculate_chart_swisseph.py, verify_chart.py, lint_copy.py, check_report.py, generate_pdf.py, render_report.mjs
│   └── modules/                           # ROADMAP, synastry/MODULE_SPEC.md, family/MODULE_SPEC.md
├── adapters/                              # Адаптеры веб-платформ (ChatGPT / Claude / Gemini)
├── dist/                                  # Готовые пакеты быстрого старта (.zip, bundle, .py, prompt)
├── tools/build_dist.mjs                   # Сборщик пакетов dist/ из skills/jyotish-horoscope/
├── examples/                              # Демо-карта (рассчитана калькулятором), контент, HTML и PDF-превью
├── tests/                                 # pytest-тесты скриптов (сверка карт и др.)
├── QUICKSTART.md                          # Пошаговый гайд для CLI и веб-версий
└── README.md
```

---

## Веб-адаптеры

- **ChatGPT (Custom GPT / Projects):** [`adapters/chatgpt/setup-guide.md`](adapters/chatgpt/setup-guide.md) и [`adapters/chatgpt/system-instructions.md`](adapters/chatgpt/system-instructions.md).
- **Claude (Claude.ai Skills / Projects):** [`adapters/claude/setup-guide.md`](adapters/claude/setup-guide.md) и [`adapters/claude/project-instructions.md`](adapters/claude/project-instructions.md).
- **Gemini (Gems / Antigravity):** [`adapters/gemini/setup-guide.md`](adapters/gemini/setup-guide.md) и [`adapters/gemini/gem-instructions.md`](adapters/gemini/gem-instructions.md).

---

## Расчёт и сверка карты, тесты

На Windows `pyswisseph` собирается только под Python 3.11, а `zoneinfo` требует пакет `tzdata`, поэтому скрипты удобно запускать через [`uv`](https://docs.astral.sh/uv/):

```bash
# Расчёт карты (Путь A)
uv run --no-project --python 3.11 --with pyswisseph --with tzdata python skills/jyotish-horoscope/scripts/calculate_chart_swisseph.py --name "Елена Смирнова" --gender female --date 1991-06-18 --time 14:25 --tz Europe/Moscow --lat 55.7558 --lon 37.6173 --place "Москва, Россия" --confidence A --ref-date 2026-12-06 --output chart.json

# Сверка присланной карты (Путь B): код 0 — совпадает, 1 — расхождения, 2 — проверить нельзя
uv run --no-project --python 3.11 --with pyswisseph --with tzdata python skills/jyotish-horoscope/scripts/verify_chart.py chart.json --tz Europe/Moscow --ref-date 2026-12-06

# Проверка клиентского текста на нейросетевую манеру: код 0 — жёстких запретов нет, 1 — есть (с JSON-путём и цитатой)
uv run --no-project --python 3.11 python -I skills/jyotish-horoscope/scripts/lint_copy.py content.json

# Тесты (tests/)
uv run --no-project --python 3.11 --with pyswisseph --with tzdata --with pytest --with jsonschema python -I -m pytest tests
```

---

## Локальная генерация PDF из примера

### Через Node.js + Chrome/Edge (без установки библиотек)
```powershell
node skills/jyotish-horoscope/scripts/render_report.mjs examples/sample_chart.json examples/sample_report_content.json skills/jyotish-horoscope/config/brand_profile.example.json examples/sample_preview.html --pdf examples/sample_preview.pdf
```

### Через Python (WeasyPrint или ReportLab)
```bash
python skills/jyotish-horoscope/scripts/generate_pdf.py examples/sample_chart.json examples/sample_report_content.json skills/jyotish-horoscope/config/brand_profile.example.json examples/sample_preview.pdf
```

---

## Как адаптировать проект под продажи

1. Скопируйте [`skills/jyotish-horoscope/config/brand_profile.example.json`](skills/jyotish-horoscope/config/brand_profile.example.json) в `skills/jyotish-horoscope/config/brand_profile.json` и впишите название своей студии, Telegram/сайт, выберите тему (`ivory_gold`, `midnight_cosmos` или `minimal_sand`) и настройте блок допродаж.
2. Пересоберите дистрибутивы для `dist/` командой:
   ```bash
   node tools/build_dist.mjs
   ```
3. Настройте тарифную линейку в [`skills/jyotish-horoscope/config/product_tiers.json`](skills/jyotish-horoscope/config/product_tiers.json).
4. Когда будете готовы запускать **совместимость пары** или **семейный гороскоп**, используйте готовые спецификации [`skills/jyotish-horoscope/modules/synastry/MODULE_SPEC.md`](skills/jyotish-horoscope/modules/synastry/MODULE_SPEC.md) и [`skills/jyotish-horoscope/modules/family/MODULE_SPEC.md`](skills/jyotish-horoscope/modules/family/MODULE_SPEC.md).
