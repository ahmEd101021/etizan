import { Suspense } from 'react';
import { duration } from '../../lib/balance';
import { BalanceList } from '../../ui/balance';
import { Fact } from '../../ui/bars';
import { Source } from '../../ui/decision';
import { Skeleton } from '../../ui/states';
import { useData, type AlertInfo, type Decision, type Now } from '../api';
import { hours, patients, toChart } from '../format';
import { Chart, Loadable } from '../loadable';

export function AlertBanner({ alert, active, link = true }: { alert: AlertInfo | null; active: Decision | null; link?: boolean }) {
  const go = link && <a className="btn btn-primary" href="#decisions">{active ? 'تابع التنفيذ' : 'راجع القرار'}</a>;
  if (active) return <section className="alert" data-tone="balanced" aria-label="قرار قائم"><div><h2>قرار قائم: {active.name}</h2><p className="why">اعتُمد عند {active.at}، ويُتابَع أثره حتى {active.until}</p></div>{go}</section>;
  if (!alert) return <section className="alert" data-tone="balanced" aria-label="الحالة"><div><h2>لا تجاوز متوقع في الطوارئ خلال 8 ساعات</h2><p className="why">الاحتمال تحت عتبة الترقّب. يستمر الفحص كل ساعة.</p></div></section>;
  const { best } = alert;
  return (
    <section className="alert" data-tone={alert.level === 'likely' ? 'over' : 'watch'} aria-label="ترقّب">
      <div><h2>{alert.breach_at ? `قد تتجاوز الطوارئ طاقتها عند ${alert.breach_at}` : 'قد تتجاوز الطوارئ طاقتها خلال 8 ساعات'}</h2>
        <p className="why">الاحتمال {alert.risk_pct}% دون تدخل. القيد الحاكم: {alert.constraint}</p></div>
      {best?.minutes_left != null ? <div><div className="left num">{duration(best.minutes_left)}</div><span className="why">لبدء أفضل خيار، قبل {best.start_by}</span></div>
        : <p className="why">{best ? `أفضل خيار يرفع احتمال النجاح إلى ${best.success_pct}%` : 'لا يوجد إجراء يغيّر الاحتمال بوضوح الآن'}</p>}
      {go}
    </section>
  );
}

export function NowScreen() {
  const state = useData<Now>('now');
  return <Loadable state={state}>{d => {
    const c = toChart(d.series), after = d.active !== null;
    return <>
      <AlertBanner alert={d.alert} active={d.active} />
      <div className="cols">
        <section className="panel"><div className="panel-head"><h2>المرضى في الطوارئ</h2><Source kind={after ? 'sim' : 'model'} /></div>
          {after && <p className="hint">الأرقام بعد القرار تقدير من المحاكي.</p>}
          <Suspense fallback={<Skeleton rows={6} />}><Chart {...c} capacity={0} unit="مريض" label="المرضى في الطوارئ، 8 ساعات مضت و8 قادمة" height={300} /></Suspense></section>
        <section className="panel"><div className="panel-head"><h2>ميزان الأقسام</h2><span className="hint">الذروة خلال 8 ساعات</span></div>
          <BalanceList items={d.departments.map(x => ({ name: x.name, now: x.load_pct, peak: Math.max(x.peak_pct, x.load_pct) }))} /></section>
      </div>
      <dl className="facts panel">
        <Fact label="ينتظرون سريرًا في الطوارئ" value={patients(d.waiting_for_bed)} />
        <Fact label="مهام مفتوحة" value={d.open_tasks || 'لا مهام'} />
        <Fact label={`توقعات صدقت، قبل ${hours(d.honesty.ahead)} من موعدها`} value={`${d.honesty.hits} من ${d.honesty.total}`}><a href="#forecast">سجل الصدق</a></Fact>
      </dl>
    </>;
  }}</Loadable>;
}
