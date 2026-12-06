# -*- coding: utf-8 -*-
"""quickjs로 국어끝판왕 앱 스크립트를 실제로 실행하는 테스트 도구 (DOM 없이)."""
import json
import os

import quickjs

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)

BASE_ORDER = [
    "config.js",
    "data/subjects.js",
    "data/content_kor.js",
    "data/encyclopedia.js",
    "data/glossary.js",
    "data/videos.js",
    "js/util.js",
    "js/store.js",
    "js/kokacards.js",
    "js/lesson.js",
    "js/tts.js",
    "js/games.js",
]

STUB = """
var window = this;
var __store = {};
var localStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); },
  removeItem: function (k) { delete __store[k]; }
};
var location = { search: '', hash: '', origin: 'http://test', href: 'http://test/' };
var navigator = { language: 'ko-KR', userAgent: 'test' };
var document = {
  getElementById: function () { return null; },
  querySelector: function () { return null; },
  querySelectorAll: function () { return []; },
  addEventListener: function () {},
  readyState: 'complete',
  createElement: function () { return { style: {}, setAttribute: function () {}, appendChild: function () {} }; }
};
var setTimeout = function () { return 0; };
var clearTimeout = function () {};
var setInterval = function () { return 0; };
var clearInterval = function () {};
"""


def new_ctx(with_data=True):
    ctx = quickjs.Context()
    ctx.eval(STUB)
    names = ["config.js"] + (BASE_ORDER[1:] if with_data else [])
    for name in names:
        if not with_data and name in ("data/subjects.js", "data/content_kor.js"):
            continue
        ctx.eval(open(os.path.join(APP, name), encoding="utf-8").read())
    return ctx


def load(ctx, name):
    ctx.eval(open(os.path.join(APP, name), encoding="utf-8").read())


def json_eval(ctx, js):
    return json.loads(ctx.eval("JSON.stringify((function(){%s})())" % js))


def unit_ids(ctx):
    return json.loads(ctx.eval("JSON.stringify(Object.keys(window.KOR_UNITS))"))
