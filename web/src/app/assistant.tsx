import { Send, TriangleAlert, X } from 'lucide-react';
import { Dialog as D } from 'radix-ui';
import { useEffect, useRef, useState } from 'react';
import { Button, IconButton } from '../ui/controls';
import { Source } from '../ui/decision';
import { useMode } from '../ui/mode';
import { ApiError, call, useSession, type Answer } from './api';

type Turn = { id: number; question: string; answer?: Answer; error?: string };
const STARTERS = ['ما اقتراحك الآن؟', 'لماذا تتوقع الازدحام؟', 'ماذا لو زاد وصول المرضى 50%؟'];
const TOOL: Record<string, string> = { hospital_status: 'حالة الأقسام', compare_actions: 'مقارنة الإجراءات', try_crisis: 'تجربة أزمة' };

export function AssistantPanel({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const mode = useMode(), { me } = useSession();
  const [turns, setTurns] = useState<Turn[]>([]), [text, setText] = useState(''), [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest' }); }, [turns, busy]);

  const ask = async (question: string) => {
    question = question.trim();
    if (!question || busy) return;
    const id = Date.now(), put = (t: Partial<Turn>) => setTurns(a => a.map(x => x.id === id ? { ...x, ...t } : x));
    setTurns(a => [...a, { id, question }]); setText(''); setBusy(true);
    try { put({ answer: await call<Answer>('assistant', { question }) }); } catch (e) { put({ error: (e as ApiError).message }); } finally { setBusy(false); }
  };
  return (
    <D.Root open={open} onOpenChange={onOpenChange}><D.Portal><D.Overlay className="scrim drawer-scrim" data-mode={mode}><D.Content className="drawer">
      <header><div><D.Title>مساعد اتّزان</D.Title><D.Description className="hint">يقترح ويشرح من نتائج المحرك. لا يعتمد قرارًا، ولا يجيب عن علاج.</D.Description></div>
        <D.Close asChild><IconButton label="إغلاق"><X /></IconButton></D.Close></header>
      <div className="talk" aria-live="polite" aria-busy={busy} tabIndex={0} role="region" aria-label="المحادثة">
        {me.assistant === 'rules' && <p className="hint">{me.recorded ? 'النسخة المسجلة لا تتصل بـ Gemini' : 'Gemini غير موصول على هذا الخادم'}، فالاقتراحات هنا من قواعد ثابتة ولا تتبع صياغة سؤالك.</p>}
        {turns.map(t => <div className="turn" key={t.id}><p className="q">{t.question}</p>
          {t.error && <p className="err" role="alert"><TriangleAlert aria-hidden="true" />{t.error}</p>}
          {t.answer && <div className="a"><p>{t.answer.text}</p>
            {t.answer.unverified.length > 0 && <p className="err"><TriangleAlert aria-hidden="true" />أرقام لا أصل لها في نتائج المحرك: {t.answer.unverified.join('، ')}</p>}
            <div className="row"><Source kind={t.answer.source === 'gemini' ? 'llm' : 'rule'} />{t.answer.tools.length > 0 && <span className="hint">قرأ: {[...new Set(t.answer.tools)].map(x => TOOL[x] ?? x).join('، ')}</span>}</div>
            {t.answer.source === 'rules' && me.assistant === 'gemini' && <p className="hint">{t.answer.note}</p>}</div>}
        </div>)}
        {busy && <p className="hint">يقرأ نتائج المحرك ويجرّب الخيارات…</p>}
        <div ref={end} />
      </div>
      {turns.length === 0 && <div className="row">{STARTERS.map(s => <button type="button" className="chip" key={s} onClick={() => ask(s)}>{s}</button>)}</div>}
      <form onSubmit={e => { e.preventDefault(); void ask(text); }}><label className="sr" htmlFor="ask">سؤالك</label>
        <input id="ask" className="input" value={text} maxLength={600} autoComplete="off" placeholder="اكتب سؤالًا تشغيليًا" onChange={e => setText(e.target.value)} />
        <Button type="submit" busy={busy} disabled={!text.trim()}>{!busy && <Send className="flip" aria-hidden="true" />}إرسال</Button></form>
    </D.Content></D.Overlay></D.Portal></D.Root>
  );
}
