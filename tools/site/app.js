/* =====================================================================
   资源森林导航站 · 前端逻辑（原生 JS，无依赖，可 file:// 离线运行）
   数据来自 window.__RF_DATA__（构建时内联）。
   ===================================================================== */
(function () {
  'use strict';
  var D = window.__RF_DATA__;
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };

  /* ------------------------------------------------------------------ 图标（Feather 风格，内联） */
  function svg(inner, size) {
    return '<svg viewBox="0 0 24 24" width="' + (size || 18) + '" height="' + (size || 18) + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + inner + '</svg>';
  }
  var ICONS = {
    menu: svg('<path d="M3 6h18M3 12h18M3 18h18"/>', 20),
    search: svg('<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>', 16),
    sun: svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>', 18),
    moon: svg('<path d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z"/>', 18),
    gear: svg('<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>', 18),
    chev: svg('<path d="m9 6 6 6-6 6"/>', 16),
    ext: svg('<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6"/><path d="M10 14 21 3"/>', 14),
    dl: svg('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>', 14),
    folder: svg('<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>', 16),
    file: svg('<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><path d="M14 2v6h6"/>', 16),
    book: svg('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>', 16),
    home: svg('<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>', 16),
    alert: svg('<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>', 16)
  };
  function icon(name) { return ICONS[name] || ''; }

  /* ------------------------------------------------------------------ 工具 */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmtSize(b) {
    if (!b) return '0 B';
    var u = ['B', 'KB', 'MB', 'GB'], i = Math.min(Math.floor(Math.log(b) / Math.log(1024)), 3), v = b / Math.pow(1024, i);
    return (i ? v.toFixed(v >= 100 ? 0 : 1) : v) + ' ' + u[i];
  }
  function uniq(a) { return a.filter(function (v, i) { return a.indexOf(v) === i; }); }
  var YEAR_RE = /(?:19|20)\d{2}/g;
  var EXAM_RE = /真题|试题|试卷|样卷|模拟卷|考卷/;
  function yearsOf(name) { var m = name.match(YEAR_RE); return m ? uniq(m.map(Number)) : []; }
  function yrange(ys) { return ys.length ? (ys[0] === ys[ys.length - 1] ? String(ys[0]) : ys[0] + '–' + ys[ys.length - 1]) : ''; }
  function isReadme(rel) { return /^README\.md$/i.test(rel); }
  function extOf(name) { var i = name.lastIndexOf('.'); return i > 0 ? name.slice(i + 1).toLowerCase() : ''; }
  var EXT_CLASS = { pdf: 'pdf', doc: 'doc', docx: 'doc', ppt: 'ppt', pptx: 'ppt', xls: 'xls', xlsx: 'xls', zip: 'arc', rar: 'arc', '7z': 'arc', gz: 'arc', jpg: 'img', jpeg: 'img', png: 'img', gif: 'img', bmp: 'img', webp: 'img' };
  function extBadge(name) {
    var e = extOf(name), cls = EXT_CLASS[e] || '';
    return '<span class="ext ' + cls + '">' + esc(e ? e.slice(0, 4) : 'file') + '</span>';
  }
  function encPath(p) { return p.split('/').map(encodeURIComponent).join('/'); }
  function load(k, d) { try { var v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }
  function save(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* 忽略：隐私模式等 */ } }
  function cmp(a, b) { return a.localeCompare(b, 'zh-Hans-CN', { numeric: true }); }
  function scrollBehavior() { return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'; }

  /* ------------------------------------------------------------------ 状态 */
  var state = {
    theme: document.documentElement.getAttribute('data-theme') || 'light',
    mirror: load('rf.mirror', 'github') === 'gitee' ? 'gitee' : 'github',
    accel: load('rf.accel', ''),
    open: {},          // 侧栏展开的仓库
    collapsed: {},     // 文件树折叠的目录
    filter: 'all',     // 课程页文件筛选：all | exam | 年份
    route: { view: 'home' },
    idx: null, hits: [], active: 0
  };

  /* ------------------------------------------------------------------ 数据索引 */
  var repoById = {};
  var TOTAL = { courses: 0, files: 0, size: 0, years: [] };
  D.repos.forEach(function (r) {
    repoById[r.id] = r;
    r.fileSet = {};
    r.stats = { files: 0, size: 0, examYears: [] };
    r.courses.forEach(function (c) {
      c.count = 0; c.size = 0; c.examYears = []; c.allYears = [];
      c.files.forEach(function (f) {
        var rel = f[0], name = rel.split('/').pop();
        r.fileSet[c.name + '/' + rel] = 1;
        if (isReadme(rel)) return;
        c.count++; c.size += f[1];
        yearsOf(name).forEach(function (y) {
          if (c.allYears.indexOf(y) < 0) c.allYears.push(y);
          if (EXAM_RE.test(rel) && c.examYears.indexOf(y) < 0) c.examYears.push(y);
        });
      });
      c.allYears.sort(); c.examYears.sort();
      c.examYears.forEach(function (y) { if (r.stats.examYears.indexOf(y) < 0) r.stats.examYears.push(y); });
    });
    r.rootFiles.forEach(function (f) { r.fileSet[f[0]] = 1; });
    r.stats.files = r.courses.reduce(function (n, c) { return n + c.count; }, 0) + r.rootFiles.length;
    r.stats.size = r.courses.reduce(function (n, c) { return n + c.size; }, 0) + r.rootFiles.reduce(function (n, f) { return n + f[1]; }, 0);
    r.stats.examYears.sort();
    TOTAL.courses += r.courses.length; TOTAL.files += r.stats.files; TOTAL.size += r.stats.size;
    r.stats.examYears.forEach(function (y) { if (TOTAL.years.indexOf(y) < 0) TOTAL.years.push(y); });
  });
  TOTAL.years.sort();

  /* ------------------------------------------------------------------ 链接 */
  function ghUrl(r, path, kind) {
    return 'https://github.com/' + r.owner + '/' + r.repo + '/' + (kind ? kind + '/' + r.branch + '/' + (path ? encPath(path) : '') : '');
  }
  function giteeUrl(r, path, kind) {
    return 'https://gitee.com/' + r.giteeOwner + '/' + r.giteeRepo + '/' + (kind ? kind + '/main/' + (path ? encPath(path) : '') : '');
  }
  function useGitee(r) { return state.mirror === 'gitee' && !!r.giteeOwner; }
  function fileUrl(r, path, kind) { return useGitee(r) ? giteeUrl(r, path, kind) : ghUrl(r, path, kind); }
  function dlUrl(r, path) {
    var u = fileUrl(r, path, 'raw');
    if (state.mirror === 'github' && state.accel) return state.accel.replace(/\/?$/, '/') + u;   // 加速前缀直接拼接
    // 计数跳转：经由同目录的 go.html 记一条 download 事件再跳转（相对地址，GitHub Pages / Cloudflare 等任何托管都适用；离线 file:// 打开时直连）
    if (D.site && D.site.downloadRedirect && location.protocol !== 'file:') return 'go.html?u=' + encodeURIComponent(u);
    return u;
  }
  function repoPath(id) { return '#/repo/' + encodeURIComponent(id); }
  function coursePath(r, c) { return '#/course/' + encodeURIComponent(r.id) + '/' + encodeURIComponent(c.name); }
  function resolvePath(r, p) { return r.fileSet[p] ? fileUrl(r, p, 'blob') : fileUrl(r, p.replace(/\/+$/, ''), 'tree'); }
  function hostLabel(r) { return useGitee(r) ? 'Gitee' : 'GitHub'; }

  /* ------------------------------------------------------------------ 路由 */
  function dec(s) { try { return decodeURIComponent(s); } catch (e) { return s; } }
  function parseHash() {
    var h = location.hash || '#/', m;
    if ((m = h.match(/^#\/course\/([^/]+)\/([^?]+)(?:\?f=(.+))?$/))) return { view: 'course', id: dec(m[1]), name: dec(m[2]), focus: m[3] ? dec(m[3]) : null };
    if ((m = h.match(/^#\/repo\/([^/?]+)/))) return { view: 'repo', id: dec(m[1]) };
    if (h.indexOf('#/preface') === 0) return { view: 'preface' };                                           // 序言
    if ((m = h.match(/^#\/think(?:\/([^/?]+))?/))) return { view: 'think', id: m[1] ? dec(m[1]) : null };     // 思考：卡片列表 / 某个话题的问答
    if ((m = h.match(/^#\/about(?:\?sec=([^&]+))?/))) return { view: 'about', sec: m[1] ? dec(m[1]) : null };   // #/about?sec=join → 定位到“参与”
    if ((m = h.match(/^#\/reads(?:\?n=(\d+))?/))) return { view: 'reads', n: m[1] ? +m[1] : null };                  // #/reads?n=2 → 定位到第 2 篇
    if (h.indexOf('#/search') === 0) {
      m = h.match(/[?&]q=([^&]*)/);
      return { view: 'search', q: m ? dec(m[1].replace(/\+/g, ' ')) : '' };
    }
    return { view: 'home' };
  }
  function route() {
    var rt = parseHash();
    if (rt.view === 'repo') { rt.repo = repoById[rt.id]; if (!rt.repo) rt = { view: 'notfound' }; }
    if (rt.view === 'course') {
      rt.repo = repoById[rt.id];
      rt.course = rt.repo && rt.repo.courses.filter(function (c) { return c.name === rt.name; })[0];
      if (!rt.course) rt = { view: 'notfound' };
    }
    state.route = rt; state.filter = 'all';
    render();
    var anchor = rt.view === 'about' && rt.sec ? document.getElementById(rt.sec)
      : rt.view === 'reads' && rt.n ? document.getElementById('excerpt-' + rt.n) : null;   // 深链定位（如 参与贡献 → #/about?sec=join）
    if (anchor) anchor.scrollIntoView(); else window.scrollTo(0, 0);
    closeSidebar(); trackPage();
  }
  /* GoatCounter PV：count.js 设了 no_onload，这里按哈希路由上报，使每个课程页都能单独计数；未配置统计时为空操作 */
  function trackPage() { try { if (window.goatcounter) goatcounter.count({ path: location.pathname + location.hash }); } catch (e) { /* 统计失败不影响浏览 */ } }
  function render() {
    var rt = state.route, main = $('#main'), title = '资源森林';
    if (rt.view === 'home') { main.innerHTML = viewHome(); loadLiveStats(); }
    else if (rt.view === 'repo') { main.innerHTML = viewRepo(rt.repo); title = rt.repo.title + ' · ' + title; }
    else if (rt.view === 'course') { main.innerHTML = viewCourse(rt.repo, rt.course); title = rt.course.name + ' · ' + title; focusFile(rt.focus); }
    else if (rt.view === 'preface') { main.innerHTML = viewPreface(); title = '序言 · ' + title; }
    else if (rt.view === 'think') {
      var t = thinkTopic(rt.id);
      if (rt.id && !t) main.innerHTML = viewNotFound(); else main.innerHTML = rt.id ? viewThinkTopic(t) : viewThink();
      title = (rt.id && t ? t.title : '思考') + ' · ' + title;
    }
    else if (rt.view === 'about') { main.innerHTML = viewAbout(); title = '关于 · ' + title; }
    else if (rt.view === 'reads') { main.innerHTML = viewReads(); title = '思想荟萃 · ' + title; initExcerpts(); }
    else if (rt.view === 'search') { main.innerHTML = viewSearch(rt.q); title = '搜索' + (rt.q ? '：' + rt.q : '') + ' · ' + title; }
    else main.innerHTML = viewNotFound();
    document.title = title;
    renderSidebar(); updateMirrorSeg();
  }

  /* ------------------------------------------------------------------ 通用片段 */
  function crumbs(items) {
    return '<nav class="crumbs" aria-label="面包屑">' + items.map(function (it, i) {
      var last = i === items.length - 1, href = Array.isArray(it) ? it[0] : null, label = Array.isArray(it) ? it[1] : it;
      return (i ? '<span class="sep">/</span>' : '') + (last || !href ? '<span>' + esc(label) + '</span>' : '<a href="' + href + '">' + esc(label) + '</a>');
    }).join('') + '</nav>';
  }
  /* 从搜索结果跳转到某个文件：展开所在目录、滚动并闪烁提示 */
  function focusFile(rel) {
    if (!rel) return;
    var row = document.querySelector('#main .file[data-path="' + (state.route.course.name + '/' + rel).replace(/"/g, '\\"') + '"]');
    if (!row) return;
    var el = row.parentElement;
    while (el && el.id !== 'main') {
      var dir = el.previousElementSibling;
      if (dir && dir.classList.contains('dir')) { dir.classList.add('open'); dir.setAttribute('aria-expanded', 'true'); }
      el = el.parentElement;
    }
    row.classList.add('flash');
    setTimeout(function () { row.scrollIntoView({ block: 'center' }); }, 30);
  }
  function mirrorNotice(r) {
    if (state.mirror !== 'gitee') return '';
    return r.giteeOwner
      ? '<div class="notice info">当前链接指向 <b>Gitee 镜像</b>（镜像同步可能滞后于 GitHub，若文件不存在请切换回 GitHub）。</div>'
      : '<div class="notice">此仓库暂无 Gitee 镜像，链接仍指向 GitHub。</div>';
  }
  /* 列表行（沿用 index-v5 的内容列表：图标 · 标题 · 等宽小字说明 · 箭头，hover 轻推） */
  function repoRow(r) {
    var desc = r.courses.map(function (c) { return c.name; }).join(' · ');
    return '<div class="row-item"><a class="main" href="' + repoPath(r.id) + '"><span class="icon">' + icon('folder') + '</span><div class="info"><h3>' + esc(r.name) + '</h3><div class="desc">' + esc(desc) + '</div></div>' +
      '<span class="cnt">' + r.courses.length + ' 课程 · ' + r.stats.files + ' 文件' + (r.stats.examYears.length ? ' · 真题 ' + yrange(r.stats.examYears) : '') + '</span><span class="arrow">→</span></a>' +
      '<a class="ext" href="' + r.github + '" target="_blank" rel="noopener">GitHub ↗</a>' + (r.gitee ? '<a class="ext" href="' + r.gitee + '" target="_blank" rel="noopener">Gitee ↗</a>' : '') + '</div>';
  }
  function courseRow(r, c) {
    var bits = [];
    if (c.term) bits.push(esc(c.term));
    if (c.examYears.length) bits.push('真题 ' + yrange(c.examYears));
    if (c.status) bits.push(esc(c.status));
    if (c.desc) bits.push(esc(c.desc));
    if (!c.count) bits.push('待补充');
    return '<div class="row-item"><a class="main" href="' + coursePath(r, c) + '"><span class="icon">' + icon('book') + '</span><div class="info"><h3>' + esc(c.name) + '</h3><div class="desc">' + bits.join(' · ') + '</div></div>' +
      '<span class="cnt">' + c.count + ' 文件' + (c.size ? ' · ' + fmtSize(c.size) : '') + '</span><span class="arrow">→</span></a></div>';
  }
  function extLink(url, label, cls) { return '<a class="btn ' + (cls || '') + '" href="' + url + '" target="_blank" rel="noopener">' + label + ' ' + icon('ext') + '</a>'; }

  /* ------------------------------------------------------------------ 视图：首页 */
  function sectionHead(num, title, sub, id) {
    return '<div class="section-head"' + (id ? ' id="' + id + '"' : '') + '>' + (num ? '<span class="section-num">' + num + ' —</span>' : '') + '<h2>' + title + '</h2>' + (sub ? '<span class="muted">' + sub + '</span>' : '') + '</div>';
  }
  /* 首页统计：总访问 = 导航站访问 + GitHub 仓库浏览 + Gitee 镜像访问；总下载 = 导航站下载 + GitHub clone + Gitee ZIP。
     静态基数来自每日快照（GitHub 逐日累计、Gitee 人工录入），导航站自身的数字由 GoatCounter 公开计数接口实时叠加。 */
  function statsBase() {
    var c = D.root.trafficCumulative, g = D.site && D.site.giteeStats;
    return { visits: (c ? c.views : 0) + (g && g.ip ? +g.ip : 0) || 0, downloads: (c ? c.clones : 0) + (g && g.zip ? +g.zip : 0) || 0 };
  }
  function statsRow() {
    var items = [[D.repos.length, '学科仓库'], [TOTAL.courses, '门课程'], [TOTAL.files, '份文件'], [TOTAL.years.length ? yrange(TOTAL.years) : '—', '真题年份']];
    var b = statsBase();
    var tipV = '导航站访问 + GitHub 仓库浏览 + Gitee 镜像访问', tipD = '导航站下载 + GitHub clone（含爬虫）+ Gitee ZIP 下载';
    return '<div class="stats-row">' + items.map(function (s) { return '<div class="stat-item"><div class="stat-num">' + s[0] + '</div><div class="stat-label">' + s[1] + '</div></div>'; }).join('') +
      '<div class="stat-item' + (liveStatsEnabled() ? ' stat-live' : '') + '" title="' + tipV + '"><div class="stat-num" id="stat-visits">' + b.visits + '</div><div class="stat-label">总访问</div></div>' +
      '<div class="stat-item' + (liveStatsEnabled() ? ' stat-live' : '') + '" title="' + tipD + '"><div class="stat-num" id="stat-downloads">' + b.downloads + '</div><div class="stat-label">总下载</div></div></div>';
  }
  /* 实时叠加：GoatCounter 公开计数接口 /counter/<path>.json（需在后台开启“允许添加访客计数”）；离线或未配置时只显示静态基数 */
  function liveStatsEnabled() {
    var a = D.site && D.site.analytics;
    return !!(a && a.provider === 'goatcounter' && a.code && location.protocol !== 'file:');
  }
  function loadLiveStats() {
    if (!liveStatsEnabled() || !$('#stat-visits')) return;
    var base = 'https://' + D.site.analytics.code + '.goatcounter.com/counter/';
    var b = statsBase();
    var get = function (p) { return fetch(base + p).then(function (r) { return r.json(); }); };
    Promise.all([get('TOTAL.json'), get('download.json').catch(function () { return null; })]).then(function (res) {
      var total = +res[0].count || 0, dl = res[1] ? (+res[1].count || 0) : 0;
      $('#stat-visits').textContent = String(b.visits + Math.max(total - dl, 0));
      $('#stat-downloads').textContent = String(b.downloads + dl);
    }).catch(function () { /* 取不到就保持静态基数 */ });
  }
  /* 参与 / 贡献者 / 推荐：内容来自 nav/site.json（D.site） */
  function joinHtml() {
    var J = D.site && D.site.join; if (!J) return '';
    var h = J.intro ? '<p class="join-intro">' + esc(J.intro) + '</p>' : '';
    if (J.steps && J.steps.length) h += '<ol class="join-steps">' + J.steps.map(function (s) { return '<li><span><strong>' + esc(s.title.trim()) + '</strong>' + esc(s.text) + '</span></li>'; }).join('') + '</ol>';
    h += '<div class="hero-actions" style="margin-bottom:0">' + extLink(D.root.github, '前往 GitHub', 'primary') + (J.issueUrl ? extLink(J.issueUrl, '提 Issue') : '') + '</div>';
    return h;
  }
  function contributorsHtml() {
    var C = (D.site && D.site.contributors) || [];
    return '<div class="contributors">' + C.map(function (c) {
      return '<div class="contributor"><div class="left"><div class="avatar">' + esc(c.initial || c.name.charAt(0)) + '</div><span class="name">' + esc(c.name) + '</span></div><span class="role">' + esc(c.role) + '</span></div>';
    }).join('') + '<div class="contributor cta"><div class="left"><div class="avatar">+</div><span class="name">下一个贡献者</span></div><a class="role" href="#" data-scroll="join">可能是你 →</a></div></div>';
  }
  /* 推荐摘录：竖排，每篇默认只显示两行（CSS line-clamp），超出部分折叠在“展开全文”里 */
  function recommendationsHtml() {
    var R = (D.site && D.site.recommendations) || [];
    return '<div class="excerpt-list">' + R.map(function (r, i) {
      var paras = (r.text || '').split(/\n\s*\n/).filter(Boolean);
      return '<article class="excerpt" id="excerpt-' + (i + 1) + '"><div class="excerpt-num">0' + (i + 1) + '</div><div>' +
        '<h3><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.title) + '</a></h3>' +
        (r.source ? '<div class="excerpt-src">' + esc(r.source) + ' · <a href="' + esc(r.url) + '" target="_blank" rel="noopener">阅读原文 ↗</a></div>' : '') +
        '<div class="excerpt-body clamp">' + paras.map(function (p) { return '<p>' + esc(p) + '</p>'; }).join('') + '</div>' +
        '<button type="button" class="excerpt-more" data-more="' + i + '" hidden>展开全文</button></div></article>';
    }).join('') + '</div>';
  }
  /* 折叠后若确有溢出才显示“展开全文” */
  function initExcerpts() {
    $$('.excerpt-body.clamp').forEach(function (el) {
      var btn = el.parentElement.querySelector('.excerpt-more');
      if (btn) btn.hidden = el.scrollHeight <= el.clientHeight + 2;
    });
  }
  function viewHome() {
    var S = D.site || {};
    var h = '<section class="hero"><div class="hero-meta"><span><span class="dot"></span>Learning Resources</span><span>Open Source</span><span>CC BY-NC-SA 4.0</span></div>';
    h += '<h1>' + esc(S.slogan || '资源森林').replace(/\n/g, '<br>') + '</h1>';
    if (S.lead) h += '<p class="lead">' + esc(S.lead) + '</p>';
    h += '<div class="hero-actions"><a class="btn primary" href="#" data-scroll="catalog">浏览资源目录 →</a><a class="btn" href="#/about?sec=join">参与贡献</a></div>';
    h += statsRow() + '</section>';
    h += sectionHead('01', '按学科浏览', D.repos.length + ' 个仓库 · 点击进入', 'catalog');
    h += '<div class="repo-grid">' + D.repos.map(repoTile).join('') + '<a class="tile" href="#/about"><div class="tile-name">关于 / 贡献指南</div><div class="tile-meta">时间线 · 参与方式 · 贡献者</div></a></div>';
    return h;
  }
  /* 首页 2×4 格：仓库序号 + 名称 + 等宽小字计数 */
  function repoTile(r, i) {
    return '<a class="tile" href="' + repoPath(r.id) + '"><div class="tile-name">' + (i + 1) + '. ' + esc(r.name) + '</div><div class="tile-meta">' + r.courses.length + ' 课程 · ' + r.stats.files + ' 文件' + (r.stats.examYears.length ? ' · 真题 ' + yrange(r.stats.examYears) : '') + '</div></a>';
  }

  /* ------------------------------------------------------------------ 视图：仓库 */
  function viewRepo(r) {
    var h = crumbs([['#/', '资源森林'], r.name]);
    var meta = (r.credits ? '<span>' + esc(r.credits) + '</span>' : '') + r.notes.map(function (n) { return '<span>' + esc(n) + '</span>'; }).join('');
    h += '<header class="page-head"><div class="page-head-main"><h1>' + esc(r.title) + '</h1>' +
      '<div class="page-sub">' + esc(r.name) + ' · ' + r.courses.length + ' 门课程 · ' + r.stats.files + ' 个文件 · ' + fmtSize(r.stats.size) + (r.stats.examYears.length ? ' · 真题 ' + yrange(r.stats.examYears) : '') +
      (r.traffic ? '<br>GitHub 近 14 天：浏览 ' + r.traffic.views + '（独立 ' + r.traffic.uniques + '）· clone ' + r.traffic.clones + '（独立 ' + r.traffic.uniqueCloners + '）· 截至 ' + esc(r.traffic.date) : '') +
      (r.trafficCumulative ? '<br>累计（自 ' + esc(r.trafficCumulative.since) + ' 起逐日记录）：浏览 ' + r.trafficCumulative.views + ' · clone ' + r.trafficCumulative.clones : '') + '</div>' +
      (r.description ? '<p class="page-desc">' + esc(r.description) + '</p>' : '') + (meta ? '<div class="page-meta">' + meta + '</div>' : '') + '</div>' +
      '<div class="page-actions">' + extLink(r.github, 'GitHub', 'primary') + (r.gitee ? extLink(r.gitee, 'Gitee 镜像') : '') + '</div></header>';
    h += mirrorNotice(r);
    if (r.overview.length) h += '<h2 class="sec-title">课程总览 <span class="muted">来自仓库 README</span></h2>' + overviewTable(r);
    h += '<h2 class="sec-title">课程 <span class="muted">' + r.courses.length + '</span></h2><div class="rows">' + r.courses.map(function (c) { return courseRow(r, c); }).join('') + '</div>';
    if (r.rootFiles.length) h += '<h2 class="sec-title">仓库根目录文件</h2><div class="ftree">' + treeHtml(r, r.rootFiles, '', null) + '</div>';
    return h;
  }
  function overviewTable(r) {
    var cols = [['term', '学期'], ['desc', '说明'], ['status', '状态']].filter(function (c) { return r.overview.some(function (o) { return o[c[0]]; }); });
    var byName = {}; r.courses.forEach(function (c) { byName[c.name] = c; });
    var rows = r.overview.map(function (o) {
      var c = byName[o.name];
      var cells = ['<td>' + (c ? '<a href="' + coursePath(r, c) + '">' + esc(o.name) + '</a>' : esc(o.name)) + '</td>'];
      cols.forEach(function (col) { cells.push('<td>' + esc(o[col[0]] || '') + '</td>'); });
      return '<tr>' + cells.join('') + '</tr>';
    });
    return '<div class="table-wrap"><table><thead><tr><th>课程</th>' + cols.map(function (c) { return '<th>' + c[1] + '</th>'; }).join('') + '</tr></thead><tbody>' + rows.join('') + '</tbody></table></div>';
  }

  /* ------------------------------------------------------------------ 视图：课程 */
  function viewCourse(r, c) {
    var h = crumbs([['#/', '资源森林'], [repoPath(r.id), r.name], c.name]);
    var tags = (c.examYears.length ? '<span class="tag exam">真题 ' + yrange(c.examYears) + '</span>' : '') +
      (c.term ? '<span class="tag ok">' + esc(c.term) + '</span>' : '') + (c.status ? '<span class="tag">' + esc(c.status) + '</span>' : '');
    h += '<header class="page-head"><div class="page-head-main"><h1>' + esc(c.name) + '</h1>' +
      '<div class="page-sub">' + esc(r.name) + ' · ' + c.count + ' 个文件' + (c.size ? ' · ' + fmtSize(c.size) : '') + '</div>' +
      (c.desc && !c.readme ? '<p class="page-desc">' + esc(c.desc) + '</p>' : '') + (tags ? '<div class="tags" style="margin-top:10px">' + tags + '</div>' : '') + '</div>' +
      '<div class="page-actions">' + extLink(fileUrl(r, c.name, 'tree'), hostLabel(r) + ' 打开目录', 'primary') +
      (c.readme ? extLink(fileUrl(r, c.name + '/README.md', 'blob'), 'README 原文') : '') + '</div></header>';
    h += mirrorNotice(r);
    var files = filteredFiles(c);
    h += '<div class="files-head"><h2>文件 <span class="muted">' + files.length + ' / ' + c.count + '</span></h2>' + filterChips(c) + '</div>';
    if (state.filter !== 'all') h += '<p class="filter-note">已筛选：' + esc(state.filter === 'exam' ? '真题 / 试卷' : state.filter + ' 年') + '，共 ' + files.length + ' 个文件。<a href="#" data-filter="all">显示全部</a></p>';
    h += '<div class="ftree">' + (files.length ? treeHtml(r, files, c.name, c) : '<div class="empty">该筛选条件下没有文件。</div>') + '</div>';
    if (c.readme) h += '<h2 class="sec-title">课程说明 <span class="muted">来自课程 README · <a href="' + fileUrl(r, c.name + '/README.md', 'blob') + '" target="_blank" rel="noopener">查看原文</a></span></h2><section class="readme">' + c.readme + '</section>';
    return h;
  }
  function filteredFiles(c) {
    var f = state.filter;
    if (f === 'all') return c.files.filter(function (x) { return !isReadme(x[0]); });
    if (f === 'exam') return c.files.filter(function (x) { return EXAM_RE.test(x[0]); });
    var y = +f;
    return c.files.filter(function (x) { return yearsOf(x[0].split('/').pop()).indexOf(y) >= 0; });
  }
  function filterChips(c) {
    var chips = [['all', '全部']];
    if (c.files.some(function (x) { return EXAM_RE.test(x[0]); })) chips.push(['exam', '真题 / 试卷']);
    c.allYears.slice().reverse().forEach(function (y) { chips.push([String(y), String(y)]); });
    return '<div class="chips">' + chips.map(function (ch) {
      return '<button type="button" class="chip' + (state.filter === ch[0] ? ' on' : '') + '" data-filter="' + ch[0] + '">' + ch[1] + '</button>';
    }).join('') + '</div>';
  }

  /* ------------------------------------------------------------------ 文件树 */
  function buildTree(files) {
    var root = { dirs: {}, files: [] };
    files.forEach(function (f) {
      var parts = f[0].split('/'), node = root;
      for (var i = 0; i < parts.length - 1; i++) node = node.dirs[parts[i]] || (node.dirs[parts[i]] = { dirs: {}, files: [] });
      node.files.push([parts[parts.length - 1], f[1]]);   // 只存 basename，完整路径由 dirPath + basename 拼回
    });
    return root;
  }
  function countLeaves(node) { var n = node.files.length; for (var k in node.dirs) n += countLeaves(node.dirs[k]); return n; }
  function treeHtml(r, files, prefix, course) {
    var root = buildTree(files), out = '';
    root.files.sort(function (a, b) { return cmp(a[0], b[0]); }).forEach(function (f) { out += fileRow(r, prefix, f); });
    Object.keys(root.dirs).sort(cmp).forEach(function (name) { out += dirHtml(r, root.dirs[name], prefix ? prefix + '/' + name : name, name, course, 1); });
    return out;
  }
  function dirHtml(r, node, path, name, course, depth) {
    var n = countLeaves(node);
    var open = (course && state.filter !== 'all') || (!state.collapsed[path] && (depth === 1 || n <= 40));
    var h = '<div class="dir' + (open ? ' open' : '') + '" data-dir="' + esc(path) + '" role="button" tabindex="0" aria-expanded="' + open + '">' +
      '<span class="chev">' + icon('chev') + '</span>' + icon('folder') + '<span class="fname">' + esc(name) + '</span><span class="cnt">' + n + ' 个</span>' +
      '<a class="open-dir" href="' + fileUrl(r, path, 'tree') + '" target="_blank" rel="noopener" title="在仓库中打开此目录">' + icon('ext') + '</a></div>';
    h += '<div class="kids">';
    node.files.sort(function (a, b) { return cmp(a[0], b[0]); }).forEach(function (f) { h += fileRow(r, path, f); });
    Object.keys(node.dirs).sort(cmp).forEach(function (child) { h += dirHtml(r, node.dirs[child], path + '/' + child, child, course, depth + 1); });
    return h + '</div>';
  }
  function fileRow(r, dirPath, f) {
    var rel = f[0], name = rel.split('/').pop(), full = dirPath ? dirPath + '/' + rel : rel;
    var ys = yearsOf(name), exam = EXAM_RE.test(full);
    var tag = ys.length ? '<span class="tag' + (exam ? ' exam' : '') + '">' + ys.join(' / ') + '</span>' : (exam ? '<span class="tag exam">真题</span>' : '');
    return '<div class="file" data-path="' + esc(full) + '">' + extBadge(name) + '<span class="fname" title="' + esc(full) + '">' + esc(name) + '</span>' + tag +
      '<span class="fsize">' + fmtSize(f[1]) + '</span><span class="actions"><a class="act" href="' + fileUrl(r, full, 'blob') + '" target="_blank" rel="noopener">查看 ↗</a>' +
      '<a class="act dl" data-track="' + esc(full) + '" href="' + dlUrl(r, full) + '" target="_blank" rel="noopener" title="打开原文件（可另存为）">下载 ↓</a></span></div>';
  }

  /* ------------------------------------------------------------------ 视图：关于 / 搜索 / 404 */
  /* 序言：主 README 的开头 + 理念（为什么做这件事） */
  function viewPreface() {
    var S = D.site || {}, h = crumbs([['#/', '资源森林'], '序言']);
    h += '<header class="page-head"><div class="page-head-main"><h1>序言</h1><div class="page-sub">知识是其表，思维是其实</div></div></header>';
    h += '<div class="prose" style="border-top:0;padding-top:0">' + D.about.intro + '</div>';
    if (S.principles && S.principles.length) {
      h += sectionHead('', '理念', '为什么做这件事', 'principles');
      h += '<div class="principles">' + S.principles.map(function (p, i) {
        return '<div class="principle"><div class="num">0' + (i + 1) + '</div><div><h3>' + esc(p.title) + '</h3><p>' + esc(p.text) + '</p></div></div>';
      }).join('') + '</div>';
      if (S.quote) h += '<blockquote class="quote-block"><p>' + esc(S.quote) + '</p></blockquote>';
    }
    h += '<p class="muted" style="margin-top:22px;font-size:14px">继续想：<a href="#/think">思考</a> · <a href="#/reads">推荐阅读</a>；如何参与：<a href="#/about">关于 / 贡献指南</a>。</p>';
    return h;
  }
  /* 关于：时间线、贡献指南、组织结构、参与、贡献者（序言与认知分享分别独立成页） */
  function viewAbout() {
    var h = crumbs([['#/', '资源森林'], '关于']);
    h += '<header class="page-head"><div class="page-head-main"><h1>关于资源森林</h1><div class="page-sub">' + esc(D.root.name) + ' · README 更新于 ' + esc(D.about.updated || '—') + '</div></div>' +
      '<div class="page-actions">' + extLink(D.root.github, 'GitHub', 'primary') + (D.root.gitee ? extLink(D.root.gitee, 'Gitee 镜像') : '') + (D.root.site_mirror ? extLink(D.root.site_mirror, 'Cloudflare 镜像') : '') + '</div></header>';
    var S = D.site || {};
    D.about.sections.forEach(function (s) { if (!/认知|分享/.test(s.title)) h += '<div class="prose"><h2>' + esc(s.title.trim()) + '</h2>' + s.html + '</div>'; });
    if (S.join) h += sectionHead('', '参与', '四种加入方式', 'join') + joinHtml();
    if (S.contributors && S.contributors.length) h += sectionHead('', '贡献者') + contributorsHtml();
    h += '<div class="prose"><h2>关于本导航站</h2><p>本站是「资源森林」各子仓库的只读索引：数据于 <b>' + esc(D.generatedAt) + '</b> 由构建脚本扫描各仓库的 git 已跟踪文件生成，全部内容仍托管在 GitHub（部分有 Gitee 镜像）；资源更新后请以仓库为准。</p>' +
      '<p><b>怎么用：</b>左侧目录树或顶部搜索框找到课程（可搜课程名、文件名、年份，如「<code>2019 真题</code>」）→ 课程页按年份筛选 → 「查看」在 GitHub 预览，「' + icon('dl') + '」打开原文件。国内访问困难时，右上角' + icon('gear') + '可设置下载加速前缀或切换 Gitee 镜像。</p>' +
      '<p>发现链接失效或资源缺失，欢迎到 <a href="https://github.com/nudter2006/Resources-Forest/issues" target="_blank" rel="noopener">Issue</a> 反馈。</p></div>';
    return h;
  }
  /* 推荐阅读：三篇摘录竖排（nav/site.json）+ 主 README 的「一些认知分享」 */
  function viewReads() {
    var S = D.site || {}, h = crumbs([['#/', '资源森林'], '推荐阅读']);
    h += '<header class="page-head"><div class="page-head-main"><h1>推荐阅读</h1><div class="page-sub">思想荟萃 · ' + (S.recommendations || []).length + ' 篇摘录 + 认知分享</div></div></header>';
    h += sectionHead('', '生存手册 · 三篇', '来自《上海交通大学生存手册》');
    h += recommendationsHtml();
    (D.about.sections || []).forEach(function (s) { if (/认知|分享/.test(s.title)) h += '<div class="prose"><h2>' + esc(s.title.trim()) + '</h2>' + s.html + '</div>'; });
    return h;
  }
  /* 思考：卡片式问题列表（nav/site.json 的 think）→ 点卡片进入问答 */
  function thinkTopics() { return (D.site && D.site.think) || []; }
  function thinkTopic(id) { return thinkTopics().filter(function (t) { return t.id === id; })[0] || null; }
  function viewThink() {
    var T = thinkTopics(), h = crumbs([['#/', '资源森林'], '思考']);
    h += '<header class="page-head"><div class="page-head-main"><h1>思考</h1><div class="page-sub">几个值得想清楚的问题 · ' + T.length + ' 个话题</div></div></header>';
    h += '<div class="repo-grid think-grid">' + T.map(function (t, i) {
      return '<a class="tile think-card" href="#/think/' + encodeURIComponent(t.id) + '"><div class="tile-name">' + (i + 1) + '. ' + esc(t.title) + '</div><div class="tile-meta">' + esc(t.teaser || '') + '</div><div class="tile-meta">' + (t.qa || []).length + ' 个问题 →</div></a>';
    }).join('') + '</div>';
    return h;
  }
  function viewThinkTopic(t) {
    var T = thinkTopics(), i = T.indexOf(t), h = crumbs([['#/', '资源森林'], ['#/think', '思考'], t.title]);
    h += '<header class="page-head"><div class="page-head-main"><h1>' + esc(t.title) + '</h1><div class="page-sub">' + esc(t.teaser || '') + '</div></div></header>';
    h += '<div class="qa">' + (t.qa || []).map(function (x, k) {
      return '<div class="qa-item"><div class="num">Q' + (k + 1) + '</div><div><h3 class="q">' + esc(x.q) + '</h3><p class="a">' + esc(x.a) + '</p></div></div>';
    }).join('') + '</div>';
    var nxt = T[(i + 1) % T.length];
    if (nxt) h += '<p class="muted" style="margin-top:22px;font-size:14px">下一个话题：<a href="#/think/' + encodeURIComponent(nxt.id) + '">' + esc(nxt.title) + ' →</a></p>';
    return h;
  }
  function viewNotFound() {
    return crumbs([['#/', '资源森林'], '未找到']) + '<div class="notice">' + icon('alert') + ' 没有找到对应的页面，<a href="#/">返回首页</a>。</div>';
  }

  /* ------------------------------------------------------------------ 搜索 */
  function ensureIndex() {
    if (state.idx) return state.idx;
    var idx = [];
    D.repos.forEach(function (r) {
      idx.push({ type: 'repo', repo: r, label: r.name, key: (r.name + ' ' + r.title + ' ' + r.description).toLowerCase(), href: repoPath(r.id) });
      r.courses.forEach(function (c) {
        idx.push({ type: 'course', repo: r, course: c, label: c.name, key: (c.name + ' ' + (c.term || '') + ' ' + (c.desc || '')).toLowerCase(), nameKey: (c.name + ' ' + (c.term || '')).toLowerCase(), href: coursePath(r, c) });
        c.files.forEach(function (f) {
          if (isReadme(f[0])) return;
          var name = f[0].split('/').pop();
          idx.push({ type: 'file', repo: r, course: c, label: name, rel: f[0], key: (name + ' ' + f[0].replace(/\//g, ' ')).toLowerCase(), href: null });
        });
      });
    });
    state.idx = idx;
    return idx;
  }
  var RANK = { repo: 0, course: 1, file: 2 };
  function search(q, limit) {
    var toks = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (!toks.length) return [];
    var res = [];
    ensureIndex().forEach(function (it) {
      var score = 0, descOnly = false;
      for (var i = 0; i < toks.length; i++) {
        var p = it.key.indexOf(toks[i]);
        if (p < 0) return;
        score += p === 0 ? 0 : 10 + p / Math.max(it.key.length, 1) * 5;
        if (it.nameKey && it.nameKey.indexOf(toks[i]) < 0) descOnly = true;   // 只在简介里命中的课程排在文件之后
      }
      res.push({ it: it, score: score + RANK[it.type] * 2 + (descOnly ? 15 : 0) });
    });
    res.sort(function (a, b) { return a.score - b.score || cmp(a.it.label, b.it.label); });
    return res.slice(0, limit || 300);
  }
  function hl(text, toks) {
    if (!toks.length) return esc(text);
    var re = new RegExp('(' + toks.map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'ig');
    return text.split(re).map(function (part, i) { return i % 2 ? '<mark>' + esc(part) + '</mark>' : esc(part); }).join('');
  }
  function hitHref(it) { return it.href || coursePath(it.repo, it.course) + '?f=' + encodeURIComponent(it.rel); }
  function hitHtml(it, toks, cls) {
    var where = esc(it.repo.name) + (it.course ? ' › ' + esc(it.course.name) : '');
    var ic = it.type === 'repo' ? icon('folder') : icon(it.type === 'course' ? 'book' : 'file');
    return '<a class="' + (cls || 'hit') + '" href="' + hitHref(it) + '">' + ic + '<span>' + hl(it.label, toks) + '</span><span class="where">' + where + '</span></a>';
  }
  function viewSearch(q) {
    var h = crumbs([['#/', '资源森林'], '搜索']);
    h += '<header class="page-head"><div class="page-head-main"><h1>搜索</h1><div class="page-sub">' + (q ? '关键词「' + esc(q) + '」' : '输入关键词') + '</div></div></header>';
    if (!q) return h + '<div class="notice">试试搜索课程名（「计算机网络」）、文件名（「2019A」）或年份（「2021 真题」）。</div>';
    var res = search(q, 300), toks = q.trim().toLowerCase().split(/\s+/);
    if (!res.length) return h + '<div class="notice">没有匹配结果，换个关键词试试。</div>';
    ['repo', 'course', 'file'].forEach(function (type) {
      var items = res.filter(function (x) { return x.it.type === type; });
      if (!items.length) return;
      h += '<h2 class="sec-title">' + ({ repo: '仓库', course: '课程', file: '文件' })[type] + ' <span class="muted">' + items.length + '</span></h2>' + items.map(function (x) { return hitHtml(x.it, toks, 'result'); }).join('');
    });
    return h;
  }
  function renderSearchPop(q) {
    var pop = $('#search-pop');
    q = q.trim();
    if (!q) { pop.hidden = true; state.hits = []; return; }
    var res = search(q, 12), toks = q.toLowerCase().split(/\s+/);
    state.hits = res.map(function (x) { return x.it; }); state.active = 0;
    var h = '', last = '';
    res.forEach(function (x, i) {
      if (x.it.type !== last) { h += '<div class="grp">' + ({ repo: '仓库', course: '课程', file: '文件' })[x.it.type] + '</div>'; last = x.it.type; }
      h += hitHtml(x.it, toks, i === 0 ? 'hit active' : 'hit');
    });
    h += '<div class="foot">共 ' + search(q, 10000).length + ' 条 · <kbd>↑</kbd><kbd>↓</kbd> 选择 · <kbd>Enter</kbd> 打开 / 查看全部 · <kbd>Esc</kbd> 关闭</div>';
    pop.innerHTML = h; pop.hidden = false;
  }

  /* ------------------------------------------------------------------ 侧栏 */
  function renderSidebar() {
    var rt = state.route, activeRepo = rt.repo ? rt.repo.id : null, activeCourse = rt.course ? rt.course.name : null;
    if (activeRepo) state.open[activeRepo] = true;
    var h = '<div class="tree"><div class="tree-row"><a class="tree-root' + (rt.view === 'home' ? ' active' : '') + '" href="#/"><span class="lbl">资源森林</span><span class="cnt">' + D.repos.length + ' 仓库</span></a></div>';
    h += '<div class="tree-row"><a class="tree-repo' + (rt.view === 'preface' ? ' active' : '') + '" href="#/preface"><span class="lbl">序言</span></a></div>';
    h += '<div class="tree-row"><a class="tree-repo' + (rt.view === 'think' ? ' active' : '') + '" href="#/think"><span class="lbl">思考</span></a></div>';
    h += '<div class="tree-section">学科仓库</div>';
    D.repos.forEach(function (r, i) {
      var open = !!state.open[r.id];
      h += '<div class="tree-row"><button type="button" class="chev" data-toggle="' + r.id + '" aria-expanded="' + open + '" aria-label="' + (open ? '收起 ' : '展开 ') + esc(r.name) + '">' + icon('chev') + '</button>' +
        '<a class="tree-repo' + (activeRepo === r.id && rt.view === 'repo' ? ' active' : '') + '" href="' + repoPath(r.id) + '"><span class="lbl">' + (i + 1) + '. ' + esc(r.name) + '</span></a></div>';
      if (open) {
        h += '<div class="tree-courses">';
        r.courses.forEach(function (c) { h += '<div class="tree-row tree-course"><a class="' + (activeCourse === c.name ? ' active' : '') + '" href="' + coursePath(r, c) + '"><span class="lbl">' + esc(c.name) + '</span></a></div>'; });
        h += '</div>';
      }
    });
    h += '<div class="tree-section">其他</div><div class="tree-row"><a class="' + (rt.view === 'about' ? 'active' : '') + '" href="#/about"><span class="lbl">关于 / 贡献指南</span></a></div>';
    // 推荐阅读：可展开，子项跳转到思想荟萃页对应篇目
    var rec = (D.site && D.site.recommendations) || [], readsOpen = !!state.open.reads || rt.view === 'reads';
    h += '<div class="tree-row"><button type="button" class="chev" data-toggle="reads" aria-expanded="' + readsOpen + '" aria-label="' + (readsOpen ? '收起 ' : '展开 ') + '推荐阅读">' + icon('chev') + '</button>' +
      '<a class="tree-repo' + (rt.view === 'reads' ? ' active' : '') + '" href="#/reads"><span class="lbl">推荐阅读</span></a></div>';
    if (readsOpen) {
      h += '<div class="tree-courses">';
      rec.forEach(function (r, i) { h += '<div class="tree-row tree-course"><a class="' + (rt.view === 'reads' && rt.n === i + 1 ? ' active' : '') + '" href="#/reads?n=' + (i + 1) + '"><span class="lbl">' + esc(r.title) + '</span></a></div>'; });
      h += '</div>';
    }
    h += '</div>';
    var sb = $('#sidebar'), top = sb.scrollTop;
    sb.innerHTML = h; sb.scrollTop = top;
  }
  function closeSidebar() { $('#sidebar').classList.remove('open'); $('#backdrop').classList.remove('show'); $('#menu-btn').setAttribute('aria-expanded', 'false'); }

  /* ------------------------------------------------------------------ 顶栏控件 */
  function updateMirrorSeg() { $$('#mirror-seg button').forEach(function (b) { b.classList.toggle('on', b.dataset.mirror === state.mirror); }); }
  function updateThemeBtn() {
    var b = $('#theme-btn'), label = state.theme === 'dark' ? '浅色' : '深色';
    b.textContent = label; b.title = '切换到' + label + '模式'; b.setAttribute('aria-label', b.title);
  }
  function updatePresets() { $$('#presets button').forEach(function (b) { b.classList.toggle('on', (b.dataset.preset || '') === state.accel); }); }
  function toggleSettings(force) {
    var pop = $('#settings-pop'), show = force == null ? pop.hidden : force;
    pop.hidden = !show; $('#settings-btn').setAttribute('aria-expanded', String(show));
    if (show) $('#accel-input').focus();
  }

  /* ------------------------------------------------------------------ 事件 */
  function bind() {
    window.addEventListener('hashchange', route);

    // 外链点击统计（仅在构建时配置了 analytics 时存在 __rfTrack）：经 go.html 跳转的下载由跳转页记，避免重复
    document.addEventListener('click', function (e) {
      if (!window.__rfTrack) return;
      var a = e.target.closest('a[href^="http"]');
      if (!a) return;
      try {
        if (a.classList.contains('dl')) {
          if (!/go\.html\?u=/.test(a.href)) {   // 不经跳转页的下载（如设置了加速前缀）：同样记事件 + /download 计数
            var file = (a.dataset.track || '').split('/').pop();
            window.__rfTrack('download', (state.route.repo ? state.route.repo.id + '/' : '') + (a.dataset.track || ''));
            try { if (window.goatcounter) goatcounter.count({ path: '/download', title: file, event: false }); } catch (err) { /* 忽略 */ }
          }
        }
        else { var u = new URL(a.href); window.__rfTrack(/github|githubusercontent/.test(u.hostname) ? 'github' : /gitee/.test(u.hostname) ? 'gitee' : 'outbound', u.pathname); }
      } catch (err) { /* 统计失败不影响跳转 */ }
    });

    $('#menu-btn').addEventListener('click', function () {
      var open = $('#sidebar').classList.toggle('open');
      $('#backdrop').classList.toggle('show', open);
      this.setAttribute('aria-expanded', String(open));
    });
    $('#backdrop').addEventListener('click', closeSidebar);

    $('#theme-btn').addEventListener('click', function () {
      state.theme = state.theme === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', state.theme);
      save('rf.theme', state.theme); updateThemeBtn();
    });
    $('#settings-btn').addEventListener('click', function (e) { e.stopPropagation(); toggleSettings(); });
    document.addEventListener('click', function (e) {
      if (!$('#settings-pop').hidden && !e.target.closest('#settings-pop') && !e.target.closest('#settings-btn')) toggleSettings(false);
      if (!$('#search-pop').hidden && !e.target.closest('#search')) $('#search-pop').hidden = true;
    });
    $('#presets').addEventListener('click', function (e) {
      var b = e.target.closest('[data-preset]'); if (!b) return;
      state.accel = b.dataset.preset || ''; $('#accel-input').value = state.accel; save('rf.accel', state.accel); updatePresets(); render();
    });
    $('#accel-input').addEventListener('change', function () {
      state.accel = this.value.trim(); save('rf.accel', state.accel); updatePresets(); render();
    });
    $('#mirror-seg').addEventListener('click', function (e) {
      var b = e.target.closest('[data-mirror]'); if (!b) return;
      state.mirror = b.dataset.mirror; save('rf.mirror', state.mirror); render();
    });
    $('#back-top').addEventListener('click', function (e) { e.preventDefault(); window.scrollTo({ top: 0, behavior: scrollBehavior() }); });

    // 主区域：页内平滑滚动 / 目录折叠 / 年份筛选 / README 相对链接
    $('#main').addEventListener('click', function (e) {
      var sc = e.target.closest('[data-scroll]');
      if (sc) {
        e.preventDefault();
        var target = document.getElementById(sc.dataset.scroll);
        if (target) target.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
        return;
      }
      var more = e.target.closest('.excerpt-more');   // 思想荟萃：展开 / 收起全文
      if (more) {
        var body = more.parentElement.querySelector('.excerpt-body');
        body.classList.toggle('clamp');
        more.textContent = body.classList.contains('clamp') ? '展开全文' : '收起';
        return;
      }
      var dir = e.target.closest('.dir');
      if (dir && !e.target.closest('a')) {
        var path = dir.dataset.dir, open = dir.classList.toggle('open');
        dir.setAttribute('aria-expanded', String(open));
        if (open) delete state.collapsed[path]; else state.collapsed[path] = true;
        return;
      }
      var chip = e.target.closest('[data-filter]');
      if (chip) { e.preventDefault(); state.filter = chip.dataset.filter; render(); return; }
      var link = e.target.closest('a[data-rf-path]');
      if (link) {
        e.preventDefault();
        var r = state.route.repo;
        if (r) window.open(resolvePath(r, link.dataset.rfPath), '_blank', 'noopener');
      }
    });
    $('#main').addEventListener('keydown', function (e) {
      if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('dir') && !e.target.closest('a')) { e.preventDefault(); e.target.click(); }
    });

    // 侧栏：展开 / 收起仓库
    $('#sidebar').addEventListener('click', function (e) {
      var b = e.target.closest('[data-toggle]'); if (!b) return;
      var id = b.dataset.toggle;
      if (state.open[id]) delete state.open[id]; else state.open[id] = true;
      renderSidebar();
    });

    // 搜索框
    var input = $('#search-input'), timer = null;
    input.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { renderSearchPop(input.value); }, 80); });
    input.addEventListener('focus', function () { if (input.value.trim()) renderSearchPop(input.value); });
    input.addEventListener('keydown', function (e) {
      var pop = $('#search-pop');
      if (e.key === 'Escape') { pop.hidden = true; input.blur(); return; }
      if (e.key === 'Enter') {
        e.preventDefault();
        if (!pop.hidden && state.hits[state.active]) { location.hash = hitHref(state.hits[state.active]); }
        else location.hash = '#/search?q=' + encodeURIComponent(input.value.trim());
        pop.hidden = true; input.blur(); return;
      }
      if (pop.hidden || !state.hits.length) return;
      var n = state.hits.length, next = state.active;
      if (e.key === 'ArrowDown') { e.preventDefault(); next = (state.active + 1) % n; }
      else if (e.key === 'ArrowUp') { e.preventDefault(); next = (state.active - 1 + n) % n; }
      else return;
      state.active = next;
      $$('.hit', pop).forEach(function (el, i) { el.classList.toggle('active', i === next); });
      var act = $('.hit.active', pop); if (act && act.scrollIntoView) act.scrollIntoView({ block: 'nearest' });
    });
    $('#search-pop').addEventListener('click', function (e) {
      var hit = e.target.closest('.hit'); if (!hit) return;
      e.preventDefault();
      var it = state.hits[$$('.hit', this).indexOf(hit)];
      location.hash = hitHref(it);
      this.hidden = true; input.blur();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { e.preventDefault(); input.focus(); input.select(); }
    });
  }

  /* ------------------------------------------------------------------ 启动 */
  function init() {
    $('#menu-btn').innerHTML = icon('menu'); $('#search-icon').innerHTML = icon('search');
    $('#settings-btn').textContent = '设置';
    $('#accel-input').value = state.accel;
    updateThemeBtn(); updatePresets();
    bind(); route();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
