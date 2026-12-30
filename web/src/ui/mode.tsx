import { createContext, useContext, type ReactNode } from 'react';
export type Mode = 'day' | 'night';
const Ctx = createContext<Mode>('day');
export const useMode = () => useContext(Ctx);
/** يحصر الوضع في جزء من الصفحة، وتتبعه القوائم والحوارات المفتوحة منه. */
export function ModeScope({ mode, children, className }: { mode: Mode; children: ReactNode; className?: string }) {
  return <Ctx.Provider value={mode}><div data-mode={mode} className={className}>{children}</div></Ctx.Provider>;
}
