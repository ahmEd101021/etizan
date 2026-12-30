import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { contrast, fullHex } from '../lib/contrast';

const css = readFileSync(new URL('./tokens.css', import.meta.url), 'utf8');
const read = (mode: string) => {
  const block = css.split(`[data-mode="${mode}"] {`)[1]!.split('}')[0]!;
  return Object.fromEntries([...block.matchAll(/--([\w-]+):\s*(#[0-9A-F]{6})/gi)].map(m => [m[1]!, m[2]!]));
};
// [نص، خلفية، الحد الأدنى]: ‏4.5 للنصوص و3 لعناصر الواجهة والرسوم
const pairs: [string, string, number][] = [
  ...['text', 'text-2', 'accent', 'over', 'watch', 'ok', 'free'].flatMap(f => ['surface', 'ground'].map(b => [f, b, 4.5] as [string, string, number])),
  ['text', 'surface-2', 4.5], ['text-2', 'surface-2', 4.5], ['accent', 'surface-2', 4.5],
  ['on-primary', 'primary', 4.5], ['on-primary', 'primary-hover', 4.5], ['on-primary', 'primary-active', 4.5], ['on-over', 'over', 4.5], ['on-over', 'over-hover', 4.5],
  ['over', 'over-bg', 4.5], ['watch', 'watch-bg', 4.5], ['ok', 'ok-bg', 4.5], ['free', 'free-bg', 4.5],
  ...['line-strong', 'focus', 'beam', 'beam-demand', 'ball', 'chart-actual', 'chart-forecast', 'chart-result'].flatMap(f => ['surface', 'ground'].map(b => [f, b, 3] as [string, string, number])),
];
describe.each(['day', 'night'])('التباين في وضع %s', mode => {
  const t = read(mode);
  it.each(pairs)('%s على %s لا يقل عن %d', (f, b, min) => expect(contrast(t[f]!, t[b]!)).toBeGreaterThanOrEqual(min));
});
it('يقبل الصيغة المختصرة للون', () => { expect(fullHex('#fff')).toBe('#FFFFFF'); expect(contrast('#fff', '#000')).toBeCloseTo(21); });
it('للوضعين مجموعة الرموز نفسها', () => expect(Object.keys(read('day')).sort()).toEqual(Object.keys(read('night')).sort()));
