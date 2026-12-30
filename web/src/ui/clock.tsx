import { useEffect, useState } from 'react';

const DAY = new Intl.DateTimeFormat('ar', { weekday: 'long' });
const parts = (calendar: string) => { const f = new Intl.DateTimeFormat(`ar-SA-u-ca-${calendar}-nu-latn`, { day: 'numeric', month: 'long', year: 'numeric' }); return (d: Date) => { const p = Object.fromEntries(f.formatToParts(d).map(x => [x.type, x.value])); return `${p.day} ${p.month} ${p.year}`; }; };
const hijri = parts('islamic-umalqura'), gregorian = parts('gregory');
const two = (n: number) => String(n).padStart(2, '0');

/** اليوم والوقت بنظام 12 ساعة، والتاريخان الهجري (تقويم أم القرى) والميلادي. */
export const moment = (d: Date) => ({ time: `${d.getHours() % 12 || 12}:${two(d.getMinutes())}`, seconds: two(d.getSeconds()), half: d.getHours() < 12 ? 'صباحًا' : 'مساءً', day: DAY.format(d), hijri: `${hijri(d)} هـ`, gregorian: `${gregorian(d)} م` });

/** الساعة الحقيقية من جهاز الزائر. منفصلة عن ساعة السيناريو، ولا تدخل في أي حساب. */
export function LiveClock({ large }: { large?: boolean }) {
  const [d, setDate] = useState(() => new Date());
  useEffect(() => {
    let id = 0;
    const tick = () => { setDate(new Date()); id = window.setTimeout(tick, 1000 - Date.now() % 1000); };
    tick();
    return () => clearTimeout(id);
  }, []);
  const m = moment(d);
  return (
    <div className="clock" data-large={large || undefined} role="group" aria-label="الوقت والتاريخ الآن">
      <p className="clock-time"><time className="num" dir="ltr">{m.time}<small>:{m.seconds}</small></time><span>{m.half}</span></p>
      <p className="clock-dates"><span><i>{m.day} </i>{m.hijri}</span><span>{m.gregorian}</span></p>
    </div>
  );
}
