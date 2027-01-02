// Trang của Công ty Lục Hoà Agent. Trò chuyện nằm giữa: giám đốc nhắn việc, công ty trả lời ngay bên dưới.
// Bảng việc, văn phòng 3D và sổ sách của công ty là các tab, mở khi cần. Cảnh 3D thu nhỏ ở góc trái.
import type { May, Nguoi, Nhin } from './canh.ts';
import { Canh, dangDungYen, datDungYen } from './canh.ts';
import { batTieng, coThu, daDongY, datTieng, dongY, dungThu, im, noi, thu } from './tieng.ts';

interface Viec { ma: string; ten: string; nguoi: string; trang: string; tom: string; de_y: string[]; nghi: boolean; phieu: number; ban: string[]; claude: string; /** Chỉ lõi Rattle gửi. */ bai_hoc?: string; chung?: boolean; rieng?: boolean }
interface Tinh { nhan_vien: Nguoi[]; may: May[]; duyet: Viec[]; claude: Viec[]; cho: Viec[]; dung: Viec[]; chua_thuan: Viec[]; nguyen_tac: string; chuoi: { nguyen: boolean; khoi: number; dut?: number; duyet: { ngay: string; dat: boolean; thuan: number; tong: number; vang: number; y_kien: string[] } | null }; ky_cuong: { nhac: number; loai: number; theo: { ten: string; nhac: number; loai: number }[]; gan: { luc: string; loai: string; ten: string; dieu: string; ma: string; loi?: string }[] }; sao_luu?: { ngay: string; loi: string }; xong: Viec[]; chua_chia: string[]; xin: { ma: string; noi: string }[]; luot: { opus: number; tran: number; nha: number; gemini: number; tran_gemini: number }; ke: string[];
  /** Chỉ lõi Rattle mới gửi các mục dưới đây. Bản Python không có, nên trang tự ẩn các nút liên quan. */
  da_lap?: boolean; can_ngay?: boolean; ngay?: string; hom_nay?: string; da_bo?: Viec[]; mo_hinh?: { ten: string; tran: number; dung: number }[];
  /** Phép chung: Ban quản trị bỏ phiếu một lần cho việc thường. */
  phep?: { con: boolean; hoi: boolean; y: string[]; van: string } }
interface ChiTiet { ten: string; nguoi: string; trang: string; giao: string; ket_qua: string; dien_bien: string; da_lam?: string[] }

const app = document.querySelector<HTMLDivElement>('#app')!;
const tao = <K extends keyof HTMLElementTagNameMap>(the: K, thuoc: Record<string, unknown> = {}, ...con: (Node | string | null | false | undefined)[]): HTMLElementTagNameMap[K] => {
  const e = document.createElement(the);
  for (const [k, v] of Object.entries(thuoc)) { if (v === undefined || v === false || v === null) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v as EventListener); else if (k === 'class') e.className = String(v); else e.setAttribute(k, v === true ? '' : String(v)); }
  for (const c of con) if (c) e.append(c);
  return e;
};
class CanMa extends Error {}
async function goi<T>(duong: string, than?: unknown): Promise<T> {
  const r = await fetch(`/api/${duong}`, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json', 'x-ct': '1' }, body: JSON.stringify(than) }).catch(() => { throw new Error('Không nối được tới công ty. Kiểm tra máy chạy công ty có đang bật không.'); });
  const x = await r.json().catch(() => ({})) as T & { loi?: string };
  if (r.status === 401 && duong !== 'vao') throw new CanMa();
  if (!r.ok) throw new Error(x.loi ?? 'Có lỗi, bạn thử lại.');
  return x;
}
let henBao = 0;
function bao(noi: string, loi = false): void { document.querySelector('.bao')?.remove(); const e = tao('p', { class: 'bao', role: 'status', 'data-loi': loi }, noi); document.body.append(e); clearTimeout(henBao); henBao = window.setTimeout(() => e.remove(), loi ? 6000 : 3500); }
// ---------- Chữ và hộp ----------
const dongTrong = (x: string): HTMLElement => tao('p', { class: 'rong' }, x);
/** Bài viết theo lối markdown đơn giản: đậm, đầu mục, danh sách, bảng, đoạn mã. Dựng bằng nút chữ, không chèn HTML. */
function bai(x: string): HTMLElement {
  const o = tao('div', { class: 'bai' }); let bang: HTMLTableElement | null = null; let ma: string[] | null = null;
  const chu = (s: string): Node[] => s.split(/(\*\*[^*]+\*\*|`[^`]+`)/).filter(Boolean).map((y) => /^\*\*.+\*\*$/.test(y) ? tao('b', {}, y.slice(2, -2)) : /^`.+`$/.test(y) ? tao('code', {}, y.slice(1, -1)) : document.createTextNode(y));
  for (const d of x.split('\n')) {
    if (/^\s*```/.test(d)) { if (ma) { o.append(tao('pre', {}, ma.join('\n'))); ma = null; } else ma = []; continue; }
    if (ma) { ma.push(d); continue; }
    if (/^\s*\|.*\|\s*$/.test(d)) { if (/^[\s|:-]+$/.test(d)) continue; if (!bang) { bang = tao('table'); o.append(tao('div', { class: 'bang' }, bang)); } const h = tao('tr'); for (const y of d.trim().slice(1, -1).split('|')) h.append(tao(bang.rows.length ? 'td' : 'th', {}, ...chu(y.trim()))); bang.append(h); continue; } bang = null;
    const t = d.trim(); const so = /^(\d{1,2})[.)] (.+)$/.exec(t); if (!t || /^-{3,}$/.test(t)) continue;
    if (/^#+ /.test(t)) o.append(tao('h4', {}, ...chu(t.replace(/^#+ /, '')))); else if (/^[-*•] /.test(t)) o.append(tao('li', {}, ...chu(t.slice(2)))); else if (so) o.append(tao('p', { class: 'so' }, tao('span', {}, `${so[1]}.`), tao('span', {}, ...chu(so[2]!)))); else if (t.startsWith('> ')) o.append(tao('blockquote', {}, ...chu(t.slice(2)))); else o.append(tao('p', {}, ...chu(t)));
  }
  if (ma) o.append(tao('pre', {}, ma.join('\n')));
  return o;
}
let moRa: HTMLElement | null = null;
function hop(ten: string, ...con: (Node | null)[]): void { moRa?.remove(); const dong = () => { im(); moRa?.remove(); moRa = null; }; moRa = tao('div', { class: 'mo', role: 'dialog', 'aria-label': ten, onclick: (e: Event) => { if (e.target === moRa) dong(); } }, tao('div', {}, tao('header', {}, tao('h2', {}, ten), tao('button', { class: 'nut', type: 'button', onclick: dong }, 'Đóng')), ...con)); document.body.append(moRa); }
addEventListener('keydown', (e) => { if (e.key === 'Escape') { moRa?.remove(); moRa = null; } });
const TEN_TRANG: Record<string, string> = { moi: 'Đang chờ làm', 'cho-phieu': 'Ban quản trị đang bàn', 'chua-thuan': 'Ban quản trị chưa thuận', 'cho-giam-doc': 'Chờ bạn duyệt', 'cho-claude': 'Claude trên máy Windows đang giữ', xong: 'Đã xong', dung: 'Đang dừng', 'da-bo': 'Đã bỏ' };
const daLam = (x: ChiTiet): HTMLElement | null => x.da_lam?.length ? tao('details', {}, tao('summary', {}, `Lệnh đã chạy, trang đã mở (${x.da_lam.length})`), tao('ul', { class: 'ke' }, ...x.da_lam.map((y) => tao('li', {}, y)))) : null;
async function xemViec(ma: string): Promise<void> { try { const x = await goi<ChiTiet>(`viec/${ma}`); hop(x.ten, tao('p', { class: 'rong' }, `${ma}, ${x.nguoi} làm. ${TEN_TRANG[x.trang] ?? ''}.`), tao('p', {}, tao('b', {}, 'Bạn giao: '), x.giao), x.ket_qua ? tao('div', { class: 'hang' }, nutNghe(() => x.ket_qua), nutChep(x.ket_qua)) : null, x.ket_qua ? bai(x.ket_qua) : dongTrong('Chưa có kết quả.'), daLam(x), tao('details', {}, tao('summary', {}, 'Diễn biến'), bai(x.dien_bien)), doiViec(ma, x)); } catch (e) { bao((e as Error).message, true); } }

let tinh: Tinh | null = null; let ve: () => void = () => {}; let taiLai: () => Promise<void> = async () => {};
const lam = async (duong: string, than: unknown, xong: string): Promise<boolean> => { try { await goi(duong, than); bao(xong); await taiLai(); return true; } catch (e) { bao((e as Error).message, true); return false; } };
const dongHop = (): void => { im(); moRa?.remove(); moRa = null; };
/** Nói thêm, đổi người, dừng, bỏ. Gập lại trong "Xem đủ" vì ít khi cần. */
function doiViec(ma: string, x: { nguoi: string; trang: string }): HTMLElement | null {
  const t = tinh; if (!t || t.da_lap === undefined) return null;
  const gui = (duong: string, than: object, xong: string) => void lam(duong, { ma, ...than }, xong).then((k) => { if (k) dongHop(); });
  const nghi = ['dung', 'da-bo', 'xong'].includes(x.trang); const moLai = nghi ? ' Việc này sẽ mở lại từ đầu.' : '';
  const them = tao('textarea', { rows: 2, maxlength: 400, required: true, placeholder: 'Bạn muốn thêm hoặc sửa gì?', 'aria-label': 'Nói thêm' });
  const chon = tao('select', { 'aria-label': 'Người làm mới', required: true }, tao('option', { value: '' }, 'Chọn người'), ...t.nhan_vien.filter((n) => n.lam_bai && n.ten !== x.nguoi).map((n) => tao('option', { value: n.ten }, `${n.ten}, ${n.phong}`)));
  const vi = tao('input', { maxlength: 400, required: true, placeholder: 'Vì sao đổi?', 'aria-label': 'Lý do đổi người' });
  let chac = false; const bo = tao('button', { class: 'nut', type: 'button', onclick: () => { if (chac) gui('xet', { lam: 'bo' }, 'Đã bỏ việc này.'); else { chac = true; bo.textContent = 'Bấm lần nữa để bỏ'; } } }, 'Bỏ việc');
  return tao('details', { class: 'doi' }, tao('summary', {}, 'Đổi việc này'),
    tao('form', { onsubmit: (e: Event) => { e.preventDefault(); gui('xet', { lam: 'lai', ly_do: them.value }, 'Đã gửi. Ban quản trị xét lại.'); } }, tao('b', {}, nghi ? 'Cho làm lại' : 'Nói thêm'), them, tao('small', {}, `Ban quản trị bỏ phiếu lại.${moLai}`), tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh' }, 'Gửi'))),
    tao('form', { onsubmit: (e: Event) => { e.preventDefault(); gui('doi', { nguoi: chon.value, ly_do: vi.value }, `Đã đổi sang ${chon.value}.`); } }, tao('b', {}, 'Đổi người làm'), chon, vi, tao('small', {}, `Ban quản trị bỏ phiếu lại.${moLai}`), tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh' }, 'Đổi người'))),
    x.trang === 'da-bo' ? null : tao('div', { class: 'hang' }, nghi ? null : tao('button', { class: 'nut', type: 'button', onclick: () => gui('xet', { lam: 'dung' }, 'Đã dừng việc này.') }, 'Dừng lại'), bo));
}
/** Lõi không tự tin đồng hồ máy khi mở sổ mới hoặc khi ngày nhảy xa. Giám đốc nhìn lịch rồi bấm. */
function theNgay(t: Tinh): HTMLElement {
  const n = (t.hom_nay ?? '').split('-').reverse().join('/');
  return tao('div', { class: 'can', 'data-ngay': true }, tao('h3', {}, `Hôm nay là ngày ${n}, đúng không?`), tao('p', {}, 'Cả đội đợi bạn xác nhận rồi mới gọi AI. Nếu ngày sai thì đừng bấm, đồng hồ máy chủ cần chỉnh lại.'), tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh', type: 'button', onclick: () => void lam('ngay', { ngay: t.hom_nay }, 'Đã xác nhận ngày.') }, 'Đúng')));
}
const TEN_AI: Record<string, string> = { opus: 'Claude', gemini: 'Gemini', nha: 'AI miễn phí' };
function doiTran(m: { ten: string; tran: number; dung: number }): void {
  const ten = TEN_AI[m.ten] ?? m.ten; const o = tao('input', { type: 'number', min: 0, max: 10000, step: 1, required: true, value: m.tran, 'aria-label': `Số lượt ${ten} mỗi ngày` });
  hop(`${ten}: số lượt mỗi ngày`, tao('p', {}, `Hôm nay đã dùng ${m.dung} trên ${m.tran} lượt. Hết lượt thì đội đợi sang ngày mai.`), tao('form', { class: 'doi', onsubmit: (e: Event) => { e.preventDefault(); void lam('tran', { ten: m.ten, tran: Number(o.value) }, 'Đã đổi.').then((k) => { if (k) dongHop(); }); } }, o, tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh' }, 'Đổi'))));
}
/** Bài học chỉ được nhớ khi giám đốc nhận bài, nên phải thấy trước khi bấm, và bỏ được. */
const dungNho = new Set<string>();
const nho = (v: Viec): HTMLElement | null => v.bai_hoc ? tao('label', { class: 'nho' }, tao('input', { type: 'checkbox', checked: !dungNho.has(v.ma), onchange: (e: Event) => { if ((e.target as HTMLInputElement).checked) dungNho.delete(v.ma); else dungNho.add(v.ma); } }), tao('span', {}, `${v.nguoi} sẽ nhớ cho lần sau: ${v.bai_hoc}`)) : null;
const nhan = (v: Viec, xong: string): void => void lam('xet', { ma: v.ma, lam: 'nhan', nho: !dungNho.has(v.ma) }, xong).then((k) => { if (k) dungNho.delete(v.ma); });
/** Hai cột ngang cho mỗi điều: được nhắc và bị loại. Số ghi bằng chữ cạnh cột, nên không phải nhìn màu mới hiểu. */
function kyCuong(k: Tinh['ky_cuong']): HTMLElement {
  const lon = Math.max(1, ...k.theo.flatMap((x) => [x.nhac, x.loai])); const cot = (so: number, loai: string) => tao('span', { class: 'cot-so' }, tao('i', { 'data-loai': loai, style: `width: ${(so / lon) * 100}%` }), tao('b', {}, String(so)));
  return tao('div', { class: 'ky-cuong' }, tao('p', {}, `${k.nhac} lần được nhắc nhở, ${k.loai} người bị loại.`), k.nhac + k.loai ? tao('div', { role: 'table', 'aria-label': 'Số lần theo từng điều' }, tao('p', { class: 'chu-giai' }, tao('i', { 'data-loai': 'nhac' }), 'Được nhắc', tao('i', { 'data-loai': 'loai' }), 'Bị loại'), ...k.theo.filter((x) => x.nhac + x.loai).map((x) => tao('div', { role: 'row', class: 'hang-so' }, tao('span', {}, x.ten), cot(x.nhac, 'nhac'), cot(x.loai, 'loai')))) : dongTrong('Chưa có ai bị nhắc hay bị loại.'), ...k.gan.map((x) => tao('p', { class: 'ke' }, `${x.luc}: ${x.ten} ${x.loai === 'loai' ? 'bị loại' : 'được nhắc'}, ${x.dieu || 'chưa rõ điều nào'}, ${x.ma}${x.loi ? `. “${x.loi}”` : ''}`)));
}
const nutNghe = (chu: () => string): HTMLElement => { const b = tao('button', { class: 'nut', type: 'button', onclick: () => { const dang = b.textContent === 'Dừng đọc'; im(); b.textContent = 'Nghe'; if (dang) return; if (noi(chu(), () => { b.textContent = 'Nghe'; })) b.textContent = 'Dừng đọc'; else bao('Máy này chưa có giọng đọc tiếng Việt.', true); } }, 'Nghe'); return b; };
const nutChep = (chu: string): HTMLElement => tao('button', { class: 'nut', type: 'button', onclick: () => void navigator.clipboard.writeText(chu).then(() => bao('Đã chép.'), () => bao('Trình duyệt không cho chép.', true)) }, 'Chép');
const hinh = (d: string): SVGElement => { const e = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); e.setAttribute('viewBox', '0 0 24 24'); e.setAttribute('aria-hidden', 'true'); const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', d); e.append(p); return e; };
const MIC = 'M12 15a3.5 3.5 0 0 0 3.5-3.5v-6a3.5 3.5 0 0 0-7 0v6A3.5 3.5 0 0 0 12 15Zm6-3.5a6 6 0 0 1-12 0H4a8 8 0 0 0 7 7.9V22h2v-2.6a8 8 0 0 0 7-7.9h-2Z'; const DUNG = 'M7 7h10v10H7z'; const LOA = 'M4 9v6h4l5 4V5L8 9H4Zm11.5-.9v7.8a4.5 4.5 0 0 0 0-7.8Zm0-4.1v2.1a6.5 6.5 0 0 1 0 11.8V20a8.5 8.5 0 0 0 0-16Z'; const LOA_TAT = 'M4 9v6h4l5 4V5L8 9H4Zm17.4.9L20 8.5l-2.1 2.1-2.1-2.1-1.4 1.4 2.1 2.1-2.1 2.1 1.4 1.4 2.1-2.1 2.1 2.1 1.4-1.4-2.1-2.1 2.1-2.1Z'; const TEN = 'M4 5h16v11H9l-5 4V5Zm4 4v2h8V9H8Z'; const TO = 'M4 4h7v2H7.4l4 4L10 11.4l-4-4V11H4V4Zm16 16h-7v-2h3.6l-4-4 1.4-1.4 4 4V13h2v7Z';

// ---------- Việc ----------
type Nhom = 'can' | 'chay' | 'xong';
const BUOC = ['Chia việc', 'Ban quản trị xét', 'Đang làm', 'Soát lỗi'];
const canClaude = (v: Viec): boolean => v.trang === 'cho-claude' && (v.claude === 'tra' || v.nghi);
const nhomCua = (v: Viec): Nhom => ['cho-giam-doc', 'chua-thuan', 'dung'].includes(v.trang) || canClaude(v) ? 'can' : v.trang === 'xong' || v.trang === 'da-bo' ? 'xong' : 'chay';
const moiViec = (t: Tinh): Viec[] => [...t.duyet, ...t.chua_thuan, ...t.claude, ...t.dung, ...t.cho, ...t.xong].sort((a, b) => Number(a.ma.slice(2)) - Number(b.ma.slice(2)));
/** Việc đang chạy thì đang ở bước nào trong bốn bước, và ai đang giữ. */
function dangToi(t: Tinh, v: Viec): [number, string] {
  if (v.trang === 'cho-claude') { const win = t.may.find((m) => m.ten === 'Máy Windows'); return [2, v.claude === 'dang' ? 'Claude đang sửa phần mềm trên bản sao, có thể mất nửa giờ' : win?.song && !/tắt/i.test(win.ghi ?? '') ? 'Đợi Claude trên máy Windows nhặt, tối đa 5 phút' : 'Máy Windows đang tắt hoặc đã tắt tự nhặt việc. Bật lên thì Claude làm tiếp']; }
  const lamViec = t.nhan_vien.filter((n) => n.dang?.ma === v.ma); const soat = lamViec.find((n) => n.dang!.buoc === 'Đang soát');
  if (v.trang === 'cho-phieu') return t.phep?.con && !v.rieng ? [1, 'Minh An đang xem có phải việc thường không'] : [1, lamViec.length ? 'Bốn người đang bỏ phiếu' : 'Đợi tới lượt'];
  return soat ? [3, `${soat.ten} đang soát bài của ${v.nguoi}`] : [2, lamViec.length ? `${v.nguoi} đang làm` : `${v.nguoi} sắp làm`];
}
const thanhBuoc = (k: number): HTMLElement => tao('span', { class: 'buoc', role: 'img', 'aria-label': `Bước ${k + 1} trên 4: ${BUOC[k]}` }, ...BUOC.map((_, i) => tao('i', { 'data-k': i < k ? 'qua' : i === k ? 'dang' : 'chua' })));
const nut = (chu: string, f: () => void, chinh = false): HTMLElement => tao('button', { class: chinh ? 'nut chinh' : 'nut', type: 'button', onclick: f }, chu);
const DAI = 900;
/** Người làm hỏi lại thì tóm tắt mở đầu bằng chữ này. Xem DAU_HOI trong tho.py. */
const DAU_HOI = 'Hỏi bạn: ';
const TAB = [['chat', 'Trò chuyện'], ['bang', 'Bảng việc'], ['van', 'Văn phòng'], ['cty', 'Công ty']] as const; type Tab = typeof TAB[number][0];
const nhoMay = (k: string, v?: string): string | null => { try { if (v !== undefined) localStorage.setItem(k, v); return localStorage.getItem(k); } catch { return null; } };

function trang(): void {
  // ---------- Khung ----------
  const phu = tao('p', { class: 'phu-de' }); const ray = tao('div', { class: 'ray-viec' }); const goc = tao('div', { class: 'goc' }); const san = tao('div', { class: 'san' });
  const dong = tao('div', { class: 'dong-chat' }); const cuon = tao('div', { class: 'cuon', tabindex: '-1' }, dong); const bang = tao('div', { class: 'ban-viec' }); const van = tao('div', { class: 'van' }); const cty = tao('div', { class: 'cty' });
  const chu = tao('textarea', { id: 'giao', rows: 1, maxlength: 600, placeholder: 'Nói hoặc gõ việc', 'aria-label': 'Giao việc' }); const nutGui = tao('button', { class: 'nut chinh' }, 'Giao'); const the = tao('div', { class: 'the-tra', hidden: true });
  let tab: Tab = 'chat'; let canh: Canh | null = null; const nutTab = new Map<Tab, HTMLButtonElement>(); const hep = matchMedia('(max-width: 900px)');
  const khoi: Record<Tab, HTMLElement> = { chat: tao('section', { class: 'chat', 'aria-label': 'Trò chuyện' }), bang: tao('section', { class: 'cuon', 'aria-label': 'Bảng việc', hidden: true }, bang), van: tao('section', { class: 'van-ngoai', 'aria-label': 'Văn phòng', hidden: true }, van), cty: tao('section', { class: 'cuon', 'aria-label': 'Công ty', hidden: true }, cty) };
  // Cảnh 3D chỉ có một, lúc thì ở góc, lúc thì chiếm cả tab.
  const datCanh = () => { const to = tab === 'van'; const gocMo = nhoMay('goc-3d') !== '0'; goc.toggleAttribute('data-dong', !gocMo); (to ? van : goc).prepend(san); san.hidden = !to && !gocMo; if (canh) { canh.nho = !to; if (!to) canh.toanCanh(); } };
  const moTab = (x: Tab) => { tab = x; for (const [k, e] of Object.entries(khoi)) e.hidden = k !== x; for (const [k, e] of nutTab) { e.setAttribute('aria-selected', String(k === x)); } document.body.dataset.tab = x; datCanh(); ve(); if (x === 'chat') xuongCuoi(); };
  const cacTab = tao('nav', { class: 'tab', role: 'tablist', 'aria-label': 'Cách xem' }, ...TAB.map(([k, ten]) => { const b = tao('button', { type: 'button', role: 'tab', 'data-tab': k, 'aria-selected': String(k === tab), onclick: () => moTab(k) }, ten); nutTab.set(k, b); return b; }));

  // ---------- Ô nhắn ----------
  const cao = () => { chu.style.height = 'auto'; chu.style.height = `${chu.scrollHeight}px`; }; const traLoi = (x: string) => { if (batTieng()) noi(x); };
  // Đang trả lời một việc thì chữ gõ vào đây là lời dặn thêm cho việc đó, không phải việc mới.
  let ve2: Viec | null = null;
  const traViec = (v: Viec | null) => { ve2 = v; the.hidden = !v; the.replaceChildren(...(v ? [tao('span', {}, v.tom.startsWith(DAU_HOI) ? 'Trả lời: ' : v.trang === 'cho-giam-doc' ? 'Làm lại: ' : 'Nói thêm về: ', tao('b', {}, v.ten)), tao('button', { type: 'button', 'aria-label': 'Thôi, nhắn việc mới', title: 'Thôi', onclick: () => traViec(null) }, '×')] : [])); chu.maxLength = v ? 400 : 600; chu.value = chu.value.slice(0, chu.maxLength); nutGui.textContent = v ? 'Gửi' : 'Giao'; datGoi(); if (v) { moTab('chat'); chu.focus(); } };
  const datGoi = () => { chu.placeholder = thuAm ? 'Đang nghe, bạn nói đi' : ve2 ? 'Sai chỗ nào, cần thêm gì?' : 'Nói hoặc gõ việc'; };
  const gui = async (e: Event) => {
    e.preventDefault(); dungThu(); const x = chu.value.trim(); if (!x) return; const v = ve2; chu.value = ''; cao();
    const duoc = v ? await lam('xet', { ma: v.ma, lam: 'lai', ly_do: x }, 'Đã gửi, họ làm lại.') : await lam('giao', { noi: x }, 'Minh An đã nhận, đang chia việc.');
    if (!duoc) { if (!chu.value) { chu.value = x; cao(); } return; }
    traViec(null); if (!v) { traLoi('Minh An đã nhận việc, đang chia cho người làm.'); canh?.theoViec(); } xuongCuoi();
  };
  chu.addEventListener('input', cao); chu.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) void gui(e); else if (e.key === 'Escape' && ve2) traViec(null); });
  // Nút thu âm: bấm mới thu, bấm lần nữa thì dừng. Chữ hiện vào ô để giám đốc xem rồi tự bấm Giao.
  let thuAm = false; const mic = tao('button', { class: 'nut tron', type: 'button', id: 'mic' }); const veMic = () => { mic.toggleAttribute('data-thu', thuAm); mic.replaceChildren(hinh(thuAm ? DUNG : MIC)); mic.setAttribute('aria-label', thuAm ? 'Dừng thu âm' : 'Nói để giao việc'); datGoi(); }; veMic();
  const batDau = () => { const truoc = chu.value.trim(); thuAm = true; veMic(); thu((x) => { chu.value = (truoc ? `${truoc} ${x}` : x).slice(0, chu.maxLength); cao(); }, (loi) => { thuAm = false; veMic(); if (loi) bao(loi, true); else if (chu.value.trim()) bao('Xem lại chữ, đúng thì bấm gửi.'); }); };
  mic.addEventListener('click', () => { if (thuAm) { dungThu(); return; } if (!coThu) { bao('Trình duyệt này chưa đổi được tiếng nói thành chữ. Bạn dùng Chrome nhé.', true); return; } if (daDongY()) { batDau(); return; }
    hop('Nói để giao việc', tao('p', {}, 'Khi bạn bấm nút này và nói, trình duyệt gửi tiếng nói tới dịch vụ của nó để đổi thành chữ. Với Chrome thì đó là Google. Không mất tiền.'), tao('p', {}, 'Chỉ thu khi bạn bấm. Chữ hiện ra để bạn sửa, bấm Giao thì mới gửi đi.'), tao('div', { class: 'hang' }, nut('Đồng ý, bắt đầu nói', () => { dongY(); dongHop(); batDau(); }, true), nut('Thôi', dongHop))); });
  const loa = tao('button', { class: 'nut tron nho', type: 'button', id: 'loa' }); const veLoa = () => { loa.replaceChildren(hinh(batTieng() ? LOA : LOA_TAT)); loa.setAttribute('aria-pressed', String(batTieng())); loa.setAttribute('aria-label', 'Giọng nói trả lời'); loa.title = batTieng() ? 'Giọng nói đang bật' : 'Giọng nói đang tắt'; }; veLoa(); loa.addEventListener('click', () => { datTieng(!batTieng()); veLoa(); if (batTieng() && !noi('Đã bật giọng nói.')) bao('Máy này chưa có giọng đọc tiếng Việt.', true); else bao(batTieng() ? 'Đã bật giọng nói.' : 'Đã tắt giọng nói.'); });

  const nhac = tao('button', { class: 'nhac', type: 'button', hidden: true, onclick: () => { const t = tinh; const v = t && moiViec(t).find((y) => nhomCua(y) === 'can'); if (v) toiViec(v.ma); else dong.querySelector('.can')?.scrollIntoView({ block: 'center' }); } });
  khoi.chat.append(nhac, cuon, tao('form', { class: 'giao', onsubmit: gui }, the, tao('div', { class: 'o-nhan' }, mic, chu, nutGui)));
  goc.append(tao('div', { class: 'goc-nut' }, tao('button', { class: 'goc-mo', type: 'button', onclick: () => moTab('van') }, 'Văn phòng'), tao('button', { class: 'goc-dong', type: 'button', onclick: () => { nhoMay('goc-3d', nhoMay('goc-3d') === '0' ? '1' : '0'); datCanh(); veGoc(); } }))); const veGoc = () => { goc.querySelector('.goc-dong')!.textContent = nhoMay('goc-3d') === '0' ? 'Hiện' : 'Ẩn'; }; veGoc();
  app.replaceChildren(tao('div', { class: 'trang' }, tao('aside', { class: 'ray', 'aria-label': 'Việc' }, tao('header', {}, tao('h1', {}, 'Công ty Lục Hoà'), phu), ray, goc), tao('main', { class: 'giua' }, tao('header', { class: 'dau' }, tao('div', { class: 'ten-nho' }, 'Lục Hoà'), cacTab, loa), ...Object.values(khoi))));

  // ---------- Cảnh 3D ----------
  const xemNguoi = (ten: string) => { const n = tinh?.nhan_vien.find((x) => x.ten === ten); if (n) hop(n.ten, tao('p', { class: 'rong' }, `Phòng ${n.phong}, nhóm ${n.nhom}`), tao('p', {}, n.viec), tao('p', {}, n.dang ? `${n.dang.buoc}, được ${n.dang.tu} giây.` : 'Đang rảnh.', ` Gần đây đã xong ${n.xong} việc.`), tao('div', { class: 'hang' }, nut(`Giao cho ${n.ten}`, () => { dongHop(); traViec(null); moTab('chat'); chu.value = `${n.ten}: `; cao(); chu.focus(); }, true), canh ? nut('Xem trong văn phòng', () => { dongHop(); moTab('van'); canh?.xemNguoi(n.ten); }) : null)); };
  const thanh = tao('div', { class: 'thanh' }); let nhin: Nhin = { loai: 'toan', id: '' }; const nutNho = (c: string, ten: string, f: () => void) => tao('button', { class: 'nut nho', type: 'button', 'aria-label': ten, title: ten, onclick: f }, c);
  const veThanh = () => { const c = canh; if (!c) return; const toan = nutNho('Toàn cảnh', 'Xem cả công ty', () => c.toanCanh()); if (nhin.loai === 'toan') { thanh.replaceChildren(tao('span', { class: 'mach' }, 'Chạm vào một phòng để lại gần')); return; }
    if (nhin.loai === 'nguoi') { const n = tinh?.nhan_vien.find((x) => x.ten === nhin.id); const viec = n?.dang ? n.dang.buoc : c.dangLam(nhin.id) || 'Đang rảnh'; thanh.replaceChildren(tao('span', {}, tao('b', {}, nhin.id), tao('small', {}, viec)), nutNho('Xem', `Xem ${nhin.id}`, () => xemNguoi(nhin.id)), toan); return; }
    thanh.replaceChildren(...(nhin.id ? [nutNho('‹', 'Phòng trước', () => c.phongKe(-1)), tao('span', {}, tao('b', {}, nhin.id)), nutNho('›', 'Phòng sau', () => c.phongKe(1))] : [tao('span', {}, 'Kéo để dời')]), toan); };
  goc.prepend(san);
  try {
    canh = new Canh(san, (n) => { nhin = n; veThanh(); }); const c = canh; const nutTen = tao('button', { class: 'nut tron nho', type: 'button', id: 'ten', 'aria-pressed': 'false', 'aria-label': 'Hiện tên mọi người', title: 'Hiện tên mọi người' }, hinh(TEN)); nutTen.addEventListener('click', () => { c.hienTen = !c.hienTen; nutTen.setAttribute('aria-pressed', String(c.hienTen)); });
    van.append(thanh, tao('div', { class: 'phong-to' }, nutTen, tao('button', { class: 'nut tron nho', type: 'button', 'aria-label': 'Lại gần', title: 'Lại gần', onclick: () => c.phong(0.7) }, '+'), tao('button', { class: 'nut tron nho', type: 'button', 'aria-label': 'Lùi ra', title: 'Lùi ra', onclick: () => c.phong(1 / 0.7) }, '−'))); setInterval(() => { if (tab === 'van' && nhin.loai === 'nguoi' && !document.hidden) veThanh(); }, 700);
  } catch { goc.remove(); van.append(tao('p', { class: 'rong giua-o' }, 'Máy này không dựng được hình 3D. Mọi phần khác vẫn dùng bình thường.')); }

  // ---------- Trò chuyện ----------
  const kho = new Map<string, { khoa: string; x: ChiTiet | null }>(); let dangNap = 0; const moBai = new Set<string>(); const daVe = new Map<string, { khoa: string; o: HTMLElement }>();
  const khoaViec = (v: Viec): string => JSON.stringify([v.trang, v.claude, v.tom, v.phieu]);
  const xuongCuoi = () => requestAnimationFrame(() => { cuon.scrollTop = cuon.scrollHeight; });
  /** Lời giao và bài làm nằm ở đường khác, nên tải dần từng việc, việc mới trước. */
  const nap = (ds: Viec[]) => { for (const v of [...ds].reverse()) { if (dangNap >= 4) return; const k = khoaViec(v); const cu = kho.get(v.ma); if (cu?.khoa === k) continue; dangNap += 1; kho.set(v.ma, { khoa: k, x: cu?.x ?? null }); void goi<ChiTiet>(`viec/${v.ma}`).then((x) => { kho.set(v.ma, { khoa: k, x }); }, () => { kho.delete(v.ma); }).then(() => { dangNap -= 1; if (kho.has(v.ma)) ve(); }); } };
  const toiViec = (ma: string) => { const t = tinh; if (!t || !moiViec(t).some((v) => v.ma === ma)) { void xemViec(ma); return; } moBai.add(ma); daVe.delete(ma); moTab('chat'); requestAnimationFrame(() => requestAnimationFrame(() => { const e = dong.querySelector<HTMLElement>(`[data-ma="${ma}"]`); e?.scrollIntoView({ block: 'start' }); e?.classList.add('sang'); setTimeout(() => e?.classList.remove('sang'), 1600); })); };
  const moDong = (ma: string) => { if (moBai.has(ma)) moBai.delete(ma); else moBai.add(ma); daVe.delete(ma); ve(); };
  const loiTra = (ten: string, ghi: string, ...con: (Node | null)[]): HTMLElement => tao('div', { class: 'tra' }, tao('span', { class: 'mat', 'aria-hidden': 'true' }, ten.trim().split(' ').at(-1)!.slice(0, 1).toUpperCase()), tao('div', {}, tao('header', {}, tao('b', {}, ten), tao('small', {}, ghi)), ...con));
  function motViec(t: Tinh, v: Viec): HTMLElement {
    const x = kho.get(v.ma)?.x ?? null; const n = nhomCua(v); const noiDung: (Node | null)[] = []; let ten = v.nguoi; let ghi = TEN_TRANG[v.trang] ?? '';
    const chiTiet = nut('Chi tiết', () => void xemViec(v.ma)); const y = v.de_y.length ? tao('ul', { class: 'y' }, ...v.de_y.map((z) => tao('li', {}, z))) : null;
    const baiLam = (): HTMLElement | null => { if (!x?.ket_qua) return null; const dai = x.ket_qua.length > DAI; const mo = !dai || moBai.has(v.ma); return tao('div', { class: 'bai-lam', 'data-gon': !mo }, bai(x.ket_qua), dai ? tao('button', { class: 'doc-het', type: 'button', onclick: () => moDong(v.ma) }, mo ? 'Thu gọn' : 'Đọc hết') : null); };
    if (n === 'chay') { const [k, g] = dangToi(t, v); if (k === 1) ten = 'Ban quản trị'; ghi = BUOC[k]!; noiDung.push(thanhBuoc(k), tao('p', { class: 'rong' }, g), tao('div', { class: 'hang nhe' }, chiTiet)); }
    else if (v.trang === 'cho-giam-doc' && v.tom.startsWith(DAU_HOI)) { ghi = 'hỏi bạn một câu rồi mới làm tiếp'; noiDung.push(x?.ket_qua ? bai(x.ket_qua) : tao('p', { class: 'tom' }, v.tom.slice(DAU_HOI.length)), v.de_y.length ? y : null, tao('div', { class: 'hang' }, nut('Trả lời', () => traViec(v), true), nut('Làm theo cách đó', () => void lam('xet', { ma: v.ma, lam: 'lai', ly_do: 'Cứ làm theo cách bạn đã định.' }, 'Đã trả lời, họ làm tiếp.')), chiTiet)); }
    else if (v.trang === 'cho-giam-doc') {
      ghi = v.claude === 'xong' ? 'Claude sửa trên bản sao, bài thử đạt' : `${v.nghi ? 'Chánh Trực còn nghi' : 'Chánh Trực đã soát'}, ${v.chung ? 'làm theo phép chung' : `${v.phieu}% thuận`}`;
      noiDung.push(v.tom ? tao('p', { class: 'tom' }, v.tom) : null, y, baiLam(), nho(v), tao('div', { class: 'hang' }, nut('Nhận', () => nhan(v, 'Đã nhận.'), true), nut('Làm lại', () => traViec(v)), nutNghe(() => [v.tom, ...v.de_y, x?.ket_qua ?? ''].join('. ')), x?.ket_qua ? nutChep(x.ket_qua) : null, chiTiet));
    } else if (v.trang === 'chua-thuan') { ten = 'Ban quản trị'; ghi = `${v.phieu}% thuận, cần đủ 100% nên chưa làm`; noiDung.push(tao('ul', { class: 'y' }, ...v.ban.filter((z) => z.includes('KHÔNG THUẬN')).map((z) => tao('li', {}, z.replace('KHÔNG THUẬN. ', '')))), tao('div', { class: 'hang' }, nut('Nói rõ thêm', () => traViec(v), true), chiTiet)); }
    else if (v.trang === 'cho-claude') { const cau = `Làm việc ${v.ma} trong sổ công ty: ${v.ten}`; ghi = 'Cần bạn mở Claude'; noiDung.push(tao('p', { class: 'tom' }, v.tom || 'Việc này Claude không tự làm được.'), v.nghi ? tao('p', { class: 'rong' }, 'Chánh Trực còn nghi phiếu này, bạn xem chi tiết trước khi chuyển.') : null, tao('p', { class: 'rong' }, 'Bạn mở Claude trên máy tính rồi dán câu nhắn này.'), y, nho(v), tao('div', { class: 'hang' }, nut('Chép câu nhắn', () => void navigator.clipboard.writeText(cau).then(() => bao('Đã chép. Mở Claude rồi dán vào.'), () => bao(cau)), true), nut('Đã xong', () => nhan(v, 'Đã ghi là xong.')), chiTiet)); }
    else if (v.trang === 'dung') noiDung.push(tao('p', { class: 'rong' }, 'Việc này bị dừng, chờ bạn quyết.'), tao('div', { class: 'hang' }, t.da_lap !== undefined ? nut('Nói thêm để làm lại', () => traViec(v), true) : null, chiTiet));
    else noiDung.push(v.tom ? tao('p', { class: 'tom' }, v.tom) : null, moBai.has(v.ma) ? baiLam() : null, tao('div', { class: 'hang nhe' }, x?.ket_qua && (x.ket_qua.length <= DAI || !moBai.has(v.ma)) ? nut(moBai.has(v.ma) ? 'Thu gọn' : 'Đọc bài', () => moDong(v.ma)) : null, chiTiet));
    return tao('article', { class: 'luot', 'data-ma': v.ma, 'data-nhom': n }, tao('div', { class: 'hoi' }, tao('p', {}, (x?.giao || v.ten).replace(/^- /, ''))), loiTra(ten, ghi, ...noiDung));
  }
  let khoaCuoi = ''; const cuoiChat = tao('div', { class: 'cuoi' }); dong.append(cuoiChat);
  const veChat = (t: Tinh, canNgay: boolean) => {
    const ds = moiViec(t); nap(ds); const gan = cuon.scrollHeight - cuon.scrollTop - cuon.clientHeight < 140; const con = new Set(ds.map((v) => v.ma)); let moi: HTMLElement | null = null;
    for (const [ma, { o }] of daVe) if (!con.has(ma)) { o.remove(); daVe.delete(ma); }
    let truoc: Element | null = null;
    for (const v of ds) {
      const khoa = JSON.stringify([v, kho.get(v.ma)?.x ?? null, nhomCua(v) === 'chay' ? dangToi(t, v) : 0]); const cu = daVe.get(v.ma); let o = cu?.o;
      if (!o || cu!.khoa !== khoa) { const m = motViec(t, v); const cuO = o ?? dong.querySelector(`:scope > [data-ma="${v.ma}"]`); if (cuO) cuO.replaceWith(m); if (v.trang === 'cho-giam-doc' && cu) moi = m; o = m; daVe.set(v.ma, { khoa, o }); }
      const dung: Element | null = truoc ? truoc.nextElementSibling : dong.firstElementChild; if (dung !== o) dong.insertBefore(o, dung); truoc = o;
    }
    const mayLoi = t.may.filter((m) => m.song === false || m.lo); const k = JSON.stringify([ds.length, t.chua_chia, t.xin, canNgay, t.hom_nay, t.da_lap, mayLoi]);
    if (k !== khoaCuoi) { khoaCuoi = k; cuoiChat.replaceChildren(
      ...t.chua_chia.map((x) => tao('article', { class: 'luot', 'data-nhom': 'chay' }, tao('div', { class: 'hoi' }, tao('p', {}, x)), loiTra('Minh An', BUOC[0]!, thanhBuoc(0), tao('p', { class: 'rong' }, 'Đang đọc và chọn người làm.')))),
      ...(t.da_lap === false ? [tao('p', { class: 'y' }, 'Công ty chưa có nhân viên nên chưa làm việc được. Người cài máy cần chạy bước lập công ty.')] : []), ...(canNgay ? [theNgay(t)] : []),
      ...t.xin.map((x) => tao('div', { class: 'can' }, tao('h3', {}, 'Minh An xin mở rộng'), tao('p', {}, x.noi), tao('div', { class: 'hang' }, nut('Đồng ý', () => void lam('xin', { ma: x.ma, dong_y: true }, 'Đã đồng ý.'), true), nut('Không', () => void lam('xin', { ma: x.ma, dong_y: false }, 'Đã từ chối.'))))),
      ...(mayLoi.length ? [tao('p', { class: 'y' }, ...mayLoi.map((m) => tao('span', {}, `${m.ten}: ${m.ghi || 'không trả lời'}`)))] : []),
      ...(!ds.length && !t.chua_chia.length && t.da_lap !== false ? [tao('div', { class: 'moi-vao' }, tao('h2', {}, 'Bạn cần công ty làm gì?'), tao('p', {}, 'Gõ hoặc nói một câu ở dưới. Minh An chọn người làm, kết quả hiện ngay tại đây.'))] : [])); }
    // Đang đọc ở trên thì để yên. Đang ở cuối mà có bài mới thì đưa tới đầu bài, không đưa tới cuối bài.
    if (gan && tab === 'chat') { if (moi) { const m = moi; requestAnimationFrame(() => m.querySelector('.tra')?.scrollIntoView({ block: 'start' })); } else xuongCuoi(); }
  };

  // ---------- Các phần còn lại ----------
  const dongViec = (t: Tinh, v: Viec): HTMLElement => tao('li', {}, tao('button', { class: 'dong', type: 'button', 'data-nhom': nhomCua(v), onclick: () => toiViec(v.ma) }, tao('i'), tao('span', {}, v.ten), tao('small', {}, nhomCua(v) === 'chay' ? BUOC[dangToi(t, v)[0]]! : v.nguoi)));
  const cho = (t: Tinh, n: Nhom): Viec[] => moiViec(t).filter((v) => nhomCua(v) === n).reverse();
  const veRay = (t: Tinh, can: number) => { const muc = (ten: string, ds: HTMLElement[], so = 0): HTMLElement | null => ds.length ? tao('section', {}, tao('h2', {}, ten, so ? tao('b', {}, String(so)) : null), tao('ul', {}, ...ds)) : null;
    ray.replaceChildren(...[muc('Cần bạn', cho(t, 'can').map((v) => dongViec(t, v)), can), muc('Đang làm', [...t.chua_chia.map((x) => tao('li', { class: 'dong', 'data-nhom': 'chay' }, tao('i'), tao('span', {}, x), tao('small', {}, BUOC[0]!))), ...cho(t, 'chay').map((v) => dongViec(t, v))]), muc('Đã xong', cho(t, 'xong').map((v) => dongViec(t, v)))].filter((x) => x !== null)); if (!ray.childElementCount) ray.append(dongTrong('Chưa có việc nào.')); };
  const veBang = (t: Tinh) => { const ban = moiViec(t).filter((v) => v.trang === 'cho-phieu').reverse(); const dangLam = cho(t, 'chay').filter((v) => v.trang !== 'cho-phieu');
    const o = (v: Viec): HTMLElement => tao('li', {}, tao('button', { class: 'o-viec', type: 'button', 'data-nhom': nhomCua(v), onclick: () => toiViec(v.ma) }, tao('b', {}, v.ten), tao('small', {}, nhomCua(v) === 'chay' ? dangToi(t, v)[1] : nhomCua(v) === 'can' ? `${v.nguoi}. ${v.tom || TEN_TRANG[v.trang]}` : v.nguoi)));
    const cot = (ten: string, ds: HTMLElement[]) => tao('section', {}, tao('h2', {}, ten, tao('span', {}, String(ds.length))), ds.length ? tao('ul', {}, ...ds) : dongTrong('Trống.'));
    bang.replaceChildren(cot('Chia và xét', [...t.chua_chia.map((x) => tao('li', {}, tao('div', { class: 'o-viec', 'data-nhom': 'chay' }, tao('b', {}, x), tao('small', {}, 'Minh An đang chia')))), ...ban.map(o)]), cot('Đang làm', dangLam.map(o)), cot('Cần bạn', cho(t, 'can').map(o)), cot('Đã xong', cho(t, 'xong').map(o))); };
  const veCty = (t: Tinh) => { const moCu = new Set([...cty.querySelectorAll('details[open]')].map((x) => x.id)); const gap = (id: string, ten: string, ghi: string, ...con: (Node | null)[]) => tao('details', { id, open: moCu.has(id) }, tao('summary', {}, tao('span', {}, ten), tao('small', {}, ghi)), ...con); const ph = t.phep; const ban = t.nhan_vien.filter((n) => n.dang).length; const ngayViet = (x: string) => x.split('-').reverse().join('/');
    cty.replaceChildren(
      gap('nguyen-tac', 'Năm giới và lục hoà', 'Đã khoá, nhắc mọi người mỗi lần làm việc', bai(t.nguyen_tac)),
      ...(ph ? [gap('phep', 'Phép chung', ph.hoi ? 'Ban quản trị đang bỏ phiếu' : ph.con ? 'Đang có, việc thường làm ngay' : 'Chưa có, việc nào cũng bỏ phiếu', bai(ph.van), ph.y.length ? tao('ul', { class: 'ke' }, ...ph.y.map((y) => tao('li', {}, y))) : null, tao('div', { class: 'hang' }, ph.hoi || ph.con ? nut('Rút phép', () => void lam('phep', { lam: 'rut' }, 'Đã rút. Việc đang làm quay về chờ bỏ phiếu.')) : nut('Hỏi Ban quản trị', () => void lam('phep', { lam: 'hoi' }, 'Đã gửi. Bốn người đang bỏ phiếu.'), true)))] : []),
      gap('nguoi', 'Nhân viên', `${t.nhan_vien.length} người, ${ban ? `${ban} đang làm` : 'đang rảnh'}`, tao('ul', {}, ...t.nhan_vien.map((n) => tao('li', {}, tao('button', { class: 'dong', type: 'button', 'data-nhom': n.dang ? 'chay' : 'xong', onclick: () => xemNguoi(n.ten) }, tao('i'), tao('span', {}, n.ten), tao('small', {}, n.dang ? n.dang.buoc : n.phong)))))),
      gap('may', 'Các máy', t.may.some((m) => m.song === false || m.lo) ? 'Có máy cần xem' : 'Bình thường', tao('ul', { class: 'may' }, ...t.may.map((m) => tao('li', {}, tao('i', { 'data-song': m.song === null ? '' : m.song ? '1' : '0', 'data-lo': m.lo }), tao('span', {}, m.ten, tao('small', {}, m.song === null ? 'Chưa nối để báo tình trạng' : (m.ghi || m.vai))), tao('small', {}, m.dia_trong !== undefined ? `Còn ${m.dia_trong} GB` : ''))))),
      gap('luot', 'Hôm nay dùng AI', `Claude ${t.luot.opus} trên ${t.luot.tran} lượt`, t.mo_hinh ? t.mo_hinh.length ? tao('ul', {}, ...t.mo_hinh.map((m) => tao('li', {}, tao('button', { class: 'dong', type: 'button', onclick: () => doiTran(m) }, tao('i'), tao('span', {}, TEN_AI[m.ten] ?? m.ten), tao('small', {}, `${m.dung} trên ${m.tran} lượt`))))) : dongTrong('Chưa đặt số lượt.') : tao('p', { class: 'ke' }, `Claude ${t.luot.opus} trên ${t.luot.tran} lượt. Gemini ${t.luot.gemini} trên ${t.luot.tran_gemini} lượt. AI miễn phí ${t.luot.nha} lượt.`)),
      gap('ky-cuong', 'Kỷ cương', `${t.ky_cuong.nhac} lần nhắc, ${t.ky_cuong.loai} người bị loại`, kyCuong(t.ky_cuong)),
      gap('ke', 'Nhật ký', t.chuoi.nguyen ? t.sao_luu?.loi ? 'Còn nguyên, chưa sao lưu được' : 'Còn nguyên' : 'CÓ CHỖ BỊ SỬA', tao('p', { class: t.chuoi.nguyen ? 'ke' : 'loi' }, t.chuoi.nguyen ? `Nối ${t.chuoi.khoi} khối, bắt đầu từ sách trắng, còn nguyên.` : `Chuỗi đứt ở khối ${t.chuoi.dut}. Cần đối chiếu với bản sao lưu.`), t.sao_luu && (t.sao_luu.loi || t.sao_luu.ngay) ? tao('p', { class: t.sao_luu.loi ? 'loi' : 'ke' }, t.sao_luu.loi ? `Chưa sao lưu được. ${t.sao_luu.loi}` : `Đã sao lưu ngày ${ngayViet(t.sao_luu.ngay)}.`) : null, t.chuoi.duyet ? tao('p', { class: 'ke' }, `Ngày ${ngayViet(t.chuoi.duyet.ngay)}: ${t.chuoi.duyet.thuan}/${t.chuoi.duyet.tong} người duyệt${t.chuoi.duyet.dat ? ', đủ 100%.' : `, chưa đủ 100%${t.chuoi.duyet.vang ? `, ${t.chuoi.duyet.vang} người vắng` : ''}.`}`, ...t.chuoi.duyet.y_kien.map((y) => tao('span', {}, y))) : null, tao('ul', { class: 'ke' }, ...t.ke.filter((x) => x.startsWith('- ')).map((x) => tao('li', {}, x.slice(2))))),
      gap('hien', 'Hình 3D', dangDungYen() ? 'Mọi người đứng yên' : 'Mọi người đi lại', tao('p', { class: 'rong' }, 'Ai có vòng xanh dưới chân là đang làm việc thật. Người rảnh đi lại, lấy nước, trò chuyện là mô phỏng.'), tao('div', { class: 'hang' }, nut(dangDungYen() ? 'Cho mọi người đi lại' : 'Cho mọi người đứng yên', () => { datDungYen(!dangDungYen()); cu = ''; ve(); }))),
      ...(t.da_bo?.length ? [gap('da-bo', 'Đã bỏ', `${t.da_bo.length} việc`, tao('ul', {}, ...t.da_bo.map((v) => dongViec(t, v))))] : [])); };

  // Việc đổi trạng thái thì báo bằng chữ và bằng tiếng, để giám đốc không phải ngồi canh.
  let truoc: Map<string, string> | null = null;
  const baoDoi = (t: Tinh) => { const nay = new Map([...t.duyet, ...t.chua_thuan, ...t.claude, ...t.dung, ...t.cho].map((v) => [v.ma, v.trang + v.claude])); if (truoc) for (const v of [...t.duyet, ...t.chua_thuan, ...t.claude, ...t.dung]) { if (truoc.get(v.ma) === v.trang + v.claude) continue; const x = v.trang === 'cho-giam-doc' && v.tom.startsWith(DAU_HOI) ? `${v.nguoi} hỏi bạn: ${v.tom.slice(DAU_HOI.length)}` : v.trang === 'cho-giam-doc' ? `${v.claude === 'xong' ? 'Claude' : v.nguoi} đã làm xong: ${v.ten}. ${v.tom} Mời giám đốc duyệt.` : v.trang === 'chua-thuan' ? `Ban quản trị chưa thuận việc: ${v.ten}. Bạn xem lý do nhé.` : v.trang === 'cho-claude' ? v.claude === 'tra' ? `Việc: ${v.ten}. Claude không tự làm xong được, bạn xem giúp.` : v.claude === 'dang' ? `Claude đang sửa phần mềm cho việc: ${v.ten}.` : `Việc: ${v.ten}. Đã chuyển cho Claude sửa phần mềm.` : `Việc bị dừng: ${v.ten}. Bạn xem giúp.`; if (tab !== 'chat') bao(x); traLoi(x); } truoc = nay; };
  let cu = ''; let lanDau = true;
  ve = () => {
    const t = tinh; if (!t) return; const canNgay = !!t.da_lap && (!!t.can_ngay || t.ngay === '0000-00-00'); canh?.cap(t); if (nhin.loai === 'nguoi') veThanh(); baoDoi(t);
    const can = cho(t, 'can').length + t.xin.length + Number(canNgay); const ban = t.nhan_vien.filter((n) => n.dang).length; phu.textContent = `${ban ? `${ban} người đang làm` : 'Mọi người đang rảnh'}, ${can ? `${can} việc cần bạn` : 'không có gì chờ bạn'}`; document.title = `${can ? `(${can}) ` : ''}Công ty Lục Hoà Agent`; nutTab.get('chat')!.toggleAttribute('data-can', can > 0); nhac.hidden = !can; nhac.textContent = `${can} việc cần bạn`;
    // Việc đang trả lời mà đã sang chuyện khác thì thôi, chữ đang gõ vẫn giữ.
    if (ve2 && !moiViec(t).some((v) => v.ma === ve2!.ma && v.trang === ve2!.trang)) { traViec(null); if (chu.value) bao('Việc đó vừa đổi trạng thái. Chữ của bạn vẫn còn trong ô.'); }
    veChat(t, canNgay); if (lanDau) { lanDau = false; xuongCuoi(); }
    const khoa = JSON.stringify([tab, canNgay, t.da_lap, t.mo_hinh, t.da_bo, t.duyet, t.claude, t.cho, t.dung, t.chua_thuan, t.xong, t.xin, t.chua_chia, t.may, t.luot, t.ke, t.ky_cuong, t.chuoi, t.sao_luu, t.phep, t.nhan_vien.map((n) => [n.ten, n.dang?.buoc, n.dang?.ma])]); if (khoa === cu) return; cu = khoa;
    veRay(t, can); if (tab === 'bang') veBang(t); if (tab === 'cty') veCty(t);
  };
  taiLai = async () => { try { tinh = await goi<Tinh>('tinh-trang'); ve(); } catch (e) { if (e instanceof CanMa) { clearInterval(hen); vao(); } else phu.textContent = (e as Error).message; } };
  hep.addEventListener('change', datCanh); document.body.dataset.tab = tab; datCanh();
  const hen = setInterval(() => { if (!document.hidden) void taiLai(); }, 2000); document.addEventListener('visibilitychange', () => { if (!document.hidden) void taiLai(); }); void taiLai();
}
function vao(loi = ''): void { const o = tao('input', { type: 'password', autocomplete: 'current-password', 'aria-label': 'Mã vào', placeholder: 'Mã vào' }); app.replaceChildren(tao('div', { class: 'vao' }, tao('form', { onsubmit: (e: Event) => { e.preventDefault(); void thuMa(o.value); } }, tao('h1', {}, 'Công ty Lục Hoà Agent'), tao('p', {}, 'Nhập mã vào của giám đốc.'), o, loi ? tao('p', { class: 'loi', role: 'alert' }, loi) : null, tao('button', { class: 'nut chinh' }, 'Vào')))); o.focus(); }
async function thuMa(ma: string): Promise<void> { try { await goi('vao', { ma }); trang(); } catch (e) { vao((e as Error).message); } }
const ma = location.hash.slice(1); if (ma) { history.replaceState(null, '', location.pathname); void thuMa(ma); } else void goi('tinh-trang').then(trang, (e: unknown) => (e instanceof CanMa ? vao() : vao((e as Error).message)));
