import '@fontsource-variable/noto-sans-arabic/wght.css';
import './styles/tokens.css'; import './styles/base.css'; import './styles/ui.css'; import './styles/showcase.css';
import { Check, Moon, Sun, X } from 'lucide-react';
import { Direction, Tooltip } from 'radix-ui';
import { StrictMode, useEffect, useRef, useState, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { loadState } from './lib/balance';
import { contrast, fullHex } from './lib/contrast';
import { BREACH, DEPARTMENTS, FORECAST, IMPACT, NOW, OPTIONS } from './sample';
import { Alert, Balance, BalanceList, Button, DecisionCard, DesignerMark, ForecastChart, IconButton, Logo, ModeScope, ScreenState, Segmented, SelectField, Signature, Skeleton, SliderField, Source, StatusTag, SwitchField, Symbol, TextField, useMode, type Mode } from './ui';

const firstMode = (): Mode => {
  const host = document.documentElement.dataset.theme;
  return host ? (host === 'dark' ? 'night' : 'day') : matchMedia('(prefers-color-scheme: dark)').matches ? 'night' : 'day';
};
function Section({ id, title, note, children }: { id: string; title: string; note?: string; children: ReactNode }) {
  return <section id={id} className="sec"><h2>{title}</h2>{note && <p className="note">{note}</p>}{children}</section>;
}

function BalanceLab() {
  const [load, setLoad] = useState(108);
  return (
    <div className="lab"><div className="lab-stage"><Balance load={load} label="الطوارئ" />
      <div className="row lab-read"><b className="num">{load}%</b><StatusTag state={loadState(load)} /></div></div>
      <div className="lab-side"><p>حرّك المنزلق لترى الحالات الأربع. الطلب جهة اليمين البنفسجية، والطاقة جهة اليسار.</p>
        <SliderField label="نسبة الطلب إلى الطاقة" min={55} max={125} value={load} onChange={setLoad} text={`${load}%`} />
        <div className="row"><Button kind="quiet" onClick={() => setLoad(74)}>فائض</Button><Button kind="quiet" onClick={() => setLoad(85)}>متزن</Button><Button kind="quiet" onClick={() => setLoad(96)}>ترقّب</Button><Button kind="quiet" onClick={() => setLoad(108)}>تجاوز</Button></div></div></div>
  );
}

const SWATCHES: [string, string, string][] = [['--text', 'النص الأساسي', '--surface'], ['--text-2', 'النص الثانوي', '--surface'], ['--on-primary', 'نص الزر الرئيسي', '--primary'], ['--accent', 'الروابط والأزرار الهادئة', '--surface'], ['--over', 'يتجاوز', '--over-bg'], ['--watch', 'ترقّب', '--watch-bg'], ['--ok', 'متزن', '--ok-bg'], ['--free', 'طاقة متاحة', '--free-bg']];
function Colors() {
  const box = useRef<HTMLUListElement>(null), mode = useMode();
  const [hex, setHex] = useState<Record<string, string>>({});
  useEffect(() => { const s = getComputedStyle(box.current!); setHex(Object.fromEntries(SWATCHES.flatMap(([a, , b]) => [a, b]).map(n => [n, fullHex(s.getPropertyValue(n))]))); }, [mode]);
  return <ul className="sw" ref={box}>{SWATCHES.map(([f, n, b]) => <li key={f} style={{ color: `var(${f})`, background: `var(${b})` }}><b>{n}</b><bdi dir="ltr" className="num">{hex[f]}</bdi><span className="num">تباين {hex[f] && hex[b] ? contrast(hex[f]!, hex[b]!).toFixed(1) : ''}</span></li>)}</ul>;
}

const TYPE: [string, string, string][] = [['--fs-3xl', 'عنوان الصفحة', '36'], ['--fs-2xl', 'الرقم البارز والمهلة', '28'], ['--fs-xl', 'عنوان التنبيه', '22'], ['--fs-lg', 'عنوان اللوحة', '18'], ['--fs-md', 'النص الأساسي', '16'], ['--fs-sm', 'النص المساند', '14'], ['--fs-xs', 'الوسوم فقط', '13']];

function Controls() {
  const [dept, setDept] = useState('الطوارئ'), [on, setOn] = useState(true), [range, setRange] = useState('8'), [name, setName] = useState('');
  return (
    <div className="two">
      <div className="panel stack"><h3>الأزرار</h3>
        <div className="row"><Button>اعتماد الخيار</Button><Button kind="secondary">تعديل</Button><Button kind="quiet">عرض التفاصيل</Button></div>
        <div className="row"><Button kind="danger">تأكيد الرفض</Button><Button busy>جارٍ الحفظ</Button><Button disabled>غير متاح</Button></div>
        <div className="row"><IconButton label="اعتماد"><Check /></IconButton><IconButton label="إغلاق"><X /></IconButton><span className="hint">زر الأيقونة له اسم يظهر عند المرور والتركيز.</span></div>
        <Segmented label="مدى التوقع" value={range} onChange={setRange} options={[{ value: '4', label: '4 ساعات' }, { value: '8', label: '8 ساعات' }, { value: '24', label: 'يوم' }]} />
        <SwitchField label="تصعيد المهمة عند فوات موعدها" checked={on} onChange={setOn} />
      </div>
      <div className="panel stack"><h3>الحقول</h3>
        <SelectField label="القسم" value={dept} onChange={setDept} options={DEPARTMENTS.map(d => d.name)} />
        <TextField label="اسم المسؤول" hint="كما يظهر في سجل القرارات" value={name} onChange={(e: { target: { value: string } }) => setName(e.target.value)} />
        <TextField label="الطاقة الفعلية" defaultValue="-4" inputMode="numeric" error="أدخل عدد أسرّة أكبر من صفر." />
        <TextField label="رمز المنشأة" disabled defaultValue="غير قابل للتعديل" />
      </div>
    </div>
  );
}

function App() {
  const [mode, setMode] = useState<Mode>(firstMode);
  const other: Mode = mode === 'day' ? 'night' : 'day';
  useEffect(() => { document.body.style.background = mode === 'day' ? '#F7F5FC' : '#1A1030'; }, [mode]);
  return (
    <Direction.Provider dir="rtl"><Tooltip.Provider delayDuration={250}>
      <ModeScope mode={mode} className="page">
        <header className="top"><div className="wrap"><Logo width={138} />
          <Segmented label="الوضع" value={mode} onChange={setMode} options={[{ value: 'day', label: 'نهاري', icon: <Sun aria-hidden="true" /> }, { value: 'night', label: 'ليلي', icon: <Moon aria-hidden="true" /> }]} /></div></header>
        <main className="wrap">
          <div className="intro"><h1>نظام تصميم اتّزان</h1><p className="note">كل ما ستُبنى منه الشاشات الست. جرّبه بالوضعين، فاعتماده يفتح مرحلة البيانات والنموذج.</p></div>
          <Section id="balance" title="الميزان"><BalanceLab /></Section>
          <Section id="now" title="التنبيه وميزان الأقسام والتنبؤ" note="يتصدر التنبيه الأكثر إلحاحًا الشاشة، ومعه المهلة المتبقية لا وقت الازدحام وحده.">
            <Alert title="الطوارئ تتجاوز طاقتها عند 17:15" why="القيد الحاكم: أسرّة التنويم، 7 مرضى ينتظرون سريرًا" now={NOW} breachAt={BREACH} effectAfter={90} action={<Button onClick={() => document.getElementById('decision')?.scrollIntoView({ behavior: 'smooth' })}>راجع القرار</Button>} />
            <div className="two wide"><div className="panel"><div className="panel-head"><h3>المرضى في الطوارئ</h3><Source kind="sample" /></div><ForecastChart points={FORECAST} capacity={40} now={14} breach={17.25} unit="مريض" label="توقع إشغال الطوارئ" /></div>
              <div className="panel"><div className="panel-head"><h3>ميزان الأقسام</h3></div><BalanceList items={DEPARTMENTS} /></div></div>
          </Section>
          <Section id="decision" title="بطاقة القرار" note="جرّب الاعتماد، أو الرفض دون كتابة سبب. الخيار الذي فات أوانه يبقى ظاهرًا ومعطلًا كي لا يتساءل المسؤول عنه.">
            <DecisionCard title="ما الذي يبقي الطوارئ ضمن طاقتها عند 18:00؟" options={OPTIONS} baseline={26} runs={200} now={NOW} breachAt={BREACH} blind="إغلاق جناح للصيانة، أو حادث جماعي لم يُبلَّغ عنه." />
          </Section>
          <Section id="impact" title="الوضعان جنبًا إلى جنب" note="اللوحة نفسها في الوضع الحالي وفي الوضع الآخر.">
            <div className="two even">{[mode, other].map(m => <ModeScope key={m} mode={m} className="scope"><div className="panel"><div className="panel-head"><h3>أثر القرار على الذروة</h3><Source kind="sim" /></div><ForecastChart points={IMPACT} capacity={40} now={14} unit="مريض" label="أثر التدخل على إشغال الطوارئ" height={240} /><div className="row" style={{ marginTop: 12 }}><StatusTag state="over" /><StatusTag state="watch" /><StatusTag state="balanced" /><StatusTag state="free" /></div></div></ModeScope>)}</div>
          </Section>
          <Section id="color" title="الألوان" note="يُقاس التباين هنا من الرموز نفسها، والحد الأدنى للنصوص 4.5."><Colors /></Section>
          <Section id="type" title="الكتابة" note="Arial أولًا، وNoto Sans Arabic مضمّن في التطبيق للأجهزة التي لا تتوفر فيها حروف Arial العربية."><ul className="type">{TYPE.map(([v, n, px]) => <li key={v}><span style={{ fontSize: `var(${v})`, fontWeight: +px > 16 ? 700 : 400 }}>{n} 0123456789</span><span className="hint num">{px} بكسل</span></li>)}</ul></Section>
          <Section id="controls" title="الأزرار والحقول" note="أصغر مساحة لمس 44 بكسل، وكلها تعمل بلوحة المفاتيح."><Controls /></Section>
          <Section id="source" title="مصدر كل نتيجة" note="وسم يرافق كل رقم محسوب، فلا يُنسب إلى الذكاء الاصطناعي ما ليس منه."><div className="row"><Source kind="model" /><Source kind="sim" /><Source kind="rule" /><Source kind="sample" /></div></Section>
          <Section id="states" title="التحميل والفراغ والخطأ"><div className="three"><div className="panel"><Skeleton rows={4} /></div>
            <div className="panel"><ScreenState title="لا تنبيهات الآن" text="كل الأقسام ضمن طاقتها للساعات الثماني القادمة. يظهر التنبيه هنا قبل التجاوز بوقت يكفي للتدخل." action={<Button kind="secondary">افتح التنبؤ</Button>} /></div>
            <div className="panel"><ScreenState title="تعذّر تحديث التوقعات" text="آخر توقع صالح من الساعة 14:00 وما زال معروضًا. تحقق من اتصال الخادم ثم أعد المحاولة." action={<Button>أعد المحاولة</Button>} /></div></div></Section>
          <Section id="brand" title="الشعار والتوقيع" note="شعار اتّزان للمنتج، وشعارك للتوقيع فقط. يظهر التوقيع مرة واحدة في كل شاشة.">
            <div className="two even">{(['day', 'night'] as Mode[]).map(m => <ModeScope key={m} mode={m} className="scope brand"><Logo width={230} /><div className="row"><Symbol size={64} /><Symbol size={32} /></div><DesignerMark width={210} /></ModeScope>)}</div></Section>
        </main>
        <footer className="wrap foot"><Signature width={128} /><span className="hint">إدارة أذكى، رعاية أفضل.</span></footer>
      </ModeScope>
    </Tooltip.Provider></Direction.Provider>
  );
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
