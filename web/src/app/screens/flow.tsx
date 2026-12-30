import { HourBars } from '../../ui/bars';
import { Source } from '../../ui/decision';
import { useData, type Flow } from '../api';
import { patients } from '../format';
import { Loadable } from '../loadable';

export function FlowScreen() {
  return <Loadable state={useData<Flow>('flow')}>{d => {
    const short = d.departments.filter(x => x.rostered && x.staff < x.rostered), net = d.ed_hours.slice(-4).reduce((n, h) => n + h.arrivals - h.departures, 0);
    return <>
      <section className="panel"><div className="panel-head"><h2>الوصول إلى الطوارئ والمغادرة منها</h2><span className="hint">آخر 12 ساعة</span></div>
        <p className="lead">{net > 0 ? `الداخلون إلى الطوارئ في آخر 4 ساعات أكثر من المغادرين، والفارق ${patients(net)}.` : net < 0 ? `المغادرون من الطوارئ في آخر 4 ساعات أكثر من الداخلين، والفارق ${patients(-net)}.` : 'تساوى الدخول والمغادرة في آخر 4 ساعات.'} القيد الحاكم الآن: {d.constraint}.</p>
        <HourBars a="وصول" b="مغادرة" rows={d.ed_hours.map(h => ({ time: h.time, a: h.arrivals, b: h.departures }))} /></section>
      <section className="panel"><div className="panel-head"><h2>الكادر والطاقة الفعلية</h2><Source kind="rule" /></div>
        <p className="lead">{short.length ? `نقص في الحضور: ${short.map(x => `${x.name} (${x.staff} من ${x.rostered})`).join('، ')}.` : 'الحضور مكتمل في كل الأقسام.'} الطاقة الفعلية هي الأقل بين الأسرّة وما يغطيه الحاضرون.</p>
        <div className="scroll" tabIndex={0} role="region" aria-label="جدول الموارد"><table className="table num resources"><thead><tr><th>القسم</th><th>الحاضر من المجدول</th><th>الطاقة الفعلية</th><th>طاقة معطلة</th><th>وصول 24 ساعة</th><th>مغادرة 24 ساعة</th><th>ينتظرون سريرًا</th></tr></thead>
          <tbody>{d.departments.map(x => <tr key={x.key}><th scope="row">{x.name}</th><td>{x.rostered ? `${x.staff} من ${x.rostered} ${x.unit}` : 'لا مناوبة'}</td><td>{x.capacity} من {x.beds}</td><td>{x.rostered && x.lost ? <b className="bad">{x.lost}</b> : '–'}</td><td>{x.arrivals_24h}</td><td>{x.departures_24h}</td><td>{x.waiting_for_bed || '–'}</td></tr>)}</tbody></table></div></section>
    </>;
  }}</Loadable>;
}
