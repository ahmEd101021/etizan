import '@fontsource-variable/noto-sans-arabic/wght.css';
import './styles/tokens.css'; import './styles/base.css'; import './styles/ui.css'; import './styles/app.css';
import { Direction, Tooltip } from 'radix-ui';
import { StrictMode, useCallback, useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ApiError, call, SessionCtx, type Me } from './app/api';
import { Login } from './app/login';
import { Shell } from './app/shell';
import { Button } from './ui/controls';
import { ModeScope, type Mode } from './ui/mode';

const saved = (): Mode => {
  try { const m = localStorage.getItem('etizan-mode'); if (m === 'day' || m === 'night') return m; } catch { /* التخزين محجوب */ }
  return matchMedia('(prefers-color-scheme: dark)').matches ? 'night' : 'day';
};
function App() {
  const [mode, setMode] = useState(saved), [me, setMe] = useState<Me | null | undefined>(), [down, setDown] = useState(''), [version, setVersion] = useState(0);
  const load = useCallback(() => { setDown(''); call<Me>('me').then(setMe, (e: ApiError) => e.status === 401 ? setMe(null) : setDown(e.message)); }, []);
  useEffect(load, [load]);
  const pick = (m: Mode) => { setMode(m); try { localStorage.setItem('etizan-mode', m); } catch { /* يبقى للجلسة */ } };
  const changed = useCallback(() => setVersion(v => v + 1), []), leave = useCallback(() => setMe(null), []);
  const session = useMemo(() => me ? { me, version, changed, expired: leave } : null, [me, version, changed, leave]);
  return (
    <Direction.Provider dir="rtl"><Tooltip.Provider delayDuration={250}><ModeScope mode={mode} className="page">
      {down ? <main className="login"><div className="panel state" role="alert"><h1>الخادم لا يستجيب</h1><p>{down}</p><Button onClick={load}>إعادة المحاولة</Button></div></main>
        : session ? <SessionCtx.Provider value={session}><Shell mode={mode} setMode={pick} leave={leave} /></SessionCtx.Provider>
        : me === null ? <Login done={load} /> : null}
    </ModeScope></Tooltip.Provider></Direction.Provider>
  );
}
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
