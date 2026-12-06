#!/usr/bin/env node
/**
 * Build ready-to-use distribution packages for Claude, ChatGPT, and Gemini into dist/:
 *   1. dist/jyotish-horoscope-claude-skill.zip  (POSIX-clean ZIP for Claude Skills upload)
 *   2. dist/jyotish-knowledge-bundle.md         (Single-file Knowledge bundle for ChatGPT / Claude / Gemini)
 *   3. dist/jyotish_pdf_builder.py              (Self-contained Python PDF builder with embedded CSS + brand)
 *
 * Usage: node tools/build_dist.mjs
 */

import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const SKILL_ROOT = path.join(ROOT_DIR, 'skills', 'jyotish-horoscope');
const DIST_DIR = path.join(ROOT_DIR, 'dist');

const CLAUDE_SKILL_FILES = [
  'SKILL.md',
  'config/brand_profile.example.json',
  'config/product_tiers.json',
  'schemas/reading_request.schema.json',
  'schemas/jyotish_chart.schema.json',
  'schemas/report_content.schema.json',
  'references/01-intake-and-verification.md',
  'references/02-jyotish-analysis-framework.md',
  'references/03-report-structure-and-copy.md',
  'references/04-commercial-qa-and-ethics.md',
  'references/05-pdf-design-and-rendering.md',
  'references/06-russian-copy-style.md',
  'templates/report-styles.css',
  'scripts/generate_pdf.py',
  'scripts/calculate_chart_swisseph.py',
  'scripts/verify_chart.py',
  'scripts/render_report.mjs',
  'scripts/lint_copy.py',
  'scripts/check_report.py',
  'modules/ROADMAP.md',
  'modules/synastry/MODULE_SPEC.md',
  'modules/family/MODULE_SPEC.md'
];

const KNOWLEDGE_BUNDLE_FILES = [
  { path: 'references/01-intake-and-verification.md', title: '1. Сбор данных, точность времени и шлюз расчётов' },
  { path: 'references/02-jyotish-analysis-framework.md', title: '2. Методология 10-слойного анализа Джйотиш и таблица 12 Лагн' },
  { path: 'references/03-report-structure-and-copy.md', title: '3. Структура отчёта, тарифы и редакционные правила' },
  { path: 'references/04-commercial-qa-and-ethics.md', title: '4. Коммерческий QA-чеклист, этика, Упайи и апселл' },
  { path: 'references/05-pdf-design-and-rendering.md', title: '5. Дизайн PDF и сборка отчёта' },
  { path: 'references/06-russian-copy-style.md', title: '6. Русский текст отчёта без нейросетевой манеры' },
  { path: 'config/product_tiers.json', title: '7. Линейка тарифов (product_tiers.json)', lang: 'json' },
  { path: 'config/brand_profile.example.json', title: '8. Профиль бренда по умолчанию (brand_profile.example.json)', lang: 'json' },
  { path: 'schemas/jyotish_chart.schema.json', title: '9. Схема верифицированной карты (jyotish_chart.schema.json)', lang: 'json' },
  { path: 'schemas/report_content.schema.json', title: '10. Схема клиентского текста (report_content.schema.json)', lang: 'json' },
  { path: 'modules/synastry/MODULE_SPEC.md', title: '11. Модуль совместимости пары (synastry)' },
  { path: 'modules/family/MODULE_SPEC.md', title: '12. Модуль семейного анализа (family)' }
];

function writeZipPosix(entries, outputZipPath) {
  const localChunks = [];
  const centralChunks = [];
  let offset = 0;

  const now = new Date();
  const dosTime =
    ((now.getHours() & 0x1f) << 11) |
    ((now.getMinutes() & 0x3f) << 5) |
    ((now.getSeconds() >> 1) & 0x1f);
  const dosDate =
    (((Math.max(1980, now.getFullYear()) - 1980) & 0x7f) << 9) |
    (((now.getMonth() + 1) & 0x0f) << 5) |
    (now.getDate() & 0x1f);

  for (const { archiveName, data } of entries) {
    const cleanName = archiveName.replace(/\\/g, '/');
    const nameBuf = Buffer.from(cleanName, 'utf8');
    const crc = zlib.crc32(data) >>> 0;
    const compressed = zlib.deflateRawSync(data, { level: 9 });

    // Local file header (30 bytes + filename)
    const localHeader = Buffer.alloc(30);
    localHeader.writeUInt32LE(0x04034b50, 0);
    localHeader.writeUInt16LE(20, 4);        // version needed
    localHeader.writeUInt16LE(0x0800, 6);    // UTF-8 flag
    localHeader.writeUInt16LE(8, 8);         // deflate
    localHeader.writeUInt16LE(dosTime, 10);
    localHeader.writeUInt16LE(dosDate, 12);
    localHeader.writeUInt32LE(crc, 14);
    localHeader.writeUInt32LE(compressed.length, 18);
    localHeader.writeUInt32LE(data.length, 22);
    localHeader.writeUInt16LE(nameBuf.length, 26);
    localHeader.writeUInt16LE(0, 28);

    localChunks.push(localHeader, nameBuf, compressed);

    // Central directory header (46 bytes + filename)
    const cdHeader = Buffer.alloc(46);
    cdHeader.writeUInt32LE(0x02014b50, 0);
    cdHeader.writeUInt16LE(0x031e, 4);    // made by Unix, version 3.0
    cdHeader.writeUInt16LE(20, 6);        // version needed
    cdHeader.writeUInt16LE(0x0800, 8);    // UTF-8 flag
    cdHeader.writeUInt16LE(8, 10);        // deflate
    cdHeader.writeUInt16LE(dosTime, 12);
    cdHeader.writeUInt16LE(dosDate, 14);
    cdHeader.writeUInt32LE(crc, 16);
    cdHeader.writeUInt32LE(compressed.length, 20);
    cdHeader.writeUInt32LE(data.length, 24);
    cdHeader.writeUInt16LE(nameBuf.length, 28);
    cdHeader.writeUInt16LE(0, 30);
    cdHeader.writeUInt16LE(0, 32);
    cdHeader.writeUInt16LE(0, 34);
    cdHeader.writeUInt16LE(0, 36);
    cdHeader.writeUInt32LE((0o100644 << 16) >>> 0, 38); // regular file permissions
    cdHeader.writeUInt32LE(offset, 42);

    centralChunks.push(cdHeader, nameBuf);
    offset += localHeader.length + nameBuf.length + compressed.length;
  }

  const centralSize = centralChunks.reduce((acc, b) => acc + b.length, 0);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(centralSize, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);

  const fullBuffer = Buffer.concat([...localChunks, ...centralChunks, eocd]);
  fs.writeFileSync(outputZipPath, fullBuffer);
}

function buildClaudeSkillZip() {
  const entries = CLAUDE_SKILL_FILES.map((relPath) => {
    const absPath = path.join(SKILL_ROOT, relPath);
    if (!fs.existsSync(absPath)) {
      throw new Error(`Missing skill file: ${relPath}`);
    }
    return {
      archiveName: `jyotish-horoscope/${relPath.replace(/\\/g, '/')}`,
      data: fs.readFileSync(absPath)
    };
  });

  const zipPath = path.join(DIST_DIR, 'jyotish-horoscope-claude-skill.zip');
  writeZipPosix(entries, zipPath);
  console.log(`Built ${zipPath} (${entries.length} files, ${fs.statSync(zipPath).size} bytes)`);
}

function buildKnowledgeBundle() {
  const parts = [
    '# База знаний навыка «Джйотиш: персональный гороскоп и PDF-отчёт»',
    '',
    'Единый монолитный справочник для загрузки в ChatGPT (Custom GPT / Projects), Claude Projects и Gemini Gems.',
    '',
    '## Оглавление',
    ...KNOWLEDGE_BUNDLE_FILES.map((item) => `- ${item.title}`),
    ''
  ];

  for (const item of KNOWLEDGE_BUNDLE_FILES) {
    const absPath = path.join(SKILL_ROOT, item.path);
    const body = fs.readFileSync(absPath, 'utf8').trim();
    parts.push('---', '', `<!-- SOURCE: ${item.path} -->`, `## ${item.title}`, '');
    if (item.lang) {
      parts.push('```' + item.lang, body, '```', '');
    } else {
      parts.push(body, '');
    }
  }

  const outPath = path.join(DIST_DIR, 'jyotish-knowledge-bundle.md');
  fs.writeFileSync(outPath, parts.join('\n'), 'utf8');
  console.log(`Built ${outPath} (${fs.statSync(outPath).size} bytes)`);
}

function buildStandalonePdfBuilder() {
  const pySrc = fs.readFileSync(path.join(SKILL_ROOT, 'scripts', 'generate_pdf.py'), 'utf8');
  const cssB64 = fs.readFileSync(path.join(SKILL_ROOT, 'templates', 'report-styles.css')).toString('base64');

  const customBrand = path.join(SKILL_ROOT, 'config', 'brand_profile.json');
  const brandPath = fs.existsSync(customBrand)
    ? customBrand
    : path.join(SKILL_ROOT, 'config', 'brand_profile.example.json');
  const brandB64 = fs.readFileSync(brandPath).toString('base64');

  const outPy = pySrc
    .replace('EMBEDDED_CSS_B64 = None', `EMBEDDED_CSS_B64 = "${cssB64}"`)
    .replace('EMBEDDED_BRAND_B64 = None', `EMBEDDED_BRAND_B64 = "${brandB64}"`);

  if (!outPy.includes(cssB64) || !outPy.includes(brandB64)) {
    throw new Error('Failed to inject embedded CSS/Brand into jyotish_pdf_builder.py');
  }

  const outPath = path.join(DIST_DIR, 'jyotish_pdf_builder.py');
  fs.writeFileSync(outPath, outPy, 'utf8');
  console.log(`Built ${outPath} (${fs.statSync(outPath).size} bytes)`);
}

function main() {
  fs.mkdirSync(DIST_DIR, { recursive: true });
  buildClaudeSkillZip();
  buildKnowledgeBundle();
  buildStandalonePdfBuilder();
}

main();
