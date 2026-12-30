import { expect, it } from 'vitest';
import { moment } from './clock';

it('التاريخان واليوم', () => { expect(moment(new Date(2026, 11, 30, 15, 6, 9))).toEqual({ time: '3:06', seconds: '09', half: 'مساءً', day: 'الأربعاء', hijri: '21 رجب 1448 هـ', gregorian: '30 ديسمبر 2026 م' }); });
it('منتصف الليل والظهر 12 لا 0', () => { const at = (h: number) => { const m = moment(new Date(2026, 0, 1, h)); return `${m.time} ${m.half}`; }; expect([0, 1, 11, 12, 13, 23].map(at)).toEqual(['12:00 صباحًا', '1:00 صباحًا', '11:00 صباحًا', '12:00 مساءً', '1:00 مساءً', '11:00 مساءً']); });
