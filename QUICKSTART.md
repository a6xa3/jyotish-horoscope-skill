# Быстрый старт: от установки до первого PDF за 2 минуты

Выберите вашу платформу и следуйте инструкции — всё уже упаковано в папке [`dist/`](dist/).

---

## Вариант 1. Claude (Claude.ai / Claude Desktop / Claude Code) — за 30 секунд

Навык уже собран в единый архив [`dist/jyotish-horoscope-claude-skill.zip`](dist/jyotish-horoscope-claude-skill.zip) с корректной структурой `jyotish-horoscope/SKILL.md`.

1. Скачайте [`dist/jyotish-horoscope-claude-skill.zip`](dist/jyotish-horoscope-claude-skill.zip) (или скачайте из [GitHub Releases](https://github.com/a6xa3/jyotish-horoscope-skill/releases)).
2. Откройте **Claude → Settings → Capabilities**:
   - Включите **Code execution and file creation** *(чтобы Claude сам собирал готовый `.pdf`)*.
   - В разделе **Skills** нажмите **Upload skill** и загрузите `jyotish-horoscope-claude-skill.zip`.
3. Для **Claude Code** (терминал/IDE) просто распакуйте архив в `.claude/skills/` вашего проекта или в `~/.claude/skills/`.
4. Вставьте в новый чат тестовый запрос из блока ниже — Claude сам запросит недостающие данные, проверит расчёт и отдаст готовый PDF.

> **Альтернатива через Claude Projects:** создайте Project, вставьте [`adapters/claude/project-instructions.md`](adapters/claude/project-instructions.md) в Instructions и прикрепите 2 файла: [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md) и [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py).

---

## Вариант 2. ChatGPT (Custom GPT или ChatGPT Projects) — за 1 минуту

1. Откройте **ChatGPT → Мои GPT (Explore GPTs → Create)** или создайте новый **Project**.
2. В поле **Instructions** вставьте текст из [`adapters/chatgpt/system-instructions.md`](adapters/chatgpt/system-instructions.md) *(текст уже сжат под жёсткий лимит OpenAI < 8 000 символов)*.
3. В **Knowledge (Файлы)** загрузите всего **2 готовых файла**:
   - [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md) *(вся методология Джйотиш, 12 Лагн, тарифы, QA и спецификации совместимости/семьи в одном файле)*
   - [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py) *(автономный сборщик PDF со встроенными стилями и профилем бренда)*
4. Обязательно поставьте галочку **Code Interpreter & Data Analysis**.
5. Нажмите **Save / Create** — ваш коммерческий бот готов к приёму заказов!

---

## Вариант 3. Обычный чат ChatGPT, Claude или Gemini (вообще без настроек)

1. Откройте любой новый чат.
2. Прикрепите к сообщению 2 файла: [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md) и [`dist/jyotish_pdf_builder.py`](dist/jyotish_pdf_builder.py).
3. Вставьте промпт из [`dist/jyotish-one-shot-prompt.md`](dist/jyotish-one-shot-prompt.md) и отправьте.

---

## Вариант 4. Gemini Gems и Antigravity

- **Gemini Gems:** создайте Gem, вставьте [`adapters/gemini/gem-instructions.md`](adapters/gemini/gem-instructions.md) и прикрепите [`dist/jyotish-knowledge-bundle.md`](dist/jyotish-knowledge-bundle.md).
- **Antigravity:** откройте корень репозитория как рабочую область или положите папку в `~/.agents/skills/jyotish-horoscope` — агент сам рендерит PDF через Chrome Headless.

---

## Готовый тестовый промпт для проверки

Чтобы сразу увидеть результат (без ожидания переписки), отправьте установленному навыку/боту такое сообщение и приложите скриншот или таблицу из **AstroSage / Jagannatha Hora** *(или данные из [`examples/sample_chart.json`](examples/sample_chart.json))*:

```text
Сделай полный коммерческий гороскоп в PDF (тариф full_natal) по этим данным:
Имя: Елена Смирнова (жен.)
Дата и время рождения: 18.06.1991, 14:25 (бирка роддома, точность A)
Место: Москва, Россия
Главный запрос: карьера и личные отношения на ближайшие 3 года.

Чтобы не выдумывать координаты, используй приложенную верифицированную карту (Sidereal / Lahiri / Whole Sign):
Лагна Весы 12°15' (Свати 2), D9 Лагна Козерог.
Солнце Близнецы 21°20' (9 дом), Луна Рак 14°10' Пушья 4 (10 дом), Марс Овен 08°20' (7 дом),
Меркурий Близнецы 27°45' (9 дом, сожжён, AK), Юпитер Стрелец 05°12' (3 дом),
Венера Телец 19°30' (8 дом), Сатурн Козерог 11°05' ретро (4 дом),
Раху Водолей 22°40' (5 дом), Кету Лев 22°40' (11 дом).
Текущая Даша: Венера (2019–2039) / Марс (07.2026–09.2027).

Собери готовый PDF-файл через скрипт сборки и отдай ссылку на скачивание.
```

---

## Как вшить свой бренд в пакеты `dist/`

1. Скопируйте [`config/brand_profile.example.json`](config/brand_profile.example.json) в `config/brand_profile.json` и впишите свои контакты, название студии, тему (`ivory_gold`, `midnight_cosmos` или `minimal_sand`) и апселл.
2. Пересоберите файлы быстрого старта одной командой:
   ```bash
   node scripts/build_dist.mjs
   ```
3. Загрузите обновлённые `dist/jyotish-horoscope-claude-skill.zip` или `dist/jyotish_pdf_builder.py` в Claude / ChatGPT.
