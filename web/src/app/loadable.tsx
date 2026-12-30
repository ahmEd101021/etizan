import { lazy, type ReactNode } from 'react';
import { Button } from '../ui/controls';
import { Skeleton } from '../ui/states';

/** المخطط أثقل جزء، فيُحمَّل بعد ظهور الشاشة. */
export const Chart = lazy(() => import('../ui/forecast').then(m => ({ default: m.ForecastChart })));

export function Loadable<T>({ state, children }: { state: { data?: T; error?: string; retry: () => void }; children: (d: T) => ReactNode }) {
  if (state.data) return children(state.data);
  if (state.error) return <div className="panel state" role="alert"><h2>لم تُحمَّل الشاشة</h2><p>{state.error}</p><Button onClick={state.retry}>إعادة المحاولة</Button></div>;
  return <div className="panel"><Skeleton rows={5} /></div>;
}
