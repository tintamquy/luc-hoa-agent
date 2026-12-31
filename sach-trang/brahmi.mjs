// Chuyển bản Pali chữ Roman sang chữ Brahmi, từng âm một, rồi chuyển ngược để kiểm. Không dịch lại, nên hai bản luôn là một.
//   node sach-trang/brahmi.mjs
import { readFileSync, writeFileSync } from 'node:fs';
const c = (x) => String.fromCodePoint(x); const PHU = 'k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v'.split(' ').map((a, i) => [a, 0x11013 + i]).concat([['s', 0x11032], ['h', 0x11033], ['ḷ', 0x11034]]);
const NGUYEN = [['a', 0x11005, 0], ['ā', 0x11006, 0x11038], ['i', 0x11007, 0x1103a], ['ī', 0x11008, 0x1103b], ['u', 0x11009, 0x1103c], ['ū', 0x1100a, 0x1103d], ['e', 0x1100f, 0x11042], ['o', 0x11011, 0x11044]]; const M = c(0x11001); const TAT = c(0x11046);
const phu = new Map(PHU.map(([a, b]) => [a, c(b)])); const dung = new Map(NGUYEN.map(([a, b]) => [a, c(b)])); const dau = new Map(NGUYEN.map(([a, , b]) => [a, b ? c(b) : '']));
export function sang(chu) {
  let ra = ''; const x = chu.normalize('NFC').toLowerCase(); let i = 0;
  while (i < x.length) {
    const hai = x.slice(i, i + 2); const p = phu.has(hai) ? hai : phu.has(x[i]) ? x[i] : '';
    if (p) { i += p.length; ra += phu.get(p); if (dau.has(x[i])) { ra += dau.get(x[i]); i += 1; } else ra += TAT; continue; }
    if (dung.has(x[i])) ra += dung.get(x[i]); else if (x[i] === 'ṃ') ra += M; else if (/\d/.test(x[i])) ra += c(0x11066 + Number(x[i])); else if (x[i] === '.') ra += ` ${c(0x11047)}`; else if (/[\s#]/.test(x[i])) ra += x[i]; else if (!/[,‘’]/.test(x[i])) throw new Error(`Chữ lạ: ${x[i]} ở “${x.slice(Math.max(0, i - 12), i + 12)}”`);
    i += 1;
  }
  return ra;
}
const nguocPhu = new Map([...phu].map(([a, b]) => [b, a])); const nguocDung = new Map([...dung].map(([a, b]) => [b, a])); const nguocDau = new Map([...dau].filter(([, b]) => b).map(([a, b]) => [b, a]));
export function ve(chu) { const x = [...chu]; let ra = ''; for (let i = 0; i < x.length; i += 1) { if (nguocPhu.has(x[i])) { ra += nguocPhu.get(x[i]); if (x[i + 1] === TAT) i += 1; else if (nguocDau.has(x[i + 1])) { ra += nguocDau.get(x[i + 1]); i += 1; } else ra += 'a'; } else if (nguocDung.has(x[i])) ra += nguocDung.get(x[i]); else if (x[i] === M) ra += 'ṃ'; } return ra; }
const S = new URL('./', import.meta.url); const pi = readFileSync(new URL('pi.md', S), 'utf8').replace(/\r\n/g, '\n'); const than = pi.slice(pi.indexOf('# Pañca')); const bra = sang(than);
const chi = (x) => x.normalize('NFC').toLowerCase().replace(/[^a-zāīūṅñṭḍṇḷṃ]/g, ''); if (ve(bra) !== chi(than)) throw new Error('Chuyển ngược không khớp'); writeFileSync(new URL('pi-brahmi.md', S), `Ghi chú: chỉ đổi phần lời Pali. Phần chú nghĩa từ mới bằng tiếng Việt nằm ở bản chữ Roman. Dấu phẩy và dấu nháy bỏ đi vì chữ Brahmi không có. Mọi chữ cái đổi ngược lại đều khớp.\n\n${bra}`); console.log(`Brahmi: ${chi(than).length} chữ Roman, chuyển đi chuyển lại khớp hoàn toàn`);
