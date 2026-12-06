# Установка навыка в Claude (Claude Skills и Claude Projects)

Claude поддерживает два удобных способа запуска: нативный **Claude Skill (.zip)** и **Claude Project**.

## Способ 1. Нативный Claude Skill (рекомендуется для Claude.ai / Claude Desktop / Claude Code)

Структура корня этого проекта уже совместима со стандартом Agent Skills (`SKILL.md` + `references/` + `scripts/` + `templates/` + `schemas/` + `config/`).

1. Упакуйте в `.zip` архив папку `jyotish-horoscope-skill` (внутри архива в корне должны лежать `SKILL.md`, `references/`, `scripts/`, `templates/`, `schemas/`, `config/`, `modules/`).
2. В Claude перейдите в **Settings → Capabilities → Skills** (или загрузите архив в проект Claude Code в `.claude/skills/jyotish-horoscope/`).
3. Включите **Code execution and file creation** в настройках Claude, чтобы он мог запускать `scripts/generate_pdf.py` и отдавать готовый `.pdf` файл.
4. Для Claude Code в терминале или IDE достаточно скопировать папку проекта в `.claude/skills/jyotish-horoscope` или `.agents/skills/jyotish-horoscope`.

## Способ 2. Claude Project (удобно для агентства или работы в команде)

1. Создайте новый проект в **Claude → Projects → New Project**.
2. В поле **Project Instructions** вставьте текст из [`project-instructions.md`](project-instructions.md).
3. В **Project Knowledge** загрузите файлы:
   - `SKILL.md`
   - все файлы из `references/`
   - `config/brand_profile.example.json` *(отредактированный под ваш бренд)* и `config/product_tiers.json`
   - `schemas/jyotish_chart.schema.json` и `schemas/reading_request.schema.json`
   - `templates/report-styles.css` и `scripts/generate_pdf.py`
   - `modules/synastry/MODULE_SPEC.md` и `modules/family/MODULE_SPEC.md`
4. Используйте отдельный чат на каждый клиентский заказ — общий контекст знаний кэшируется автоматически.
