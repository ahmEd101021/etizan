import { expect, it } from 'vitest';
import { hours, patients, toChart } from './format';

it('يصل الفعلي بالمتوقع ويعبر منتصف الليل', () => {
  const { points, now } = toChart([{ time: '22:00', actual: 30, capacity: 40 }, { time: '23:00', actual: 31, capacity: 40 }, { time: '00:00', low: 28.4, mid: 32.6, high: 37.5, capacity: 36 }]);
  expect(now).toBe(23);
  expect(points.map(p => p.hour)).toEqual([22, 23, 24]);
  expect(points[1]).toMatchObject({ actual: 31, mid: 31 });
  expect(points[2]).toEqual({ hour: 24, cap: 36, mid: 33, low: 28, high: 38 });
});
it('لا يرسم طاقة صفرية لقسم مغلق', () => { expect(toChart([{ time: '08:00', actual: 0, capacity: 0 }]).points[0]!.cap).toBeUndefined(); });
it('تمييز العدد', () => { expect([0, 1, 2, 7, 11, 47, 103].map(patients)).toEqual(['لا مرضى', 'مريض واحد', 'مريضان', '7 مرضى', '11 مريضًا', '47 مريضًا', '103 مرضى']); expect(hours(2)).toBe('ساعتان'); });
