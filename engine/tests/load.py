"""حمل متزامن على خادم يعمل على 8000: python tests/load.py 30"""
import http.client, json, threading, time, statistics as st, collections, sys
T=collections.defaultdict(list); bad=[]; lock=threading.Lock()
def judge(i):
    c=http.client.HTTPConnection('127.0.0.1',8000,timeout=60); ck={}
    def q(name,m,p,b=None):
        t=time.time(); c.request(m,p,None if b is None else json.dumps(b),{**ck,**({'content-type':'application/json'} if b is not None else {})}); r=c.getresponse(); d=r.read(); dt=time.time()-t
        with lock: T[name].append(dt); r.status>=400 and bad.append((name,r.status,d[:80]))
        return r,d
    r,_=q('login','POST','/api/session',{'role':'manager'}); ck['cookie']=r.getheader('set-cookie').split(';')[0]
    for p in ('now','flow','forecast/ed','forecast/ward','decisions'): q(p.split('/')[0],'GET','/api/'+p)
    o=[x for x in json.loads(q('decisions','GET','/api/decisions')[1])['options'] if x['feasible']]
    q('approve','POST','/api/decisions',{'action':o[i%len(o)]['key'],'verdict':'approved'})
    for h in range(4): q('clock','POST','/api/clock',{'hours':1}); q('now','GET','/api/now'); q('decisions','GET','/api/decisions'); q('impact','GET','/api/impact')
    q('simulate','POST','/api/simulate',{'surge_pct':10*(i%8)}); q('assistant','POST','/api/assistant',{'question':'؟'})
n=int(sys.argv[1]); t=time.time(); ts=[threading.Thread(target=judge,args=(i,)) for i in range(n)]; [x.start() for x in ts]; [x.join() for x in ts]
print(f'{n} مستخدم، {time.time()-t:.1f} ث، أخطاء {len(bad)}',bad[:3])
for k,v in T.items(): v.sort(); print(f'{k:10} n={len(v):4} وسيط {st.median(v)*1000:6.0f}  p95 {v[int(.95*(len(v)-1))]*1000:6.0f}  أقصى {v[-1]*1000:6.0f} مث')
