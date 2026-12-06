# Установка навыка в Gemini (Gemini CLI, Antigravity и Gemini Gems)

## Вариант 1. Gemini CLI — установка одной командой

Репозиторий содержит [`../../gemini-extension.json`](../../gemini-extension.json), [`../../GEMINI.md`](../../GEMINI.md) и папку `skills/jyotish-horoscope/`:
```bash
gemini extensions install https://github.com/a6xa3/jyotish-horoscope-skill
```
Или только как Agent Skill:
```bash
gemini skills install https://github.com/a6xa3/jyotish-horoscope-skill.git
```

## Вариант 2. Antigravity — установка как плагина

Репозиторий содержит корневой манифест [`../../plugin.json`](../../plugin.json):
- **macOS / Linux:**
  ```bash
  git clone https://github.com/a6xa3/jyotish-horoscope-skill ~/.gemini/config/plugins/jyotish-horoscope
  ```
- **Windows (PowerShell):**
  ```powershell
  git clone https://github.com/a6xa3/jyotish-horoscope-skill "$env:USERPROFILE\.gemini\config\plugins\jyotish-horoscope"
  ```
- Либо через универсальный установщик: `npx skills add a6xa3/jyotish-horoscope-skill -a antigravity`.

Агент автоматически увидит навык, подключит справочники из `skills/jyotish-horoscope/references/` и через `skills/jyotish-horoscope/scripts/render_report.mjs` + Chrome Headless соберёт готовый брендированный `.pdf`.

## Вариант 3. Google Gemini Gems (веб-интерфейс Gemini)

1. Откройте **Gemini** → **Менеджер Gem-ботов (Gem manager)** → **Создать Gem (New Gem)**.
2. **Название:** `Джйотиш Мастер · Коммерческие гороскопы`.
3. **Инструкции (Instructions):** вставьте содержимое [`gem-instructions.md`](gem-instructions.md).
4. **Знания (Knowledge / Add files):** прикрепите [`../../dist/jyotish-knowledge-bundle.md`](../../dist/jyotish-knowledge-bundle.md) (или файлы из `skills/jyotish-horoscope/`).
5. Нажмите **Сохранить (Save)**.
6. Если веб-версия Gem не отдаёт PDF напрямую, попросите Gem сгенерировать `chart.json` + `content.json`, а локально соберите PDF одной командой:
   ```powershell
   node skills/jyotish-horoscope/scripts/render_report.mjs chart.json content.json skills/jyotish-horoscope/config/brand_profile.example.json report.html --pdf report.pdf
   ```
