# Установка навыка в Gemini (Gemini Gems и Antigravity)

## Вариант 1. Google Gemini Gems (веб-интерфейс Gemini)

1. Откройте **Gemini** → **Менеджер Gem-ботов (Gem manager)** → **Создать Gem (New Gem)**.
2. **Название:** `Джйотиш Мастер · Коммерческие гороскопы`.
3. **Инструкции (Instructions):** вставьте содержимое [`gem-instructions.md`](gem-instructions.md).
4. **Знания (Knowledge / Add files):** прикрепите файлы проекта:
   - `SKILL.md`
   - `references/01-intake-and-verification.md`
   - `references/02-jyotish-analysis-framework.md`
   - `references/03-report-structure-and-copy.md`
   - `references/04-commercial-qa-and-ethics.md`
   - `references/05-pdf-design-and-rendering.md`
   - `config/brand_profile.example.json` *(ваш профиль студии)*
   - `config/product_tiers.json`
   - `schemas/jyotish_chart.schema.json`
   - `modules/synastry/MODULE_SPEC.md` и `modules/family/MODULE_SPEC.md`
5. Нажмите **Сохранить (Save)**.
6. Если веб-версия Gem не имеет прямого скачивания PDF из локального скрипта, попросите Gem сгенерировать `content.json` + `chart.json` (или готовый HTML-файл с CSS и SVG-картами), после чего локально превратите их в PDF одной командой:
   ```powershell
   node scripts/render_report.mjs chart.json content.json config/brand_profile.example.json report.html --pdf report.pdf
   ```

## Вариант 2. Antigravity (локальная агентская среда — полный автомат)

1. Откройте папку `jyotish-horoscope-skill` как рабочую область (workspace) в Antigravity или скопируйте её в `~/.agents/skills/jyotish-horoscope`.
2. Агент автоматически увидит `SKILL.md`, подключит нужные справочники из `references/` и через `scripts/render_report.mjs` + Chrome Headless (или `scripts/generate_pdf.py`) соберёт готовый брендированный `.pdf` прямо на вашем компьютере.
