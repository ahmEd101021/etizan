import { useEffect, useState } from 'react';
import { Logo, Signature } from '../ui/brand';
import { LiveClock } from '../ui/clock';
import { Button, TextField } from '../ui/controls';
import { ApiError, call, type Role } from './api';

const ROLES: [Role, string, string][] = [
  ['manager', 'مدير المناوبة', 'يعتمد القرارات أو يرفضها، ويتابع تنفيذها'],
  ['supervisor', 'رئيس قسم أو مشرف', 'ينجز المهام المسندة إلى قسمه'],
  ['executive', 'المدير التنفيذي للتشغيل', 'يطّلع على الحمل وأثر القرارات'],
  ['quality', 'محلل الجودة', 'يراجع دقة التنبؤ والتقارير'],
];
export function Login({ done }: { done: () => void }) {
  const [busy, setBusy] = useState<Role | ''>(''), [error, setError] = useState(''), [locked, setLocked] = useState(false), [password, setPassword] = useState('');
  useEffect(() => { document.title = 'الدخول | اتّزان'; call<{ password: boolean }>('roles').then(r => setLocked(r.password), (e: ApiError) => setError(e.message)); }, []);
  const enter = async (role: Role) => { setBusy(role); setError(''); try { await call('session', { role, password }); done(); } catch (e) { setError((e as ApiError).message); setBusy(''); } };
  return (
    <main className="login">
      <div className="login-head"><Logo width={210} /><p>إدارة أذكى، رعاية أفضل</p><LiveClock large /></div>
      <section className="panel" aria-labelledby="as">
        <h1 id="as">ادخل بدورك</h1><p className="hint">نسخة عرض ببيانات اصطناعية. لكل زائر سيناريو مستقل.</p>
        {locked && <TextField label="كلمة مرور العرض" type="password" autoComplete="current-password" value={password} onChange={(e: { target: { value: string } }) => setPassword(e.target.value)} />}
        <ul>{ROLES.map(([id, name, what], i) => <li key={id}><div><h2>{name}</h2><p className="hint">{what}</p></div><Button kind={i ? 'secondary' : 'primary'} aria-label={`دخول: ${name}`} busy={busy === id} disabled={!!busy} onClick={() => enter(id)}>دخول</Button></li>)}</ul>
        {error && <p className="err" role="alert">{error}</p>}
      </section>
      <Signature />
    </main>
  );
}
