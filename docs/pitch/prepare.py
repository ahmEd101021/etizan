"""يجهّز المشروع كاملًا على حاسوب جديد. يحتاج إنترنت مرة واحدة، ويمكن تكراره بأمان.
التشغيل: python docs/pitch/prepare.py   (في ويندوز: نقرة مزدوجة على setup.bat)"""
import os, shutil, subprocess, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[2]; VENV = R / '.venv'
PY = VENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python'); t0 = time.time()
def stop(why): print('\nتوقف التجهيز:', why, flush=True); sys.exit(1)
def step(n, what, cmd, where=R, hint=''):
    print(f'\n[{n}/6] {what}', flush=True)
    if subprocess.run([str(c) for c in cmd], cwd=where, env=os.environ | {'PYTHONUTF8': '1'}, stdout=subprocess.DEVNULL if n in (3, 4) else None).returncode: stop(hint or f'تعذرت خطوة: {what}. تأكد من الإنترنت ثم أعد المحاولة، وأرسل ما ظهر أعلاه إن تكرر')
if sys.version_info < (3, 12): stop('يلزم Python 3.13 من https://www.python.org/downloads/')
npm = shutil.which('npm')
if not npm: stop('يلزم Node.js من https://nodejs.org ثم أعد تشغيل الملف')
if int(subprocess.run([shutil.which('node'), '-v'], capture_output=True, text=True).stdout.strip().lstrip('v').split('.')[0]) < 22: stop('نسخة Node.js قديمة. ثبّت الأحدث من https://nodejs.org')
step(1, 'تجهيز بيئة Python', [sys.executable, '-m', 'venv', VENV])
step(2, 'تثبيت مكتبات المحرك (دقيقة أو أكثر)', [PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', '-e', R / 'engine'])
if subprocess.run([str(PY), '-c', 'import lightgbm'], capture_output=True).returncode: stop('ثبّت مكوّن مايكروسوفت من https://aka.ms/vs/17/release/vc_redist.x64.exe ثم أعد تشغيل الملف' if os.name == 'nt' else 'تعذر تحميل LightGBM. في ماك: brew install libomp')
step(3, 'توليد البيانات وتدريب النموذج (دقيقة أو أكثر)', [PY, '-m', 'etizan.evaluate'], R / 'engine')
(R / 'web/public-recorded').mkdir(exist_ok=True)
shutil.copy(R / 'web/public/icon.svg', R / 'web/public-recorded/icon.svg')
step(4, 'تسجيل النسخة الاحتياطية (دقيقتان أو أكثر)', [PY, '-m', 'etizan.record', '../web/public-recorded/recorded.json'], R / 'engine')
step(5, 'تثبيت مكتبات الواجهة', [npm, 'ci', '--no-audit', '--no-fund'], R / 'web')
step(6, 'بناء الواجهة', [npm, 'run', 'build'], R / 'web'); step(6, 'بناء النسخة الاحتياطية', [npm, 'run', 'build:recorded'], R / 'web')
print(f'\nاكتمل التجهيز في {(time.time() - t0) / 60:.0f} دقائق. للعرض: start.bat في ويندوز، أو docs/pitch/start.py', flush=True)
