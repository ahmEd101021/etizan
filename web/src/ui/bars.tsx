import type { ReactNode } from 'react';
import { Tip } from './controls';

/** أعمدة مزدوجة للوصول والمغادرة. القيم في التلميح وفي نص بديل لكل ساعة. */
export function HourBars({ rows, a, b }: { rows: { time: string; a: number; b: number }[]; a: string; b: string }) {
  const max = Math.max(1, ...rows.flatMap(r => [r.a, r.b]));
  return (
    <figure>
      <figcaption className="legend"><span><i className="key" style={{ background: 'var(--chart-actual)' }} />{a}</span><span><i className="key" style={{ background: 'var(--chart-forecast)' }} />{b}</span><span>الأعلى {max} في الساعة</span></figcaption>
      <ol className="hbars" dir="ltr">{rows.map((r, i) => (
        <li key={r.time}><Tip text={`${r.time}: ${a} ${r.a}، ${b} ${r.b}`}><button type="button" aria-label={`${r.time}: ${a} ${r.a}، ${b} ${r.b}`}>
          <i style={{ height: `${100 * r.a / max}%`, background: 'var(--chart-actual)' }} /><i style={{ height: `${100 * r.b / max}%`, background: 'var(--chart-forecast)' }} /></button></Tip>
          <span className="num" aria-hidden="true">{i % 2 ? '' : r.time.slice(0, 2)}</span></li>))}
      </ol>
    </figure>
  );
}

/** ما رفع التوقع إلى اليمين البنفسجي، وما خفضه إلى اليسار، كاتجاه الميزان. */
export function Reasons({ rows }: { rows: { reason: string; patients: number }[] }) {
  const max = Math.max(.1, ...rows.map(r => Math.abs(r.patients)));
  return <ul className="reasons">{rows.map(r => (
    <li key={r.reason}><span>{r.reason}</span><span className="axis" dir="ltr" aria-hidden="true"><i data-up={r.patients > 0 || undefined} style={{ width: `${50 * Math.abs(r.patients) / max}%` }} /></span>
      <span className="num"><b>{Math.abs(r.patients)}</b> {r.patients > 0 ? 'يرفع' : 'يخفض'}</span></li>))}</ul>;
}

export function Fact({ value, label, children }: { value: ReactNode; label: string; children?: ReactNode }) {
  return <div className="fact"><dt>{label}</dt><dd><b className="num">{value}</b>{children && <span>{children}</span>}</dd></div>;
}
