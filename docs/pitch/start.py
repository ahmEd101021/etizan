"""يجهّز يوم العرض بأمر واحد ودون إنترنت: الشرائح، والنظام المباشر على 8000، والنسخة الاحتياطية على 8001.
التشغيل من بيئة المحرك: python docs/pitch/start.py   (أضف --quiet كي لا يفتح المتصفح). الإيقاف: Ctrl+C"""
import signal, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path
R = Path(__file__).resolve().parents[2]; quiet = '--quiet' in sys.argv
for s in (signal.SIGINT, signal.SIGTERM): signal.signal(s, signal.default_int_handler)
need = {'الواجهة': R / 'web/dist/index.html', 'النسخة الاحتياطية': R / 'web/dist-recorded/index.html'}
for name, f in need.items():
    if not f.exists(): sys.exit(f'{name} غير مبنية. راجع README: npm run build ثم npm run build:recorded')
run = [subprocess.Popen([sys.executable, '-m', 'uvicorn', 'etizan.api:app', '--port', '8000', '--log-level', 'warning'], cwd=R / 'engine'),
       subprocess.Popen([sys.executable, '-m', 'http.server', '8001', '--bind', '127.0.0.1', '-d', str(R / 'web/dist-recorded')], stderr=subprocess.DEVNULL)]
try:
    for _ in range(120):
        try: urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2); break
        except OSError: time.sleep(.5)
    else: sys.exit('لم يبدأ الخادم خلال دقيقة. استعمل النسخة الاحتياطية')
    pages = [(R / 'docs/pitch/present.html').as_uri(), 'http://localhost:8000/', 'http://localhost:8001/']
    print('جاهز. الشرائح، ثم النظام، ثم الاحتياطي:', *pages, sep='\n', flush=True)
    if not quiet: [webbrowser.open_new_tab(p) for p in pages]
    run[1].wait()
except KeyboardInterrupt: pass
finally: [p.terminate() for p in run]
