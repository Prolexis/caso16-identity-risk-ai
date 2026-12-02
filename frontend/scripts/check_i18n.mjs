import fs from 'node:fs';
import path from 'node:path';

const i18nPath = path.resolve('frontend/src/i18n.tsx');
const src = fs.readFileSync(i18nPath, 'utf8');

function extractDict(blockName) {
  const regex = new RegExp(`${blockName}:\\s*\\{([\\s\\S]*?)\\n  \\}`, 'm');
  const match = src.match(regex);
  if (!match) throw new Error(`No se encontró el diccionario ${blockName}`);
  const entries = {};
  const duplicates = [];
  for (const line of match[1].split('\n')) {
    const m = line.match(/^\s*'([^']+)':\s*'((?:[^'\\]|\\.)*)'/);
    if (m) {
      const [, k, v] = m;
      if (k in entries) duplicates.push(k);
      entries[k] = v;
    }
  }
  return { entries, duplicates };
}

const es = extractDict('es');
const en = extractDict('en');

const esKeys = new Set(Object.keys(es.entries));
const enKeys = new Set(Object.keys(en.entries));

const missingInEn = [...esKeys].filter((k) => !enKeys.has(k));
const missingInEs = [...enKeys].filter((k) => !esKeys.has(k));
const emptyInEs = [...esKeys].filter((k) => !es.entries[k].trim());
const emptyInEn = [...enKeys].filter((k) => !en.entries[k].trim());

const result = {
  totalKeysEs: esKeys.size,
  totalKeysEn: enKeys.size,
  duplicatesEs: es.duplicates,
  duplicatesEn: en.duplicates,
  missingInEn,
  missingInEs,
  emptyInEs,
  emptyInEn,
};

console.log(JSON.stringify(result, null, 2));

if (
  es.duplicates.length ||
  en.duplicates.length ||
  missingInEn.length ||
  missingInEs.length ||
  emptyInEs.length ||
  emptyInEn.length
) {
  process.exit(1);
}
