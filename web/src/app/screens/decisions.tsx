import { Check } from 'lucide-react';
import { RadioGroup } from 'radix-ui';
import { useEffect, useRef, useState } from 'react';
import { duration } from '../../lib/balance';
import { Button, Dialog, TextField } from '../../ui/controls';
import { Source } from '../../ui/decision';
import { ApiError, call, useData, useSession, type Decisions, type OptionRow } from '../api';
import { points } from '../format';
import { Loadable } from '../loadable';
import { AlertBanner } from './now';

const when = (o: OptionRow) => !o.feasible ? o.why_not : o.minutes_left_to_start === 0 ? 'ابدأ الآن' : o.start_by ? `ابدأ قبل ${o.start_by}` : `يظهر أثره بعد ${duration(o.effect_minutes)}`;
export function OptionList({ options, chosen, onChoose, locked }: { options: OptionRow[]; chosen: string; onChoose: (k: string) => void; locked?: boolean }) {
  const best = options.find(o => o.feasible && o.gain_points >= 5)?.key;
  return <RadioGroup.Root value={chosen} onValueChange={onChoose} aria-label="خيارات التدخل" disabled={locked}>{options.map(o => (
    <RadioGroup.Item key={o.key} value={o.key} disabled={!o.feasible || !!o.verdict} className="opt" data-late={!o.feasible || undefined} data-best={o.key === best || undefined}>
      <span className="dot" /><span>{o.name}</span><span className="bar" aria-hidden="true"><i style={{ width: `${o.success_pct}%` }} /></span>
      <span className="num"><b>{o.success_pct}%</b><small>{o.verdict === 'rejected' ? 'مرفوض' : when(o)}</small></span>
    </RadioGroup.Item>))}</RadioGroup.Root>;
}

export function DecisionsScreen() { return <Loadable state={useData<Decisions>('decisions')}>{d => <View d={d} />}</Loadable>; }

function View({ d }: { d: Decisions }) {
  const { me, changed } = useSession();
  const first = d.options.find(o => o.feasible && !o.verdict && o.gain_points >= 1)?.key ?? '';
  const [chosen, setChosen] = useState(first), [busy, setBusy] = useState(''), [error, setError] = useState(''), [asking, setAsking] = useState(false), [reason, setReason] = useState(''), [missing, setMissing] = useState('');
  const rejected = d.options.filter(o => o.verdict).length;
  useEffect(() => { setChosen(first); setError(''); }, [d.time, rejected, first]);
  // الزر المضغوط يختفي بعد نجاحه، فننقل التركيز إلى ما تغيّر بدل أن يضيع
  const moved = useRef('');
  useEffect(() => { if (moved.current && (!document.activeElement || document.activeElement === document.body)) (document.querySelector<HTMLElement>(moved.current) ?? document.getElementById('main'))?.focus(); moved.current = ''; }, [d]);
  const act = async (name: string, path: string, body: object) => { setBusy(name); setError(''); try { await call(path, body); setAsking(false); setReason(''); moved.current = name === 'approve' ? '#decided' : name === 'reject' ? '' : '.tasks button, #tasks'; changed(); } catch (e) { setError((e as ApiError).message); } finally { setBusy(''); } };
  const pick = d.options.find(o => o.key === chosen), can = me.can.includes('decide');
  const reject = () => { if (reason.trim().length < 3) { setMissing('اكتب سبب الرفض، فهو يُحفظ في السجل.'); return; } void act('reject', 'decisions', { action: chosen, verdict: 'rejected', reason }); };
  return <>
    <AlertBanner alert={d.alert} active={d.active} link={false} />
    <div className="cols">
      {d.active ? <section className="panel"><div className="panel-head"><h2>ما اعتمدته</h2><Source kind="sim" /></div>
          <p className="lead">{d.active.name}. رفع احتمال بقاء الطوارئ ضمن طاقتها من {d.active.facts.without_action_pct}% إلى {d.active.facts.success_pct}% وقت الاعتماد.</p>
          <p className="hint">لا يُعتمد قرار ثانٍ حتى ينتهي أثر هذا القرار عند {d.active.until}، كي لا يختلط أثر القرارين.</p><p><a href="#impact">شاهد الأثر</a></p></section>
        : <section className="panel"><div className="panel-head"><div><h2>الخيارات</h2><p className="hint">احتمال بقاء الطوارئ ضمن طاقتها 8 ساعات، من {d.runs} محاكاة لكل خيار. دون تدخل: {d.without_action.success_pct}%</p></div><Source kind="sim" /></div>
          <OptionList options={d.options} chosen={chosen} onChoose={setChosen} locked={!can || !!busy} />
          {pick && <p className="lead gap">{pick.gain_points >= 5 ? `يضيف ${points(pick.gain_points)} مئوية عن عدم التدخل، والذروة المتوقعة ${pick.peak_patients} بدل ${d.without_action.peak_patients}. التنفيذ: ${pick.owner}.` : 'لا يغيّر الاحتمال بوضوح في هذه الساعة. الانتظار والمتابعة خيار مقبول.'}</p>}
          <p className="hint gap">أثر كل إجراء افتراض معلن. لا يعرف المحاكي أعطال اليوم ولا ظروف الكادر، فراجعها قبل الاعتماد.</p>
          <p className="err" role="alert">{!asking && error}</p>
          {can ? <div className="row"><Button busy={busy === 'approve'} disabled={!pick || !!busy} onClick={() => act('approve', 'decisions', { action: chosen, verdict: 'approved' })}>اعتماد الخيار</Button><Button kind="secondary" disabled={!pick || !!busy} onClick={() => { setMissing(''); setAsking(true); }}>رفض مع السبب</Button></div>
            : <p className="hint">الاعتماد والرفض لمدير المناوبة.</p>}</section>}
      <section className="panel"><div className="panel-head"><h2 id="tasks" tabIndex={-1}>المهام</h2><Source kind="rule" /></div>
        {d.tasks.length ? <ul className="tasks">{d.tasks.map(t => <li key={t.id} data-done={!!t.done || undefined}><div><b>{t.title}</b><p className="hint">{t.owner}. {t.done ? `أُنجزت عند ${t.done}` : t.escalated ? `متأخرة عن ${t.due}، وصُعّدت` : t.late ? `متأخرة عن ${t.due}` : `البدء قبل ${t.due}`}</p></div>
            {t.done ? <Check aria-hidden="true" /> : me.can.includes('task') && <Button kind="secondary" busy={busy === `t${t.id}`} disabled={!!busy} aria-label={`تم: ${t.title}`} onClick={() => act(`t${t.id}`, `tasks/${t.id}/done`, {})}>تم</Button>}</li>)}</ul>
          : <p className="hint">عند اعتماد خيار تُرسل مهمته إلى المسؤول عنه، ثم يُذكَّر في موعدها، وتُصعَّد بعده بساعة.</p>}
        {d.active && error && <p className="err" role="alert">{error}</p>}</section>
    </div>
    <section className="panel"><div className="panel-head"><h2>سجل القرارات والأتمتة</h2></div>
      {d.log.length ? <ol className="log">{d.log.map((r, i) => <li key={d.log.length - i}><span className="num">{r.time}</span><b>{r.actor}</b><span>{r.text}</span></li>)}</ol> : <p className="hint">لم يُسجَّل شيء بعد.</p>}</section>
    <Dialog open={asking} onOpenChange={setAsking} title="لماذا ترفض هذا الخيار؟" description={pick?.name ?? ''}>
      <TextField label="سبب الرفض" multiline maxLength={300} value={reason} error={missing || error} placeholder="مثال: الكادر غير متاح اليوم" onChange={(e: { target: { value: string } }) => { setReason(e.target.value); setMissing(''); }} />
      <div className="row"><Button kind="danger" busy={busy === 'reject'} onClick={reject}>تأكيد الرفض</Button><Button kind="secondary" onClick={() => setAsking(false)}>رجوع</Button></div>
    </Dialog>
  </>;
}
