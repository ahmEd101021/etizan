import { LineChart, type LineSeriesOption } from 'echarts/charts';
import { GridComponent, MarkLineComponent, MarkPointComponent, TooltipComponent } from 'echarts/components';
import { init, use as register } from 'echarts/core';
import { SVGRenderer } from 'echarts/renderers';
import { Table2, ChartSpline } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { IconButton } from './controls';
import { useMode } from './mode';

register([LineChart, GridComponent, TooltipComponent, MarkLineComponent, MarkPointComponent, SVGRenderer]);

export interface ForecastPoint { hour: number; actual?: number; mid?: number; low?: number; high?: number; result?: number; cap?: number }
const hh = (h: number) => `${String(Math.floor(h) % 24).padStart(2, '0')}:00`;

/** مخطط التنبؤ: الفعلي متصل، والمتوقع متقطع، والنطاق مظلل. الزمن من اليسار إلى اليمين. */
export function ForecastChart({ points, capacity, now, nowLabel, breach, unit, label, height = 280 }: { points: ForecastPoint[]; capacity: number; now: number; nowLabel?: string; breach?: number; unit: string; label: string; height?: number }) {
  const box = useRef<HTMLDivElement>(null), mode = useMode();
  const [table, setTable] = useState(false);
  const hasActual = points.some(p => p.actual !== undefined), hasCap = points.some(p => p.cap !== undefined);
  const hasResult = points.some(p => p.result !== undefined), hasBand = points.some(p => p.low !== undefined);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const v = (n: string) => getComputedStyle(el).getPropertyValue(n).trim();
    const font = v('--font'), c = { text: v('--text'), muted: v('--text-2'), line: v('--line'), surface: v('--surface'), over: v('--over'), actual: v('--chart-actual'), mid: v('--chart-forecast'), result: v('--chart-result'), band: v('--chart-band') };
    // مخطط يُنشأ وهو مخفي عرضه صفر، فنرسمه من جديد كلما تغيّر العرض بدل تمديده
    let chart: ReturnType<typeof init> | undefined, drawn = 0;
    const draw = () => {
    if (!el.clientWidth || el.clientWidth === drawn) return;
    drawn = el.clientWidth; chart?.dispose(); chart = init(el, undefined, { renderer: 'svg' });
    const line = (key: keyof ForecastPoint, extra: LineSeriesOption): LineSeriesOption => ({ type: 'line', symbol: 'none', silent: true, emphasis: { disabled: true }, data: points.filter(p => p[key] !== undefined).map(p => [p.hour, p[key] as number]), ...extra });
    const max = Math.ceil(Math.max(1, capacity, ...points.map(p => p.cap ?? 0), ...points.map(p => p.high ?? p.mid ?? p.actual ?? 0)) / 10) * 10, span = points.at(-1)!.hour - points[0]!.hour;
    const band: LineSeriesOption[] = hasBand ? [
      line('low', { stack: 'band', lineStyle: { opacity: 0 } }),
      { type: 'line', symbol: 'none', silent: true, emphasis: { disabled: true }, stack: 'band', lineStyle: { opacity: 0 }, areaStyle: { color: c.band, opacity: 1 }, data: points.filter(p => p.low !== undefined).map(p => [p.hour, p.high! - p.low!]) },
    ] : [];
    chart.setOption({
      animation: false, textStyle: { fontFamily: font }, grid: { left: 34, right: 14, top: 30, bottom: 28 },
      xAxis: { type: 'value', min: points[0]!.hour, max: points.at(-1)!.hour, interval: (el.clientWidth < 460 ? 4 : 2) * (span > 20 ? 2 : 1), axisLabel: { formatter: hh, hideOverlap: true, showMaxLabel: el.clientWidth >= 460, color: c.muted, fontSize: 13 }, axisLine: { lineStyle: { color: c.line } }, axisTick: { show: false }, splitLine: { show: false }, axisPointer: { snap: true } },
      yAxis: { type: 'value', min: 0, max, interval: max > 100 ? 40 : max > 60 ? 20 : 10, axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: c.muted, fontSize: 13 }, splitLine: { lineStyle: { color: c.line } } },
      tooltip: {
        trigger: 'axis', confine: true, backgroundColor: c.surface, borderColor: c.line, textStyle: { color: c.text, fontFamily: font, fontSize: 14 }, axisPointer: { type: 'line', lineStyle: { color: c.muted, width: 1, type: 'solid' } },
        formatter: (raw: unknown) => {
          const x = (raw as { value: [number, number] }[])[0]?.value[0], p = points.find(q => q.hour === x);
          if (!p) return '';
          const row = (color: string, name: string, val: string) => `<div style="display:flex;gap:8px;align-items:center"><i style="width:14px;height:3px;border-radius:2px;background:${color}"></i><b>${val}</b><span style="color:${c.muted}">${name}</span></div>`;
          return `<div dir="rtl" style="text-align:right">${hh(p.hour)}${p.actual !== undefined ? row(c.actual, 'الفعلي', `${p.actual}`) : ''}${p.result !== undefined ? row(c.result, 'بعد التدخل', `${p.result}`) : ''}${p.mid !== undefined ? row(c.mid, hasResult ? 'دون تدخل' : 'المتوقع', `${p.mid}`) : ''}${p.low !== undefined ? row(c.band, 'نطاق 80%', `${p.low} إلى ${p.high}`) : ''}${p.cap !== undefined ? row(c.over, 'الطاقة', `${p.cap}`) : ''}</div>`;
        },
      },
      series: [...band,
        line('mid', { silent: false, lineStyle: { width: 2, type: [7, 5], color: c.mid }, itemStyle: { color: c.mid },
          markLine: { silent: true, symbol: 'none', animation: false, data: [
            ...(hasCap ? [] : [{ yAxis: capacity, lineStyle: { color: c.over, width: 1.5, type: 'solid' as const }, label: { formatter: `الطاقة ${capacity}`, position: 'insideStartTop' as const, color: c.text, fontWeight: 'bold' as const, fontSize: 13 } }]),
            { xAxis: now, lineStyle: { color: c.muted, width: 1, type: 'solid' }, label: { formatter: nowLabel ?? (hasResult ? 'القرار' : 'الآن'), position: 'start', distance: -20, offset: [-20, 0], color: c.muted, fontSize: 13 } } ] },
          ...(breach !== undefined && { markPoint: { silent: true, symbol: 'circle', symbolSize: 12, data: [{ name: 'لحظة التجاوز', coord: [breach, capacity] }], itemStyle: { color: c.over, borderColor: c.surface, borderWidth: 2 }, label: { formatter: `${String(Math.floor(breach))}:${String(Math.round((breach % 1) * 60)).padStart(2, '0')}`, position: 'bottom', distance: 12, color: c.text, fontWeight: 'bold', fontSize: 13 } } }) }),
        ...(hasCap ? [line('cap', { step: 'middle', lineStyle: { width: 1.5, color: c.over }, itemStyle: { color: c.over } })] : []),
        line('actual', { silent: false, lineStyle: { width: 2.5, color: c.actual, cap: 'round' }, itemStyle: { color: c.actual } }),
        ...(hasResult ? [line('result', { silent: false, lineStyle: { width: 2.5, color: c.result, cap: 'round' }, itemStyle: { color: c.result } })] : []) ],
    });
    };
    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(el);
    return () => { ro.disconnect(); chart?.dispose(); };
  }, [points, capacity, now, nowLabel, breach, mode, hasResult, hasBand, hasCap, table]);

  const key = (color: string, dash?: string) => <svg viewBox="0 0 26 12" aria-hidden="true"><path d="M1 6H25" stroke={color} strokeWidth="3" strokeDasharray={dash} /></svg>;
  return (
    <figure>
      <div className="row" style={{ justifyContent: 'space-between', flexWrap: 'nowrap' }}>
        <figcaption className="legend">{hasActual && <span>{key('var(--chart-actual)')}الفعلي</span>}{hasResult && <span>{key('var(--chart-result)')}بعد التدخل</span>}{points.some(p => p.mid !== undefined) && <span>{key('var(--chart-forecast)', '6 4')}{hasResult ? 'دون تدخل' : 'المتوقع'}</span>}{hasBand && <span><svg viewBox="0 0 26 12" aria-hidden="true"><rect width="26" height="12" rx="2" fill="var(--chart-band)" /></svg>نطاق 80%</span>}{hasCap && <span>{key('var(--over)')}الطاقة</span>}</figcaption>
        <IconButton label={table ? 'عرض المخطط' : 'عرض الجدول'} onClick={() => setTable(!table)}>{table ? <ChartSpline /> : <Table2 />}</IconButton>
      </div>
      {table ? (
        <div key="table" className="scroll" style={{ height, overflowY: 'auto' }} tabIndex={0} role="region" aria-label={`جدول ${label}`}><table className="table num"><thead><tr><th>الساعة</th>{hasActual && <th>الفعلي</th>}{hasResult && <th>بعد التدخل</th>}<th>{hasResult ? 'دون تدخل' : 'المتوقع'}</th>{hasBand && <th>النطاق</th>}{hasCap && <th>الطاقة</th>}</tr></thead>
          <tbody>{points.map(p => <tr key={p.hour}><td>{hh(p.hour)}</td>{hasActual && <td>{p.actual ?? '–'}</td>}{hasResult && <td>{p.result ?? '–'}</td>}<td>{p.mid ?? '–'}</td>{hasBand && <td>{p.low === undefined ? '–' : `${p.low} إلى ${p.high}`}</td>}{hasCap && <td>{p.cap ?? '–'}</td>}</tr>)}</tbody></table></div>
      ) : <div key="chart" ref={box} className="chart" dir="ltr" style={{ height }} role="img" aria-label={`${label}، بوحدة ${unit}. القيم كاملة في الجدول.`} />}
    </figure>
  );
}
