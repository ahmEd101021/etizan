import { Source } from '../../ui/decision';
import { useData, type Metrics } from '../api';
import { hours } from '../format';
import { Loadable } from '../loadable';

const pc = (x: number) => `${Math.round(100 * x)}%`;
export function ModelScreen() {
  return <Loadable state={useData<Metrics>('model')}>{m => {
    const a = m.alerts.test, gates: [string, string, string, boolean][] = [
      ['خفض الخطأ عن الأسبوع الماضي', '10% فأكثر', `${m.overall.improvement}%`, m.gates.improvement!], ['وقوع الفعلي داخل النطاق', '75–85%', `${m.overall.coverage}%`, m.gates.coverage!],
      ['تجاوزات سبقها ترقّب', '80% فأكثر', `${pc(a.recall)} (${a.caught} من ${a.events})`, m.gates.recall!], ['حالات ترقّب صدقت', '60% فأكثر', `${pc(a.precision)} (${a.true_alerts} من ${a.alerts})`, m.gates.precision!], ['وسيط زمن الإنذار', '3 ساعات فأكثر', hours(a.median_lead), m.gates.lead!]];
    return <>
      <section className="panel"><div className="panel-head"><h2>هل نجح النموذج؟</h2><Source kind="model" /></div>
        <p className="lead">حقق {gates.filter(g => g[3]).length} شروط من {gates.length} وُضعت قبل بنائه. الشرط الذي لم يتحقق هو صدق الترقّب، ولذلك نعرض الاحتمال دائمًا ولا نقول إن التجاوز مؤكد.</p>
        <div className="scroll" tabIndex={0} role="region" aria-label="شروط القبول"><table className="table num gates"><thead><tr><th>الشرط</th><th>المطلوب</th><th>النتيجة</th><th>الحكم</th></tr></thead><tbody>{gates.map(([n, want, got, ok]) => <tr key={n}><th scope="row">{n}</th><td>{want}</td><td>{got}<small>المطلوب {want}</small></td><td><b className={ok ? 'good' : 'bad'}>{ok ? 'تحقق' : 'لم يتحقق'}</b></td></tr>)}</tbody></table></div>
        <p className="hint gap">تبقى الطوارئ في حالة ترقّب {pc(m.alerts.departments.ed!.share_on)} من ساعاتها غير المتجاوزة. هذا ثمن ألا يفوتنا تجاوز.</p></section>
      <div className="cols even">
        <section className="panel"><div className="panel-head"><h2>هل يصدق المحاكي؟</h2><Source kind="sim" /></div>
          <p className="lead">سألناه {m.simulator.checks} مرة عن احتمال التجاوز، ثم قارنّا بما حدث.</p>
          <div className="scroll" tabIndex={0} role="region" aria-label="صدق المحاكي"><table className="table num"><thead><tr><th>الاحتمال المعلن</th><th>المرات</th><th>متوسط المعلن</th><th>ما حدث</th></tr></thead><tbody>{m.simulator.bins.map(b => <tr key={b.range[0]}><td>{Math.round(100 * b.range[0])}–{Math.round(100 * b.range[1])}%</td><td>{b.n}</td><td>{pc(b.said)}</td><td>{pc(b.happened)}</td></tr>)}</tbody></table></div></section>
        <section className="panel"><div className="panel-head"><h2>الدقة حسب القسم</h2><Source kind="model" /></div>
          <p className="lead">متوسط الخطأ بعدد المرضى، مقارنة بتكرار الأسبوع الماضي.</p>
          <div className="scroll" tabIndex={0} role="region" aria-label="الدقة حسب القسم"><table className="table num"><thead><tr><th>القسم</th><th>النموذج</th><th>الأسبوع الماضي</th><th>التغطية</th></tr></thead><tbody>{Object.values(m.departments).map(x => <tr key={x.name}><th scope="row">{x.name}</th><td>{x.mae}</td><td>{x.mae_week}</td><td>{x.coverage}%</td></tr>)}</tbody></table></div></section>
      </div>
      <div className="cols even">
        <section className="panel"><div className="panel-head"><h2>القواعد الثابتة</h2><Source kind="rule" /></div><ul className="plain">
          <li>متزن من 80% إلى 90% من الطاقة، وترقّب فوق 90%، وتجاوز فوق 100%.</li><li>يظهر الترقّب عند احتمال {pc(m.alerts.threshold)} لأي ساعة من الثماني القادمة.</li><li>يُستبعد الإجراء إذا بدأ أثره بعد التجاوز المتوقع.</li><li>يُذكَّر المسؤول في موعد المهمة، وتُصعَّد بعده بساعة.</li><li>قرار واحد قائم في كل 8 ساعات.</li></ul></section>
        <section className="panel"><div className="panel-head"><h2>الحدود</h2></div><ul className="plain">
          <li>كل البيانات اصطناعية: {m.data.rows.toLocaleString('en')} سجلًا بالساعة. لا تثبت الأداء في مستشفى حقيقي.</li><li>آثار الإجراءات افتراضات معلنة تحتاج معايرة ميدانية.</li><li>لا يتوقع النموذج الأحداث المفاجئة قبل وقوعها.</li><li>لا تشخيص ولا علاج ولا فرز. القرار التشغيلي للمسؤول.</li><li>المساعد اللغوي يشرح نتائج المحرك ولا يحسبها.</li></ul></section>
      </div>
    </>;
  }}</Loadable>;
}
