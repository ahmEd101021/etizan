const channel = (v: number) => { const c = v / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
/** يوحّد الصيغة، فأداة البناء تختصر ‎#FFFFFF‎ إلى ‎#fff‎. */
export function fullHex(hex: string): string {
  const h = hex.trim().replace('#', '');
  return `#${h.length === 3 ? [...h].map(c => c + c).join('') : h}`.toUpperCase();
}
function luminance(hex: string): number {
  const n = parseInt(fullHex(hex).slice(1), 16);
  return 0.2126 * channel(n >> 16) + 0.7152 * channel((n >> 8) & 255) + 0.0722 * channel(n & 255);
}
export function contrast(a: string, b: string): number {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p) as [number, number];
  return (x + 0.05) / (y + 0.05);
}
