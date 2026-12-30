import { useId } from 'react';

/** شعار اتّزان. ألوانه من رموز الوضع الحالي. */
export function Logo({ width = 150 }: { width?: number }) {
  return (
    <svg viewBox="0 0 1380 670" width={width} height={width * 670 / 1380} role="img" aria-label="اتّزان">
<g fill="none" strokeLinecap="round" strokeWidth="71.5" stroke="var(--logo-1)">
<path d="M822 118.500V415M1042.500 330V404C1042.500 484 996 525 917 525M1195 296.500V372C1195 400 1181 415 1154 415H1050" strokeLinejoin="round"/><path d="M1339 118.500V415" stroke="var(--logo-2)"/>
<path strokeWidth="25" d="M1135.500 43.500V62.500a29.700 29.700 0 0 0 59.400 0a29.700 29.700 0 0 0 59.400 0V43.500M1194.900 50.500V62.500"/></g>
<path fill="var(--logo-1)" d="M385.500 379H64a35.700 35.700 0 0 0 0 71.500H385.500z"/><path fill="var(--logo-2)" d="M385.500 379H707.500a35.700 35.700 0 0 1 0 71.500H385.500z"/>
<g fill="var(--logo-1)"><circle cx="1042.500" cy="228.500" r="37.300"/><circle cx="1148.500" cy="174.500" r="37.300"/><circle cx="1241.500" cy="174.500" r="37.300"/></g><circle cx="385.500" cy="318.500" r="61" fill="var(--logo-3)"/>
<g fill="none" stroke="var(--logo-2)" strokeWidth="9.500"><path d="M1023 619H995.500V656.500H1023M995.500 637H1019M1055 619H1092M1073.500 619V661M1124 619H1150M1137 619V656.500M1124 656.500H1150M1185 619H1214L1190 656.500H1221"/><path strokeLinejoin="bevel" d="M1255 661L1273 615L1291 661M1262 649H1284M1331.500 661V616L1364.500 659V614"/></g>
    </svg>
  );
}

/** الرمز المختصر. تحت 40 بكسل تصغر الكرة كي لا يختفي الفراغ حولها. */
export function Symbol({ size = 40 }: { size?: number }) {
  return (
    <svg viewBox="1580 124 398 378" width={size} height={size * 378 / 398} role="img" aria-label="رمز اتّزان">
      <rect x="1587" y="130" width="99" height="366" rx="49.5" fill="var(--logo-1)" />
      <rect x="1872" y="130" width="99" height="366" rx="49.5" fill="var(--logo-2)" />
      <circle cx="1779" cy="313" r={size < 40 ? 62 : 84.5} fill="var(--logo-3)" />
    </svg>
  );
}

/** شعار المصمم. */
export function DesignerMark({ width = 92 }: { width?: number }) {
  const id = useId();
  return (
    <svg viewBox="90 88 1022 258" width={width} height={width * 258 / 1022} style={{ width }} role="img" aria-label="شعار المصمم أحمد">
<defs><linearGradient id={`${id}l`} gradientUnits="userSpaceOnUse" x1="134" y1="0" x2="940" y2="0"><stop stopColor="var(--sig-1)"/><stop offset="1" stopColor="var(--sig-2)"/></linearGradient><linearGradient id={`${id}d`} gradientUnits="userSpaceOnUse" x1="1010" y1="190" x2="985" y2="330"><stop stopColor="var(--sig-2)"/><stop offset="1" stopColor="var(--sig-3)"/></linearGradient></defs>
<g fill="none" strokeLinecap="round" strokeLinejoin="round"><path stroke={`url(#${id}l)`} strokeWidth="20" d="M134 245.500H838C912 245.500 902 128 972 126"/><path stroke={`url(#${id}d)`} strokeWidth="23" d="M987 125C1048 128 1091.500 172 1091.500 229A98.500 98.500 0 0 1 965 323L930.500 312.500Z"/><path stroke="var(--sig-ink)" strokeWidth="23" d="M109 315.500L179 117.500L249 315.500M301 117.500V315.500M417.500 117.500V315.500M493.500 315.500V117.500L580.500 243L667.500 117.500V315.500M860 117.500H743.500V315.500H860"/></g>
<g fill="var(--sig-node)" stroke="var(--sig-ring)" strokeWidth="9.500"><circle cx="134" cy="245" r="23.500"/><circle cx="301" cy="245" r="23.500"/><circle cx="417.500" cy="245" r="23.500"/><circle cx="580.500" cy="245" r="23.500"/><circle cx="987.500" cy="123.500" r="23.500"/></g>
    </svg>
  );
}

/** توقيع الحقوق: يوضع مرة واحدة في كل صفحة، أسفل التنقل أو في التذييل. */
export function Signature({ width }: { width?: number }) {
  return <div className="sig"><DesignerMark width={width} /><span>تصميم وتطوير<b>أحمد الحربي</b></span></div>;
}
