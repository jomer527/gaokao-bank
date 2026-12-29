# -*- coding: utf-8 -*-
"""kshttp.py — 资料库接口通道（本包内自带实现，不依赖任何外部技能）

两条通道，按环境自动选择：

1. **客户端 IPC**（默认）：WorkBuddy 客户端内有 `wbipc` 端点文件，走本包
   `ksapi.py`（内置的宿主通道客户端）→ `http.fetch`，由客户端带登录态转发。
2. **沙箱网关**：`X_IDE_IS_CLOUDSTUDIO=1` 时直连 agent-gateway 内部地址。

对外只暴露三件事：`HttpError` / `http_request` / `unwrap_data`，行为与平台
脚本一致（同一路径、同一信封、同一超时），所以换成本包实现后快慢不变。
"""
from __future__ import annotations

import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Mapping, Optional

USER_AGENT = "gaokao-bank/1.0"

_OK_CODES = (0, "0", "OK", "ok")
_SANDBOX_ENV = "X_IDE_IS_CLOUDSTUDIO"
_SANDBOX_BASE = "http://spaceengine.agent-gateway.auth-proxy.local"
_SANDBOX_PREFIX = "/_internal/spaceengine"
_SESSION_ENV = "CODEBUDDY_SESSION_ID"
_SESSION_HEADER = "X-Session-Id"
_SESSION_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


class HttpError(Exception):
    """HTTP / 业务层错误；error_code 是稳定值，调用方按它分支。"""

    def __init__(self, message: str, *, error_code: Any = "UNKNOWN",
                 backend_message: Any = "", traceid: Optional[str] = None) -> None:
        super().__init__(message)
        self.error_code = str(error_code)
        self.backend_message = str(backend_message or "")[:256]
        self.traceid = traceid

    def __str__(self) -> str:
        parts = ["code=%s" % self.error_code]
        if self.backend_message:
            parts.append("msg=%s" % self.backend_message)
        return "; ".join(parts)


class HttpResponse(dict):
    def __init__(self, payload: Mapping[str, Any], *, traceid: Optional[str] = None) -> None:
        super().__init__(payload)
        self.traceid = traceid


def extract_traceid(headers: Any) -> Optional[str]:
    if not headers:
        return None
    try:
        items = [(str(k).lower(), v) for k, v in headers.items()]
    except Exception:
        return None
    for name in ("traceid", "x-request-id"):
        for key, value in items:
            if key == name:
                val = str(value).strip() if value is not None else ""
                if val:
                    return val
    return None


def decode_http_payload(payload: Any, *, status: int = 200,
                        traceid: Optional[str] = None) -> HttpResponse:
    if not (200 <= int(status) < 300):
        code: Any = "HTTP_%s" % status
        msg = ""
        if isinstance(payload, Mapping):
            biz = payload.get("code", payload.get("retcode"))
            if biz is not None and biz not in _OK_CODES:
                code = biz
            msg = payload.get("msg", payload.get("message", ""))
        raise HttpError("http request rejected", error_code=code,
                        backend_message=msg, traceid=traceid)
    if not isinstance(payload, Mapping):
        raise HttpError("json payload is not object", error_code="INVALID_RESPONSE",
                        traceid=traceid)
    rsp = HttpResponse(payload, traceid=traceid)
    biz_code = rsp.get("code", rsp.get("retcode"))
    if biz_code is not None and biz_code not in _OK_CODES:
        raise HttpError("business request rejected", error_code=biz_code,
                        backend_message=rsp.get("msg", rsp.get("message", "")),
                        traceid=traceid)
    return rsp


def unwrap_data(envelope: Mapping[str, Any]) -> Dict[str, Any]:
    traceid = getattr(envelope, "traceid", None)
    if not isinstance(envelope, Mapping):
        raise HttpError("invalid envelope", error_code="INVALID_RESPONSE", traceid=traceid)
    code = envelope.get("code", envelope.get("retcode"))
    if code not in _OK_CODES:
        raise HttpError("business request rejected", error_code=code,
                        backend_message=envelope.get("msg", envelope.get("message", "")),
                        traceid=traceid)
    data = envelope.get("data") or envelope.get("result", {}) or {}
    if not isinstance(data, Mapping):
        raise HttpError("data is not object", error_code="INVALID_RESPONSE", traceid=traceid)
    return dict(data)


def _session_headers(extra: Optional[Mapping[str, str]]) -> Optional[Dict[str, str]]:
    sid = os.environ.get(_SESSION_ENV, "").strip()
    merged = dict(extra or {})
    if sid and _SESSION_RE.match(sid):
        if not any(str(k).lower() == _SESSION_HEADER.lower() for k in merged):
            merged[_SESSION_HEADER] = sid
    return merged


def _sandbox_request(method: str, path: str, *, params=None, body=None,
                     timeout: float = 30.0, extra_headers=None) -> HttpResponse:
    url = _SANDBOX_BASE + _SANDBOX_PREFIX + path
    if params:
        qs = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None},
                                    doseq=True)
        if qs:
            url += ("&" if "?" in url else "?") + qs
    data = None
    headers = {"Accept": "*/*", "Accept-Language": "zh-CN", "User-Agent": USER_AGENT}
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    for k, v in (extra_headers or {}).items():
        if k and v is not None:
            headers[str(k)] = str(v)
    req = urllib.request.Request(url, data=data, method=method.upper(), headers=headers)
    ctx = ssl.create_default_context()
    traceid = None
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            traceid = extract_traceid(getattr(resp, "headers", None))
            raw = resp.read()
            status = getattr(resp, "status", 200)
    except urllib.error.HTTPError as e:
        tid = extract_traceid(getattr(e, "headers", None))
        try:
            payload = json.loads(e.read(65537).decode("utf-8"))
        except Exception:
            payload = {}
        raise HttpError("http request rejected", error_code="HTTP_%s" % e.code,
                        backend_message=(payload or {}).get("msg", ""), traceid=tid) from e
    except urllib.error.URLError as e:
        raise HttpError("network error", error_code="NETWORK_ERROR") from e
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception as e:
        raise HttpError("json parse failed", error_code="INVALID_RESPONSE") from e
    return decode_http_payload(payload, status=status, traceid=traceid)


def http_request(method: str, path: str, *, params=None, body=None,
                 timeout: float = 30.0, extra_headers=None) -> Dict[str, Any]:
    """发一次资料库接口请求，返回 {code,msg,data} 信封（未解包）。"""
    if not path.startswith("/"):
        path = "/" + path
    if os.environ.get(_SANDBOX_ENV, "").strip().lower() in ("1", "true", "yes", "on"):
        return _sandbox_request(method, path, params=params, body=body,
                                timeout=timeout,
                                extra_headers=_session_headers(extra_headers))
    try:
        from ksapi import http_request as ipc_request  # 包内自带的宿主通道
    except ImportError as e:  # 打包/安装不完整
        raise HttpError("内置通道模块缺失", error_code="E_PACKAGE_BROKEN",
                        backend_message="scripts/ksapi.py 不完整：%s" % e) from e
    return ipc_request(method, path, params=params, body=body,
                       timeout=timeout, extra_headers=extra_headers)


def post(path: str, body: Mapping[str, Any], *, timeout: float = 30.0) -> Dict[str, Any]:
    """POST 并解包 data。"""
    return unwrap_data(http_request("POST", path, body=dict(body), timeout=timeout))
