import { Activity, ChartSpline, ClipboardCheck, FlaskConical, LogOut, MessageSquareText, Moon, RotateCcw, Scale, Scroll, StepForward, Sun, TrendingUp } from 'lucide-react';
import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { Logo, Signature, Symbol } from '../ui/brand';
import { LiveClock } from '../ui/clock';
import { Button, IconButton } from '../ui/controls';
import type { Mode } from '../ui/mode';
import { Skeleton } from '../ui/states';
import { ApiError, call, useData, useSession, type Now } from './api';
import { AssistantPanel } from './assistant';
import { NowScreen } from './screens/now';

const FlowScreen = lazy(() => import('./screens/flow').then(m => ({ default: m.FlowScreen })));
const ForecastScreen = lazy(() => import('./screens/forecast').then(m => ({ default: m.ForecastScreen })));
const DecisionsScreen = lazy(() => import('./screens/decisions').then(m => ({ default: m.DecisionsScreen })));
const SimulateScreen = lazy(() => import('./screens/simulate').then(m => ({ default: m.SimulateScreen })));
const ImpactScreen = lazy(() => import('./screens/impact').then(m => ({ default: m.ImpactScreen })));
const ModelScreen = lazy(() => import('./screens/model').then(m => ({ default: m.ModelScreen })));

const PAGES = [
  { id: 'now', name: 'الآن', short: 'الآن', icon: Scale, view: NowScreen },
  { id: 'flow', name: 'التدفق والموارد', short: 'التدفق', icon: Activity, view: FlowScreen },
  { id: 'forecast', name: 'التنبؤ', short: 'التنبؤ', icon: TrendingUp, view: ForecastScreen },
  { id: 'decisions', name: 'القرارات', short: 'القرارات', icon: ClipboardCheck, view: DecisionsScreen },
  { id: 'simulate', name: 'المحاكاة', short: 'المحاكاة', icon: FlaskConical, view: SimulateScreen },
  { id: 'impact', name: 'الأثر والتقارير', short: 'الأثر', icon: ChartSpline, view: ImpactScreen },
  { id: 'model', name: 'النموذج والقواعد', short: '', icon: Scroll, view: ModelScreen },
] as const;
type PageId = typeof PAGES[number]['id'];
const read = (): PageId => PAGES.find(p => `#${p.id}` === location.hash)?.id ?? 'now';

export function Shell({ mode, setMode, leave }: { mode: Mode; setMode: (m: Mode) => void; leave: () => void }) {
  const { me } = useSession();
  const [page, setPage] = useState<PageId>(read), [asking, setAsking] = useState(false);
  const main = useRef<HTMLElement>(null), first = useRef(true);
  useEffect(() => { const f = () => setPage(read()); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f); }, []);
  const { name, view: View } = PAGES.find(p => p.id === page)!;
  useEffect(() => { document.title = `${name} | اتّزان`; if (first.current) { first.current = false; return; } scrollTo(0, 0); main.current?.focus({ preventScroll: true }); }, [name]);
  return (
    <div className="app">
      <a className="skip" href="#main" onClick={e => { e.preventDefault(); main.current?.focus(); }}>تجاوز إلى المحتوى</a>
      <aside className="side">
        <a href="#now" className="side-logo" aria-label="اتّزان، الشاشة الرئيسية"><Logo width={132} /></a>
        <nav aria-label="الشاشات">{PAGES.map(p => <a key={p.id} href={`#${p.id}`} aria-current={p.id === page ? 'page' : undefined} data-extra={!p.short || undefined}><p.icon aria-hidden="true" /><span className="long">{p.name}</span><span className="short">{p.short}</span></a>)}</nav>
        <Signature width={92} />
      </aside>
      <div className="body">
        <header className="topbar">
          <span className="bar-symbol"><Symbol size={32} /></span>
          <TimeControl />
          <LiveClock />
          <div className="bar-end">
            <Button kind="secondary" onClick={() => setAsking(true)}><MessageSquareText aria-hidden="true" />اسأل المساعد</Button>
            <IconButton label={mode === 'day' ? 'الوضع الليلي' : 'الوضع النهاري'} onClick={() => setMode(mode === 'day' ? 'night' : 'day')}>{mode === 'day' ? <Moon /> : <Sun />}</IconButton>
            <span className="who">{me.name}</span>
            <IconButton label="تغيير الدور" onClick={leave}><LogOut /></IconButton>
          </div>
        </header>
        <main id="main" ref={main} tabIndex={-1}><h1 className="sr">{name}</h1><Suspense key={page} fallback={<div className="panel loading"><Skeleton rows={5} /></div>}><View /></Suspense></main>
        <footer className="tail"><p>{me.recorded && 'نسخة مسجلة من مخرجات الخادم، من 16:00 إلى منتصف الليل. '}بيانات اصطناعية. أداة تشغيلية، ولا تصلح لقرار علاجي.</p><a href="#model" className="only-small">النموذج والقواعد</a><div className="only-small"><Signature width={84} /></div></footer>
      </div>
      <AssistantPanel open={asking} onOpenChange={setAsking} />
    </div>
  );
}

const DAYS = new Intl.DateTimeFormat('ar', { weekday: 'long', timeZone: 'UTC' });
const DATES = new Intl.DateTimeFormat('ar-u-nu-latn', { day: 'numeric', month: 'long', timeZone: 'UTC' });
/** ساعة العرض. البيانات مسجلة مسبقًا، ومدير المناوبة يقدّم الوقت بنفسه. */
function TimeControl() {
  const { data } = useData<Now>('now'), { me, changed } = useSession();
  const [busy, setBusy] = useState(''), [error, setError] = useState('');
  const run = async (what: string, path: string, body: object) => {
    setBusy(what); setError('');
    try { await call(path, body); changed(); } catch (e) { setError((e as ApiError).message); } finally { setBusy(''); }
  };
  if (!data) return <span className="when" />;
  const d = new Date(`${data.time.replace(' ', 'T')}:00Z`);
  return (
    <div className="when">
      <div><small className="when-label">السيناريو</small><b className="num">{data.time.slice(11)}</b><span>{DAYS.format(d)} {DATES.format(d)}</span></div>
      {me.can.includes('clock') && <>
        <Button kind="quiet" busy={busy === 'step'} disabled={!!busy} onClick={() => run('step', 'clock', { hours: 1 })}>{busy !== 'step' && <StepForward className="flip" aria-hidden="true" />}تقدّم ساعة</Button>
        <IconButton label="إعادة السيناريو إلى بدايته" disabled={!!busy} onClick={() => run('reset', 'reset', {})}><RotateCcw /></IconButton></>}
      <span className="err" role="status">{error}</span>
    </div>
  );
}
