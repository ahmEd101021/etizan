import { Copy, Download, Printer } from 'lucide-react';
import { Suspense, useState } from 'react';
import { Button } from '../../ui/controls';
import { Source } from '../../ui/decision';
import { ScreenState, Skeleton } from '../../ui/states';
import { useSession, useData, type Impact, type Kpi } from '../api';
import { hours, patients, startHour } from '../format';
import { Chart, Loadable } from '../loadable';

const ROWS: [string, (k: Kpi) => string][] = [['أعلى عدد في الطوارئ', k => k.peak === null ? '–' : patients(k.peak)], ['مدة تجاوز الطاقة', k => hours(k.hours_over)], ['مجموع ساعات المرضى فوق الطاقة', k => `${k.patient_hours_over}`]];
/** إطار المراجعة يمنع التنزيل والطباعة، فتنسخ النسخة المسجلة التقرير نصًا. */
function CopyReport({ d }: { d: Impact }) {
  const [state, setState] = useState('نسخ التقرير');
  const text = [['الساعة', 'المسجل دون تدخل', 'بعد القرار (محاكاة)', 'الطاقة'], ...d.rows.map(r => [r.time, r.recorded, r.after, r.capacity]), ...d.decisions.map(x => [x.at, 'اعتماد', x.name])].map(r => r.join('\t')).join('\n');
  return <Button onClick={() => navigator.clipboard.writeText(text).then(() => setState('نُسخ التقرير'), () => setState('تعذر النسخ'))}><Copy aria-hidden="true" /><span role="status">{state}</span></Button>;
}

export function ImpactScreen() {
  const { me } = useSession();
  return <Loadable state={useData<Impact>('impact')}>{d => {
    const decided = d.decisions.length > 0, h0 = startHour(d.rows[0]!.time), at = decided ? d.rows.findIndex(r => r.time === d.decisions.at(-1)!.at) : -1;
    return <>
      <section className="panel"><div className="panel-head"><h2>قبل القرار وبعده</h2><Source kind="sim" /></div>
        <p className="lead">{!decided ? 'لم يُعتمد قرار بعد. يظهر هنا المسجل، ثم يُقارن بمسار ما بعد القرار.' : d.hours_elapsed === 0 ? 'اعتُمد القرار الآن. قدّم الوقت ساعة بعد ساعة ليظهر أثره.' : `الذروة ${d.with.peak} بدل ${d.without.peak}، وتجاوز الطاقة ${hours(d.with.hours_over)} بدل ${hours(d.without.hours_over)}.`}</p>
        {d.rows.length > 1 && <Suspense fallback={<Skeleton rows={6} />}><Chart height={310} unit="مريض" label="الطوارئ دون تدخل وبعد القرار" capacity={0} now={at < 0 ? -1 : h0 + at} points={d.rows.map((r, i) => decided ? { hour: h0 + i, mid: r.recorded, result: r.after, cap: r.capacity } : { hour: h0 + i, actual: r.recorded, cap: r.capacity })} /></Suspense>}
        <p className="hint gap">«دون تدخل» هو المسجل في البيانات الاصطناعية. «بعد التدخل» هو المسجل ناقصًا ما يخففه القرار في المحاكي، وليس قياسًا.</p></section>
      <div className="cols even">
        <section className="panel"><div className="panel-head"><h2>المؤشرات</h2><span className="hint">{d.hours_elapsed ? `خلال ${hours(d.hours_elapsed)}` : 'تبدأ مع تقدّم الوقت'}</span></div>
          {d.hours_elapsed ? <table className="table num kpi"><thead><tr><th>المؤشر</th><th>دون تدخل</th><th>بعد القرار</th></tr></thead><tbody>{ROWS.map(([n, f]) => <tr key={n}><th scope="row">{n}</th><td>{f(d.without)}</td><td><b>{f(d.with)}</b></td></tr>)}</tbody></table>
            : <ScreenState title="لا ساعات مقيسة بعد" text="تُحسب المؤشرات من الساعات التي مرّت بعد بداية السيناريو." />}</section>
        <section className="panel"><div className="panel-head"><h2>التقرير</h2></div>
          <p className="lead">{decided ? `اعتُمد: ${d.decisions.map(x => `${x.name} (${x.at})`).join('، ')}. أُنجز من المهام ${d.tasks_done} من ${d.tasks_total}.` : 'يضم الساعات والقرارات وأسباب الرفض.'}</p>
          <div className="row no-print">{me.recorded ? <CopyReport d={d} /> : <><a className="btn btn-primary" href="api/report.csv" download="etizan-report.csv"><Download aria-hidden="true" />تنزيل CSV</a><Button kind="secondary" onClick={() => print()}><Printer aria-hidden="true" />طباعة</Button></>}</div></section>
      </div>
    </>;
  }}</Loadable>;
}
