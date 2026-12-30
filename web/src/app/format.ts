import type { Point } from './api';
import type { ForecastPoint } from '../ui/forecast';

/** ساعات الخادم نصوص تعبر منتصف الليل. نحولها إلى محور متصل يبدأ من ساعة أول نقطة. */
export const startHour = (time: string) => Number(time.slice(0, 2));

export function toChart(series: Point[]): { points: ForecastPoint[]; now: number; breach?: number } {
  const h0 = startHour(series[0]!.time), last = series.findLastIndex(p => p.actual !== undefined);
  const points = series.map((p, i): ForecastPoint => {
    const { actual, capacity } = p;
    const at = { hour: h0 + i, cap: capacity || undefined };
    if (i < last) return { ...at, actual };
    if (i === last) return { ...at, actual, mid: actual, low: actual, high: actual };     // وصل الفعلي بالمتوقع
    return { ...at, mid: Math.round(p.mid!), low: Math.round(p.low!), high: Math.round(p.high!) };
  });
  return { points, now: h0 + last };
}

const FEW = (n: number) => n % 100 >= 3 && n % 100 <= 10;
/** تمييز العدد: مريض، مريضان، 3 مرضى، 11 مريضًا. */
export function counted(n: number, one: string, two: string, few: string, many: string): string {
  if (n === 0) return `لا ${few}`;
  return n === 1 ? one : n === 2 ? two : `${n} ${FEW(n) ? few : many}`;
}
export const patients = (n: number) => counted(n, 'مريض واحد', 'مريضان', 'مرضى', 'مريضًا');
export const hours = (n: number) => counted(n, 'ساعة واحدة', 'ساعتان', 'ساعات', 'ساعة');
export const points = (n: number) => counted(n, 'نقطة واحدة', 'نقطتان', 'نقاط', 'نقطة');
