#!/usr/bin/env node
/**
 * Jyotish Horoscope Skill — Zero-Dependency HTML & PDF Report Renderer
 * Usage:
 *   node scripts/render_report.mjs <chart.json> <content.json> <brand.json> <output.html> [--pdf <output.pdf>]
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');

const SIGN_NAMES_RU = {
  1: 'Овен', 2: 'Телец', 3: 'Близнецы', 4: 'Рак',
  5: 'Лев', 6: 'Дева', 7: 'Весы', 8: 'Скорпион',
  9: 'Стрелец', 10: 'Козерог', 11: 'Водолей', 12: 'Рыбы'
};

const SHORT_PLANET_RU = {
  Sun: 'Сл', Moon: 'Лн', Mars: 'Мр', Mercury: 'Мк',
  Jupiter: 'Юп', Venus: 'Вн', Saturn: 'Ст', Rahu: 'Ра', Ketu: 'Ке'
};

const DIGNITY_RU_MAP = {
  exalted: 'Экзальтация',
  moolatrikona: 'Мулатрикона',
  own_sign: 'Собств. знак',
  great_friend: 'Большой друг',
  friend: 'Друг',
  neutral: 'Нейтрально',
  enemy: 'Враг',
  great_enemy: 'Сильн. враг',
  debilitated: 'Падение'
};

// North Indian Diamond chart geometry inside viewBox="0 0 400 400"
const HOUSE_COORDS = {
  1:  { signX: 200, signY: 178, textX: 200, textY: 96,  maxPerRow: 2 },
  2:  { signX: 105, signY: 88,  textX: 105, textY: 42,  maxPerRow: 2 },
  3:  { signX: 84,  signY: 108, textX: 42,  textY: 102, maxPerRow: 1 },
  4:  { signX: 176, signY: 204, textX: 98,  textY: 196, maxPerRow: 2 },
  5:  { signX: 84,  signY: 298, textX: 42,  textY: 294, maxPerRow: 1 },
  6:  { signX: 105, signY: 318, textX: 105, textY: 356, maxPerRow: 2 },
  7:  { signX: 200, signY: 226, textX: 200, textY: 298, maxPerRow: 2 },
  8:  { signX: 295, signY: 318, textX: 295, textY: 356, maxPerRow: 2 },
  9:  { signX: 316, signY: 298, textX: 358, textY: 294, maxPerRow: 1 },
  10: { signX: 224, signY: 204, textX: 302, textY: 196, maxPerRow: 2 },
  11: { signX: 316, signY: 108, textX: 358, textY: 102, maxPerRow: 1 },
  12: { signX: 295, signY: 88,  textX: 295, textY: 42,  maxPerRow: 2 }
};

function esc(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function readJson(filePath) {
  const raw = fs.readFileSync(filePath, 'utf8');
  return JSON.parse(raw);
}

function validateInputs(chart, content) {
  const missingChart = ['lagna', 'planets', 'panchanga', 'vimshottari_dasha'].filter((k) => !chart[k]);
  if (missingChart.length) {
    throw new Error(`В chart.json отсутствуют обязательные поля: ${missingChart.join(', ')}`);
  }
  if (!Array.isArray(chart.planets) || chart.planets.length !== 9) {
    throw new Error('В chart.json поле planets должно содержать ровно 9 планет (Сл..Ке).');
  }
  if (!content.chapters || !Array.isArray(content.chapters)) {
    throw new Error('В content.json отсутствует массив chapters.');
  }
}

function formatPlanetTag(p, isD9 = false) {
  const label = p.short_ru || SHORT_PLANET_RU[p.code] || p.code.slice(0, 2);
  let suffix = '';
  if (p.retrograde && p.code !== 'Rahu' && p.code !== 'Ketu') suffix += '(R)';
  if (!isD9) {
    if (p.dignity === 'exalted') suffix += '↑';
    else if (p.dignity === 'debilitated') suffix += '↓';
    if (p.combust) suffix += '°';
  }
  return `${label}${suffix}`;
}

function buildNorthIndianSvg(ascSignNum, planets, isD9 = false) {
  const houses = {};
  for (let h = 1; h <= 12; h++) {
    const signNum = ((ascSignNum - 1 + (h - 1)) % 12) + 1;
    houses[h] = { signNum, items: [] };
  }

  for (const p of planets) {
    const pSign = isD9 ? p.d9_sign_num : p.sign_num;
    if (!pSign) continue;
    const houseNum = ((pSign - ascSignNum + 12) % 12) + 1;
    houses[houseNum].items.push(formatPlanetTag(p, isD9));
  }

  const lines = [];
  lines.push('<svg class="chart-svg" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg" role="img">');
  lines.push('  <rect x="10" y="10" width="380" height="380" fill="var(--chart-fill)" stroke="var(--chart-stroke)" stroke-width="2.2"/>');
  lines.push('  <line x1="10" y1="10" x2="390" y2="390" stroke="var(--chart-stroke)" stroke-width="1.5"/>');
  lines.push('  <line x1="390" y1="10" x2="10" y2="390" stroke="var(--chart-stroke)" stroke-width="1.5"/>');
  lines.push('  <polygon points="200,10 10,200 200,390 390,200" fill="none" stroke="var(--chart-stroke)" stroke-width="1.8"/>');

  for (let h = 1; h <= 12; h++) {
    const cfg = HOUSE_COORDS[h];
    const hData = houses[h];
    lines.push(
      `  <text x="${cfg.signX}" y="${cfg.signY}" text-anchor="middle" font-size="11" font-weight="700" fill="var(--accent-strong)" font-family="Segoe UI, Arial, sans-serif">${hData.signNum}</text>`
    );

    if (hData.items.length > 0) {
      const rows = [];
      for (let i = 0; i < hData.items.length; i += cfg.maxPerRow) {
        rows.push(hData.items.slice(i, i + cfg.maxPerRow).join(' '));
      }
      const lineHeight = 14;
      const startY = cfg.textY - ((rows.length - 1) * lineHeight) / 2;
      rows.forEach((rowText, idx) => {
        lines.push(
          `  <text x="${cfg.textX}" y="${Math.round(startY + idx * lineHeight)}" text-anchor="middle" font-size="11.5" font-weight="600" fill="var(--text-main)" font-family="Segoe UI, Arial, sans-serif">${esc(rowText)}</text>`
        );
      });
    }
  }

  lines.push('</svg>');
  return lines.join('\n');
}

function renderHtml(chart, content, brand, cssText) {
  const theme = brand.theme || 'ivory_gold';
  const subject = chart.subject || {};
  const lagna = chart.lagna || {};
  const panchanga = chart.panchanga || {};
  const dashas = chart.vimshottari_dasha || {};
  const confidence = subject.time_confidence || 'A';
  const isChandraMode = confidence === 'C';

  const confidenceLabels = {
    A: 'Высокая точность (A): D1 + D9 + D10',
    B: 'Приблизительное время (B): требуется учёт границ',
    C: 'Время неизвестно (C): разбор от Луны и Солнца'
  };

  const d1Asc = isChandraMode
    ? (chart.planets.find((p) => p.code === 'Moon')?.sign_num || 1)
    : lagna.sign_num;
  const d1Title = isChandraMode ? 'Лунная карта (Чандра-Лагна)' : 'Карта рождения D1 (Раши)';
  const d1Subtitle = isChandraMode
    ? `Отсчёт от знака Луны: ${SIGN_NAMES_RU[d1Asc] || ''}`
    : `Восходящий знак: ${lagna.sign_ru} (${lagna.degree_formatted || lagna.degree + '°'})`;

  const d1Svg = buildNorthIndianSvg(d1Asc, chart.planets, false);

  let d9BlockHtml = '';
  if (!isChandraMode && lagna.d9_lagna_sign_num) {
    const d9Svg = buildNorthIndianSvg(lagna.d9_lagna_sign_num, chart.planets, true);
    d9BlockHtml = `
      <div class="chart-box">
        <div class="chart-box-title">Карта зрелости и брака D9 (Навамша)</div>
        <div class="chart-box-subtitle">Лагна D9: ${esc(lagna.d9_lagna_sign_ru || SIGN_NAMES_RU[lagna.d9_lagna_sign_num])}</div>
        ${d9Svg}
      </div>`;
  } else {
    d9BlockHtml = `
      <div class="chart-box">
        <div class="chart-box-title">Режим без времени рождения</div>
        <div class="chart-box-subtitle">Карта D9 (Навамша) не строится</div>
        <div style="padding: 48px 14px; font-size: 9pt; color: var(--text-muted); text-align: left;">
          Для построения дробных карт D9 и сетки домов от Асцендента необходимо время рождения с точностью до нескольких минут.
          В этом отчёте вся аналитика опирается на устойчивые космические ритмы дня рождения, положение Луны (Чандра-Лагну),
          Солнца и планетные сочетания.
        </div>
      </div>`;
  }

  const planetRows = chart.planets.map((p) => {
    const flags = [];
    if (p.retrograde && p.code !== 'Rahu' && p.code !== 'Ketu') flags.push('R');
    if (p.combust) flags.push('Сожж.');
    if (p.vargottama) flags.push('Варготтама');
    if (p.chara_karaka) flags.push(p.chara_karaka);
    const digRu = p.dignity_ru || DIGNITY_RU_MAP[p.dignity] || p.dignity;
    return `
      <tr>
        <td><strong>${esc(p.code_ru)}</strong>${flags.length ? ` <span class="tag">${esc(flags.join(' · '))}</span>` : ''}</td>
        <td>${esc(p.sign_ru)}</td>
        <td>${esc(p.degree_formatted || `${Number(p.degree).toFixed(2)}°`)}</td>
        <td>${isChandraMode ? '—' : esc(p.house)}</td>
        <td>${esc(p.nakshatra)} (${esc(p.pada)})</td>
        <td>${esc(digRu)}</td>
        <td>${isChandraMode || !p.d9_sign_num ? '—' : esc(p.d9_sign_ru || SIGN_NAMES_RU[p.d9_sign_num])}</td>
      </tr>`;
  }).join('');

  const dashaRows = (dashas.timeline_3_5_years || []).map((d) => `
    <tr>
      <td><strong>${esc(d.mahadasha)} / ${esc(d.antardasha)}</strong></td>
      <td>${esc(d.start)} — ${esc(d.end)}</td>
      <td>${esc(d.theme)}</td>
    </tr>`).join('');

  const yogasHtml = (chart.yogas && chart.yogas.length)
    ? `<div class="summary-box" style="margin-top: 12px;">
         <div class="section-eyebrow">Ключевые комбинации (Йоги карты)</div>
         <ul class="bullet-list">
           ${chart.yogas.map((y) => `<li><strong>${esc(y.name)}</strong> (${esc((y.planets || []).join(' + '))}): ${esc(y.summary)}</li>`).join('')}
         </ul>
       </div>`
    : '';

  const qs = content.quick_summary || {};
  const chaptersHtml = (content.chapters || []).map((ch) => {
    const sectionsHtml = (ch.sections || []).map((sec) => {
      const paragraphsHtml = (sec.paragraphs || []).map((p) => `<p>${esc(p)}</p>`).join('');
      const calloutHtml = sec.callout
        ? `<div class="callout ${sec.callout.type === 'warning' ? 'warning' : ''}">
             <div class="callout-title">${esc(sec.callout.title)}</div>
             <p>${esc(sec.callout.text)}</p>
           </div>`
        : '';
      return `
        <div class="topic-block">
          <h3 class="topic-heading">${esc(sec.heading)}</h3>
          ${sec.indicator_badge ? `<div class="indicator-pill">${esc(sec.indicator_badge)}</div>` : ''}
          ${paragraphsHtml}
          ${calloutHtml}
        </div>`;
    }).join('');

    return `
      <section class="chapter">
        <div class="chapter-header">
          <div class="chapter-num">Глава ${esc(ch.number || '')}</div>
          <h2 class="chapter-title">${esc(ch.title)}</h2>
        </div>
        ${ch.lead ? `<p class="chapter-lead">${esc(ch.lead)}</p>` : ''}
        ${sectionsHtml}
      </section>`;
  }).join('');

  const planHtml = (content.plan_90_days && content.plan_90_days.length)
    ? `<section class="chapter">
         <div class="chapter-header">
           <div class="chapter-num">Практикум</div>
           <h2 class="chapter-title">План гармоничных шагов на 90 дней</h2>
         </div>
         <div class="plan-grid">
           ${content.plan_90_days.map((ph) => `
             <div class="plan-card">
               <div class="plan-card-title">${esc(ph.phase)}</div>
               <ul>${(ph.actions || []).map((a) => `<li>${esc(a)}</li>`).join('')}</ul>
             </div>`).join('')}
         </div>
       </section>`
    : '';

  const glossaryHtml = (content.glossary && content.glossary.length)
    ? `<section class="chapter">
         <div class="chapter-header">
           <div class="chapter-num">Справочник</div>
           <h2 class="chapter-title">Краткий глоссарий терминов</h2>
         </div>
         <div class="glossary-grid">
           ${content.glossary.map((g) => `
             <div class="glossary-item">
               <span class="glossary-term">${esc(g.term)}:</span> ${esc(g.meaning)}
             </div>`).join('')}
         </div>
       </section>`
    : '';

  const upsell = brand.upsell_offer || {};
  const upsellHtml = upsell.title
    ? `<div class="upsell-box">
         <div class="section-eyebrow">Продолжение работы</div>
         <h3 style="margin-bottom: 4px;">${esc(upsell.title)}</h3>
         <p style="margin: 0 0 8px 0; font-size: 9.2pt;">${esc(upsell.description)}</p>
         <div class="upsell-options">
           ${(upsell.options || []).map((opt) => `
             <div class="upsell-item">
               <strong>${esc(opt.name)}</strong>
               <span>${esc(opt.summary)}</span>
             </div>`).join('')}
         </div>
         <div style="font-size: 9pt; font-weight: 600; color: var(--accent-strong);">
           ${esc(upsell.cta_text || '')} ${brand.contact_telegram ? `· ${esc(brand.contact_telegram)}` : ''} ${brand.contact_website ? `· ${esc(brand.contact_website)}` : ''}
         </div>
       </div>`
    : '';

  return `<!DOCTYPE html>
<html lang="ru" data-theme="${esc(theme)}" data-footer="${esc(brand.footer_note || brand.brand_name || '')}">
<head>
  <meta charset="UTF-8">
  <title>${esc(content.report_title || 'Гороскоп Джйотиш')} — ${esc(subject.name || '')}</title>
  <style>${cssText}</style>
</head>
<body>
  <section class="cover-page">
    <div>
      <div class="cover-brand">${esc(brand.brand_name || 'Джйотиш Студия')}</div>
      <div class="cover-tagline">${esc(brand.tagline || '')}</div>
    </div>

    <div class="cover-hero">
      <div class="cover-kicker">${esc(brand.author_title || 'Ведическая астрология Джйотиш')}</div>
      <h1 class="cover-title">${esc(content.report_title || 'Персональный гороскоп Джйотиш')}</h1>
      <div class="cover-client-name">${esc(subject.name || 'Клиент')}</div>
      <p class="cover-subtitle">${esc(content.report_subtitle || '')}</p>
    </div>

    <div>
      <div class="cover-card">
        <div class="cover-meta-grid">
          <div>
            <div class="cover-meta-label">Дата и время рождения</div>
            <div class="cover-meta-value">${esc(subject.birth_date || '')}${subject.birth_time ? `, ${esc(subject.birth_time)}` : ' (время не указано)'}</div>
          </div>
          <div>
            <div class="cover-meta-label">Место рождения</div>
            <div class="cover-meta-value">${esc(subject.birth_place || '')}</div>
          </div>
          <div>
            <div class="cover-meta-label">Система расчёта</div>
            <div class="cover-meta-value">Сидерический зодиак · Лахири · Whole Sign</div>
          </div>
          <div>
            <div class="cover-meta-label">Точность исходных данных</div>
            <div class="cover-meta-value">${esc(confidenceLabels[confidence] || confidence)}</div>
          </div>
        </div>
      </div>
      <div class="cover-footer" style="margin-top: 14px;">
        <span>${esc(brand.contact_website || '')} ${brand.contact_telegram ? `· ${esc(brand.contact_telegram)}` : ''}</span>
        <span>Дата выпуска: ${esc(content.generated_date || '')}</span>
      </div>
    </div>
  </section>

  <main class="content-wrap">
    ${content.time_accuracy_banner ? `<div class="accuracy-banner">${esc(content.time_accuracy_banner)}</div>` : ''}

    <section class="summary-box">
      <div class="section-eyebrow">Ваша карта за 2 минуты</div>
      <h2 class="summary-headline">${esc(qs.headline || 'Ключевые акценты гороскопа')}</h2>
      <div class="summary-cards">
        <div class="mini-card">
          <div class="mini-card-title">Главная опора</div>
          <p>${esc(qs.superpower || '')}</p>
        </div>
        <div class="mini-card">
          <div class="mini-card-title">Зона роста</div>
          <p>${esc(qs.growth_zone || '')}</p>
        </div>
        <div class="mini-card">
          <div class="mini-card-title">Вектор периода</div>
          <p>${esc(qs.year_focus || '')}</p>
        </div>
      </div>
      ${(qs.key_bullets && qs.key_bullets.length)
        ? `<ul class="bullet-list">${qs.key_bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>`
        : ''}
    </section>

    <section class="charts-section">
      <div class="section-eyebrow">Астрологический паспорт</div>
      <h2 style="font-size: 15pt; margin-bottom: 10px;">Натальная геометрия и положение планет</h2>

      <div class="panchanga-bar">
        <div class="panchanga-cell"><div class="panchanga-label">День (Вара)</div><div class="panchanga-val">${esc(panchanga.vara)}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Лунные сутки</div><div class="panchanga-val">${esc(panchanga.tithi)}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Накшатра Луны</div><div class="panchanga-val">${esc(panchanga.nakshatra)} (${esc(panchanga.pada)})</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Йога</div><div class="panchanga-val">${esc(panchanga.yoga || '—')}</div></div>
        <div class="panchanga-cell"><div class="panchanga-label">Текущая Даша</div><div class="panchanga-val">${esc(dashas.current_mahadasha?.lord_ru || '')} / ${esc(dashas.current_antardasha?.lord_ru || '')}</div></div>
      </div>

      <div class="charts-grid">
        <div class="chart-box">
          <div class="chart-box-title">${esc(d1Title)}</div>
          <div class="chart-box-subtitle">${esc(d1Subtitle)}</div>
          ${d1Svg}
        </div>
        ${d9BlockHtml}
      </div>

      <div style="font-size: 8pt; color: var(--text-muted); margin: -8px 0 10px 0;">
        Обозначения: Сл — Солнце, Лн — Луна, Мр — Марс, Мк — Меркурий, Юп — Юпитер, Вн — Венера, Ст — Сатурн, Ра — Раху, Ке — Кету; (R) — ретроградность, ↑ — экзальтация, ↓ — падение, ° — сожжение.
      </div>

      <table class="data-table">
        <thead>
          <tr>
            <th>Планета</th>
            <th>Знак (D1)</th>
            <th>Градус</th>
            <th>Дом</th>
            <th>Накшатра (Пада)</th>
            <th>Состояние</th>
            <th>Знак (D9)</th>
          </tr>
        </thead>
        <tbody>${planetRows}</tbody>
      </table>

      ${dashaRows ? `
        <table class="data-table">
          <thead>
            <tr>
              <th>Период (Махадаша / Антардаша)</th>
              <th>Даты</th>
              <th>Ключевая тема периода</th>
            </tr>
          </thead>
          <tbody>${dashaRows}</tbody>
        </table>` : ''}

      ${yogasHtml}
    </section>

    ${chaptersHtml}
    ${planHtml}
    ${glossaryHtml}
    ${upsellHtml}

    <div class="disclaimer-box">
      <strong>Важное примечание:</strong> ${esc(brand.disclaimer_text || '')}
    </div>
  </main>
</body>
</html>`;
}

function findBrowserExecutable() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser'
  ].filter(Boolean);

  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  return null;
}

function main() {
  const args = process.argv.slice(2);
  if (args.length < 4) {
    console.error('Использование: node scripts/render_report.mjs <chart.json> <content.json> <brand.json> <output.html> [--pdf <output.pdf>]');
    process.exit(1);
  }

  const [chartPath, contentPath, brandPath, outputHtmlPath] = args;
  const pdfIdx = args.indexOf('--pdf');
  const outputPdfPath = pdfIdx !== -1 ? args[pdfIdx + 1] : null;

  const chart = readJson(path.resolve(chartPath));
  const content = readJson(path.resolve(contentPath));
  const brand = readJson(path.resolve(brandPath));
  validateInputs(chart, content);

  const cssPath = path.join(ROOT_DIR, 'templates', 'report-styles.css');
  const cssText = fs.readFileSync(cssPath, 'utf8');
  const html = renderHtml(chart, content, brand, cssText);

  const absHtmlPath = path.resolve(outputHtmlPath);
  fs.mkdirSync(path.dirname(absHtmlPath), { recursive: true });
  fs.writeFileSync(absHtmlPath, html, 'utf8');
  console.log(`HTML отчёт сохранён: ${absHtmlPath}`);

  if (outputPdfPath) {
    const browser = findBrowserExecutable();
    if (!browser) {
      console.error('Chrome/Edge не найден для печати PDF. Откройте HTML в браузере и сохраните в PDF, либо задайте CHROME_PATH.');
      process.exit(2);
    }
    const absPdfPath = path.resolve(outputPdfPath);
    fs.mkdirSync(path.dirname(absPdfPath), { recursive: true });
    const fileUrl = 'file:///' + absHtmlPath.replace(/\\/g, '/');

    execFileSync(
      browser,
      [
        '--headless=new',
        '--disable-gpu',
        '--no-sandbox',
        '--no-pdf-header-footer',
        `--print-to-pdf=${absPdfPath}`,
        fileUrl
      ],
      { stdio: 'pipe' }
    );
    const stat = fs.statSync(absPdfPath);
    console.log(`PDF отчёт сохранён: ${absPdfPath} (${stat.size} байт)`);
  }
}

main();
