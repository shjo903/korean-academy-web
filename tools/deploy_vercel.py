#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어끝판왕 국어 학습 앱 · Vercel 정적 배포

토큰은 환경변수 VERCEL_TOKEN 에서만 읽습니다(파일에 저장하지 않음).

사용법:
    VERCEL_TOKEN=... python3 tools/deploy_vercel.py            # 프로덕션 배포
    VERCEL_TOKEN=... python3 tools/deploy_vercel.py --dry-run  # 올릴 파일만 확인

동작:
 1) 이 폴더에서 .vercelignore 규칙에 맞는 파일만 고른다.
 2) POST /v2/files 로 업로드(sha1 digest)
 3) POST /v13/deployments 로 프로덕션 배포 생성 (name=korean-academy-web, 프레임워크 없음)
 4) READY 가 될 때까지 폴링하고 URL·별칭 출력
"""
import base64  # noqa: F401  (Vercel 응답 호환용)
import fnmatch
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
API = "https://api.vercel.com"
PROJECT = os.environ.get("VERCEL_PROJECT", "korean-academy-web")
TOKEN = os.environ.get("VERCEL_TOKEN", "").strip()
DRY = "--dry-run" in sys.argv


def load_ignore():
    path = os.path.join(ROOT, ".vercelignore")
    pats = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                pats.append(line.rstrip("/"))
    return pats


def collect():
    pats = load_ignore()
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = os.path.relpath(dirpath, ROOT)
        if rel_dir == ".":
            rel_dir = ""
        dirnames[:] = [d for d in sorted(dirnames)
                       if d not in (".git", ".vercel", "__pycache__")
                       and not any(fnmatch.fnmatch(d, p) or fnmatch.fnmatch(rel_dir + "/" + d, p) for p in pats)]
        for fn in sorted(filenames):
            rel = os.path.join(rel_dir, fn).replace(os.sep, "/")
            if rel == ".vercelignore":
                continue
            if any(rel == p or rel.startswith(p + "/") or fnmatch.fnmatch(rel, p) for p in pats):
                continue
            files.append(rel)
    return files


def call(method, url, data=None, headers=None, raw=False):
    h = {"Authorization": "Bearer " + TOKEN}
    if headers:
        h.update(headers)
    if data is not None and not raw:
        data = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            body = r.read()
            return r.status, (json.loads(body) if body[:1] in (b"{", b"[") else body)
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            body = json.loads(body)
        except Exception:
            body = body.decode("utf-8", "replace")
        return e.code, body


def upload_one(rel):
    """파일 하나를 Vercel 에 올린다(429·5xx 는 세 번까지 다시)."""
    p = os.path.join(ROOT, rel)
    with open(p, "rb") as fh:
        data = fh.read()
    sha1 = hashlib.sha1(data).hexdigest()
    last = None
    for attempt in range(3):
        code, body = call("POST", API + "/v2/files", data=data,
                          headers={"Content-Length": str(len(data)), "x-vercel-digest": sha1}, raw=True)
        if code < 300:
            sha = body.get("sha") if isinstance(body, dict) else None
            return {"file": rel, "sha": sha or sha1, "size": len(data)}
        last = (code, body)
        if code in (429, 500, 502, 503, 504):
            time.sleep(1.5 * (attempt + 1))
            continue
        break
    raise SystemExit("[upload 실패] %s http %s %s" % (rel, last[0], last[1]))


def upload_all(files, workers=16):
    """여러 파일을 동시에 올린다 — 파일이 수천 개인 앱도 한 번에 끝나게."""
    from concurrent.futures import ThreadPoolExecutor
    out, done = [], 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(upload_one, files):
            out.append(res)
            done += 1
            if done % 200 == 0 or done == len(files):
                print("[upload] %d/%d" % (done, len(files)), flush=True)
    return out


def main():
    if not TOKEN and not DRY:
        sys.exit("VERCEL_TOKEN 환경변수가 없습니다.")
    files = collect()
    print("[files] %d개 (project=%s)" % (len(files), PROJECT))
    for f in files:
        print("   ", f)
    if DRY:
        return 0

    t0 = time.time()
    uploaded = upload_all(files)
    print("[upload] %d개 · %.1f초" % (len(uploaded), time.time() - t0), flush=True)
    if "--upload-only" in sys.argv:
        return 0

    payload = {
        "name": PROJECT,
        "files": uploaded,
        "target": "production",
        "projectSettings": {
            "framework": None,
            "buildCommand": None,
            "installCommand": None,
            "outputDirectory": None,
            "devCommand": None,
            "rootDirectory": None,
        },
    }
    code, dep = call("POST", API + "/v13/deployments", data=payload)
    print("[deploy] http %s" % code)
    if code >= 300:
        print(json.dumps(dep, ensure_ascii=False)[:3000])
        return 1
    dep_id = dep.get("id")
    print("[deploy] id=%s url=%s alias=%s" % (dep_id, dep.get("url"), dep.get("alias")))

    state = None
    for _ in range(80):
        c, info = call("GET", API + "/v13/deployments/" + str(dep_id))
        state = info.get("readyState") if isinstance(info, dict) else None
        print("[poll]", state)
        if state in ("READY", "ERROR", "CANCELED"):
            print(json.dumps({
                "id": dep_id, "readyState": state, "url": info.get("url"),
                "alias": info.get("alias"), "aliasError": info.get("aliasError"),
                "errorMessage": info.get("errorMessage")
            }, ensure_ascii=False, indent=2))
            break
        time.sleep(5)
    return 0 if state == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
