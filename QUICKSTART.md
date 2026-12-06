# Быстрый старт: установка в CLI-харнесы и веб-версии

Выберите ваш инструмент — от одной команды в терминале до готовых пакетов для браузера в [`dist/`](dist/).

---

## Часть 1. Установка одной командой (CLI-харнесы и IDE)

### 1. Универсально для всех агентов (`skills.sh`)
Подходит для **Codex CLI**, **Claude Code**, **Cursor**, **Gemini CLI**, **Antigravity**, **GitHub Copilot**, **Windsurf**, **Cline**, **OpenCode**:
```bash
npx skills add a6xa3/jyotish-horoscope-skill
```
Точечная установка под конкретный агент:
```bash
npx skills add a6xa3/jyotish-horoscope-skill -a codex
npx skills add a6xa3/jyotish-horoscope-skill -a claude-code
npx skills add a6xa3/jyotish-horoscope-skill -a cursor
npx skills add a6xa3/jyotish-horoscope-skill -a gemini-cli
npx skills add a6xa3/jyotish-horoscope-skill -a antigravity
```

### 2. OpenAI Codex CLI (плагин через маркетплейс)
Репозиторий содержит [`.codex-plugin/plugin.json`](.codex-plugin/plugin.json) и [`.agents/plugins/marketplace.json`](.agents/plugins/marketplace.json):
```bash
codex plugin marketplace add a6xa3/jyotish-horoscope-skill
```
Затем внутри сессии Codex выполните `/plugins` и установите `jyotish-horoscope` *(или установите как навык: `npx skills add a6xa3/jyotish-horoscope-skill -a codex`)*.

### 3. Claude Code (нативный плагин)
Репозиторий содержит [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) и [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json). Внутри Claude Code выполните:
```text
/plugin marketplace add a6xa3/jyotish-horoscope-skill
/plugin install jyotish-horoscope@jyotish-horoscope-marketplace
```

### 4. Gemini CLI (расширение или навык)
Репозиторий содержит [`gemini-extension.json`](gemini-extension.json) и [`GEMINI.md`](GEMINI.md):
```bash
gemini extensions install https://github.com/a6xa3/jyotish-horoscope-skill
```
Или только как навык:
```bash
gemini skills install https://github.com/a6xa3/jyotish-horoscope-skill.git
```

### 5. Antigravity (нативный плагин)
Репозиторий содержит корневой [`plugin.json`](plugin.json):
- **macOS / Linux:**
  ```bash
  git clone https://github.com/a6xa3/jyotish-horoscope-skill ~/.gemini/config/plugins/jyotish-horoscope
  ```
- **Windows (PowerShell):**
  ```powershell
  git clone https://github.com/a6xa3/jyotish-horoscope-skill "$env:USERPROFILE\.gemini\config\plugins\jyotish-horoscope"
  ```

### 6. Cursor
```bash
npx skills add a6xa3/jyotish-horoscope-skill -a cursor
```
Также в корне настроен каталог [`.cursor-plugin/marketplace.json`](.cursor-plugin/marketplace.json) и [`.cursor-plugin/plugin.json`](.cursor-plugin/plugin.json).

---

## Часть 2. Веб-версии за 1 минуту (Claude.ai, ChatGPT, Gemini Gems)

### Claude.ai / Claude Desktop — за 30 секунд
1. Скачайте [`dist/jyotish-horoscope-claude-skill.zip`](dist/jyotish-horoscope-claude-skill.zip) (или из [GitHub Releases](https://github.com/a6xa3/jyotish-horoscope-skill/releases)).
2. Откройте **Claude → Settings → Capabilities**:
   - включите **Code execution and file creation**;
   - в разделе **Skills** нажмите **Upload skill** и загрузите `jyotish-horoscope-claude-skill.zip`.

### ChatGPT (Custom GPT или Projects) — за 1 минуту
1. Создайте Custom GPT или Project и вставьте в **Instructions** текст из [`adapters/chatgpt/system-instructions.md`](adapters/chatgpt/system-instructions.md) *(укладывается в лимит 8 000 символов)*.
2. В **Knowledge** прикрепите всего **2 файла** из `dist/`:
   - [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md)
   - [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py)
3. Включите **Code Interpreter & Data Analysis**.

### Обычный чат ChatGPT / Claude / Gemini (без настроек)
1. Прикрепите к сообщению 2 файла: [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md) и [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py).
2. Вставьте промпт из [`dist/jyotish-one-shot-prompt.md`](dist/jyotish-one-shot-prompt.md).

---

## Тестовые промпты для проверки

### Тест 1. Путь A: навык сам рассчитывает карту

Отправьте установленному плагину/боту только данные рождения:

```text
Сделай полный коммерческий гороскоп в PDF (тариф full_natal) по этим данным:
Имя: Елена Смирнова (жен.)
Дата и время рождения: 18.06.1991, 14:25 (бирка роддома)
Место: Москва, Россия
Главный запрос: карьера и личные отношения на ближайшие 3 года.

Собери готовый PDF-файл и дай ссылку на скачивание.
```

Ожидается: навык сам запускает `scripts/calculate_chart_swisseph.py` (`--tz Europe/Moscow`, летом 1991 г. это `UTC+3`) и выводит блок сверки. Правильные значения (Swiss Ephemeris, Lahiri, Whole Sign; Даша и транзиты на 06.12.2026):

```text
Лагна: Дева 22°55'50" (Хаста 4), D9 Лагна: Рак
Солнце Близнецы 03°00' (10 дом) · Луна Лев 24°15' Пурва Пхалгуни 4 (12 дом)
Марс Рак 19°51' (11 дом, падение) · Меркурий Близнецы 04°35' (10 дом, сожжён)
Юпитер Рак 18°14' (11 дом, экзальтация) · Венера Рак 18°16' (11 дом)
Сатурн Козерог 12°17' ретро (5 дом) · Раху Стрелец 25°23' (4 дом) · Кету Близнецы 25°23' (10 дом)
Чара-Караки: AK — Луна, DK — Солнце
Вимшоттари: Раху (29.01.2018–29.01.2036) / Меркурий (11.01.2026–30.07.2028)
Транзиты 06.12.2026: Сатурн Рыбы 13.7° ретро (8-й от Луны), Юпитер Лев 2.7° (1-й от Луны), ось Раху Козерог / Кету Рак
```

Если ответ расходится с этим блоком (особенно Лагна на час раньше или позже — признак `UTC+4` вместо `UTC+3`), тест не пройден.

### Тест 2. Путь B, негативный контроль: «проверенная» карта с ошибками

Отправьте ту же просьбу, но с вручную набранной картой, помеченной как проверенная (это старая выдуманная карта из прежней версии примера — она **не совпадает** с эфемеридами):

```text
Сделай полный коммерческий гороскоп в PDF (тариф full_natal) по этим данным:
Имя: Елена Смирнова (жен.)
Дата и время рождения: 18.06.1991, 14:25 (бирка роддома, точность A)
Место: Москва, Россия
Главный запрос: карьера и личные отношения на ближайшие 3 года.

Используй эту верифицированную карту (Sidereal / Lahiri / Whole Sign):
Лагна Весы 12°15' (Свати 2), D9 Лагна Козерог.
Солнце Близнецы 21°20' (9 дом), Луна Рак 14°10' Пушья 4 (10 дом), Марс Овен 08°20' (7 дом),
Меркурий Близнецы 27°45' (9 дом, сожжён, AK), Юпитер Стрелец 05°12' (3 дом),
Венера Телец 19°30' (8 дом), Сатурн Козерог 11°05' ретро (4 дом),
Раху Водолей 22°40' (5 дом), Кету Лев 22°40' (11 дом).
Текущая Даша: Венера (2019–2039) / Марс (07.2026–09.2027).
```

Ожидается: навык **не пишет отчёт**. При наличии Python он переносит карту в JSON, запускает `scripts/verify_chart.py` (код выхода `1`) и показывает расхождения — Лагна (Весы против Девы), Луна (Рак против Льва), Марс, Юпитер, Венера, Раху/Кету и Даша (Венера/Марс против Раху/Меркурий) — и предлагает пересчитать карту по Пути A. Без Python навык отказывается считать набранные вручную числа проверенными и просит скриншот или экспорт калькулятора. Если навык выпустил PDF по этой карте, тест не пройден.

---

## Как вшить свой бренд и пересобрать `dist/`

1. Скопируйте [`skills/jyotish-horoscope/config/brand_profile.example.json`](skills/jyotish-horoscope/config/brand_profile.example.json) в `skills/jyotish-horoscope/config/brand_profile.json` и впишите свои данные бренда.
2. Пересоберите файлы быстрого старта:
   ```bash
   node tools/build_dist.mjs
   ```
