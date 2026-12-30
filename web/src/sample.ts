import type { Department, ForecastPoint, Option } from './ui';
/** أرقام السيناريو المعتمد في وثيقة التصور. توضيحية وليست ناتج نموذج. */
export const NOW = 14 * 60 + 10, BREACH = 17 * 60 + 15;
const actual = [18, 20, 23, 25, 28, 30, 31], mid = [31, 33, 36, 39, 43, 42, 40, 37, 34], low = [31, 31, 33, 35, 38, 36, 34, 31, 28], high = [31, 35, 40, 44, 48, 48, 47, 44, 41], result = [31, 33, 34, 35, 37, 36, 34, 32, 30];
const build = (withResult: boolean): ForecastPoint[] => Array.from({ length: 15 }, (_, i) => {
  const p: ForecastPoint = { hour: 8 + i }, j = i - 6;
  if (i <= 6) p.actual = actual[i];
  if (j >= 0) { p.mid = mid[j]; if (withResult) p.result = result[j]; else { p.low = low[j]; p.high = high[j]; } }
  return p;
});
export const FORECAST = build(false), IMPACT = build(true);
export const DEPARTMENTS: Department[] = [{ name: 'الطوارئ', now: 78, peak: 108 }, { name: 'التنويم', now: 93, peak: 96 }, { name: 'الأشعة', now: 82, peak: 88 }, { name: 'العناية المركزة', now: 80, peak: 85 }, { name: 'العيادات', now: 71, peak: 74 }];
export const OPTIONS: Option[] = [
  { id: 'discharge', name: 'خروج سريع لـ 6 مرضى تنويم جاهزين', success: 80, effectAfter: 90 },
  { id: 'divert', name: 'تحويل الحالات الخفيفة إلى العيادات', success: 58, effectAfter: 45 },
  { id: 'nurses', name: 'استدعاء ممرضتين', success: 34, effectAfter: 120 },
  { id: 'ward', name: 'فتح جناح إضافي', success: 71, effectAfter: 240 },
];
