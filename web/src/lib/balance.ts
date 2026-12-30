/** منطق الميزان ومهلة التدخل. دوال خالصة يعتمد عليها كل من الواجهة والاختبارات. */
export type LoadState = 'free' | 'balanced' | 'watch' | 'over';

export const TARGET = 85; // النسبة المستهدفة، قابلة للتعديل من الإعدادات لاحقًا
export const LIMITS = { balanced: 80, watch: 90, over: 100 } as const;

export const STATE_LABEL: Record<LoadState, string> = {
  free: 'طاقة متاحة', balanced: 'متزن', watch: 'ترقّب', over: 'يتجاوز',
};

/** load نسبة الطلب إلى الطاقة الفعلية. */
export function loadState(load: number): LoadState {
  if (load > LIMITS.over) return 'over';
  if (load > LIMITS.watch) return 'watch';
  if (load >= LIMITS.balanced) return 'balanced';
  return 'free';
}

/** موضع الكرة من ‎-1‎ (طاقة فائضة) إلى ‎+1‎ (طلب زائد). */
export function lean(load: number): number {
  return Math.max(-1, Math.min(1, (load - TARGET) / 30));
}

/** آخر دقيقة مجدية للبدء، بالدقائق من بداية اليوم. */
export const latestStart = (breachAt: number, effectAfter: number): number => breachAt - effectAfter;

export const isFeasible = (now: number, breachAt: number, effectAfter: number): boolean =>
  latestStart(breachAt, effectAfter) >= now;

export function clock(minutes: number): string {
  const m = ((Math.round(minutes) % 1440) + 1440) % 1440;
  return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
}

function count(n: number, one: string, two: string, few: string, many: string): string {
  if (n === 1) return one;
  if (n === 2) return two;
  const r = n % 100;
  return `${n} ${r >= 3 && r <= 10 ? few : many}`;
}

/** مدة بالعربية مع صيغ المثنى والجمع. */
export function duration(minutes: number): string {
  const total = Math.max(0, Math.round(minutes));
  if (total === 0) return 'انتهت المهلة';
  const h = Math.floor(total / 60), m = total % 60;
  const hs = h ? count(h, 'ساعة', 'ساعتان', 'ساعات', 'ساعة') : '';
  const ms = m ? count(m, 'دقيقة', 'دقيقتان', 'دقائق', 'دقيقة') : '';
  return hs && ms ? `${hs} و${ms}` : hs || ms;
}
