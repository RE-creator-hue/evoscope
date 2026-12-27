"""将分析快照渲染为一份可直接在浏览器内打开的离线报告。"""

import json


def render(data: dict) -> str:
    """按输入顺序展示各项目的版本，不请求服务器或第三方脚本。"""
    # 仓库名、目录名等均可能含有 HTML 特殊字符，避免提前结束 script 元素。
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    return _PAGE.replace("@@SNAPSHOTS@@", payload)


_PAGE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy"
 content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
<title>EvoScope · Python 函数复杂度演化</title>
<style>
:root{--ink:#162e40;--muted:#546979;--teal:#006f65;--line:#dce4e7;--coral:#ad491f;--paper:#f3f6f7}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--paper);font:14px/1.5 "Segoe UI","Microsoft YaHei",sans-serif;
 font-variant-numeric:tabular-nums}
[hidden]{display:none!important}
button,input,select{font:inherit;color:inherit;border:1px solid #c9d5da;border-radius:6px;
 height:36px;padding:0 11px;background:#fff;max-width:100%;min-width:0}
select,button{cursor:pointer}
button:hover:enabled,select:hover:enabled{border-color:var(--teal);color:var(--teal)}
button:disabled,select:disabled{opacity:.6;cursor:default}
:focus-visible{outline:3px solid #e59435;outline-offset:2px}
h1,h2,p,dl,dd{margin:0}
h1{font-size:16px;font-weight:500;letter-spacing:.03em}
h2{font-size:17px}
small,.sub{font-size:13px;color:var(--muted);font-weight:400}
.wrap{width:min(1176px,93%);margin:auto}
.row,.brand,.controls,.tools{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.row{justify-content:space-between}
header{background:#132f40;color:white}
header>.wrap{min-height:76px;padding:16px 0}
.brand{gap:9px}
.brand strong{font-size:24px;letter-spacing:-.6px}
.brand h1{border-left:1px solid #496272;padding-left:17px;margin-left:9px}
.controls label{display:flex;gap:9px;align-items:center;color:#d0dfe7;font-size:13px}
.controls select{font-size:15px;font-weight:600;color:#173446;min-width:119px;max-width:23vw}
main{padding:24px 0 38px}
section{background:white;border:1px solid var(--line);border-radius:12px;overflow:hidden}
#overview{display:grid;grid-template-columns:31% 1fr}
.summary,.chart{padding:24px 28px}
.summary{border-right:1px solid var(--line)}
.summary .row{gap:5px}
#ratio{font-size:49px;line-height:1.2;font-weight:650;color:var(--teal);letter-spacing:-1.6px;
 margin:10px 0 5px}
#delta{font-size:13px;color:var(--muted);overflow-wrap:anywhere}
.up{color:var(--coral)!important}
.down{color:var(--teal)!important}
dl{display:grid;grid-template-columns:1fr 1fr;border-top:1px solid var(--line);margin-top:17px;
 padding-top:14px;gap:9px 16px}
dt{color:var(--muted);font-size:13px}
dd{font-size:21px;font-weight:650}
.chart{min-width:0}
#chartScroll{overflow:auto;margin-top:10px;padding:0 3px}
#plot{height:220px;position:relative;margin-left:40px;font-size:13px}
.gridline{position:absolute;width:100%;border-top:1px dashed var(--line)}
.gridline span{position:absolute;right:calc(100% + 8px);transform:translateY(-50%);color:var(--muted);font-size:12px}
.curve{position:absolute;width:100%;left:0;overflow:visible;pointer-events:none}
.point{position:absolute;top:3px;bottom:6px;height:auto;display:flex;align-items:center;
 justify-content:center;background:none;border:0;color:var(--muted);padding:0;border-radius:5px}
.point:hover,.point[aria-pressed=true]{background:#0b89750c;color:var(--teal);font-weight:650}
.value,.marker,.tick{position:absolute;transform:translateY(-50%)}
.value{font-size:14px;font-weight:650;color:var(--ink);text-shadow:-2px 0 white,2px 0 white}
.point[aria-pressed=true] .value{color:var(--teal)}
.marker{border:2px solid var(--teal);border-radius:50%;width:11px;height:11px;background:white}
.point[aria-pressed=true] .marker,.point:hover .marker{background:var(--teal);outline:4px solid #118a7429}
.tick{top:calc(100% - 16px);max-width:95%;padding:2px 6px;overflow:hidden;text-overflow:ellipsis;
 white-space:nowrap;border-radius:4px}
.point[aria-pressed=true] .tick{background:var(--teal);color:white}
.histogram{margin-top:14px}
.bin{display:grid;grid-template-columns:66px minmax(0,1fr) 100px;align-items:center;gap:10px;
 min-height:41px;text-align:right}
.bar{display:block;background:#ebf1f2;height:11px;border-radius:3px;overflow:hidden}
.bar i{display:block;height:100%;background:#168579;border-radius:3px}
#details{margin-top:20px}
.toolbar{padding:18px 25px}
.toolbar h2{display:flex;gap:13px;align-items:center}
.tools{gap:9px}
input{width:244px}
input::placeholder{color:#697c88}
.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;text-align:right;white-space:nowrap;font-size:14px}
th,td{padding:10px 16px;border-top:1px solid #e5ebee}
th{color:var(--muted);background:#f6f8f9;font-size:13px;font-weight:500}
th:first-child,td:first-child{padding-left:25px;text-align:left;width:40%;white-space:normal;
 min-width:230px;overflow-wrap:anywhere}
th:nth-child(2),td:nth-child(2){width:20%;min-width:152px}
th:last-child,td:last-child{padding-right:25px}
tbody tr:hover{background:#f6fbfa}
code{font:600 14px/1.55 Consolas,"Courier New",monospace}
td small{display:block;line-height:1.55;font-size:12px}
.disclose{height:auto;white-space:normal;text-align:left;overflow-wrap:anywhere;border:0;
 background:none;padding:0 0 0 17px;position:relative}
.disclose:before{content:"";border:solid var(--muted);border-width:0 1.5px 1.5px 0;
 width:5px;height:5px;position:absolute;left:2px;top:7px;transform:rotate(-45deg)}
.disclose[aria-expanded=true]:before{transform:rotate(45deg)}
.disclose[aria-expanded=true]{color:var(--teal)}
.disclose+small{padding-left:17px}
.breakdown{background:#f4faf9;color:#284f53;font-size:13px}
.breakdown strong{margin-right:10px}
.breakdown span{display:inline-block;padding:4px 8px}
.extra{display:none}
.score{display:flex;align-items:center;justify-content:flex-end;gap:11px;font-weight:650}
.score .bar{height:7px;width:68%;min-width:44px}
.score span:last-child{min-width:3ch}
.score.low i{background:#9aafb8}
.pagination{padding:14px 24px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
.pagination button{height:31px}
#note{padding:12px 2px 0}
#warning{padding:10px 15px;margin-bottom:14px;background:#fff1df;border:1px solid #efd2b1;
 color:#7b4112;border-radius:7px}
.empty{padding:52px 12px;text-align:center;color:var(--muted)}
@media(max-width:960px){
 #overview{grid-template-columns:35% 1fr}
 .summary,.chart,.toolbar{padding:18px}
 .tools{width:100%}
 input{flex:1 1 165px}
 .controls{gap:10px}
 .controls select{min-width:97px}
 .brand h1{border:0;margin:0;padding:0;width:100%;font-size:14px}
}
@media(max-width:720px){
 .wrap{width:94%}
 header>.wrap{padding:12px 4px 15px}
 .brand h1{width:auto}
 .brand strong{font-size:21px}
 .controls{width:100%;display:grid;grid-template-columns:1fr 1fr}
 .controls label{min-width:0;gap:6px;white-space:nowrap}
 .controls select{flex:1;max-width:100%;min-width:0;padding:0 5px}
 main{padding-top:14px}
 #overview{display:block}
 .summary{border-right:0;border-bottom:1px solid var(--line)}
 .summary,.chart,.toolbar,.pagination{padding:15px}
 #plot{margin-left:32px}
 .value,.tick,.gridline span{font-size:11px}
 .tick{padding:3px}
 #ratio{font-size:39px}
 dl{grid-template-columns:repeat(4,1fr);gap:6px}
 dt{font-size:12px}
 dd{font-size:19px}
 input{flex-basis:100%}
 .tools{gap:7px}
 .tools select{padding:0 4px;flex:1}
 .tools button{padding:0 7px}
 th,td{padding:9px}
 th:first-child,td:first-child{min-width:0;width:auto;padding-left:12px}
 th:nth-child(2),td:nth-child(2){min-width:58px}
 th:nth-child(n+4),td:nth-child(n+4){display:none}
 th:nth-child(3),td:nth-child(3){width:68px;padding-right:12px}
 .extra{display:block}
 .score .bar{display:none}
 code{font-size:13px}
 .bin{grid-template-columns:52px 1fr 84px;font-size:13px}
}
@media print{
 *{print-color-adjust:exact}
 body{background:white}
 .wrap{width:100%}
 .tools,.pagination button{display:none}
 tr,#overview{break-inside:avoid}
}
</style>
</head>
<body>
<header>
 <div class="wrap row">
  <div class="brand">
   <svg viewBox="0 0 34 34" width="32" height="32" aria-hidden="true">
    <path fill="none" stroke="#64d5c0" stroke-width="3" d="M6 26V8m0 16c0-13 20-1 20-16"/>
    <g stroke="#74e4ce" stroke-width="3" fill="#132f40">
     <circle cx="6" cy="7" r="4"/><circle cx="6" cy="27" r="4"/><circle cx="26" cy="7" r="4"/>
    </g>
   </svg>
   <strong>EvoScope</strong><h1>Python 函数复杂度演化</h1>
  </div>
  <div class="controls" id="controls">
   <label>项目<select id="project"></select></label>
   <label>版本<select id="version"></select></label>
  </div>
 </div>
</header>
<main class="wrap">
 <noscript>请在浏览器中启用 JavaScript，以查看这份离线报告。</noscript>
 <p id="noData" class="empty" hidden>没有可用的版本快照。</p>
 <div id="report" hidden>
  <p id="warning" hidden></p>
  <section id="overview">
   <div class="summary" aria-live="polite">
    <div class="row"><h2>高复杂度函数占比</h2><small id="criterion"></small></div>
    <div id="ratio"></div><p id="delta"></p>
    <dl>
     <div><dt>源文件</dt><dd id="files"></dd></div>
     <div><dt>函数总数</dt><dd id="count"></dd></div>
     <div><dt>高复杂度</dt><dd id="high"></dd></div>
     <div><dt>最高复杂度</dt><dd id="max"></dd></div>
    </dl>
   </div>
   <div class="chart">
    <div class="row"><h2 id="plotTitle"></h2><small id="hint"></small></div>
    <div id="chartScroll"></div>
   </div>
  </section>
  <section id="details">
   <div class="row toolbar">
    <h2>函数明细<small id="matches" aria-live="polite"></small></h2>
    <div class="tools">
     <input type="search" id="search" placeholder="搜索函数名或文件路径" aria-label="搜索函数名或文件路径">
     <select id="filter" aria-label="筛选条件">
      <option value="all">全部函数</option><option value="high">高复杂度</option>
      <option value="up">复杂度上升</option><option value="down">复杂度下降</option>
      <option value="unmatched">上版无匹配</option><option value="method">仅方法</option>
      <option value="async">仅异步函数</option><option value="nodoc">无文档字符串</option>
     </select>
     <select id="sort" aria-label="排序方式">
      <option value="complexity">复杂度降序</option><option value="change">增量降序</option>
      <option value="span">跨度降序</option><option value="params">参数量降序</option>
      <option value="name">名称升序</option>
     </select>
     <button id="reset">重置</button>
    </div>
   </div>
   <div class="scroll">
    <table aria-label="函数与类方法指标">
     <thead><tr>
      <th>名称与源码位置</th><th>复杂度</th><th>较上版</th>
      <th>跨度（行）</th><th>参数量</th><th>文档字符串</th>
     </tr></thead>
     <tbody id="rows"></tbody>
    </table>
   </div>
   <p id="nothing" class="empty" hidden></p>
   <div class="row pagination">
    <span id="range"></span>
    <div class="row"><button id="prev">上一页</button><span id="pages"></span><button id="next">下一页</button></div>
   </div>
  </section>
  <p id="note" class="sub">函数总数含类方法。较上版为当前复杂度减去上一采样版本中相同路径、限定名及重名序号的复杂度。无匹配可能源于新增、改名或移动。跨度从定义行算到末行，含首尾。</p>
 </div>
</main>
<script id="data" type="application/json">@@SNAPSHOTS@@</script>
<script>
'use strict';
const $ = id => document.getElementById(id);
const {threshold, snapshots} = JSON.parse($('data').textContent);
const projects = new Map();
const pageSize = 12;
let series, current, previous, matching, page;

function add(parent, tag, text, css) {
  const item = document.createElement(tag);
  if (text != null) item.textContent = text;
  if (css) item.className = css;
  parent.append(item);
  return item;
}

// 保留输入中的版本顺序。空样本的占比没有定义，不用零填补。
for (const s of snapshots) {
  if (!projects.has(s.project)) projects.set(s.project, []);
  const n = s.functions.length;
  const high = s.functions.filter(f => f.complexity >= threshold).length;
  const max = s.functions.reduce((m, f) => Math.max(m, f.complexity), 0);
  projects.get(s.project).push({...s, n, high, max, pct:n ? 100 * high / n : null});
}

const percent = value => value === null ? '—' : value.toFixed(2) + '%';
const signClass = x => x > 0 ? 'up' : x < 0 ? 'down' : '';
const signed = x => x > 0 ? '+' + x : String(x);

function chooseProject() {
  series = projects.get($('project').value);
  $('version').replaceChildren();
  series.forEach((s, i) => $('version').add(new Option(s.version, i)));
  $('version').disabled = series.length === 1;
  resetFilters();
  chooseVersion(series.length - 1);
}

function chooseVersion(index) {
  $('version').selectedIndex = index;
  current = series[index];
  const before = series[index - 1];
  previous = before ? new Map(before.functions.map(f => [f.id, f.complexity])) : null;
  $('ratio').textContent = percent(current.pct);
  $('criterion').textContent = '复杂度 ≥ ' + threshold;
  $('files').textContent = current.files;
  $('count').textContent = current.n;
  $('high').textContent = current.high;
  $('max').textContent = current.max || '—';
  $('delta').className = '';
  if (before && before.pct !== null && current.pct !== null) {
    const change = current.pct - before.pct;
    $('delta').textContent = '较 ' + before.version + ' ' +
      (change > 0 ? '+' : '') + change.toFixed(2) + ' 个百分点';
    $('delta').className = signClass(change);
  } else {
    $('delta').textContent = !current.n ? '当前版本未提取到函数' :
      before ? '上一采样版本没有函数' : '首个采样版本，作为比较基准';
  }
  $('warning').hidden = !current.errors.length;
  $('warning').textContent = '此版本有 ' + current.errors.length + ' 条扫描错误，统计仅涵盖成功解析的函数。';
  for (const opt of document.querySelectorAll('#filter option, #sort option')) {
    opt.disabled = !previous && ['up','down','unmatched','change'].includes(opt.value);
    if (opt.disabled && opt.selected) opt.parentElement.selectedIndex = 0;
  }
  if (series.length === 1) drawHistogram();
  else drawTrend(index);
  filterRows();
}

// 折线的横轴按采样顺序等距排列，空版本断线，纵轴从 0 开始。
function drawTrend(index) {
  $('plotTitle').textContent = '各版本高复杂度函数占比';
  $('hint').textContent = '点击版本查看明细';
  const scroll = $('chartScroll');
  scroll.replaceChildren();
  const plot = add(scroll, 'div');
  plot.id = 'plot';
  const n = series.length;
  plot.style.minWidth = (n * 54) + 'px';
  const peak = series.reduce((m, s) => Math.max(m, s.pct || 0), 0);
  const step = [0.25,0.5,1,2,2.5,3,4,5,8,10,15,20,25].find(v => 4*v >= peak);
  const top = 36, height = 135;
  for (let i=0; i<=4; i++) {
    const grid = add(plot, 'div', null, 'gridline');
    grid.style.top = (top + height * (1-i/4)) + 'px';
    add(grid,'span', i * step + '%');
  }
  const svgNS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNS, 'svg');
  svg.setAttribute('viewBox', '0 0 ' + n + ' ' + height);
  svg.setAttribute('preserveAspectRatio', 'none');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('class', 'curve');
  svg.style.top = top + 'px';
  svg.style.height = height + 'px';
  plot.append(svg);
  let last = null;
  series.forEach((s, i) => {
    const y = s.pct === null ? null : height * (1-s.pct/(4*step));
    if (last !== null && y !== null) {
      const line = document.createElementNS(svgNS, 'line');
      line.setAttribute('x1', i - .5); line.setAttribute('x2', i + .5);
      line.setAttribute('y1', last); line.setAttribute('y2', y);
      line.setAttribute('stroke','#168579'); line.setAttribute('stroke-width','2.5');
      line.setAttribute('vector-effect','non-scaling-stroke');
      svg.append(line);
    }
    last = y;
    const button = add(plot, 'button', null, 'point');
    button.style.width = (100/n) + '%';
    button.style.left = (100*i/n) + '%';
    button.setAttribute('aria-pressed', String(index === i));
    button.title = s.version + '　高复杂度 ' + s.high + ' / ' + s.n + '　' + percent(s.pct);
    button.onclick = () => {
      chooseVersion(i);
      scroll.querySelector('[aria-pressed=true]').focus({preventScroll:true});
    };
    add(button,'span',s.version,'tick');
    add(button,'span',percent(s.pct),'value').style.top = (top + y - 26) + 'px';
    if (y !== null) add(button,'span',null,'marker').style.top = (top + y - 3) + 'px';
  });
  scroll.scrollLeft = (index + .5) * plot.clientWidth/n - scroll.clientWidth/2 + 40;
}

function drawHistogram() {
  $('plotTitle').textContent = '复杂度分布';
  $('hint').textContent = '函数数与占比';
  const scroll = $('chartScroll');
  scroll.replaceChildren();
  if (!current.n) {
    add(scroll,'p','没有可统计的函数','empty');
    return;
  }
  const plot = add(scroll,'div',null,'histogram');
  let start = 1;
  for (const end of [1, 3, 6, 9, Infinity]) {
    const count = current.functions.filter(f => f.complexity >= start && f.complexity <= end).length;
    const label = end === Infinity ? '≥ ' + start : (start === end ? start : start + '–' + end);
    const bin = add(plot,'div',null,'bin');
    add(bin,'span',label);
    add(add(bin,'span',null,'bar'),'i').style.width = (100*count/current.n) + '%';
    add(bin,'span',count + '  (' + (100*count/current.n).toFixed(1) + '%)');
    start = end + 1;
  }
}

function difference(f) {
  return previous && previous.has(f.id) ? f.complexity - previous.get(f.id) : null;
}

function filterRows() {
  const query = $('search').value.trim().toLowerCase();
  const matches = {
    all: () => true, high: f => f.complexity >= threshold,
    up: f => difference(f) > 0, down: f => difference(f) < 0,
    unmatched: f => difference(f) === null, method: f => f.kind === 'method',
    async: f => f.is_async, nodoc: f => !f.has_docstring
  }[$('filter').value];
  matching = current.functions.filter(f => f.id.toLowerCase().includes(query) && matches(f));
  const by = $('sort').value;
  matching.sort((a, b) => {
    let order = 0;
    if (by === 'name') order = a.qualname.localeCompare(b.qualname);
    else if (by === 'change') order = (difference(b) ?? -Infinity) - (difference(a) ?? -Infinity);
    else order = b[by] - a[by];
    return order || a.id.localeCompare(b.id);
  });
  page = 0;
  drawRows();
}

// 按需展开明细，解释复杂度的六类判定点，兼容没有分项数据的快照。
function toggleDetails(button, row, f) {
  if (button.getAttribute('aria-expanded') === 'true') {
    row.nextElementSibling.remove();
    button.setAttribute('aria-expanded','false');
    return;
  }
  button.setAttribute('aria-expanded','true');
  const details = document.createElement('tr');
  row.after(details);
  const cell = add(details,'td',null,'breakdown');
  cell.colSpan = 6;
  add(cell, 'div', '跨度 ' + f.span + ' 行　参数 ' + f.params + '　' +
      (f.has_docstring ? '有' : '无') + '文档字符串', 'extra');
  const names = {branch:'分支', loop:'循环', handler:'异常处理', boolean:'布尔连接',
                 comprehension:'推导式', case:'模式匹配'};
  if (Object.keys(names).every(key => Number.isInteger(f[key]))) {
    add(cell,'strong','复杂度 ' + f.complexity + ' = 1');
    for (const [key, label] of Object.entries(names)) {
      add(cell,'span','+ ' + label + ' ' + f[key]);
    }
  } else {
    add(cell,'span','此快照没有保存分项计数。');
  }
}

function drawRows() {
  const n = matching.length, start = page * pageSize, end = Math.min(n, start + pageSize);
  $('rows').replaceChildren();
  $('matches').textContent = n + ' / ' + current.n;
  $('nothing').hidden = n > 0;
  $('nothing').textContent = current.n ? '没有符合条件的函数，请修改筛选条件。' : '此版本没有函数。';
  $('range').textContent = n ? '第 ' + (start + 1) + '–' + end + ' 条，共 ' + n + ' 条' : '共 0 条';
  $('pages').textContent = n ? (page + 1) + ' / ' + Math.ceil(n/pageSize) : '—';
  $('prev').disabled = page === 0;
  $('next').disabled = end >= n;
  for (const f of matching.slice(start, end)) {
    const row = add($('rows'), 'tr');
    const name = add(row,'td');
    const button = add(name,'button',null,'disclose');
    button.setAttribute('aria-expanded','false');
    button.title = '查看复杂度分项';
    button.onclick = () => toggleDetails(button,row,f);
    add(button, 'code', f.qualname);
    add(name, 'small', f.path + ':' + f.lineno + '–' + f.end_lineno + (f.is_async ? '　异步' : ''));
    const score = add(add(row,'td'),'div',null,f.complexity >= threshold ? 'score' : 'score low');
    add(add(score,'span',null,'bar'),'i').style.width = (100*f.complexity/current.max) + '%';
    add(score,'span',f.complexity);
    const d = difference(f);
    add(row,'td',previous ? (d === null ? '无匹配' : signed(d)) : '—',signClass(d));
    add(row,'td',f.span);
    add(row,'td',f.params);
    add(row,'td',f.has_docstring ? '有' : '无');
  }
}

function resetFilters() {
  $('search').value = '';
  $('filter').selectedIndex = $('sort').selectedIndex = 0;
}

if (projects.size) {
  $('report').hidden = false;
  for (const name of projects.keys()) $('project').add(new Option(name,name));
  $('project').disabled = projects.size === 1;
  $('project').onchange = chooseProject;
  $('version').onchange = () => chooseVersion($('version').selectedIndex);
  $('filter').onchange = $('sort').onchange = $('search').oninput = filterRows;
  $('reset').onclick = () => { resetFilters(); filterRows(); };
  $('prev').onclick = () => { page--; drawRows(); };
  $('next').onclick = () => { page++; drawRows(); };
  chooseProject();
} else {
  $('controls').hidden = true;
  $('noData').hidden = false;
}
</script>
</body>
</html>
"""
