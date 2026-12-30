import { describe, expect, it } from 'vitest';
import { clock, duration, isFeasible, latestStart, lean, loadState } from './balance';

describe('حالة الحمل', () => {
  it.each([[79.9, 'free'], [80, 'balanced'], [90, 'balanced'], [90.1, 'watch'], [100, 'watch'], [100.1, 'over'], [0, 'free']] as const)('%d%% ← %s', (l, s) => expect(loadState(l)).toBe(s));
  it('تبقى الكرة داخل العارضة مهما تطرف الحمل', () => { expect(lean(400)).toBe(1); expect(lean(0)).toBe(-1); expect(lean(85)).toBe(0); });
});
describe('مهلة التدخل', () => {
  const breach = 17 * 60 + 15, now = 14 * 60 + 10;
  it('تطرح زمن ظهور الأثر من لحظة التجاوز', () => { expect(clock(latestStart(breach, 90))).toBe('15:45'); expect(latestStart(breach, 90) - now).toBe(95); });
  it('تستبعد الحل الذي فات أوانه وتقبل آخر دقيقة', () => { expect(isFeasible(now, breach, 200)).toBe(false); expect(isFeasible(now, breach, 185)).toBe(true); });
  it('تلتف الساعة عند منتصف الليل', () => { expect(clock(1450)).toBe('00:10'); expect(clock(-10)).toBe('23:50'); });
});
describe('المدة بالعربية', () => {
  it.each([[95, 'ساعة و35 دقيقة'], [122, 'ساعتان ودقيقتان'], [185, '3 ساعات و5 دقائق'], [60, 'ساعة'], [1, 'دقيقة'], [11, '11 دقيقة'], [0, 'انتهت المهلة'], [-5, 'انتهت المهلة']])('%d', (m, s) => expect(duration(m)).toBe(s));
});
