# Навык «Джйотиш: персональный гороскоп и PDF-отчёт»

> **Быстрый старт за 1 минуту (Claude / ChatGPT / Gemini):** пошаговая инструкция в [`QUICKSTART.md`](QUICKSTART.md) и готовые пакеты в папке [`dist/`](dist/) (а также в разделе [Releases](https://github.com/a6xa3/jyotish-horoscope-skill/releases)):
> - **Claude (Skills):** загрузите [`dist/jyotish-horoscope-claude-skill.zip`](dist/jyotish-horoscope-claude-skill.zip) в *Settings → Capabilities → Skills*.
> - **ChatGPT (Custom GPT / Projects):** вставьте [`adapters/chatgpt/system-instructions.md`](adapters/chatgpt/system-instructions.md) и прикрепите 2 файла: [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md) + [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py).
> - **Обычный чат ChatGPT / Claude / Gemini:** скопируйте [`dist/jyotish-one-shot-prompt.md`](dist/jyotish-one-shot-prompt.md) и прикрепите 2 файла из `dist/` выше.

Коммерчески готовый кроссплатформенный проект ИИ-навыка для **ChatGPT**, **Claude** и **Gemini** (включая Antigravity), который:
1. Запрашивает у клиента **минимально необходимые данные** за одно сообщение (с честной градацией точности времени рождения `A` / `B` / `C`).
2. Исключает астрологические галлюцинации через **Шлюз точности расчётов** (Swiss Ephemeris `pyswisseph` или верифицированная карта из Jagannatha Hora / AstroSage / VedAstro).
3. Проводит **глубокий 10-слойный разбор Джйотиш** (Сидерический зодиак, Аянамша Лахири, дома «Знак = Дом» / Whole Sign).
4. Редактирует текст на **понятном русском языке** (без эффекта Барнума, без запугивания, с формулой *Показатель → Жизнь → Шаг*) и прогоняет его через **12-пунктовый коммерческий QA-чеклист**.
5. Автоматически собирает **эстетичный PDF-отчёт** с векторными Североиндийскими картами D1 и D9, таблицами планет и Даш, планом на 90 дней, глоссарием, дисклеймером и воронкой допродаж.
6. Изначально спроектирован с модульным заделом под **совместимость пары (синастрию)** и **семейный анализ**.

---

## Структура проекта

```text
jyotish-horoscope-skill/
├── SKILL.md                               # Точка входа (стандарт Agent Skills)
├── README.md                              # Обзор, быстрый старт и архитектура
├── config/
│   ├── brand_profile.example.json         # White-label профиль студии/астролога (темы, контакты, апселл)
│   └── product_tiers.json                 # Линейка тарифов (express, full_natal, vip_deep + заделы)
├── schemas/
│   ├── reading_request.schema.json        # Универсальный запрос (subjects[]: 1..N)
│   └── jyotish_chart.schema.json          # Каноническая схема верифицированной карты
├── references/
│   ├── 01-intake-and-verification.md      # Минимальный опрос, уровни A/B/C, часовые пояса, расчёт
│   ├── 02-jyotish-analysis-framework.md   # 10 слоёв Джйотиш + таблица 12 Лагн по БПХШ
│   ├── 03-report-structure-and-copy.md    # Структура глав, редактура, схема content.json
│   ├── 04-commercial-qa-and-ethics.md     # 12-пунктовый QA, этика, безопасные Упайи, допродажи
│   └── 05-pdf-design-and-rendering.md     # Темы, типографика, SVG-карты, команды сборки PDF
├── adapters/
│   ├── chatgpt/                           # Custom GPT (<8000 симв.) + ChatGPT Projects
│   ├── claude/                            # Claude Skills (.zip) + Claude Projects
│   └── gemini/                            # Gemini Gems + Antigravity
├── templates/
│   └── report-styles.css                  # Печатные стили A4 (3 темы: ivory_gold, midnight_cosmos, minimal_sand)
├── scripts/
│   ├── calculate_chart_swisseph.py        # Точный расчёт карты на pyswisseph (Лахири, D1/D9/D10, Даши)
│   ├── generate_pdf.py                    # Python-сборщик PDF (WeasyPrint / ReportLab fallback + HTML)
│   └── render_report.mjs                  # Zero-dependency Node.js рендер HTML + PDF через Chrome/Edge
├── modules/
│   ├── ROADMAP.md                         # План развития продуктовой линейки
│   ├── synastry/MODULE_SPEC.md            # Спецификация совместимости пары (Аштакута 36, Куджа-доша, D9)
│   └── family/MODULE_SPEC.md              # Спецификация семейного разбора (2–6 человек, дети, циклы)
└── examples/
    ├── sample_chart.json                  # Эталонная верифицированная карта (Лагна Весы)
    └── sample_report_content.json         # Образец коммерческого текста отчёта
```

---

## Быстрый старт по платформам

- **ChatGPT (Custom GPT / Projects):** инструкция в [`adapters/chatgpt/setup-guide.md`](adapters/chatgpt/setup-guide.md), промпт в [`adapters/chatgpt/system-instructions.md`](adapters/chatgpt/system-instructions.md).
- **Claude (Claude Skills / Projects):** инструкция в [`adapters/claude/setup-guide.md`](adapters/claude/setup-guide.md), промпт в [`adapters/claude/project-instructions.md`](adapters/claude/project-instructions.md).
- **Gemini / Antigravity:** инструкция в [`adapters/gemini/setup-guide.md`](adapters/gemini/setup-guide.md), промпт в [`adapters/gemini/gem-instructions.md`](adapters/gemini/gem-instructions.md).

---

## Локальная генерация PDF из примера

### Через Node.js + Chrome/Edge (без установки библиотек)
```powershell
node scripts/render_report.mjs examples/sample_chart.json examples/sample_report_content.json config/brand_profile.example.json examples/sample_preview.html --pdf examples/sample_preview.pdf
```

### Через Python (WeasyPrint или ReportLab)
```bash
python scripts/generate_pdf.py examples/sample_chart.json examples/sample_report_content.json config/brand_profile.example.json examples/sample_preview.pdf
```

---

## Как адаптировать проект под продажи

1. Скопируйте [`config/brand_profile.example.json`](config/brand_profile.example.json) в `config/brand_profile.json` и впишите название своей студии, Telegram/сайт, выберите тему (`ivory_gold`, `midnight_cosmos` или `minimal_sand`) и настройте блок допродаж.
2. Настройте тарифную линейку в [`config/product_tiers.json`](config/product_tiers.json) (`express`, `full_natal`, `vip_deep`).
3. Когда будете готовы запускать **совместимость пары** или **семейный гороскоп**, опирайтесь на готовые спецификации [`modules/synastry/MODULE_SPEC.md`](modules/synastry/MODULE_SPEC.md) и [`modules/family/MODULE_SPEC.md`](modules/family/MODULE_SPEC.md) — единые схемы `reading_request.schema.json` и `jyotish_chart.schema.json` уже поддерживают массив из 2–6 участников.
