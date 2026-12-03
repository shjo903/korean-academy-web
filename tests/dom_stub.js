/* 최소 DOM 스텁 — 실제 앱 스크립트를 quickjs에서 실행하기 위한 것.
   지원: innerHTML(간단 파서), textContent, classList, hidden/disabled, value,
   addEventListener/click/fire, getElementById, querySelector(All)의 단순 선택자,
   canvas 2d context 스텁, localStorage, confirm, setTimeout. */
(function(global){
  var ALL = [];
  var VOID = {input:1, br:1, img:1, hr:1, meta:1, link:1, source:1, area:1, base:1, col:1, embed:1, param:1, track:1, wbr:1};

  function decode(s){
    return String(s).replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"')
      .replace(/&#39;/g,"'").replace(/&nbsp;/g,' ').replace(/&amp;/g,'&');
  }

  function TextNode(data){ this.nodeType = 3; this.data = data; this.parentNode = null; }

  function N(tag){
    this.nodeType = 1;
    this.tagName = String(tag || 'div').toUpperCase();
    this.childNodes = [];
    this.attrs = {};
    this.style = {                  /* 2026-12-03: setAccent 의 CSS 변수(--acc 등)를 시험하려면 setProperty 가 필요하다 */
      setProperty: function(k, v){ this[String(k)] = String(v); },
      getPropertyValue: function(k){ var v = this[String(k)]; return v === undefined ? '' : String(v); },
      removeProperty: function(k){ var v = this[String(k)]; delete this[String(k)]; return v === undefined ? '' : String(v); }
    };
    this._handlers = {};
    this.parentNode = null;
    this.value = '';
    this._html = '';
    var self = this;
    this.classList = {
      add: function(c){ var s = self._classes(); if (s.indexOf(c) < 0) s.push(c); self.attrs['class'] = s.join(' '); },
      remove: function(c){ var s = self._classes().filter(function(x){ return x !== c; }); self.attrs['class'] = s.join(' '); },
      contains: function(c){ return self._classes().indexOf(c) >= 0; },
      toggle: function(c, force){
        var has = self.classList.contains(c);
        var want = (force === undefined) ? !has : !!force;
        if (want) self.classList.add(c); else self.classList.remove(c);
        return want;
      }
    };
    ALL.push(this);
  }
  N.prototype._classes = function(){ return String(this.attrs['class'] || '').split(/\s+/).filter(Boolean); };
  Object.defineProperty(N.prototype, 'id', {
    get: function(){ return this.attrs.id || ''; },
    set: function(v){ this.attrs.id = String(v); }
  });
  Object.defineProperty(N.prototype, 'className', {
    get: function(){ return this.attrs['class'] || ''; },
    set: function(v){ this.attrs['class'] = String(v); }
  });
  Object.defineProperty(N.prototype, 'hidden', {
    get: function(){ return Object.prototype.hasOwnProperty.call(this.attrs, 'hidden') && this.attrs.hidden !== 'false'; },
    set: function(v){ if (v) this.attrs.hidden = ''; else delete this.attrs.hidden; }
  });
  Object.defineProperty(N.prototype, 'disabled', {
    get: function(){ return Object.prototype.hasOwnProperty.call(this.attrs, 'disabled'); },
    set: function(v){ if (v) this.attrs.disabled = ''; else delete this.attrs.disabled; }
  });
  Object.defineProperty(N.prototype, 'parentElement', {
    get: function(){ return this.parentNode && this.parentNode.nodeType === 1 ? this.parentNode : null; }
  });
  Object.defineProperty(N.prototype, 'innerHTML', {
    get: function(){ return this._html; },
    set: function(v){
      this._html = String(v);
      this.childNodes = [];
      parseHTML(this._html, this);
    }
  });
  Object.defineProperty(N.prototype, 'textContent', {
    get: function(){
      var out = '';
      (function walk(n){
        for (var i = 0; i < n.childNodes.length; i++){
          var c = n.childNodes[i];
          if (c.nodeType === 3) out += c.data;
          else if (c.tagName !== 'SCRIPT') walk(c);
        }
      })(this);
      return out;
    },
    set: function(v){
      this._html = String(v);
      this.childNodes = [];
      var t = new TextNode(String(v));
      t.parentNode = this;
      this.childNodes.push(t);
    }
  });
  N.prototype.appendChild = function(c){ c.parentNode = this; this.childNodes.push(c); return c; };
  N.prototype.removeChild = function(c){
    var i = this.childNodes.indexOf(c);
    if (i >= 0) this.childNodes.splice(i, 1);
    c.parentNode = null;
    return c;
  };
  N.prototype.setAttribute = function(k, v){ this.attrs[k] = String(v); };
  N.prototype.getAttribute = function(k){ return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; };
  N.prototype.removeAttribute = function(k){ delete this.attrs[k]; };
  N.prototype.hasAttribute = function(k){ return Object.prototype.hasOwnProperty.call(this.attrs, k); };
  N.prototype.addEventListener = function(t, fn, opt){
    if (!this._handlers[t]) this._handlers[t] = [];
    this._handlers[t].push(fn);
  };
  N.prototype.removeEventListener = function(t, fn){
    if (!this._handlers[t]) return;
    this._handlers[t] = this._handlers[t].filter(function(x){ return x !== fn; });
  };
  N.prototype.dispatch = function(type, extra){
    var ev = {type: type, currentTarget: this, target: this, isComposing: false,
              preventDefault: function(){}, stopPropagation: function(){}};
    if (extra) for (var k in extra) ev[k] = extra[k];
    var hs = (this._handlers[type] || []).slice();
    for (var i = 0; i < hs.length; i++) hs[i].call(this, ev);
    return ev;
  };
  N.prototype.click = function(){ this.dispatch('click'); };
  N.prototype.fire = function(type, extra){ return this.dispatch(type, extra); };
  N.prototype.focus = function(){ global.document.activeElement = this; };
  N.prototype.blur = function(){ if (global.document.activeElement === this) global.document.activeElement = null; };
  N.prototype.scrollIntoView = function(){};
  N.prototype.getBoundingClientRect = function(){ return {width: 420, height: 300, left: 0, top: 0, right: 420, bottom: 300}; };
  N.prototype.getContext = function(){
    var noop = function(){};
    return {setTransform: noop, clearRect: noop, beginPath: noop, moveTo: noop, quadraticCurveTo: noop,
            lineTo: noop, stroke: noop, arc: noop, fill: noop, save: noop, restore: noop,
            closePath: noop, fillRect: noop, strokeRect: noop};
  };

  function addText(parent, txt){
    if (!txt) return;
    var t = new TextNode(decode(txt));
    t.parentNode = parent;
    parent.childNodes.push(t);
  }
  function attrValue(raw){ return decode(raw); }

  function parseHTML(html, parent){
    var i = 0, stack = [parent];
    while (i < html.length){
      var lt = html.indexOf('<', i);
      if (lt < 0){ addText(stack[stack.length - 1], html.slice(i)); break; }
      if (lt > i) addText(stack[stack.length - 1], html.slice(i, lt));
      if (html.substr(lt, 4) === '<!--'){
        var ce = html.indexOf('-->', lt);
        i = ce < 0 ? html.length : ce + 3;
        continue;
      }
      if (html.substr(lt, 2) === '</'){
        var gt0 = html.indexOf('>', lt);
        if (stack.length > 1) stack.pop();
        i = gt0 + 1;
        continue;
      }
      var gt = html.indexOf('>', lt);
      if (gt < 0) break;
      var raw = html.slice(lt + 1, gt);
      var nameMatch = raw.match(/^[a-zA-Z][\w:-]*/);
      if (!nameMatch){ i = gt + 1; continue; }
      var tagName = nameMatch[0];
      var selfClose = /\/\s*$/.test(raw);
      var node = new N(tagName);
      var rest = raw.slice(tagName.length);
      var attrRe = /([\w:-]+)(?:\s*=\s*"([^"]*)"|\s*=\s*'([^']*)'|\s*=\s*([^\s>]+))?/g;
      var mm;
      while ((mm = attrRe.exec(rest))){
        if (!mm[1]) continue;
        var v = mm[2] !== undefined ? mm[2] : (mm[3] !== undefined ? mm[3] : (mm[4] !== undefined ? mm[4] : ''));
        node.attrs[mm[1]] = attrValue(v);
      }
      node.parentNode = stack[stack.length - 1];
      stack[stack.length - 1].childNodes.push(node);
      if (tagName.toLowerCase() === 'script' || tagName.toLowerCase() === 'style'){
        var closeRe = new RegExp('</' + tagName + '\\s*>', 'i');
        var after = html.slice(gt + 1);
        var cm = after.match(closeRe);
        var inner = cm ? after.slice(0, cm.index) : after;
        var tn = new TextNode(inner);
        tn.parentNode = node;
        node.childNodes.push(tn);
        i = cm ? gt + 1 + cm.index + cm[0].length : html.length;
        continue;
      }
      if (!selfClose && !VOID[tagName.toLowerCase()]) stack.push(node);
      i = gt + 1;
    }
  }

  function isConnected(n){
    while (n){ if (n === global.document.documentElement) return true; n = n.parentNode; }
    return false;
  }
  function descendants(root, out){
    out = out || [];
    for (var i = 0; i < root.childNodes.length; i++){
      var c = root.childNodes[i];
      if (c.nodeType === 1){ out.push(c); descendants(c, out); }
    }
    return out;
  }
  function parseCompound(c){
    var out = {tag: null, id: null, classes: [], attrs: []};
    var re = /(^[a-zA-Z][\w-]*)|#([\w-]+)|\.([\w-]+)|\[([\w-]+)(?:="([^"]*)")?\]/g;
    var m;
    var first = true;
    while ((m = re.exec(c))){
      if (m[1] && first) out.tag = m[1].toUpperCase();
      else if (m[1]) out.tag = m[1].toUpperCase();
      else if (m[2]) out.id = m[2];
      else if (m[3]) out.classes.push(m[3]);
      else if (m[4]) out.attrs.push({k: m[4], v: m[5]});
      first = false;
    }
    return out;
  }
  function matchCompound(n, c){
    if (n.nodeType !== 1) return false;
    if (c.tag && n.tagName !== c.tag) return false;
    if (c.id && n.id !== c.id) return false;
    for (var i = 0; i < c.classes.length; i++) if (!n.classList.contains(c.classes[i])) return false;
    for (var k = 0; k < c.attrs.length; k++){
      var a = c.attrs[k];
      if (!n.hasAttribute(a.k)) return false;
      if (a.v !== undefined && String(n.getAttribute(a.k)) !== a.v) return false;
    }
    return true;
  }
  function matchSelector(n, sel){
    var parts = sel.trim().split(/\s+/).map(parseCompound);
    var last = parts[parts.length - 1];
    if (!matchCompound(n, last)) return false;
    var idx = parts.length - 2, node = n.parentNode;
    while (idx >= 0){
      var found = false;
      while (node && node.nodeType === 1){
        if (matchCompound(node, parts[idx])){ found = true; break; }
        node = node.parentNode;
      }
      if (!found) return false;
      idx--;
      if (node) node = node.parentNode;
    }
    return true;
  }
  N.prototype.querySelectorAll = function(sel){
    return descendants(this).filter(function(n){ return matchSelector(n, sel); });
  };
  N.prototype.querySelector = function(sel){
    var r = this.querySelectorAll(sel);
    return r.length ? r[0] : null;
  };

  var documentElement = new N('html');
  var head = new N('head');
  var body = new N('body');
  documentElement.childNodes.push(head); head.parentNode = documentElement;
  documentElement.childNodes.push(body); body.parentNode = documentElement;
  ALL.push(documentElement, head, body);

  var doc = new N('#document');
  doc.nodeType = 9;
  doc.documentElement = documentElement;
  doc.head = head;
  doc.body = body;
  doc.activeElement = null;
  doc.fullscreenElement = null;
  doc.getElementById = function(id){
    for (var i = ALL.length - 1; i >= 0; i--){
      var n = ALL[i];
      if (n.nodeType === 1 && n.attrs && n.attrs.id === id && isConnected(n)) return n;
    }
    return null;
  };
  doc.createElement = function(tag){ return new N(tag); };
  doc.querySelectorAll = function(sel){ return descendants(documentElement).filter(function(n){ return matchSelector(n, sel); }); };
  doc.querySelector = function(sel){ var r = doc.querySelectorAll(sel); return r.length ? r[0] : null; };
  doc.createTextNode = function(t){ return new TextNode(String(t)); };
  doc.addEventListener = N.prototype.addEventListener;
  doc.dispatch = N.prototype.dispatch;
  doc.fire = N.prototype.fire;
  doc.head.appendChild = N.prototype.appendChild;

  function parseBody(html){
    parseHTML(html, body);
  }

  var store = {};
  var localStorage = {
    getItem: function(k){ return Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null; },
    setItem: function(k, v){ store[k] = String(v); },
    removeItem: function(k){ delete store[k]; },
    clear: function(){ store = {}; },
    key: function(i){ return Object.keys(store)[i] || null; },
    get length(){ return Object.keys(store).length; }
  };

  var win = {
    document: doc,
    localStorage: localStorage,
    devicePixelRatio: 2,
    confirm: function(){ win.__confirmCalls = (win.__confirmCalls || 0) + 1; return true; },
    print: function(){ win.__printCalls = (win.__printCalls || 0) + 1; },
    scrollTo: function(){},
    addEventListener: function(t, fn){ doc.addEventListener('win:' + t, fn); },
    setTimeout: function(){ return 0; },
    clearTimeout: function(){},
    alert: function(){},
    console: {log: function(){}, warn: function(){}, error: function(){}}
  };
  win.__store = store;

  global.window = win;
  global.document = doc;
  global.localStorage = localStorage;
  global.location = {href: 'file:///app.html'};
  global.navigator = {userAgent: 'test'};
  global.console = win.console;
  global.setTimeout = function(fn){ try { fn(); } catch (e) {} return 0; };
  global.clearTimeout = function(){};
  global.__parseBody = parseBody;
  global.__ALL = ALL;
  global.__isConnected = isConnected;
})(this);
