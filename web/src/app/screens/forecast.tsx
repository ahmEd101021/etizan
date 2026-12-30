import { Suspense, useState } from 'react';
import { Reasons } from '../../ui/bars';
import { Segmented, Tip } from '../../ui/controls';
import { Source } from '../../ui/decision';
import { Skeleton } from '../../ui/states';
import { useData, type Forecast } from '../api';
import { hours, toChart } from '../format';
import { Chart, Loadable } from '../loadable';

const DEPTS = [['ed', 'الطوارئ'], ['ward', 'التنويم'], ['icu', 'العناية المركزة'], ['clinics', 'العيادات'], ['radiology', 'الأشعة']] as const;
export function ForecastScreen() {
  const [dept, setDept] = useState<string>('ed'), state = useData<Forecast>(`forecast/${dept}`);
  return <>
    <div className="scroll seg-scroll"><Segmented label="القسم" value={dept} onChange={setDept} options={DEPTS.map(([value, label]) => ({ value, label }))} /></div>
    <Loadable state={state}>{d => <>
      <section className="panel"><div className="panel-head"><h2>{d.name} خلال 24 ساعة</h2><Source kind="model" /></div>
        <Suspense fallback={<Skeleton rows={6} />}><Chart {...toChart(d.series)} capacity={0} unit={dept === 'radiology' ? 'فحص' : 'مريض'} label={`توقع ${d.name} خلال 24 ساعة`} height={330} /></Suspense></section>
      <div className="cols even">
        <section className="panel"><div className="panel-head"><h2>ما وراء التوقع</h2><Source kind="model" /></div>
          <p className="lead">أثر كل عامل في توقع ساعة الذروة خلال 8 ساعات، بعدد {dept === 'radiology' ? 'الفحوص' : 'المرضى'}.</p><Reasons rows={d.reasons} />
          <p className="hint">هذه عوامل ارتباط داخل النموذج، وليست أسبابًا مثبتة.</p></section>
        <section className="panel"><div className="panel-head"><h2>سجل الصدق</h2><a href="#model">كيف قسنا النموذج</a></div>
          <p className="lead">توقعنا كل ساعة قبل موعدها بـ {hours(d.honesty.ahead)}. وقع الفعلي داخل النطاق في <b className="num">{d.honesty.hits} من {d.honesty.total}</b>.</p>
          <ol className="truth" dir="ltr">{d.honesty.rows.map(r => { const t = `${r.time}: الفعلي ${r.actual}، والنطاق ${r.low} إلى ${r.high}${r.inside ? '' : '، خارج النطاق'}`; return <li key={r.time}><Tip text={t}><button type="button" aria-label={t} data-miss={!r.inside || undefined}>{r.inside ? '' : <svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.500 2.500l7 7m0-7l-7 7" stroke="currentColor" strokeWidth="2.200" strokeLinecap="round" /></svg>}</button></Tip></li>; })}</ol>
          <p className="hint">من الأقدم يسارًا إلى الآن يمينًا. المتوقع على المدى الطويل نحو 8 من كل 10. متوسط الخطأ {d.metrics.mae}، ومع طريقة الأسبوع الماضي {d.metrics.mae_week}.</p></section>
      </div></>}</Loadable>
  </>;
}
