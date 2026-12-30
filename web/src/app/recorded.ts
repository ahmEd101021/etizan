/* نسخة مسجلة: ردود الخادم محفوظة مسبقًا، فتعمل الواجهة دون خادم.
   الأرقام كلها من التسجيل. ما يُحسب هنا هو حالة المهام والرفض فقط، لأنها أفعال المستخدم. */
import type { Answer, Decisions, Impact, LogRow, Me, Now, Role, Simulation } from './api';

type State = Record<string, number> & { crises?: Record<string, number> };
export class Refusal extends Error { constructor(m: string, readonly status = 409) { super(m); } }
const HOURS = 8, NAMES: Record<Role, string> = { manager: 'مدير المناوبة', supervisor: 'رئيس قسم أو مشرف', executive: 'المدير التنفيذي للتشغيل', quality: 'محلل الجودة' };
const CAN: Record<Role, string[]> = { manager: ['decide', 'task', 'clock'], supervisor: ['task'], executive: [], quality: [] };
const clock = (h: number) => `${String((16 + h) % 24).padStart(2, '0')}:00`, hourOf = (time: string) => (Number(time.slice(0, 2)) + 24 - 16) % 24;

let role: Role | undefined, h = 0, approved = '', done: Record<number, number> = {}, rejected: { h: number; key: string; name: string; reason: string }[] = [];
const wipe = () => { h = 0; approved = ''; done = {}; rejected = []; };
let file: Promise<[Record<string, State>, ...unknown[]]> | undefined;
const load = () => file ??= fetch('./recorded.json').then(r => { if (!r.ok) throw new Error(); return r.json(); }).catch(() => { file = undefined; throw new Refusal('تعذر تحميل التسجيل. حدّث الصفحة.', 0); });

async function part<T>(name: string): Promise<T> {
  const d = await load(), s = d[0][name === 'model' ? 'model' : `${h}|${approved}`]!;
  return structuredClone(d[1 + s[name]!]) as T;
}
/** يضيف إلى السجل المسجل ما فعله المستخدم، ويحذف التذكير والتصعيد بعد إنجاز المهمة. */
async function decisions(): Promise<Decisions> {
  const d = await part<Decisions>('decisions');
  const mine: LogRow[] = [...rejected.map(r => ({ time: clock(r.h), actor: NAMES.manager, kind: 'rejected', text: `رفض: ${r.name}. السبب: ${r.reason}` }))];
  for (const t of d.tasks) if (t.id in done) {
    const at = done[t.id]!;
    d.log = d.log.filter(l => !(['remind', 'escalate'].includes(l.kind) && l.text.includes(t.title) && hourOf(l.time) > at));
    Object.assign(t, { done: clock(at), late: false, escalated: false });
    mine.push({ time: clock(at), actor: NAMES.manager, kind: 'done', text: `أُنجزت: ${t.title}` });
  }
  d.log = [...mine.reverse(), ...d.log].sort((a, b) => hourOf(b.time) - hourOf(a.time));
  for (const o of d.options) if (rejected.some(r => r.h === h && r.key === o.key)) o.verdict = 'rejected';
  return d;
}
const refuse = (m: string): never => { throw new Refusal(m); };
const me = (): Me & { recorded: true } => ({ role: role!, name: NAMES[role!], can: CAN[role!], assistant: 'rules', recorded: true });

export async function answer(path: string, body?: Record<string, never>): Promise<unknown> {
  const b = (body ?? {}) as Record<string, unknown>;
  if (path === 'roles') return { password: false };
  if (path === 'session') { role = b.role as Role; await load(); return me(); }
  if (!role) throw new Refusal('ادخل أولًا', 401);
  if (path === 'me') return me();
  if (path === 'reset') { wipe(); return part('now'); }
  if (path === 'clock') { if (h >= HOURS) refuse('انتهى التسجيل عند منتصف الليل. أعد السيناريو إلى بدايته.'); h++; return part('now'); }
  if (path === 'decisions' && body) {
    const d = await decisions(), key = String(b.action), o = d.options.find(x => x.key === key) ?? refuse('تغيّرت الخيارات. حدّث الصفحة.');
    if (b.verdict === 'rejected') rejected.push({ h, key, name: o.name, reason: String(b.reason).trim() });
    else if (!((await load())[0][`${h}|${h}:${key}`])) refuse('سُجّل أثر الاعتماد حتى الساعة 18:00 فقط. أعد السيناريو إلى بدايته لتجربته.');
    else approved = `${h}:${key}`;
    return decisions();
  }
  if (path.startsWith('tasks/')) { done[Number(path.split('/')[1])] ??= h; return decisions(); }
  if (path === 'decisions') return decisions();
  if (path === 'simulate') {
    const d = await load(), s = d[0][`${h}|${approved}`]!, same = (k: string) => { const c = JSON.parse(k) as Record<string, unknown>; return Object.keys(c).every(x => c[x] === b[x]); };
    if (!s.crises) refuse('سُجّلت الأزمات مع أفضل خيار عند 16:00 أو دون قرار. أعد السيناريو إلى بدايته لتجربتها.');
    const k = Object.keys(s.crises!).find(same) ?? refuse('تضم النسخة المسجلة الأزمات الأربع الجاهزة. القيم الأخرى يحسبها الخادم.');
    return d[1 + s.crises![k]!] as Simulation;
  }
  if (path === 'assistant') return part<Answer>('answer');
  if (path === 'now') { const n = await part<Now>('now'), t = (await decisions()).tasks; n.open_tasks = t.filter(x => !x.done).length; return n; }
  if (path === 'impact') { const i = await part<Impact>('impact'); i.tasks_done = (await decisions()).tasks.filter(x => x.done).length; return i; }
  return part(path);
}
