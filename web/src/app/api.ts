import { createContext, useCallback, useContext, useEffect, useState } from 'react';

export type Role = 'manager' | 'supervisor' | 'executive' | 'quality';
export interface Me { role: Role; name: string; can: string[]; assistant: 'gemini' | 'rules'; recorded?: boolean }
export interface Point { time: string; actual?: number; low?: number; mid?: number; high?: number; capacity: number }
export interface Dept { key: string; name: string; open: boolean; patients: number; capacity: number; load_pct: number; peak_pct: number; peak_at: string; status: string }
export interface AlertInfo { level: 'watch' | 'likely'; risk_pct: number; breach_at: string | null; constraint: string; best: { name: string; success_pct: number; start_by: string | null; minutes_left: number | null } | null }
export interface Decision { id: number; at: string; action: string; name: string; verdict: 'approved' | 'rejected'; reason: string; by: string; until: string; facts: { success_pct: number; without_action_pct: number; peak_patients: number } }
export interface Now { time: string; series: Point[]; departments: Dept[]; waiting_for_bed: number; alert: AlertInfo | null; active: Decision | null; open_tasks: number; honesty: { hits: number; total: number; ahead: number } }
export interface Flow { time: string; constraint: string; departments: { key: string; name: string; arrivals_24h: number; departures_24h: number; waiting_for_bed: number; staff: number; rostered: number; unit: string; covers: number; beds: number; capacity: number; lost: number }[]; ed_hours: { time: string; arrivals: number; departures: number }[] }
export interface Forecast { dept: string; name: string; series: Point[]; reasons: { reason: string; patients: number }[]; honesty: { hits: number; total: number; ahead: number; rows: { time: string; low: number; mid: number; high: number; actual: number; inside: boolean }[] }; metrics: { mae: number; mae_week: number; improvement: number; coverage: number } }
export interface OptionRow { key: string; name: string; owner: string; success_pct: number; gain_points: number; effect_minutes: number; peak_patients: number; feasible: boolean; why_not: string; path: number[]; minutes_left_to_start: number | null; start_by?: string | null; verdict?: string | null }
export interface Task { id: number; title: string; owner: string; due: string; done: string | null; late: boolean; escalated: boolean }
export interface LogRow { time: string; actor: string; kind: string; text: string }
export interface Outlook { success_pct: number; peak_patients: number; path: number[] }
export interface Decisions { time: string; alert: AlertInfo | null; active: Decision | null; without_action: Outlook; breach_at: string | null; constraint: string | null; runs: number; options: OptionRow[]; tasks: Task[]; history: Decision[]; log: LogRow[] }
export interface Simulation { runs: number; without_action: Outlook; calm: Outlook; capacity: number[]; hours: string[]; breach_at: string | null; binding_constraint: string; options: OptionRow[] }
export interface Kpi { peak: number | null; hours_over: number; patient_hours_over: number }
export interface Impact { rows: { time: string; recorded: number; after: number; capacity: number }[]; hours_elapsed: number; without: Kpi; with: Kpi; decisions: Decision[]; tasks_done: number; tasks_total: number }
export interface Answer { text: string; source: 'gemini' | 'rules'; note: string; tools: string[]; unverified: string[] }
export interface Metrics { overall: { improvement: number; coverage: number }; departments: Record<string, { name: string; mae: number; mae_week: number; improvement: number; improvement_strong: number; coverage: number }>; gates: Record<string, boolean>; alerts: { threshold: number; per_day: number; test: { recall: number; precision: number; median_lead: number; caught: number; events: number; true_alerts: number; alerts: number }; departments: Record<string, { share_on: number }> }; simulator: { checks: number; brier: number; brier_reference: number; bins: { range: [number, number]; n: number; said: number; happened: number }[] }; data: { rows: number } }

export class ApiError extends Error { constructor(message: string, readonly status: number) { super(message); } }

export async function call<T>(path: string, body?: unknown): Promise<T> {
  if (import.meta.env.MODE === 'recorded') {
    const { answer, Refusal } = await import('./recorded');
    try { return await answer(path, body as Record<string, never> | undefined) as T; } catch (e) { throw e instanceof Refusal ? new ApiError(e.message, e.status) : e; }
  }
  let r: Response;
  try {
    r = await fetch(`api/${path}`, body === undefined ? {} : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  } catch { throw new ApiError('تعذر الاتصال بالخادم. تحقق أنه يعمل ثم أعد المحاولة.', 0); }
  const data = await r.json().catch(() => null) as { detail?: unknown } | null;
  if (!r.ok) throw new ApiError(typeof data?.detail === 'string' ? data.detail : 'تعذر تنفيذ الطلب. أعد المحاولة.', r.status);
  return data as T;
}

interface Session { me: Me; version: number; changed: () => void; expired: () => void }
export const SessionCtx = createContext<Session | null>(null);
export const useSession = () => { const s = useContext(SessionCtx); if (!s) throw new Error('خارج الجلسة'); return s; };

/** يقرأ من الخادم، ويعيد القراءة بعد كل تغيير. يبقي البيانات السابقة ظاهرة أثناء التحديث. */
export function useData<T>(path: string) {
  const { version, expired } = useSession();
  const [state, set] = useState<{ path: string; data?: T; error?: string }>({ path });
  const [again, setAgain] = useState(0);
  useEffect(() => {
    let live = true;
    call<T>(path).then(data => live && set({ path, data }), (e: ApiError) => { if (!live) return; if (e.status === 401) expired(); else set(s => ({ ...s, path, error: e.message })); });
    return () => { live = false; };
  }, [path, version, again, expired]);
  const retry = useCallback(() => { set({ path }); setAgain(n => n + 1); }, [path]);
  return { data: state.path === path ? state.data : undefined, error: state.path === path ? state.error : undefined, retry };
}
