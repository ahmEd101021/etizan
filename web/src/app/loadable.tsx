import { lazy, Suspense, type ComponentProps, type ReactNode } from 'react';
import { Button } from '../ui/controls';
import { Skeleton } from '../ui/states';

/** المخطط أثقل جزء، فيُحمَّل بعد ظهور الشاشة. */
const Lazy = lazy(() => import('../ui/forecast').then(m => ({ default: m.ForecastChart })));
/** مكانه محجوز بارتفاعه، فلا يقفز ما تحته عند وصوله. */
export function Chart(p: ComponentProps<typeof Lazy>) {
  return <div className="chart-slot" style={{ minHeight: (p.height ?? 300) + 44 }}><Suspense fallback={<Skeleton rows={6} />}><Lazy {...p} /></Suspense></div>;
}

export function Loadable<T>({ state, children }: { state: { data?: T; error?: string; retry: () => void }; children: (d: T) => ReactNode }) {
  if (state.data) return children(state.data);
  if (state.error) return <div className="panel state" role="alert"><h2>لم تُحمَّل الشاشة</h2><p>{state.error}</p><Button onClick={state.retry}>إعادة المحاولة</Button></div>;
  return <div className="panel loading"><Skeleton rows={5} /></div>;
}
