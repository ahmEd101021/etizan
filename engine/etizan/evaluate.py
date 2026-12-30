"""يولّد البيانات ويدرّب النموذج ويقيّمه على فترة لم يرها، ويكتب التقرير كما هو نجح أو لم ينجح.

    python -m etizan.evaluate
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from . import alerts
from .config import CALIB_END, DEPARTMENTS, KEYS, TRAIN_END
from .features import Panel, wide
from .forecast import Forecaster, exceed_probability, widen
from .generator import generate
from .simulate import HORIZON, Flow, Scenario, State, run

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS, REPORT = ROOT / "artifacts", ROOT.parent / "docs" / "model-report.md"
GATES = {"improvement": 10, "coverage": (75, 85), "recall": 80, "precision": 60, "lead": 3}
_w: dict = {}


def _init(df, flow): _w.update(panel=Panel(df), wide=wide(df), flow=flow)


def _sim(job):
    t, q = job
    p, f = _w["panel"], _w["flow"]
    s = State.at(p, _w["wide"], t)
    r = run(s, f, Scenario(), runs=100, seed=int(t))
    paths = np.maximum(0, r.paths + q - r.median)
    return 1 - (paths <= r.capacity).all(axis=1).mean(), bool((p.demand[t + 1:t + 1 + HORIZON, 0] > p.capacity[t + 1:t + 1 + HORIZON, 0]).any())


def main() -> dict:
    df, shocks = generate()
    panel, ix = Panel(df), pd.DatetimeIndex(df.time.unique())
    a, b, end = ix.get_loc(pd.Timestamp(TRAIN_END)), ix.get_loc(pd.Timestamp(CALIB_END)), len(ix) - 24
    model = Forecaster.train(panel, np.arange(panel.first, a - 24))
    model.save(ARTIFACTS / "model")
    x, m = panel.build(np.arange(a, end))
    t, h, d = m["t"], m["h"], m["d"]
    y = panel.load[t + h, d]
    q = widen(model.raw(x), y, today=b + (t - b) // 168 * 168, **m)
    is_open = panel.rostered[t + h, d] > 0
    test = (t >= b) & is_open
    err = np.abs(q[:, 1] - y)
    week = np.abs(panel.baseline(**m) - y)
    drift = np.abs(np.maximum(0, panel.load[t, d] + panel.profile[t + h, d] - panel.profile[t, d]) - y)   # أساس أقوى: الحالي مع حركة اليوم المعتادة
    inside = (y >= q[:, 0]) & (y <= q[:, 2])
    better = lambda s, ref: round(100 * (1 - err[s].mean() / ref[s].mean()), 1)
    summary = lambda s: {"improvement": better(s, week), "improvement_strong": better(s, drift), "coverage": round(100 * inside[s].mean(), 1)}
    out: dict = {"overall": summary(test), "departments": {}, "horizons": {}}
    for i, k in enumerate(KEYS):
        s = test & (d == i)
        out["departments"][k] = {"name": DEPARTMENTS[k].name, "mae": round(float(err[s].mean() * panel.beds[i]), 2), "mae_week": round(float(week[s].mean() * panel.beds[i]), 2)} | summary(s)
    for lo, hi in ((1, 3), (4, 8), (9, 16), (17, 24)):
        out["horizons"][f"{lo}-{hi}"] = summary(test & (h >= lo) & (h <= hi))

    # التنبيهات: العتبة تُختار من فترة الضبط، ثم تُقاس مرة واحدة على الاختبار
    cap = panel.expected_capacity(**m) / panel.beds[d]
    p = np.where(is_open & (h <= alerts.WINDOW), exceed_probability(q, cap), 0).reshape(end - a, 24, len(KEYS)).max(axis=1)
    over = (panel.demand > panel.capacity)[a:end] & (panel.rostered[a:end] > 0)
    cut = b - a
    part = lambda rows, th: alerts.merge([alerts.score(p[rows, i], over[rows, i], th) for i in range(len(KEYS))])
    grid = [(th, part(slice(0, cut), th)) for th in np.arange(.02, .71, .02)]
    # لا عتبة تحقق الشرطين معًا، فنقدّم ألا يفوتنا تجاوز، ونعرض الاحتمال مع كل ترقّب
    meets = [g for g in grid if g[1]["recall"] >= .8]
    th, tuned = max(meets, key=lambda g: g[1]["precision"])
    days = (end - b) / 24
    al = part(slice(cut, None), th)
    out["alerts"] = {"threshold": round(float(th), 2), "calibration": tuned, "test": al, "per_day": round(al["alerts"] / days, 1),
                     "departments": {k: alerts.merge([alerts.score(p[cut:, i], over[cut:, i], th)]) for i, k in enumerate(KEYS)}}

    # المحاكي: هل احتمالاته المعلنة تطابق ما حدث؟
    flow = Flow.fit(df[df.time < TRAIN_END])
    origins = np.arange(b + 1, end, 6)
    origins = origins[~over[origins - a, 0]]      # التجاوز القائم ليس توقعًا
    ed = q[:, 1].reshape(end - a, 24, len(KEYS))[origins - a, :HORIZON, 0] * panel.beds[0]
    with ProcessPoolExecutor(4, initializer=_init, initargs=(df, flow)) as pool:
        said, was = map(np.array, zip(*pool.map(_sim, zip(origins, ed), chunksize=16)))
    bins = [(0, .1), (.1, .3), (.3, .6), (.6, 1.01)]
    out["simulator"] = {"checks": len(origins), "brier": round(float(((said - was) ** 2).mean()), 4), "brier_reference": round(float(was.mean() * (1 - was.mean())), 4), "said": round(float(said.mean()), 3), "happened": round(float(was.mean()), 3),
                        "bins": [{"range": [lo, min(hi, 1)], "n": int(s.sum()), "said": round(float(said[s].mean()), 2), "happened": round(float(was[s].mean()), 2)} for lo, hi in bins if (s := (said >= lo) & (said < hi)).any()]}
    o = out["overall"]
    out["gates"] = {"improvement": o["improvement"] >= 10, "coverage": 75 <= o["coverage"] <= 85, "recall": al["recall"] >= .8, "precision": al["precision"] >= .6, "lead": al["median_lead"] >= 3}
    out["data"] = {"rows": len(df), "from": str(ix[0]), "to": str(ix[-1]), "hidden_shocks": len(shocks), "test_from": CALIB_END}
    (ARTIFACTS / "metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=lambda v: v.item()), 'utf-8')
    REPORT.parent.mkdir(exist_ok=True); REPORT.write_text(report(out), 'utf-8')
    return out


def report(r: dict) -> str:
    o, a, s, g = r["overall"], r["alerts"]["test"], r["simulator"], r["gates"]
    v = lambda ok: "تحقق" if ok else "**لم يتحقق**"
    rows = "\n".join(f"| {x['name']} | {x['mae']} | {x['mae_week']} | {x['improvement']}% | {x['improvement_strong']}% | {x['coverage']}% |" for x in r["departments"].values())
    hs = "\n".join(f"| {k} | {x['improvement']}% | {x['improvement_strong']}% | {x['coverage']}% |" for k, x in r["horizons"].items())
    ds = "\n".join(f"| {DEPARTMENTS[k].name} | {x['events']} | {x['caught']} | {x['alerts']} | {x['true_alerts']} |" for k, x in r["alerts"]["departments"].items())
    bs = "\n".join(f"| {round(100 * b['range'][0])}–{round(100 * b['range'][1])}% | {b['n']} | {round(100 * b['said'])}% | {round(100 * b['happened'])}% |" for b in s["bins"])
    return f"""# تقرير تقييم النموذج

يُولَّد آليًا من `python -m etizan.evaluate`، ولا يُحرَّر يدويًا. كل البيانات اصطناعية: {r['data']['rows']:,} سجلًا بالساعة لخمسة أقسام. الاختبار على الأشهر الثلاثة الأخيرة، ولم يرها التدريب ولا الضبط.

## شروط القبول

| الشرط | المطلوب | النتيجة | الحكم |
|---|---|---|---|
| خفض الخطأ عن «الساعة نفسها الأسبوع الماضي» | 10% فأكثر | {o['improvement']}% | {v(g['improvement'])} |
| وقوع الفعلي داخل نطاق 80% | 75–85% | {o['coverage']}% | {v(g['coverage'])} |
| تجاوزات سبقها تنبيه | 80% فأكثر | {100 * a['recall']:.0f}% ({a['caught']} من {a['events']}) | {v(g['recall'])} |
| تنبيهات صادقة | 60% فأكثر | {100 * a['precision']:.0f}% ({a['true_alerts']} من {a['alerts']}) | {v(g['precision'])} |
| وسيط زمن الإنذار المبكر | 3 ساعات فأكثر | {a['median_lead']:g} ساعات | {v(g['lead'])} |

التجاوز المعتد به: حمل فوق الطاقة ساعتين فأكثر. التنبيه الصادق: يليه تجاوز خلال {alerts.WINDOW} ساعات. عتبة الاحتمال {r['alerts']['threshold']} اختيرت من فترة الضبط وحدها، والمعدل {r['alerts']['per_day']} تنبيه يوميًا للمستشفى كله.

تبقى الطوارئ في حالة ترقّب {100 * r['alerts']['departments']['ed']['share_on']:.0f}% من ساعاتها غير المتجاوزة، والتنويم {100 * r['alerts']['departments']['ward']['share_on']:.0f}%. هذا ثمن الالتقاط العالي، وينبغي قراءته معه.

### لماذا لم يتحقق شرط صدق التنبيه

كُتبت الشروط قبل بناء البيانات. جرّبنا على فترة الضبط ثلاث قواعد للاحتمال ومصنّفًا مستقلًا للتجاوز، ولم تتجاوز نسبة الصدق نحو 20% عند التقاط 80% من التجاوزات. أغلب تجاوزات الطوارئ هنا سببها وصول عشوائي قصير لا يسبقه أثر. لم نغيّر البيانات ولا الشروط بعد ظهور النتيجة. رأينا نتيجة الاختبار بقاعدتين: الأولى تقدّم الصدق فالتقطت 6 تجاوزات من 49، ثم هذه القاعدة التي تقدّم الالتقاط. لذلك أرقام التنبيه أقل حيادًا من أرقام التوقع.

الأثر على المنتج: المستوى الأول اسمه «ترقّب» ويظهر معه الاحتمال، ولا يُصاغ كأنه مؤكد. الاحتمال المعلن نفسه مُختبَر في قسم صدق المحاكي أدناه.

## الدقة حسب القسم

الخطأ بعدد المرضى (الأشعة: الفحوص). «الأساس الأقوى» هو الحمل الحالي مضافًا إليه حركة اليوم المعتادة.

| القسم | خطأ النموذج | خطأ الأسبوع الماضي | التحسن عنه | التحسن عن الأساس الأقوى | التغطية |
|---|---|---|---|---|---|
{rows}

| الأفق بالساعات | التحسن عن الأسبوع الماضي | التحسن عن الأساس الأقوى | التغطية |
|---|---|---|---|
{hs}

ساعات إغلاق العيادات مستبعدة، لأن توقع الصفر فيها سهل ويجمّل النتيجة.

## التنبيهات حسب القسم

| القسم | التجاوزات | سبقها تنبيه | التنبيهات | الصادقة |
|---|---|---|---|---|
{ds}

## صدق المحاكي

سألنا المحاكي {s['checks']} مرة في فترة الاختبار عن احتمال تجاوز الطوارئ خلال {HORIZON} ساعات وهي غير متجاوزة، ثم قارنّا جوابه بما حدث. خطأ برير {s['brier']} مقابل {s['brier_reference']} لمن يكرر المتوسط دائمًا.

| الاحتمال المعلن | المرات | متوسط المعلن | ما حدث |
|---|---|---|---|
{bs}

هذا يختبر مسار «دون تدخل» فقط. **آثار التدخلات نفسها افتراضات معلنة** في `simulate.py`، ولا يمكن إثباتها ببيانات اصطناعية.

## فحص تسرب المستقبل

وضعنا قاعدة مسبقة: أي تحسن يفوق 30% يستدعي البحث عن تسرب. اختبار `test_no_leakage_from_the_future` يفسد كل ما بعد لحظة التوقع ويتأكد أن الخصائص لا تتغير. جزء من التحسن الكبير سببه ضعف أساس الأسبوع الماضي في الأقسام بطيئة الحركة كالتنويم، ولذلك نعرض الأساس الأقوى بجانبه.

## الحدود

- النتائج تثبت أن المنهج يعمل على بيانات اصطناعية، ولا تتنبأ بأدائه في مستشفى حقيقي.
- المولّد والنموذج من تصميم الفريق نفسه، فالواقع أصعب.
- الصدمات المخفية ({r['data']['hidden_shocks']} في الفترة كلها) لا يتوقعها النموذج قبل وقوعها.
- التنبؤ والمحاكاة تشغيليان، ولا يصلحان لأي قرار علاجي.
"""


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: r[k] for k in ("overall", "departments", "horizons", "gates", "simulator")}, ensure_ascii=False, default=lambda v: v.item()))
    print(r["alerts"]["threshold"], r["alerts"]["calibration"], r["alerts"]["test"]); print(r["alerts"]["departments"])
