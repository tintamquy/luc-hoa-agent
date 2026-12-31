// Trang 3D của Công ty Lục Hoà Agent. Mỗi người AI một bàn, mỗi máy một khối. Ai đang làm thì ngồi gõ và có nhãn xanh, ai rảnh thì đứng uống nước.
import * as THREE from 'three';
import type { BoTri, Ghe } from '@vps/canh/bo-tri.ts';
import { boTri } from '@vps/canh/bo-tri.ts';
import { Gom, dungSan, vat } from '@vps/canh/dung-hinh.ts';
import { HinhNguoi } from '@vps/canh/nguoi.ts';
import type { NguoiDong } from '@vps/canh/song.ts';

interface Nguoi { ten: string; phong: string; nhom: string; viec: string; xong: number; cho: number; dang?: { buoc: string; ma: string; tu: number } }
interface May { ten: string; vai: string; song: boolean | null; ghi?: string; lo?: boolean; dia_trong?: number; dia_tong?: number; ram?: number; tai?: number }
interface Viec { ma: string; ten: string; nguoi: string; trang: string; tom: string; de_y: string[]; nghi: boolean; phieu: number; ban: string[] }
interface Tinh { nhan_vien: Nguoi[]; may: May[]; duyet: Viec[]; claude: Viec[]; cho: Viec[]; dung: Viec[]; chua_thuan: Viec[]; nguyen_tac: string; chuoi: { nguyen: boolean; khoi: number; dut?: number; duyet: { ngay: string; dat: boolean; thuan: number; tong: number; vang: number; y_kien: string[] } | null }; ky_cuong: { nhac: number; loai: number; theo: { ten: string; nhac: number; loai: number }[]; gan: { luc: string; loai: string; ten: string; dieu: string; ma: string }[] }; xong: Viec[]; chua_chia: string[]; xin: { ma: string; noi: string }[]; luot: { opus: number; tran: number; nha: number; gemini: number; tran_gemini: number }; ke: string[] }

const app = document.querySelector<HTMLDivElement>('#app')!;
const tao = <K extends keyof HTMLElementTagNameMap>(the: K, thuoc: Record<string, unknown> = {}, ...con: (Node | string | null | false | undefined)[]): HTMLElementTagNameMap[K] => {
  const e = document.createElement(the);
  for (const [k, v] of Object.entries(thuoc)) { if (v === undefined || v === false || v === null) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v as EventListener); else if (k === 'class') e.className = String(v); else e.setAttribute(k, v === true ? '' : String(v)); }
  for (const c of con) if (c) e.append(c);
  return e;
};
class CanMa extends Error {}
async function goi<T>(duong: string, than?: unknown): Promise<T> {
  const r = await fetch(`/api/${duong}`, than === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json', 'x-ct': '1' }, body: JSON.stringify(than) }).catch(() => { throw new Error('Không nối được tới công ty. Kiểm tra máy Spark có đang bật không.'); });
  const x = await r.json().catch(() => ({})) as T & { loi?: string };
  if (r.status === 401 && duong !== 'vao') throw new CanMa();
  if (!r.ok) throw new Error(x.loi ?? 'Có lỗi, bạn thử lại.');
  return x;
}
let henBao = 0;
function bao(noi: string, loi = false): void { document.querySelector('.bao')?.remove(); const e = tao('p', { class: 'bao', role: 'status', 'data-loi': loi }, noi); document.body.append(e); clearTimeout(henBao); henBao = window.setTimeout(() => e.remove(), loi ? 6000 : 3500); }

// ---------- Cảnh 3D ----------
const MAU = ['#0f7a68', '#d9822b', '#3f74c9', '#8a5cc2', '#c4567a', '#4f8f3a', '#2f8fa3', '#b0702a'];
const chuDong = matchMedia('(prefers-reduced-motion: reduce)');
class Canh {
  readonly #may: THREE.WebGLRenderer; readonly #canh = new THREE.Scene(); readonly #cam = new THREE.PerspectiveCamera(32, 1, 1, 300); readonly #o: HTMLElement; readonly #lop: HTMLElement;
  #nha = new THREE.Group(); #khoa = ''; #b: BoTri | null = null; #ai = new Map<string, { h: HinhNguoi; ghe: Ghe; nhan: HTMLButtonElement; dang: boolean; soat: boolean; nac: number }>(); #hop: { den: THREE.Mesh; nhan: HTMLElement; x: number; z: number }[] = []; #phong: { e: HTMLElement; x: number; z: number }[] = [];
  #thu: { m: THREE.Mesh; a: THREE.Vector3; b: THREE.Vector3; t: number }[] = []; #truoc = new Map<string, string>(); #xoay = 0; #tam = new THREE.Vector3(); #xa = 30; #hop4 = new THREE.Box3(); readonly #chon: (ten: string) => void; #ve = 0; #cuoi = 0;
  constructor(o: HTMLElement, chon: (ten: string) => void) {
    this.#o = o; this.#chon = chon; this.#may = new THREE.WebGLRenderer({ antialias: true, alpha: true }); this.#may.shadowMap.enabled = true; this.#may.toneMapping = THREE.NeutralToneMapping; this.#may.setPixelRatio(Math.min(devicePixelRatio, 2)); o.append(this.#may.domElement); this.#lop = tao('div', { class: 'nhan-lop' }); o.append(this.#lop);
    this.#canh.add(new THREE.HemisphereLight('#ffffff', '#cfe0d8', 2.1)); const n = new THREE.DirectionalLight('#fff3df', 2.5); n.position.set(-14, 26, 15); n.castShadow = true; n.shadow.mapSize.set(2048, 2048); n.shadow.radius = 3; n.shadow.bias = -0.0006; n.shadow.normalBias = 0.03; Object.assign(n.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, far: 80 }); this.#canh.add(n);
    const nen = new THREE.Mesh(new THREE.PlaneGeometry(260, 260), new THREE.ShadowMaterial({ opacity: 0.11 })); nen.rotation.x = -Math.PI / 2; nen.position.y = -0.13; nen.receiveShadow = true; this.#canh.add(nen, this.#nha);
    let keo: number | null = null; const c = this.#may.domElement; c.addEventListener('pointerdown', (e) => { keo = e.clientX; c.setPointerCapture(e.pointerId); }); c.addEventListener('pointermove', (e) => { if (keo === null) return; this.#xoay = THREE.MathUtils.clamp(this.#xoay - (e.clientX - keo) * 0.004, -0.75, 0.75); keo = e.clientX; }); for (const x of ['pointerup', 'pointercancel']) c.addEventListener(x, () => { keo = null; });
    new ResizeObserver(() => this.#co()).observe(o); const lap = (t: number) => { this.#ve = requestAnimationFrame(lap); if (document.hidden || t - this.#cuoi < 30) return; const d = Math.min(0.05, (t - this.#cuoi) / 1000); this.#cuoi = t; this.#khung(t / 1000, d); }; this.#ve = requestAnimationFrame(lap);
  }
  #co(): void { const { clientWidth: r, clientHeight: c } = this.#o; if (!r || !c) return; this.#may.setSize(r, c); this.#cam.aspect = r / c; this.#cam.updateProjectionMatrix(); this.#vua(); }
  /** Lùi máy quay tới khi cả công ty vừa khung. */
  #vua(): void {
    if (this.#hop4.isEmpty()) return; this.#hop4.getCenter(this.#tam); const { min, max } = this.#hop4; const goc: THREE.Vector3[] = []; for (const x of [min.x, max.x]) for (const y of [0, 2.4]) for (const z of [min.z, max.z]) goc.push(new THREE.Vector3(x, y, z));
    for (this.#xa = 14; this.#xa < 140; this.#xa += 1) { this.#dat(0); this.#cam.updateMatrixWorld(); if (goc.every((g) => { const v = g.clone().project(this.#cam); return Math.abs(v.x) < 0.95 && v.y < 0.8 && v.y > -0.7; })) break; }
  }
  #dat(x: number): void { this.#cam.position.set(this.#tam.x + Math.sin(x) * this.#xa * 0.7, this.#xa * 0.72, this.#tam.z + Math.cos(x) * this.#xa * 0.7); this.#cam.lookAt(this.#tam.x, 0.4, this.#tam.z); }

  #dung(t: Tinh): void {
    this.#nha.clear(); this.#lop.replaceChildren(); this.#ai.clear(); this.#hop = []; this.#phong = [];
    const ph = [...new Set(t.nhan_vien.map((n) => n.phong))]; const b = boTri(ph.map((p, i) => ({ id: p, ten: p, mau: MAU[i % MAU.length]!, nguoi: t.nhan_vien.filter((n) => n.phong === p).map((n, j) => ({ id: n.ten, vai: j ? 'nhan_vien' as const : 'truong_phong' as const })) })), 1.9, 'Công ty Lục Hoà Agent'); this.#b = b;
    const san = dungSan(b, new Set(ph.map((p) => t.nhan_vien.find((n) => n.phong === p)!.ten))); const luoi = (g: THREE.BufferGeometry, m: THREE.Material, bong = true) => { const x = new THREE.Mesh(g, m); x.castShadow = x.receiveShadow = bong; this.#nha.add(x); return x; }; luoi(san.dac, vat); luoi(san.kinh, new THREE.MeshStandardMaterial({ vertexColors: true, transparent: true, opacity: 0.3, depthWrite: false }), false);
    for (const p of b.phong) if (p.id) { const e = tao('span', { class: 'nhan nhan-phong' }, p.ten); this.#lop.append(e); this.#phong.push({ e, x: (p.x0 + p.x1) / 2, z: p.z1 - 0.3 }); }
    for (const [i, n] of t.nhan_vien.entries()) {
      const ghe = b.ghe.get(n.ten); if (!ghe) continue;
      const h = new HinhNguoi(n.ten, { da: '#F4CBA6', toc: ['#2b2320', '#3a2a22', '#4a3527'][i % 3]!, ao: MAU[ph.indexOf(n.phong) % MAU.length]!, kieuToc: 'ngan' }); this.#nha.add(h.goc);
      const e = tao('button', { class: 'nhan', type: 'button', onclick: () => this.#chon(n.ten) }); this.#lop.append(e); this.#ai.set(n.ten, { h, ghe, nhan: e, dang: false, soat: false, nac: (t.nhan_vien.filter((x) => x.phong === n.phong).indexOf(n) % 2) * 0.75 });
    }
    // Ba máy đứng phía sau toà nhà.
    const giua = (b.nha.x0 + b.nha.x1) / 2; const z = b.nha.z0 - 3.1; const dai = Math.min(7.5, (b.nha.x1 - b.nha.x0) / 2.4);
    for (const [i, m] of t.may.entries()) {
      const x = giua + (i - (t.may.length - 1) / 2) * dai; const g = new Gom(); g.hop([4.2, 0.14, 2.3], '#dfe7e4', [x, 0.02, z], 0.05);
      if (/spark/i.test(m.ten)) { g.hop([1.5, 0.62, 1.5], '#c9a24a', [x, 0.42, z], 0.12); g.hop([1.42, 0.5, 0.05], '#7d6326', [x, 0.42, z + 0.74], 0.02); for (let k = 0; k < 7; k += 1) g.hop([0.09, 0.42, 0.03], '#e9cf86', [x - 0.54 + k * 0.18, 0.42, z + 0.77], 0.01); }
      else if (/chủ/i.test(m.ten)) { g.hop([1.15, 2, 1], '#2f3b47', [x, 1.05, z], 0.05); for (let k = 0; k < 7; k += 1) { g.hop([0.98, 0.18, 0.04], '#46566a', [x, 0.32 + k * 0.24, z + 0.51], 0.01); g.hop([0.06, 0.06, 0.03], k % 3 ? '#5fd3b4' : '#f4c14b', [x + 0.38, 0.32 + k * 0.24, z + 0.54], 0.01); } }
      else { g.hop([2.1, 0.08, 0.9], '#e2b67c', [x, 0.72, z], 0.03); for (const s of [-0.95, 0.95]) g.hop([0.07, 0.66, 0.8], '#8d9aa8', [x + s, 0.38, z], 0.01); g.hop([1.05, 0.62, 0.05], '#34414f', [x - 0.2, 1.2, z], 0.02); g.hop([0.97, 0.54, 0.02], '#9fd4f0', [x - 0.2, 1.2, z + 0.035], 0); g.hop([0.3, 0.7, 0.6], '#3b4754', [x + 0.75, 1.1, z], 0.03); g.hop([0.6, 0.03, 0.2], '#c3ceda', [x - 0.2, 0.78, z + 0.3], 0); }
      luoi(g.xong(), vat); const den = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 12), new THREE.MeshBasicMaterial()); den.position.set(x + 1.75, 0.3, z + 0.8); this.#nha.add(den);
      const e = tao('div', { class: 'nhan nhan-may' }); this.#lop.append(e); this.#hop.push({ den, nhan: e, x, z });
    }
    this.#hop4.set(new THREE.Vector3(b.nha.x0 - 0.5, 0, z - 1.6), new THREE.Vector3(b.nha.x1 + 0.5, 2, b.nha.z1 + 0.8)); this.#co();
  }
  /** Phong bì bay từ người giao tới người nhận, để thấy việc đang chạy đi đâu. */
  #gui(tu: string, den: string): void { const [a, b] = [this.#ai.get(tu)?.ghe, this.#ai.get(den)?.ghe]; if (!a || !b || tu === den || chuDong.matches) return; const g = new Gom(); g.hop([0.5, 0.05, 0.34], '#ffffff', [0, 0, 0], 0.02); g.hop([0.12, 0.06, 0.12], '#d9574a', [0, 0.01, 0], 0.02); const m = new THREE.Mesh(g.xong(), vat); this.#canh.add(m); this.#thu.push({ m, a: new THREE.Vector3(a.x, 1.6, a.z), b: new THREE.Vector3(b.x, 1.6, b.z), t: 0 }); }

  cap(t: Tinh): void {
    const khoa = JSON.stringify([t.nhan_vien.map((n) => [n.ten, n.phong]), t.may.map((m) => m.ten)]); if (khoa !== this.#khoa) { this.#khoa = khoa; this.#dung(t); }
    for (const n of t.nhan_vien) {
      const a = this.#ai.get(n.ten); if (!a) continue; const buoc = n.dang?.buoc ?? ''; const truoc = this.#truoc.get(n.ten) ?? '';
      if (buoc !== truoc) { if (buoc === 'Đang viết') this.#gui('Minh An', n.ten); if (buoc === 'Chờ soát') this.#gui(n.ten, 'Chánh Trực'); if (buoc === 'Đang sửa bài') this.#gui('Chánh Trực', n.ten); this.#truoc.set(n.ten, buoc); }
      a.dang = !!buoc && buoc !== 'Chờ soát'; a.soat = buoc === 'Đang soát' || buoc === 'Đang bỏ phiếu'; a.nhan.toggleAttribute('data-dang', !!buoc); a.nhan.replaceChildren(n.ten, ...(buoc || n.cho ? [tao('small', {}, buoc ? `${buoc}${n.dang!.ma ? ` ${n.dang!.ma}` : ''}` : `${n.cho} việc đang đợi`)] : [])); a.nhan.setAttribute('aria-label', `${n.ten}, ${buoc || 'đang rảnh'}`);
    }
    for (const [i, m] of t.may.entries()) { const h = this.#hop[i]; if (!h) continue; (h.den.material as THREE.MeshBasicMaterial).color.set(m.song === null ? '#9aa8b1' : !m.song ? '#d9432f' : m.lo ? '#e2a11b' : '#1fc393'); h.nhan.dataset.song = m.song === null ? '' : m.song ? '1' : '0'; h.nhan.toggleAttribute('data-lo', !!m.lo); h.nhan.replaceChildren(tao('b', {}, m.ten), tao('small', {}, m.song === null ? 'Chưa có tin' : m.ghi || (m.song ? 'Đang chạy' : 'Không trả lời'))); }
  }
  #khung(gio: number, d: number): void {
    if (!this.#b) return; this.#dat(this.#xoay); const tinh = chuDong.matches;
    for (const [ten, a] of this.#ai) { const g = a.ghe; const ra = !a.dang; const l = [...ten].reduce((x, c) => x + c.charCodeAt(0), 0); const s = { id: ten, x: ra ? g.x + Math.cos(g.huong) * 0.95 : g.x, z: ra ? g.z - Math.sin(g.huong) * 0.95 + 0.1 : g.z, huong: ra ? 0.15 + Math.sin(gio * 0.2 + l) * 0.5 : g.huong, dang: ra ? 'dung' : 'ngoi', cao: g.ngoi ?? 0.44, tay: ra ? (l % 2 ? 'uong' : 'xuoi') : a.soat ? 'voi' : 'go', vat: ra ? (l % 2 ? 'coc' : null) : a.soat ? 'giay' : null, bong: a.dang ? (a.soat ? 'giay' : 'y') : null, gat: false } as unknown as NguoiDong; a.h.cap(s, gio, d, tinh, a.dang, 0.62); }
    this.#thu = this.#thu.filter((x) => { x.t += d / 1.5; if (x.t >= 1) { this.#canh.remove(x.m); x.m.geometry.dispose(); return false; } x.m.position.lerpVectors(x.a, x.b, x.t); x.m.position.y += Math.sin(x.t * Math.PI) * 2.6; x.m.rotation.set(0.5, x.t * 5, 0); return true; });
    this.#may.render(this.#canh, this.#cam); const { clientWidth: r, clientHeight: c } = this.#o; const v = new THREE.Vector3(); const cho = (e: HTMLElement, x: number, y: number, z: number, len: boolean) => { v.set(x, y, z).project(this.#cam); e.style.transform = `translate(${((v.x + 1) / 2) * r}px, ${((1 - v.y) / 2) * c}px) translate(-50%, ${len ? '-100%' : '-50%'})`; };
    for (const a of this.#ai.values()) cho(a.nhan, a.h.goc.position.x, (a.dang ? 2.75 : 2.05) + a.nac, a.h.goc.position.z, true); for (const h of this.#hop) cho(h.nhan, h.x, 2.5, h.z, true); for (const p of this.#phong) cho(p.e, p.x, 0, p.z, false);
  }
}

// ---------- Bảng bên phải ----------
const dongTrong = (x: string): HTMLElement => tao('p', { class: 'rong' }, x);
/** Bài viết theo lối markdown đơn giản: đậm, đầu mục, gạch đầu dòng, bảng. Dựng bằng nút chữ, không chèn HTML. */
function bai(x: string): HTMLElement {
  const o = tao('div', { class: 'bai' }); const chu = (s: string): Node[] => s.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((y) => (/^\*\*.+\*\*$/.test(y) ? tao('b', {}, y.slice(2, -2)) : document.createTextNode(y.replace(/`/g, '')))); let bang: HTMLTableElement | null = null;
  for (const d of x.split('\n')) {
    if (/^\s*\|.*\|\s*$/.test(d)) { if (/^[\s|:-]+$/.test(d)) continue; if (!bang) { bang = tao('table'); o.append(tao('div', { class: 'bang' }, bang)); } const h = tao('tr'); for (const y of d.trim().slice(1, -1).split('|')) h.append(tao(bang.rows.length ? 'td' : 'th', {}, ...chu(y.trim()))); bang.append(h); continue; } bang = null;
    const t = d.trim(); if (!t || /^-{3,}$/.test(t)) continue; if (/^#+ /.test(t)) o.append(tao('h4', {}, ...chu(t.replace(/^#+ /, '')))); else if (/^[-*•] /.test(t)) o.append(tao('li', {}, ...chu(t.slice(2)))); else o.append(tao('p', {}, ...chu(t)));
  }
  return o;
}
let moRa: HTMLElement | null = null;
function hop(ten: string, ...con: (Node | null)[]): void { moRa?.remove(); const dong = () => { moRa?.remove(); moRa = null; }; moRa = tao('div', { class: 'mo', role: 'dialog', 'aria-label': ten, onclick: (e: Event) => { if (e.target === moRa) dong(); } }, tao('div', {}, tao('header', {}, tao('h2', {}, ten), tao('button', { class: 'nut', type: 'button', onclick: dong }, 'Đóng')), ...con)); document.body.append(moRa); }
addEventListener('keydown', (e) => { if (e.key === 'Escape') { moRa?.remove(); moRa = null; } });
const TEN_TRANG: Record<string, string> = { moi: 'Đang chờ làm', 'cho-phieu': 'Ban quản trị đang bàn', 'chua-thuan': 'Ban quản trị chưa thuận', 'cho-giam-doc': 'Chờ bạn duyệt', 'cho-claude': 'Đội Claude đang giữ', xong: 'Đã xong', dung: 'Đang dừng' };
async function xemViec(ma: string): Promise<void> { try { const x = await goi<{ ten: string; nguoi: string; trang: string; giao: string; ket_qua: string; dien_bien: string }>(`viec/${ma}`); hop(x.ten, tao('p', { class: 'rong' }, `${ma}, ${x.nguoi} làm. ${TEN_TRANG[x.trang] ?? ''}.`), tao('p', {}, tao('b', {}, 'Bạn giao: '), x.giao), x.ket_qua ? bai(x.ket_qua) : dongTrong('Chưa có kết quả.'), tao('details', {}, tao('summary', {}, 'Diễn biến'), bai(x.dien_bien))); } catch (e) { bao((e as Error).message, true); } }

let tinh: Tinh | null = null; const dangSua = new Set<string>(); let ve: () => void = () => {}; let taiLai: () => Promise<void> = async () => {};
const lam = async (duong: string, than: unknown, xong: string): Promise<boolean> => { try { await goi(duong, than); bao(xong); await taiLai(); return true; } catch (e) { bao((e as Error).message, true); return false; } };
function theDuyet(v: Viec): HTMLElement {
  const dau = [tao('div', {}, tao('h3', {}, v.ten), tao('span', { class: 'ai' }, `${v.nguoi} làm, ${v.nghi ? 'Chánh Trực còn nghi' : 'Chánh Trực đã soát'}, ${v.phieu}% thuận`)), v.tom ? tao('p', {}, v.tom) : null, v.de_y.length ? tao('ul', { class: 'y' }, ...v.de_y.map((x) => tao('li', {}, x))) : null];
  if (dangSua.has(v.ma)) { const o = tao('textarea', { rows: 2, maxlength: 400, placeholder: 'Sai chỗ nào? Cả nhóm sẽ nhớ', 'aria-label': 'Chỗ cần sửa' }); setTimeout(() => o.focus()); return tao('li', { class: 'the', 'data-duyet': true, 'data-ma': v.ma }, ...dau, tao('form', { onsubmit: (e: Event) => { e.preventDefault(); void lam('xet', { ma: v.ma, lam: 'lai', ly_do: o.value }, 'Đã trả lại, họ đang sửa.').then((k) => { if (k) { dangSua.delete(v.ma); ve(); } }); } }, o, tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh' }, 'Trả lại'), tao('button', { class: 'nut', type: 'button', onclick: () => { dangSua.delete(v.ma); ve(); } }, 'Thôi')))); }
  return tao('li', { class: 'the', 'data-duyet': true, 'data-ma': v.ma }, ...dau, tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh', type: 'button', onclick: () => void lam('xet', { ma: v.ma, lam: 'nhan' }, 'Đã nhận.') }, 'Nhận'), tao('button', { class: 'nut', type: 'button', onclick: () => { dangSua.add(v.ma); ve(); } }, 'Làm lại'), tao('button', { class: 'nut', type: 'button', onclick: () => void xemViec(v.ma) }, 'Xem đủ')));
}
/** Thiếu phiếu thì giám đốc nói rõ thêm để ban xét lại. Không có nút làm bừa. */
function theChuaThuan(v: Viec): HTMLElement { const o = tao('textarea', { rows: 2, maxlength: 400, placeholder: 'Bạn nói rõ thêm để ban xét lại', 'aria-label': 'Nói rõ thêm' }); o.addEventListener('input', () => { if (o.value) dangSua.add(v.ma); else dangSua.delete(v.ma); }); return tao('li', { class: 'the' }, tao('h3', {}, v.ten), tao('span', { class: 'ai' }, `${v.phieu}% thuận, cần đủ 100% nên chưa làm`), tao('ul', { class: 'y' }, ...v.ban.filter((x) => x.includes('KHÔNG THUẬN')).map((x) => tao('li', {}, x.replace('KHÔNG THUẬN. ', '')))), tao('form', { onsubmit: (e: Event) => { e.preventDefault(); void lam('xet', { ma: v.ma, lam: 'lai', ly_do: o.value }, 'Ban quản trị đang xét lại.').then((k) => { if (k) { dangSua.delete(v.ma); ve(); } }); } }, o, tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh' }, 'Gửi ban xét lại'), tao('button', { class: 'nut', type: 'button', onclick: () => void xemViec(v.ma) }, 'Xem đủ')))); }
const dongViec = (v: Viec, ghi?: string): HTMLElement => tao('li', {}, tao('button', { class: 'dong', type: 'button', onclick: () => void xemViec(v.ma) }, tao('span', {}, v.ten), tao('small', {}, ghi ?? v.nguoi)));

/** Hai cột ngang cho mỗi điều: được nhắc và bị loại. Số ghi bằng chữ cạnh cột, nên không phải nhìn màu mới hiểu. */
function kyCuong(k: Tinh['ky_cuong']): HTMLElement {
  const lon = Math.max(1, ...k.theo.flatMap((x) => [x.nhac, x.loai])); const cot = (so: number, loai: string) => tao('span', { class: 'cot-so' }, tao('i', { 'data-loai': loai, style: `width: ${(so / lon) * 100}%` }), tao('b', {}, String(so)));
  return tao('div', { class: 'ky-cuong' }, tao('p', {}, `${k.nhac} lần được nhắc nhở, ${k.loai} người bị loại.`), k.nhac + k.loai ? tao('div', { role: 'table', 'aria-label': 'Số lần theo từng điều' }, tao('p', { class: 'chu-giai' }, tao('i', { 'data-loai': 'nhac' }), 'Được nhắc', tao('i', { 'data-loai': 'loai' }), 'Bị loại'), ...k.theo.filter((x) => x.nhac + x.loai).map((x) => tao('div', { role: 'row', class: 'hang-so' }, tao('span', {}, x.ten), cot(x.nhac, 'nhac'), cot(x.loai, 'loai')))) : dongTrong('Chưa có ai bị nhắc hay bị loại.'), ...k.gan.map((x) => tao('p', { class: 'ke' }, `${x.luc}: ${x.ten} ${x.loai === 'loai' ? 'bị loại' : 'được nhắc'}, ${x.dieu || 'chưa rõ điều nào'}, ${x.ma}`)));
}
function trang(): void {
  const o = tao('main', { class: 'canh' }); const cot = tao('aside', { class: 'cot', 'aria-label': 'Việc và duyệt' }); const phu = tao('p'); const chu = tao('textarea', { id: 'giao', rows: 1, maxlength: 600, placeholder: 'Giao việc cho công ty, viết như nói', 'aria-label': 'Giao việc' }); const nut = tao('button', { class: 'nut chinh' }, 'Giao việc');
  const gui = async (e: Event) => { e.preventDefault(); const x = chu.value.trim(); if (!x) return; chu.value = ''; chu.style.height = ''; if (!(await lam('giao', { noi: x }, 'Minh An đã nhận, đang chia việc.')) && !chu.value) chu.value = x; };
  chu.addEventListener('input', () => { chu.style.height = 'auto'; chu.style.height = `${chu.scrollHeight}px`; }); chu.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) void gui(e); });
  o.append(tao('header', { class: 'dau' }, tao('h1', {}, 'Công ty Lục Hoà Agent'), phu), tao('form', { class: 'giao', onsubmit: gui }, chu, nut)); app.replaceChildren(tao('div', { class: 'trang' }, o, cot));
  let canh: Canh | null = null; try { canh = new Canh(o, (ten) => { const n = tinh?.nhan_vien.find((x) => x.ten === ten); if (n) hop(n.ten, tao('p', { class: 'rong' }, `Phòng ${n.phong}, nhóm ${n.nhom}`), tao('p', {}, n.viec), tao('p', {}, n.dang ? `${n.dang.buoc} ${n.dang.ma}, được ${n.dang.tu} giây.` : 'Đang rảnh.', ` Gần đây đã xong ${n.xong} việc.`), tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh', type: 'button', onclick: () => { moRa?.remove(); moRa = null; chu.value = `${n.ten}: `; chu.focus(); } }, `Giao cho ${n.ten}`))); }); } catch { o.prepend(tao('p', { class: 'rong' }, 'Máy này không dựng được hình 3D. Phần giao việc và duyệt vẫn dùng bình thường.')); }
  let cu = '';
  ve = () => {
    const t = tinh; if (!t) return; canh?.cap(t); const cho = t.duyet.length + t.xin.length + t.chua_thuan.length; const ban = t.nhan_vien.filter((n) => n.dang).length; phu.textContent = `${ban ? `${ban} người đang làm` : 'Mọi người đang rảnh'}, ${cho ? `${cho} việc chờ bạn` : 'không có gì chờ bạn'}`; document.title = `${cho ? `(${cho}) ` : ''}Công ty Lục Hoà Agent`;
    const khoa = JSON.stringify([t.duyet, t.claude, t.cho, t.dung, t.chua_thuan, t.xong, t.xin, t.chua_chia, t.may, t.luot, t.ke, t.ky_cuong, t.chuoi, [...dangSua]]); if (khoa === cu || (cot.contains(document.activeElement) && document.activeElement?.tagName === 'TEXTAREA' && [...dangSua].some((m) => [...t.duyet, ...t.chua_thuan].some((v) => v.ma === m)))) return; cu = khoa; const moCu = new Set([...cot.querySelectorAll('details[open]')].map((x) => x.id)); const n = t.duyet.length + t.xin.length;
    const gap = (id: string, ten: string, ...con: Node[]) => tao('details', { id, open: moCu.has(id) }, tao('summary', {}, ten), ...con);
    cot.replaceChildren(
      tao('section', {}, tao('h2', {}, 'Chờ bạn duyệt', n ? tao('b', {}, String(n)) : null), n ? tao('ul', {}, ...t.xin.map((x) => tao('li', { class: 'the', 'data-duyet': true }, tao('h3', {}, 'Minh An xin mở rộng'), tao('p', {}, x.noi), tao('div', { class: 'hang' }, tao('button', { class: 'nut chinh', type: 'button', onclick: () => void lam('xin', { ma: x.ma, dong_y: true }, 'Đã đồng ý.') }, 'Đồng ý'), tao('button', { class: 'nut', type: 'button', onclick: () => void lam('xin', { ma: x.ma, dong_y: false }, 'Đã từ chối.') }, 'Không')))), ...t.duyet.map(theDuyet)) : dongTrong('Không có gì. Bạn nghỉ được rồi.')),
      ...(t.chua_thuan.length ? [tao('section', {}, tao('h2', {}, 'Ban quản trị chưa thuận', tao('b', {}, String(t.chua_thuan.length))), tao('ul', {}, ...t.chua_thuan.map(theChuaThuan)))] : []),
      ...(t.dung.length ? [tao('section', {}, tao('h2', {}, 'Bị dừng, cần bạn xem'), tao('ul', {}, ...t.dung.map((v) => dongViec(v))))] : []),
      tao('section', {}, tao('h2', {}, 'Đang chạy'), t.cho.length + t.claude.length + t.chua_chia.length ? tao('ul', {}, ...t.chua_chia.map((x) => tao('li', { class: 'dong' }, tao('span', {}, x), tao('small', {}, 'Đang chia'))), ...t.cho.map((v) => dongViec(v, v.trang === 'cho-phieu' ? 'Đang bỏ phiếu' : undefined)), ...t.claude.map((v) => tao('li', {}, tao('button', { class: 'dong', type: 'button', onclick: () => void xemViec(v.ma) }, tao('span', {}, v.ten), tao('small', {}, 'Đội Claude'))))) : dongTrong('Chưa có việc nào.')),
      tao('section', {}, tao('h2', {}, 'Các máy'), tao('ul', { class: 'may' }, ...t.may.map((m) => tao('li', {}, tao('i', { 'data-song': m.song === null ? '' : m.song ? '1' : '0', 'data-lo': m.lo }), tao('span', {}, m.ten, tao('small', {}, m.song === null ? 'Chưa có tin' : (m.ghi || m.vai))), tao('small', {}, m.dia_trong !== undefined ? `Còn ${m.dia_trong} GB` : ''))))),
      gap('xong', `Đã xong ${t.xong.length ? `(${t.xong.length} việc gần nhất)` : ''}`, t.xong.length ? tao('ul', {}, ...t.xong.map((v) => dongViec(v))) : dongTrong('Chưa có.')),
      gap('ky-cuong', 'Thống kê kỷ cương', kyCuong(t.ky_cuong)), gap('nguyen-tac', 'Nguyên tắc tối thượng', bai(t.nguyen_tac)), gap('luot', 'Hôm nay dùng AI', tao('p', { class: 'ke' }, `Claude ${t.luot.opus} trên ${t.luot.tran} lượt. Gemini ${t.luot.gemini} trên ${t.luot.tran_gemini} lượt. AI miễn phí ${t.luot.nha} lượt.`)), gap('ke', t.chuoi.nguyen ? 'Nhật ký' : 'Nhật ký, CÓ CHỖ BỊ SỬA', tao('p', { class: t.chuoi.nguyen ? 'ke' : 'loi' }, t.chuoi.nguyen ? `Nối ${t.chuoi.khoi} khối, bắt đầu từ sách trắng, còn nguyên.` : `Chuỗi đứt ở khối ${t.chuoi.dut}. Cần đối chiếu với bản sao lưu.`), ...(t.chuoi.duyet ? [tao('p', { class: 'ke' }, `Ngày ${t.chuoi.duyet.ngay.split('-').reverse().join('/')}: ${t.chuoi.duyet.thuan}/${t.chuoi.duyet.tong} người duyệt${t.chuoi.duyet.dat ? ', đủ 100%.' : `, chưa đủ 100%${t.chuoi.duyet.vang ? `, ${t.chuoi.duyet.vang} người vắng` : ''}.`}`, ...t.chuoi.duyet.y_kien.map((y) => tao('span', {}, y)))] : []), tao('ul', { class: 'ke' }, ...t.ke.filter((x) => x.startsWith('- ')).map((x) => tao('li', {}, x.slice(2))))));
  };
  taiLai = async () => { try { tinh = await goi<Tinh>('tinh-trang'); ve(); } catch (e) { if (e instanceof CanMa) { clearInterval(hen); vao(); } else phu.textContent = (e as Error).message; } };
  const hen = setInterval(() => { if (!document.hidden) void taiLai(); }, 2000); void taiLai();
}
function vao(loi = ''): void { const o = tao('input', { type: 'password', autocomplete: 'current-password', 'aria-label': 'Mã vào', placeholder: 'Mã vào' }); app.replaceChildren(tao('div', { class: 'vao' }, tao('form', { onsubmit: (e: Event) => { e.preventDefault(); void thuMa(o.value); } }, tao('h1', {}, 'Công ty Lục Hoà Agent'), tao('p', {}, 'Nhập mã vào của giám đốc.'), o, loi ? tao('p', { class: 'loi', role: 'alert' }, loi) : null, tao('button', { class: 'nut chinh' }, 'Vào')))); o.focus(); }
async function thuMa(ma: string): Promise<void> { try { await goi('vao', { ma }); trang(); } catch (e) { vao((e as Error).message); } }
const ma = location.hash.slice(1); if (ma) { history.replaceState(null, '', location.pathname); void thuMa(ma); } else void goi('tinh-trang').then(trang, (e: unknown) => (e instanceof CanMa ? vao() : vao((e as Error).message)));
