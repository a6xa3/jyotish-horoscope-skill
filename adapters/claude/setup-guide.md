# Установка навыка в Claude (Claude Code, Claude Skills и Claude Projects)

## Способ 1. Claude Code — установка плагина одной командой

В репозитории настроены [`.claude-plugin/plugin.json`](../../.claude-plugin/plugin.json) и [`.claude-plugin/marketplace.json`](../../.claude-plugin/marketplace.json). В активной сессии Claude Code выполните:
```text
/plugin marketplace add a6xa3/jyotish-horoscope-skill
/plugin install jyotish-horoscope@jyotish-horoscope-marketplace
```
Либо установите сам навык универсальным CLI:
```bash
npx skills add a6xa3/jyotish-horoscope-skill -a claude-code
```

## Способ 2. Нативный Claude Skill за 30 секунд (Claude.ai / Claude Desktop)

Готовый архив уже собран в [`../../dist/jyotish-horoscope-claude-skill.zip`](../../dist/jyotish-horoscope-claude-skill.zip) (внутри него — папка `jyotish-horoscope/` со всеми правилами, схемами и Python-сборщиком PDF).

1. Скачайте `dist/jyotish-horoscope-claude-skill.zip` (пересобрать после изменения бренда можно командой `node tools/build_dist.mjs`).
2. В **Claude.ai / Claude Desktop** перейдите в **Settings → Capabilities**:
   - Включите **Code execution and file creation**, чтобы Claude сам собирал готовый `.pdf`.
   - В разделе **Skills** нажмите **Upload skill** и выберите `jyotish-horoscope-claude-skill.zip`.

## Способ 3. Claude Project (удобно для агентства или работы в команде)

1. Создайте новый проект в **Claude → Projects → New Project**.
2. В поле **Project Instructions** вставьте текст из [`project-instructions.md`](project-instructions.md).
3. В **Project Knowledge** загрузите файлы:
   - либо 2 готовых файла из [`../../dist/`](../../dist/): `jyotish-knowledge-bundle.md` и `jyotish_pdf_builder.py`;
   - либо исходные файлы из [`../../skills/jyotish-horoscope/`](../../skills/jyotish-horoscope/) (`SKILL.md`, `references/`, `config/`, `schemas/`, `templates/report-styles.css`, `scripts/generate_pdf.py`, `scripts/calculate_chart_swisseph.py`, `scripts/verify_chart.py`, `modules/`).
4. Используйте отдельный чат на каждый клиентский заказ — общий контекст знаний кэшируется автоматически.
