import { Cpu, FlaskConical, ListChecks, MessageSquareText, PenLine } from 'lucide-react';
import { RadioGroup } from 'radix-ui';
import { useState, type ReactNode } from 'react';
import { clock, duration, isFeasible, latestStart } from '../lib/balance';
import { Button, Dialog, TextField, Tip } from './controls';

/** يوضح طبيعة كل نتيجة كي لا تُنسب إلى الذكاء الاصطناعي ما ليس منه. */
const SOURCE = {
  model: ['تعلّم آلي', 'ناتج نموذج تنبؤي مدرَّب، ومعه نطاق للخطأ.', Cpu],
  sim: ['محاكاة', 'ناتج تكرار السيناريو في المحاكي. ليس ذكاءً اصطناعيًا.', FlaskConical],
  rule: ['قاعدة ثابتة', 'شرط محدد مسبقًا يمكن مراجعته في الإعدادات.', ListChecks],
  llm: ['نموذج لغوي', 'نص كتبه Gemini من نتائج المحرك. قد يخطئ، فراجعه قبل القرار.', MessageSquareText],
  sample: ['بيانات توضيحية', 'أرقام لعرض التصميم فقط.', PenLine],
} as const;
export function Source({ kind }: { kind: keyof typeof SOURCE }) {
  const [name, about, Icon] = SOURCE[kind];
  return <Tip text={about}><button type="button" className="src"><Icon aria-hidden="true" />{name}</button></Tip>;
}

export function Alert({ title, why, now, breachAt, effectAfter, action }: { title: string; why: string; now: number; breachAt: number; effectAfter: number; action?: ReactNode }) {
  const left = latestStart(breachAt, effectAfter) - now;
  return (
    <section className="alert" data-tone={left > 240 ? 'watch' : 'over'} aria-label="تنبيه استباقي">
      <div><h3>{title}</h3><p className="why">{why}</p></div>
      <div><div className="left num">{duration(left)}</div><span className="why">{left > 0 ? `ابدأ قبل ${clock(now + left)}` : 'راجع خيارات أسرع أثرًا'}</span></div>
      {action}
    </section>
  );
}

export interface Option { id: string; name: string; success: number; effectAfter: number }
type Outcome = { kind: 'approved' | 'rejected'; text: string } | null;

export function DecisionCard({ title, options, baseline, now, breachAt, runs, blind }: { title: string; options: Option[]; baseline: number; now: number; breachAt: number; runs: number; blind: string }) {
  const usable = options.filter(o => isFeasible(now, breachAt, o.effectAfter)).sort((a, b) => b.success - a.success);
  const best = usable[0];
  const [chosen, setChosen] = useState(best?.id ?? '');
  const [busy, setBusy] = useState(false);
  const [asking, setAsking] = useState(false);
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [outcome, setOutcome] = useState<Outcome>(null);
  const pick = options.find(o => o.id === chosen);

  const approve = () => { setBusy(true); setTimeout(() => { setBusy(false); setOutcome({ kind: 'approved', text: `اعتُمد «${pick?.name}». المهمة لدى مشرف التنويم حتى ${clock(latestStart(breachAt, pick?.effectAfter ?? 0))}.` }); }, 700); };
  const reject = () => { if (reason.trim().length < 5) { setError('اكتب سببًا من 5 أحرف على الأقل، فهو يُحفظ في سجل القرارات.'); return; } setAsking(false); setOutcome({ kind: 'rejected', text: `رُفضت التوصية. السبب المسجل: ${reason.trim()}` }); };

  return (
    <section className="panel" aria-label="بطاقة القرار">
      <div className="panel-head"><div><h3>{title}</h3><p className="hint">احتمال البقاء ضمن الطاقة، من {runs} محاكاة لكل خيار. دون تدخل: {baseline}%</p></div><Source kind="sim" /></div>
      <RadioGroup.Root value={chosen} onValueChange={setChosen} aria-label="خيارات التدخل" disabled={!!outcome || busy}>
        {options.map(o => {
          const ok = isFeasible(now, breachAt, o.effectAfter);
          return (
            <RadioGroup.Item key={o.id} value={o.id} disabled={!ok || !!outcome} className="opt" data-late={!ok || undefined} data-best={o.id === best?.id || undefined}>
              <span className="dot" /><span>{o.name}</span><span className="bar" aria-hidden="true"><i style={{ width: `${o.success}%` }} /></span>
              <span className="num"><b>{o.success}%</b><small>{ok ? `ابدأ قبل ${clock(latestStart(breachAt, o.effectAfter))}` : 'فات أوانه'}</small></span>
            </RadioGroup.Item>
          );
        })}
      </RadioGroup.Root>
      <p className="hint" style={{ margin: 'var(--s4) 0' }}><b>ما لا يعرفه النموذج:</b> {blind}</p>
      <div aria-live="polite">{outcome && <p style={{ marginBottom: 'var(--s3)' }}><b>{outcome.text}</b></p>}</div>
      <div className="row">{outcome
        ? <Button kind="secondary" onClick={() => { setOutcome(null); setReason(''); }}>تراجع</Button>
        : <><Button onClick={approve} busy={busy} disabled={!pick}>{busy ? 'جارٍ الاعتماد' : 'اعتماد الخيار'}</Button><Button kind="secondary" disabled={busy} onClick={() => { setError(''); setAsking(true); }}>رفض مع السبب</Button></>}
      </div>
      <Dialog open={asking} onOpenChange={setAsking} title="لماذا ترفض التوصية؟" description="يظهر السبب في سجل القرارات، ويساعد على تحسين مكتبة الإجراءات.">
        <TextField label="سبب الرفض" multiline value={reason} error={error} placeholder="مثال: الجناح مغلق للصيانة" onChange={(e: { target: { value: string } }) => { setReason(e.target.value); setError(''); }} />
        <div className="row"><Button kind="danger" onClick={reject}>تأكيد الرفض</Button><Button kind="secondary" onClick={() => setAsking(false)}>رجوع</Button></div>
      </Dialog>
    </section>
  );
}
