import { lean, loadState, STATE_LABEL, type LoadState } from '../lib/balance';

const BALL: Record<LoadState, string> = { over: 'var(--over)', watch: 'var(--watch)', balanced: 'var(--ball)', free: 'var(--beam-demand)' };

/** الميزان: عنصر الهوية الحي. الكرة نحو البنفسجي تعني طلبًا يفوق الطاقة. */
export function Balance({ load, label }: { load: number; label: string }) {
  const k = lean(load), state = loadState(load);
  return (
    <svg className="balance" viewBox="0 0 200 54" role="img" aria-label={`${label}: ${load}% من الطاقة، ${STATE_LABEL[state]}`}>
      <g className="arm" style={{ transform: `rotate(${k * 7}deg)` }}>
        <path fill="var(--beam)" d="M100 30H14a6 6 0 0 0 0 12H100z" />
        <path fill="var(--beam-demand)" d="M100 30H186a6 6 0 0 1 0 12H100z" />
        <circle className="ball" cx="100" cy="19" r="11" style={{ transform: `translateX(${k * 74}px)`, fill: BALL[state] }} />
      </g>
    </svg>
  );
}

const SHAPE: Record<LoadState, React.ReactNode> = {
  over: <path d="M6 1l5.500 10H.5z" fill="currentColor" />,
  watch: <path d="M6 .5L11.500 6 6 11.500.5 6z" fill="currentColor" />,
  balanced: <circle cx="6" cy="6" r="5" fill="currentColor" />,
  free: <circle cx="6" cy="6" r="4.200" fill="none" stroke="currentColor" strokeWidth="1.800" />,
};
/** لكل حالة شكل ولون ونص، فلا تعتمد على اللون وحده. */
export function StatusTag({ state }: { state: LoadState }) {
  return <span className={`tag tag-${state}`}><svg viewBox="0 0 12 12" aria-hidden="true">{SHAPE[state]}</svg>{STATE_LABEL[state]}</span>;
}

export interface Department { name: string; now: number; peak: number }
export function BalanceList({ items }: { items: Department[] }) {
  return <ul>{items.map(d => (
    <li className="dep" key={d.name}><span>{d.name}</span><Balance load={d.peak} label={d.name} />
      <span><StatusTag state={loadState(d.peak)} /><span className="v num">{d.now}% الآن، ذروته {d.peak}%</span></span></li>
  ))}</ul>;
}
