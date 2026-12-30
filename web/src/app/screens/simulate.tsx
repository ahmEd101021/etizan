import { Suspense, useState } from 'react';
import { Fact } from '../../ui/bars';
import { Button, SliderField, SwitchField } from '../../ui/controls';
import { Source } from '../../ui/decision';
import { ScreenState, Skeleton } from '../../ui/states';
import { ApiError, call, useSession, type Simulation } from '../api';
import { startHour } from '../format';
import { Chart } from '../loadable';

const CALM = { surge_pct: 0, absence_pct: 0, closed_beds: 0, imaging_down: false };
const PRESETS: [string, typeof CALM][] = [['تدفق مفاجئ', { ...CALM, surge_pct: 60 }], ['غياب كوادر', { ...CALM, absence_pct: 25 }], ['تعطل جهاز أشعة', { ...CALM, imaging_down: true }], ['إغلاق جناح', { ...CALM, closed_beds: 30 }]];
export function SimulateScreen() {
  const { version } = useSession();
  const [crisis, setCrisis] = useState(CALM), [result, setResult] = useState<{ of: string; data: Simulation }>(), [busy, setBusy] = useState(false), [error, setError] = useState('');
  const now = JSON.stringify([crisis, version]), stale = result && result.of !== now;
  const set = (c: Partial<typeof CALM>) => setCrisis(x => ({ ...x, ...c }));
  const run = async (c: typeof CALM) => { setCrisis(c); setBusy(true); setError(''); try { setResult({ of: JSON.stringify([c, version]), data: await call<Simulation>('simulate', c) }); } catch (e) { setError((e as ApiError).message); } finally { setBusy(false); } };
  const d = result?.data, best = d?.options.find(o => o.feasible && o.gain_points >= 5), h0 = d ? startHour(d.hours[0]!) : 0;
  return (
    <div className="cols sim">
      <section className="panel"><div className="panel-head"><h2>ماذا لو؟</h2></div>
        <div className="row presets">{PRESETS.map(([n, c]) => <button type="button" className="chip" key={n} disabled={busy} onClick={() => run(c)}>{n}</button>)}</div>
        <Knob label="زيادة وصول المرضى" text={`${crisis.surge_pct}%`} max={150} step={10} value={crisis.surge_pct} onChange={v => set({ surge_pct: v })} />
        <Knob label="غياب الكادر" text={`${crisis.absence_pct}%`} max={60} step={5} value={crisis.absence_pct} onChange={v => set({ absence_pct: v })} />
        <Knob label="أسرّة تنويم مغلقة" text={`${crisis.closed_beds}`} max={60} step={5} value={crisis.closed_beds} onChange={v => set({ closed_beds: v })} />
        <SwitchField label="تعطل جهاز أشعة" checked={crisis.imaging_down} onChange={v => set({ imaging_down: v })} />
        <Button busy={busy} onClick={() => run(crisis)}>{busy ? 'جارٍ الحساب' : 'احسب الأثر'}</Button><p className="err" role="alert">{error}</p></section>
      <section className="panel" aria-live="polite" aria-busy={busy}><div className="panel-head"><h2>الأثر خلال 8 ساعات</h2><Source kind="sim" /></div>
        {!d ? busy ? <Skeleton rows={6} /> : <ScreenState title="اختر أزمة" text="يعيد المحاكي حساب الساعات الثماني القادمة 200 مرة لكل خيار، انطلاقًا من وضع المستشفى الحالي، ومعه أثر أي قرار قائم." />
          : <div className="result" data-stale={stale || busy || undefined}>
            {stale && !busy && <p className="hint">غيّرت الأزمة. احسب الأثر لتحديث النتيجة.</p>}
            <dl className="facts"><Fact label="احتمال البقاء ضمن الطاقة" value={`${d.without_action.success_pct}%`}>كان {d.calm.success_pct}%</Fact><Fact label="ذروة الطوارئ المتوقعة" value={d.without_action.peak_patients}>كانت {d.calm.peak_patients}</Fact><Fact label="القيد الحاكم" value={d.binding_constraint} /></dl>
            <Suspense fallback={<Skeleton rows={5} />}><Chart height={250} unit="مريض" label="مسار الطوارئ في الأزمة" capacity={0} now={-1} nowLabel="" points={d.hours.map((_, i) => ({ hour: h0 + i, mid: d.without_action.path[i], result: best?.path[i], cap: d.capacity[i] }))} /></Suspense>
            <p className="lead gap">{best ? `أفضل استجابة: ${best.name}، وترفع الاحتمال إلى ${best.success_pct}%.` : 'لا يكفي أي إجراء من المكتبة وحده أمام هذه الأزمة. يلزم تصعيد خارج القسم.'}</p>
            <ul className="mini">{d.options.map(o => <li key={o.key}><span>{o.name}</span><b className="num">{o.success_pct}%</b>{!o.feasible && <span className="hint">{o.why_not}</span>}</li>)}</ul></div>}
      </section>
    </div>
  );
}
function Knob({ label, text, ...p }: { label: string; text: string; value: number; max: number; step: number; onChange: (v: number) => void }) {
  return <div className="knob"><span>{label}</span><b className="num">{text}</b><SliderField label={label} min={0} text={text} {...p} /></div>;
}
