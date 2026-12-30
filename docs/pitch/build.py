"""يبني شرائح العرض ومعاينتها والنص المنطوق من مصدر واحد. التشغيل: python3 docs/pitch/build.py"""
import json, re
from pathlib import Path
R = Path(__file__).parent; P = R / 'deck/project'
logo, sig = ((R / 'deck' / f).read_text('utf-8') for f in ('logo.txt', 'sig.txt'))
blobs = json.loads((R / 'deck/assets.json').read_text('utf-8')) if (R / 'deck/assets.json').exists() else {}
full = lambda n, alt: f'<img class="full" src="img:{n}" alt="{alt}" width="1920" height="1080">'
box = lambda style, body, cls='': f'<div class="{cls}" style="position:absolute;{style}">{body}</div>'
SIGN = lambda right, top: (f'<svg style="position:absolute;right:{right}px;top:{top}px;width:190px;height:48px" width="190" height="48" viewBox="90 88 1022 258" aria-label="شعار المصمم أحمد">{sig.replace('"sl"',f'"sl{top}"').replace('"sd"',f'"sd{top}"').replace('#sl)',f'#sl{top})').replace('#sd)',f'#sd{top})')}</svg>'
  f'<p class="small soft" style="position:absolute;right:{right+214}px;top:{top+4}px;width:420px">تصميم وتطوير: أحمد الحربي</p>')

# مخطط الأثر: مخرجات /api/impact للسيناريو نفسه حتى 21:00
HOURS = [16, 17, 18, 19, 20, 21]; BEFORE = [34, 40, 35, 36, 47, 42]; AFTER = [34, 40, 33, 32, 42, 35]
X = lambda i: 40 + i * 176; Y = lambda v: round(470 - (v - 25) * 19)
line = lambda vals: 'M' + 'L'.join(f'{X(i)} {Y(v)}' for i, v in enumerate(vals))
CHART = (f'<svg style="position:absolute;left:0;top:0;width:960px;height:500px" width="960" height="500" viewBox="0 0 960 500" aria-label="عدد المرضى في الطوارئ من 16:00 إلى 21:00: الذروة 47 دون تدخل و42 بعد القرار، والطاقة 40">'
  f'<rect x="40" y="{Y(50)}" width="880" height="{Y(40)-Y(50)}" fill="#FF9296" fill-opacity="0.08"/><path d="M40 470H920" stroke="#5A4680" stroke-width="2"/><path d="M40 {Y(40)}H920" stroke="#FF9296" stroke-width="3"/>'
  f'<path d="{line(BEFORE)}" fill="none" stroke="#B99AE8" stroke-width="5" stroke-dasharray="14 10" stroke-linejoin="round"/><path d="{line(AFTER)}" fill="none" stroke="#3BCB9F" stroke-width="8" stroke-linejoin="round" stroke-linecap="round"/>'
  f'<circle cx="{X(4)}" cy="{Y(47)}" r="11" fill="#B99AE8"/><circle cx="{X(4)}" cy="{Y(42)}" r="13" fill="#3BCB9F"/></svg>')
lab = lambda x, y, t, cls='', extra='': f'<p class="lab {cls}" style="position:absolute;left:{x}px;top:{y}px;{extra}">{t}</p>'
CHART += ''.join(lab(X(i) - 40, 484, f'{h}:00', 'soft', 'width:80px;text-align:center') for i, h in enumerate(HOURS))
CHART += lab(40, Y(40) - 44, 'الطاقة 40', 'over') + lab(X(4) - 226, Y(47) - 22, '47 دون تدخل', '', 'width:200px;text-align:right;color:#D9C6F5') + lab(X(4) - 90, Y(35) + 4, '<b>42 بعد القرار</b>', 'ok', 'width:220px;text-align:center')

SRC = 'صورة توضيحية مولّدة، والأرقام من بيانات اصطناعية'
S = {}
def slide(id, cls, sec, body, notes='', hidden=False, tr='fade'):
    S[id] = (sec, notes, f'<section id="{id}" class="{cls}" dir="rtl" lang="ar" data-transition="{tr}"{" hidden" if hidden else ""}>\n{body}\n<aside>{notes}</aside>\n</section>\n')

slide('cover', 'night', 15, full('cover', 'مدير مناوبة من الخلف أمام نافذة تطل على مدخل الطوارئ عند الغسق') +
  f'<svg style="position:absolute;right:128px;top:216px;width:560px;height:272px" width="560" height="272" viewBox="0 0 1380 670" aria-label="شعار اتّزان">{logo}</svg>'
  '<h1 class="in" style="position:absolute;right:128px;top:560px;width:720px;font-size:72px">إدارة أذكى،<br>رعاية أفضل</h1>'
  '<p class="soft in d1" style="position:absolute;right:128px;top:776px;width:700px">يرى الازدحام قبل وقوعه،<br>ويحدد آخر موعد ينفع فيه التدخل</p>' + SIGN(128, 936),
  'السلام عليكم، أنا أحمد الحربي. أقدّم لكم اتّزان: منصة تنبّه مدير المناوبة في المستشفى إلى الازدحام قبل وقوعه، وتخبره متى يفوت وقت التدخل.')
slide('calm', '', 20, full('calm', 'صالة انتظار طوارئ شبه خالية وقت العصر') +
  '<p class="huge in" style="position:absolute;right:128px;top:196px;width:760px">16:00</p>'
  '<h2 class="in d1" style="position:absolute;right:128px;top:480px;width:700px">34 مريضًا، والطاقة 40</h2>'
  '<p class="in d2" style="position:absolute;right:128px;top:580px;width:640px;font-size:40px">كل شيء يبدو تحت السيطرة</p>' + f'<p class="small" style="position:absolute;right:128px;top:700px;width:420px">{SRC.replace("، ","،<br>")}</p>',
  'الساعة الرابعة عصرًا في قسم الطوارئ. أربعة وثلاثون مريضًا، والقسم يتسع لأربعين. لو سألت مدير المناوبة الآن لقال لك: كل شيء تحت السيطرة. وهذه بالضبط هي المشكلة.')
slide('crowd', 'night', 20, full('crowd', 'صالة الانتظار نفسها ليلًا وقد امتلأت بأشخاص تظهر حركتهم ضبابية') +
  '<p class="huge over in" style="position:absolute;right:128px;top:196px;width:760px">20:00</p>'
  '<h2 class="in d1" style="position:absolute;right:128px;top:480px;width:560px">47 مريضًا، والطاقة 40</h2>'
  '<p class="in d2" style="position:absolute;right:128px;top:580px;width:520px;font-size:40px">كان التدخل ممكنًا قبل ساعتين</p>' + f'<p class="small soft" style="position:absolute;right:128px;top:944px;width:640px">{SRC}</p>',
  'بعد أربع ساعات فقط، سبعة وأربعون مريضًا. حين يظهر الازدحام على الشاشة يكون قد وقع. واستدعاء ممرضة أو تمديد عيادة يحتاج وقتًا، وذلك الوقت انتهى قبل ساعتين.')
tick = lambda x, t, h, s, c: box(f'left:{x}px;top:0;width:420px;height:290px', f'<p style="position:absolute;left:0;top:0;width:420px;text-align:center;font-size:60px;line-height:1.2;font-weight:700">{t}</p><x-shape kind="ellipse" style="position:absolute;left:192px;top:100px;width:36px;height:36px;background:{c}"></x-shape><p style="position:absolute;left:0;top:162px;width:420px;text-align:center;font-size:36px;font-weight:700">{h}</p><p class="soft" style="position:absolute;left:0;top:220px;width:420px;text-align:center;font-size:30px">{s}</p>')
slide('deadline', 'violet', 25, '<h2 class="soft" style="font-weight:400">المهم أن تعرف آخر موعد ينفع فيه قرارك</h2>'
  '<p class="huge in" style="position:absolute;right:128px;top:236px;width:1300px;font-size:300px;line-height:1.15">ساعتان</p>' +
  box('left:128px;top:656px;width:1664px;height:290px', '<div style="position:absolute;left:210px;top:115px;width:622px;height:6px;background:#FFB3B5"></div><div style="position:absolute;left:832px;top:115px;width:622px;height:6px;background:#7FE3C4"></div>' +
    tick(1244, '16:00', 'التنبيه', 'باحتمال 76%', '#FFFFFF') + tick(622, '18:00', 'آخر موعد للتدخل', 'لبدء أفضل خيار', '#7FE3C4') + tick(0, '20:00', 'التجاوز المتوقع', 'القيد الحاكم: حجم الوصول', '#FFB3B5'), 'in d2'),
  'اتّزان يقول ثلاثة أشياء في الرابعة عصرًا: قد تتجاوز الطوارئ طاقتها عند الثامنة، باحتمال ستة وسبعين بالمئة. السبب هو حجم الوصول. وأمامك ساعتان لتبدأ أفضل خيار. لنرَ ذلك في النظام نفسه.')
pick = lambda t, y: f'<p class="pick" style="position:absolute;right:128px;top:{y}px;width:420px">{t}</p>'
slide('demo', '', 130, '<h2>اختر الأزمة، ويحسبها النظام أمامك</h2>'
  '<img class="shot in" style="position:absolute;left:128px;top:252px;width:1120px;height:700px;object-fit:cover" src="img:app-now" alt="شاشة الآن في اتّزان: تنبيه بتجاوز متوقع عند 20:00 وميزان الأقسام" width="1120" height="700">'
  '<p class="soft" style="position:absolute;right:128px;top:268px;width:420px">سؤال للجنة: ما الذي يربك المناوبة الليلة؟</p>' + pick('تدفق مفاجئ', 416) + pick('غياب كوادر', 516) + pick('تعطل جهاز أشعة', 616) + pick('إغلاق جناح', 716) +
  '<p class="soft" style="position:absolute;right:128px;top:836px;width:420px">والقرار الأخير يبقى للمسؤول</p>',
  '[انتقل إلى النظام] هذه شاشة مدير المناوبة. تنبيه واحد في الأعلى، وميزان لكل قسم. أضغط: راجع القرار. خمسة خيارات جرّب النظام كلًّا منها مئتي مرة. الأول، تمديد العيادات مع استدعاء ممرضتين، يرفع احتمال البقاء ضمن الطاقة من أربعة وعشرين إلى واحد وخمسين بالمئة. النظام يقترح، والمدير يقرر. أعتمد الخيار، فتصل المهام إلى أصحابها بمواعيدها. [افتح المحاكاة] والآن الدور لكم: ما الذي يربك المناوبة الليلة؟ تدفق مفاجئ، أم غياب كوادر، أم تعطل جهاز، أم إغلاق جناح؟ [اضغط اختيار المحكّم وانتظر] حُسبت الآن أمامكم. وحين لا يكفي أي إجراء، يقول النظام ذلك بوضوح ويطلب التصعيد. [عُد إلى الشرائح]')
slide('impact', 'night', 35, '<h2>قرار واحد في وقته</h2>' + box('left:128px;top:300px;width:1120px;height:540px', CHART, 'in') +
  '<p class="huge ok in d1" style="position:absolute;right:128px;top:276px;width:420px;font-size:240px">42</p><p class="in d1" style="position:absolute;right:128px;top:552px;width:420px;font-size:44px;font-weight:700">ذروة المرضى بدل 47</p>'
  '<p class="in d2" style="position:absolute;right:128px;top:664px;width:420px;font-size:36px"><b>ساعة واحدة</b> فوق الطاقة بدل ساعتين</p>'
  '<p class="small soft" style="position:absolute;right:128px;top:944px;width:1500px">«دون تدخل» هو المسجل في البيانات الاصطناعية، و«بعد القرار» محاكاة وليس قياسًا ميدانيًا</p>',
  'ماذا غيّر القرار؟ الذروة اثنان وأربعون بدل سبعة وأربعين، وساعة واحدة فوق الطاقة بدل ساعتين. لاحظوا أن التجاوز لم يختفِ، لكنه صار أصغر وأقصر. هذه محاكاة على بيانات اصطناعية، ولا أقدّمها قياسًا من مستشفى حقيقي.')
row = lambda a, b, c, k='ok': f'<tr><td>{a}</td><td style="text-align:left"><b><span class="{k}">{b}</span></b></td><td><span class="soft">{c}</span></td></tr>'
fact = lambda y, n, c, t, s: box(f'right:128px;top:{y}px;width:960px;height:150px', f'<p class="{c}" style="position:absolute;right:0;top:0;width:290px;font-size:104px;line-height:1.2;font-weight:700">{n}</p><p style="position:absolute;right:320px;top:8px;width:640px;font-size:38px;line-height:1.4;font-weight:700">{t}</p><p class="soft" style="position:absolute;right:320px;top:66px;width:640px;font-size:30px;line-height:1.5">{s}</p>', 'in')
slide('honesty', 'night', 30, full('balance', 'عارضة متزنة تستقر في منتصفها كرة زجاجية خضراء') +
  '<h2 style="position:absolute;right:128px;top:112px;width:1300px">ما أثبتناه، وما لم نثبته بعد</h2>' +
  fact(292, '96%', 'ok', 'تجاوزات سبقها تنبيه', '47 من 49 تجاوزًا') + fact(476, '39%', 'ok', 'خطأ أقل في التوقع', 'مقارنة بالساعة نفسها من الأسبوع الماضي') + fact(660, '29%', 'over', 'تنبيهات صادقة، والهدف 60%', '43 من 150 تنبيهًا. لم يتحقق الهدف') +
  '<p class="small soft" style="position:absolute;right:128px;top:944px;width:960px">فترة اختبار لم يرها النموذج، على بيانات اصطناعية</p>',
  'والآن ما أثبتناه وما لم نثبته. اختبرنا النموذج على فترة لم يرها. نبّه قبل سبعة وأربعين تجاوزًا من تسعة وأربعين. لكن تسعة وعشرين بالمئة فقط من تنبيهاته تلاها تجاوز فعلي، وهدفنا ستون. لم نحققه بعد، والنظام نفسه يعرض ذلك للمستخدم.')
slide('ask', 'night', 25, full('dawn', 'ممرضة من الخلف تمشي في ممر مستشفى هادئ نحو نافذة مضيئة عند الفجر') +
  '<h1 class="in" style="position:absolute;right:128px;top:176px;width:800px;font-size:92px">قسم طوارئ واحد<br><span class="ok">ثمانية أسابيع</span></h1>'
  '<p class="in d1" style="position:absolute;right:128px;top:460px;width:720px;font-size:38px">يعمل بجانب الفريق دون أن يغيّر قرارًا، ونقيس صدق التنبيه قبل أي توسع</p>'
  '<p class="soft in d2" style="position:absolute;right:128px;top:626px;width:720px;font-size:30px">750 إلى 1,900 ريال شهريًا للتشغيل. تقدير تخطيطي لا يشمل الربط بأنظمة المستشفى ولا التدقيق الأمني</p>'
  '<h3 style="position:absolute;right:128px;top:836px;width:720px;font-size:44px">إدارة أذكى، رعاية أفضل</h3>' + SIGN(128, 930),
  'طلبي محدد: قسم طوارئ واحد، ثمانية أسابيع. يعمل اتّزان بجانب الفريق دون أن يغيّر أي قرار، ونقيس صدق تنبيهاته على بيانات حقيقية قبل أي توسع. اتّزان: إدارة أذكى، رعاية أفضل. شكرًا لكم.')
shot = lambda id, n, t, alt: slide(id, '', 0, f'<h2>{t}</h2><img class="shot" style="position:absolute;left:352px;top:216px;width:1216px;height:760px;object-fit:contain" src="img:{n}" alt="{alt}" width="1216" height="760">', 'شريحة احتياطية إن تعطلت التجربة المباشرة.', True)
shot('b-now', 'app-now', 'شاشة الآن', 'شاشة الآن: التنبيه والتوقع وميزان الأقسام')
shot('b-decision', 'app-decision', 'خيارات القرار', 'خمسة خيارات، أفضلها يرفع احتمال البقاء ضمن الطاقة إلى 51%')
shot('b-crisis', 'app-crisis', 'أزمة: تدفق مفاجئ بزيادة 60%', 'نتيجة محاكاة تدفق مفاجئ: الذروة المتوقعة 62 ولا يكفي أي إجراء وحده')
shot('b-effect', 'app-effect', 'الأثر بعد خمس ساعات', 'شاشة الأثر: الذروة 42 بدل 47')
tbl = lambda rows, w: '<table style="position:absolute;right:128px;top:276px;width:1664px">' + ''.join('<tr>' + ''.join(f'<{"th" if i == 0 else "td"}{f" style=%swidth:{w[j]}%%%s" % (chr(34), chr(34)) if i == 0 else ""}>{c}</{"th" if i == 0 else "td"}>' for j, c in enumerate(r)) + '</tr>' for i, r in enumerate(rows)) + '</table>'
slide('b-ai', '', 0, '<h2>أين الذكاء الاصطناعي، وأين القواعد؟</h2>' + tbl([['الوظيفة', 'المصدر', 'التفصيل'], ['توقع عدد المرضى', 'تعلّم آلي', 'نموذج LightGBM مع أسباب التوقع ونطاق ثقة 80%'], ['مقارنة الخيارات والأزمات', 'محاكاة', '200 تجربة لكل خيار'], ['المهام والتذكير والتصعيد', 'قواعد ثابتة', 'معلنة في شاشة النموذج والقواعد'], ['المساعد النصي', 'نموذج لغوي', 'يشرح أرقام النظام ولا يقرر'], ['البيانات', 'اصطناعية', '65,760 سجلًا بالساعة لخمسة أقسام']], [30, 20, 50]), 'شريحة احتياطية لسؤال: هل هذا ذكاء اصطناعي حقيقي؟', True)
slide('b-cost', '', 0, '<h2>التكلفة التقديرية</h2>' + tbl([['المرحلة', 'التكلفة', 'ما تشمله'], ['العرض على الحاسوب', 'صفر', 'يعمل كاملًا دون إنترنت'], ['خادم لأسبوع', '17 ريالًا', 'رابط يفتحه المحكّمون'], ['خادم لشهر', '73 ريالًا', 'الخادم نفسه'], ['تجربة في مستشفى', '750–1,900 ريال شهريًا', 'لا تشمل الربط بالأنظمة ولا التدقيق الأمني']], [28, 30, 42]) + '<p class="small soft" style="position:absolute;right:128px;top:944px;width:1200px">أرقام المستشفى افتراض تخطيطي، وليست عرض سعر</p>', 'شريحة احتياطية لسؤال التكلفة.', True)

if __name__ == '__main__':
    for f in (P / 'slides').glob('*.html'): f.unlink()
    sub = lambda h, m: re.sub(r'src="img:([\w-]+)"', lambda x: f'src="{m(x[1])}"', h)
    for id, (_, _, h) in S.items(): (P / 'slides' / f'{id}.html').write_text(sub(h, lambda n: blobs.get(n, f'/_blob/MISSING-{n}')), 'utf-8')
    d = json.loads((P / 'deck.json').read_text('utf-8')); d['order'] = list(S); (P / 'deck.json').write_text(json.dumps(d, ensure_ascii=False, indent=1), 'utf-8')
    local = lambda n: f'img/{n}.' + ('png' if n.startswith('app-') else 'jpg')
    body = ''.join(re.sub(r'<aside>.*?</aside>', '', sub(h, local), flags=re.S) for h in (v[2] for v in S.values()))
    body = re.sub(r'<x-shape kind="ellipse" style="([^"]*)"></x-shape>', r'<div style="\1;border-radius:50%"></div>', body).replace(' hidden>', ' data-backup>')
    css = (P / 'deck.css').read_text('utf-8')
    (R / 'present.html').write_text('<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><title>عرض اتّزان</title><style>' + css + '''
html,body{margin:0;background:#120A22;overflow:hidden;height:100%}section{position:absolute;left:0;top:0;transform-origin:0 0;display:none;overflow:hidden}section.on{display:block}
table{border-collapse:collapse}th,td{text-align:right;padding:.42em .6em;border-bottom:2px solid #DDD5EC}
@media (prefers-reduced-motion:reduce){.in{animation:none}}
@page{size:1920px 1080px;margin:0}@media print{html,body{overflow:visible;height:auto;background:none}section{display:block!important;position:relative;transform:none!important;left:0!important;top:0!important;break-after:page}section[data-backup]{display:block!important}.in{animation:none}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
</style><body>''' + body + '''<script>
const all=[...document.querySelectorAll('section')],main=all.filter(s=>!('backup' in s.dataset)).length;let i=Math.max(0,all.findIndex(s=>'#'+s.id===location.hash));
const fit=()=>{const k=Math.min(innerWidth/1920,innerHeight/1080);for(const s of all){s.style.transform=`scale(${k})`;s.style.left=(innerWidth-1920*k)/2+'px';s.style.top=(innerHeight-1080*k)/2+'px'}};
const show=n=>{i=Math.max(0,Math.min(all.length-1,n));all.forEach((s,j)=>s.classList.toggle('on',j===i));history.replaceState(0,'','#'+all[i].id)};
addEventListener('resize',fit);addEventListener('keydown',e=>{if(['ArrowLeft','PageDown',' ','Enter'].includes(e.key))show(i===main-1?i:i+1);if(['ArrowRight','PageUp'].includes(e.key))show(i-1);if(e.key==='b')show(i<main?main:0);if(e.key==='f')document.documentElement.requestFullscreen()});
addEventListener('click',()=>show(i===main-1?i:i+1));fit();show(i)</script></body></html>''', 'utf-8')
    t = 0; out = ['# نص العرض: خمس دقائق', '', 'الأقواس المربعة تعليمات لك، ولا تُقرأ.', '']
    for id, (sec, n, h) in S.items():
        if not sec: continue
        words = len(re.sub(r'\[.*?\]', '', n).split()); a, t = t, t + sec
        out += [f'## {a//60}:{a%60:02d} – {t//60}:{t%60:02d} · {dict(cover="الافتتاح", calm="الهدوء", crowd="الازدحام", deadline="الموعد", demo="التجربة المباشرة", impact="الأثر", honesty="الصدق", ask="الطلب")[id]}', '', n, '']
        print(f'{id:9} {sec:4}ث {words:4} كلمة  {words/sec*60:.0f} كلمة/د')
    (R / 'script.md').write_text('\n'.join(out), 'utf-8'); print('المجموع', t, 'ثانية')
