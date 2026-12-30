"""ذاكرة نتائج مشتركة: إذا طلب عدة زوار الحساب نفسه في اللحظة نفسها حُسب مرة واحدة وانتظره الباقون."""
from __future__ import annotations

import inspect
from collections import OrderedDict
from concurrent.futures import Future
from functools import wraps
from threading import Lock


def shared(maxsize: int):
    def decorate(fn):
        cache: OrderedDict = OrderedDict()
        lock, sig = Lock(), inspect.signature(fn)

        @wraps(fn)
        def call(*args, **kwargs):
            b = sig.bind(*args, **kwargs); b.apply_defaults()        # options(t) وoptions(t, relief=()) مفتاح واحد
            key = tuple(b.arguments.values())
            with lock:
                f, mine = cache.get(key), False
                if f is None:
                    f = cache[key] = Future(); mine = True
                    while len(cache) > maxsize: cache.popitem(last=False)
                else: cache.move_to_end(key)
            if mine:
                try: f.set_result(fn(*args, **kwargs))
                except BaseException as e:
                    with lock: cache.pop(key, None)                  # الخطأ لا يُحفظ، فيمكن إعادة المحاولة
                    f.set_exception(e)
            return f.result()
        return call
    return decorate
