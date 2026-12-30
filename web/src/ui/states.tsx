import type { ReactNode } from 'react';
export function Skeleton({ rows = 3 }: { rows?: number }) {
  return <div role="status" aria-label="جارٍ التحميل" style={{ display: 'grid', gap: 14 }}>{Array.from({ length: rows }, (_, i) => <div key={i} className="skel" style={{ height: i ? 18 : 28, width: `${[60, 100, 82][i % 3]}%` }} />)}</div>;
}
export function ScreenState({ title, text, action }: { title: string; text: string; action?: ReactNode }) {
  return <div className="state"><h3>{title}</h3><p>{text}</p>{action}</div>;
}
