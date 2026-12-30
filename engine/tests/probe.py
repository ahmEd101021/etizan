"""محاولات اختراق ومدخلات شاذة على خادم يعمل على 8000. كل سطر BAD خلل: python tests/probe.py"""
import http.client, json, socket
H='127.0.0.1'
def req(m,p,b=None,h={},raw=False):
    c=http.client.HTTPConnection(H,8000,timeout=15); hd={'content-type':'application/json'} if b is not None else {}
    hd|=h; c.request(m,p,b if raw or b is None else json.dumps(b),hd); r=c.getresponse(); return r.status,dict((k.lower(),v) for k,v in r.getheaders()),r.read()
s,h,b=req('POST','/api/session',{'role':'manager'}); ck=h['set-cookie'].split(';')[0]; print('login',s,h['set-cookie'].split(';',1)[1]); C={'cookie':ck}
t=ck.split('=')[1]; room,role,mark=t.split('.')
s,h,b=req('POST','/api/session',{'role':'quality'}); Q={'cookie':h['set-cookie'].split(';')[0]}
def show(n,x,want): print('OK ' if x[0] in want else 'BAD',n,x[0],x[2][:70].decode('utf8','replace') if x[0]>=500 else '')
show('no cookie',req('GET','/api/now'),[401])
show('forged role',req('GET','/api/now',h={'cookie':f'etizan={room}.executive.{mark}'}),[401])
show('empty sig',req('GET','/api/now',h={'cookie':f'etizan={room}.manager.'}),[401])
show('quality decides',req('POST','/api/decisions',{'action':'divert','verdict':'approved'},Q),[403])
show('quality clock',req('POST','/api/clock',{'hours':1},Q),[403]); show('quality reset',req('POST','/api/reset',{},Q),[403])
show('quality task',req('POST','/api/tasks/1/done',{},Q),[403])
show('foreign origin',req('POST','/api/reset',{},C|{'origin':'https://evil.example'}),[415])
show('null origin',req('POST','/api/reset',{},C|{'origin':'null'}),[415])
show('form post',req('POST','/api/reset','a=1',C|{'content-type':'text/plain'},True),[415])
show('sqli action',req('POST','/api/decisions',{'action':"x' OR 1=1--",'verdict':'approved'},C),[404])
show('extra field',req('POST','/api/clock',{'hours':1,'room':'x'},C),[422]); show('neg hours',req('POST','/api/clock',{'hours':-1},C),[422])
show('huge task id',req('POST','/api/tasks/99999999999999999999999/done',{},C),[404,422])
show('bad json',req('POST','/api/clock','{',C,True),[422]); show('nan',req('POST','/api/simulate','{"surge_pct":NaN}',C,True),[422])
show('surrogate',req('POST','/api/decisions','{"action":"divert","verdict":"rejected","reason":"\\ud800abc"}',C,True),[200,422]); show('after surrogate',req('GET','/api/decisions',h=C),[200])
for p in ['/../../engine/etizan/api.py','/%2e%2e/%2e%2e/README.md','/assets/../../../README.md','/assets/%2e%2e/%2e%2e/%2e%2e/README.md','/api/../.env']:
    x=req('GET',p); print('OK ' if b'uvicorn' not in x[2] and b'import' not in x[2][:200] else 'BAD','path',p,x[0],x[1].get('content-type'))
show('bad content-length',(lambda:(lambda k:(k.connect((H,8000)),k.sendall(b'POST /api/reset HTTP/1.1\r\nHost: a\r\nContent-Type: application/json\r\nContent-Length: abc\r\n\r\n'),(int(k.recv(200).split()[1]),0,b''))[-1])(socket.socket()))(),[400])
def chunked(n):
    k=socket.create_connection((H,8000)); k.sendall(f'POST /api/clock HTTP/1.1\r\nHost: a\r\nCookie: {ck}\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\n'.encode())
    try:
        for _ in range(n): k.sendall(b'10000\r\n'+b' '*65536+b'\r\n')
        k.sendall(b'0\r\n\r\n')
    except OSError: pass
    try: return int(k.recv(300).split()[1]),0,b''
    except Exception as e: return 0,0,repr(e).encode()
show('chunked 20MB body',chunked(320),[411,413])
r=req('GET','/api/now',h=C); print({k:r[1].get(k) for k in ('content-security-policy','x-content-type-options','cache-control','referrer-policy','server')})
