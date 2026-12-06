# Установка навыка в ChatGPT (Custom GPT и ChatGPT Projects)

## Вариант 1. Custom GPT (лучше всего для коммерческого потока и продаж)

1. Откройте ChatGPT → **Мои GPT (My GPTs)** → **Создать GPT (Create a GPT)** → вкладка **Настроить (Configure)**.
2. **Имя:** `Мастер Джйотиш · Коммерческие PDF-гороскопы` (или название вашего бренда).
3. **Инструкции (Instructions):** скопируйте содержимое файла [`system-instructions.md`](system-instructions.md) целиком. Оно специально уложено в лимит **< 8 000 символов** OpenAI.
4. **Загрузка файлов знаний (Knowledge):** загрузите следующие файлы проекта:
   - `references/01-intake-and-verification.md`
   - `references/02-jyotish-analysis-framework.md`
   - `references/03-report-structure-and-copy.md`
   - `references/04-commercial-qa-and-ethics.md`
   - `references/05-pdf-design-and-rendering.md`
   - `config/brand_profile.example.json` *(замените на ваш профиль бренда!)*
   - `config/product_tiers.json`
   - `schemas/jyotish_chart.schema.json`
   - `templates/report-styles.css`
   - `scripts/generate_pdf.py`
   - `modules/synastry/MODULE_SPEC.md` и `modules/family/MODULE_SPEC.md`
5. **Возможности (Capabilities):** обязательно включите **Интерпретатор кода и анализ данных (Code Interpreter & Data Analysis)** — именно он запускает `generate_pdf.py` и выдаёт файл `.pdf` для скачивания.
6. **Стартовые фразы (Conversation Starters):**
   - *«Создай полный натальный гороскоп в PDF»*
   - *«Экспресс-разбор Джйотиш по данным клиента»*
   - *«Проверить скриншот карты из AstroSage и собрать отчёт»*

> **Совет по монетизации:** создайте 2–3 копии `brand_profile.json` под разные тарифы или каналы продаж, или оставьте Custom GPT приватным («Только по ссылке» / «Только для меня») как свой производственный конвейер.

## Вариант 2. ChatGPT Projects (быстрый старт)

1. Создайте новый **Проект (Project)** в левом меню ChatGPT.
2. Вставьте [`system-instructions.md`](system-instructions.md) в **Инструкции проекта (Project Instructions)**.
3. Загрузите файлы из пункта 4 выше в **Файлы проекта (Project Files)**.
4. Каждый новый клиент — это отдельный чат внутри проекта: его данные и история не смешиваются с другими заказами.

## Примечание про эфемериды в контейнере ChatGPT
В стандартной песочнице ChatGPT библиотека `pyswisseph` обычно не предустановлена и доступ в сеть отключён. Поэтому для коммерческой точности используйте **Путь B**:
1. Получите таблицу/JSON/скриншот карты из **Jagannatha Hora** или **AstroSage** (Sidereal / Lahiri / Whole Sign).
2. Прикрепите её в чат к данным клиента.
3. GPT сверит карту, напишет глубокий разбор, сам вызовет `generate_pdf.py` в Code Interpreter и отдаст готовый коммерческий PDF.
