# Установка навыка в Claude (Claude Skills и Claude Projects)

Claude поддерживает два удобных способа запуска: нативный **Claude Skill (.zip)** и **Claude Project**.

## Способ 1. Нативный Claude Skill за 30 секунд (готовый архив)

Готовый архив уже собран в [`../../dist/jyotish-horoscope-claude-skill.zip`](../../dist/jyotish-horoscope-claude-skill.zip) (внутри него — папка `jyotish-horoscope/` со всеми правилами, схемами и Python-сборщиком PDF).

1. Скачайте `dist/jyotish-horoscope-claude-skill.zip` (пересобрать после изменения бренда можно командой `node scripts/build_dist.mjs`).
2. В **Claude.ai / Claude Desktop** перейдите в **Settings → Capabilities**:
   - Включите **Code execution and file creation**, чтобы Claude сам собирал готовый `.pdf`.
   - В разделе **Skills** нажмите **Upload skill** и выберите `jyotish-horoscope-claude-skill.zip`.
3. Для **Claude Code** распакуйте этот же архив в `.claude/skills/` или скопируйте корень проекта в `~/.agents/skills/jyotish-horoscope`.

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
