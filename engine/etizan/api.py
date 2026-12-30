"""الواجهة البرمجية. التشغيل: uvicorn etizan.api:app"""

import hashlib
import hmac
import mimetypes
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Cookie, Depends, FastAPI, HTTPException, Path as Part, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .assistant import Assistant
from .engine import Engine
from .service import CAN, ROLES, Refused, Service
from .store import Store

COOKIE = "etizan"
for _t, _x in (("text/javascript", ".js"), ("text/css", ".css"), ("image/svg+xml", ".svg"), ("image/png", ".png"), ("application/manifest+json", ".webmanifest")): mimetypes.add_type(_t, _x)   # سجل ويندوز قد يعطي .js نوعًا يرفضه المتصفح
ROOT_FILES = {"icon.svg", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "manifest.webmanifest"}
WEB = Path(os.environ.get("ETIZAN_WEB", Path(__file__).resolve().parents[2] / "web" / "dist"))
CSP = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"


class Limiter:
    """حد للطلبات في الساعة، حتى لا يستهلك زائر مفتاح Gemini أو المعالج."""
    def __init__(self): self.hits: dict[str, deque] = defaultdict(deque); self.lock = threading.Lock()

    def check(self, key: str, limit: int) -> None:
        now = time.monotonic()
        with self.lock:
            if len(self.hits) > 5000: self.hits = defaultdict(deque, {k: v for k, v in self.hits.items() if v and now - v[-1] < 3600})
            q = self.hits[key]
            while q and now - q[0] > 3600: q.popleft()
            if len(q) >= limit: raise HTTPException(429, "بلغت الحد المسموح في الساعة. حاول لاحقًا.")
            q.append(now)


class Body(BaseModel): model_config = ConfigDict(extra="forbid")
class Login(Body): role: Literal["manager", "supervisor", "executive", "quality"]; password: str = Field("", max_length=200)
class Decide(Body): action: str = Field(max_length=60); verdict: Literal["approved", "rejected"]; reason: str = Field("", max_length=300)
class Clock(Body): hours: int = Field(ge=1, le=8)
class Crisis(Body): surge_pct: int = Field(0, ge=0, le=150); absence_pct: int = Field(0, ge=0, le=60); imaging_down: bool = False; closed_beds: int = Field(0, ge=0, le=60)
class Ask(Body): question: str = Field(min_length=1, max_length=600)


class User(BaseModel): room: str; role: str


def create_app(engine: Engine | None = None, store: Store | None = None, assistant: Assistant | None = None) -> FastAPI:
    engine = engine or Engine(workers=int(os.environ.get("ETIZAN_WORKERS", min(4, os.cpu_count() or 1))))
    service = Service(engine, store or Store(os.environ.get("ETIZAN_DB", ":memory:")))
    helper = assistant or Assistant(engine)
    key = os.environ.get("ETIZAN_SECRET", "").encode() or secrets.token_bytes(32)      # دون سر ثابت تنتهي الجلسات بإعادة التشغيل
    password, limiter = os.environ.get("ETIZAN_PASSWORD", ""), Limiter()
    service.engine.options(service.start)            # تسخين لحظة البداية
    engine.warm(range(service.start + 1, service.start + 9))
    app = FastAPI(title="ETIZAN", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    sign = lambda text: hmac.new(key, text.encode(), hashlib.sha256).hexdigest()

    def current(etizan: Annotated[str | None, Cookie()] = None) -> User:
        room, _, rest = (etizan or "").partition(".")
        role, _, mark = rest.partition(".")
        if role not in ROLES or not hmac.compare_digest(mark.encode(), sign(f"{room}.{role}").encode()): raise HTTPException(401, "ادخل أولًا")
        return User(room=room, role=role)

    Me = Annotated[User, Depends(current)]

    def need(user: User, what: str) -> None:
        if user.role not in CAN[what]: raise HTTPException(403, "دورك لا يملك هذه الصلاحية")

    @app.middleware("http")
    async def guard(request: Request, call_next):
        # الجلسة كعكة SameSite=Strict، ومع ذلك لا نقبل كتابة إلا بصيغة JSON من المصدر نفسه
        if request.method == "POST":
            origin = request.headers.get("origin")
            if not request.headers.get("content-type", "").startswith("application/json") or (origin and origin.split("://")[-1] != request.headers.get("host")):
                return JSONResponse({"detail": "طلب غير مقبول"}, 415)
            if "content-length" not in request.headers: return JSONResponse({"detail": "حجم الطلب غير معلن"}, 411)      # الجسم المجزأ لا حد لحجمه
            if int(request.headers["content-length"]) > 8_000: return JSONResponse({"detail": "الطلب كبير"}, 413)
        r = await call_next(request)
        r.headers.update({"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"})
        r.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.url.scheme == "https": r.headers["Strict-Transport-Security"] = "max-age=31536000"
        # أسماء ملفات assets تتغير مع محتواها، فتُحفظ في المتصفح. الصفحة نفسها تُراجَع كل مرة
        r.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api") else "public, max-age=31536000, immutable" if request.url.path.startswith("/assets/") and r.status_code == 200 else "no-cache"
        return r

    @app.exception_handler(Refused)
    async def refused(_, e: Refused): return JSONResponse({"detail": str(e)}, e.code)

    @app.exception_handler(RequestValidationError)
    async def invalid(_, e: RequestValidationError): return JSONResponse({"detail": "قيمة غير مقبولة في الطلب."}, 422)      # لا نعيد المدخل نفسه، فقد لا يصلح للترميز

    @app.get("/api/health")
    def health(): return {"ok": True}

    @app.post("/api/session")
    def login(body: Login, request: Request, response: Response, etizan: Annotated[str | None, Cookie()] = None):
        limiter.check(f"login:{request.client.host if request.client else ''}", 300)
        if password and not hmac.compare_digest(body.password.encode(), password.encode()): raise HTTPException(401, "كلمة المرور غير صحيحة")
        try: room = current(etizan).room                      # تبديل الدور يبقي السيناريو نفسه
        except HTTPException: room = secrets.token_urlsafe(16)
        service.store.open_room(room, service.start)
        text = f"{room}.{body.role}"
        response.set_cookie(COOKIE, f"{text}.{sign(text)}", httponly=True, samesite="strict", secure=request.url.scheme == "https", max_age=172_800)
        return {"role": body.role, "name": ROLES[body.role]}

    @app.get("/api/me")
    def me(user: Me):
        service.now(user.room)
        return {"role": user.role, "name": ROLES[user.role], "can": [k for k, v in CAN.items() if user.role in v], "assistant": "gemini" if helper.client else "rules"}

    @app.get("/api/roles")
    def roles(): return {"roles": ROLES, "password": bool(password)}

    @app.get("/api/now")
    def now(user: Me): return service.now_view(user.room)

    @app.get("/api/flow")
    def flow(user: Me): return service.flow(user.room)

    @app.get("/api/forecast/{dept}")
    def forecast(dept: str, user: Me): return service.forecast(user.room, dept)

    @app.get("/api/decisions")
    def decisions(user: Me): return service.decisions_view(user.room)

    @app.post("/api/decisions")
    def decide(body: Decide, user: Me): need(user, "decide"); return service.decide(user.room, user.role, body.action, body.verdict, body.reason)

    @app.post("/api/tasks/{task}/done")
    def done(task: Annotated[int, Part(ge=1, le=2**53)], user: Me): need(user, "task"); return service.finish(user.room, user.role, task)

    @app.post("/api/clock")
    def clock(body: Clock, user: Me): need(user, "clock"); limiter.check(f"clock:{user.room}", 200); return service.advance(user.room, body.hours)

    @app.post("/api/reset")
    def reset(user: Me): need(user, "clock"); return service.reset(user.room)

    @app.post("/api/simulate")
    def simulate(body: Crisis, user: Me): limiter.check(f"sim:{user.room}", 120); limiter.check("sim", 2000); return service.simulate(user.room, **body.model_dump())

    @app.get("/api/impact")
    def impact(user: Me): return service.impact(user.room)

    @app.get("/api/report.csv")
    def report(user: Me): return Response(service.report_csv(user.room), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="etizan-report.csv"'})

    @app.get("/api/model")
    def model(user: Me): return engine.metrics

    @app.post("/api/assistant")
    def ask(body: Ask, user: Me):
        limiter.check(f"ask:{user.room}", 30); limiter.check("ask", 300)
        t, relief, context = service.for_assistant(user.room)
        a = helper.ask(t, body.question, relief, context)
        return {"text": a.text, "source": a.source, "note": a.note, "tools": a.tools, "unverified": a.unverified}

    @app.api_route("/api/{path:path}", methods=["GET", "POST"], include_in_schema=False)
    def missing(path: str): raise HTTPException(404, "غير موجود")

    if (WEB / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def web(path: str): return FileResponse(WEB / (path if path in ROOT_FILES else "index.html"))
    return app


def __getattr__(name: str):          # app يُبنى عند الطلب فقط، فلا يُحمَّل المحرك مع كل استيراد
    if name == "app":
        globals()["app"] = create_app(); return globals()["app"]
    raise AttributeError(name)
