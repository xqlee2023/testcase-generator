#!/usr/bin/env python3
"""Generate standalone HTML test report from test cases JSON."""

import json, sys
from pathlib import Path
from datetime import datetime


PRIORITY_COLORS = {
    'Smoke': '#dc3545', 'P0': '#dc3545', 'P1': '#fd7e14',
    'P2': '#0d6efd', 'P3': '#6c757d',
}
TYPE_COLORS = {
    'api_test': '#0d6efd', 'negative_test': '#fd7e14',
    'security_test': '#dc3545', 'performance_test': '#198754',
    'business_flow': '#6f42c1', '功能测试': '#0dcaf0',
    'ui_test': '#20c997',
}


def generate_report(test_cases, output_path, title='Test Report'):
    total = len(test_cases)
    types = {}
    priorities = {}
    modules = set()
    for tc in test_cases:
        t = tc.get('Type', tc.get('type', 'unknown'))
        p = tc.get('Priority', tc.get('priority', 'unknown'))
        m = tc.get('Module', tc.get('module', 'unknown'))
        types[t] = types.get(t, 0) + 1
        priorities[p] = priorities.get(p, 0) + 1
        modules.add(m)

    risk = 'Low'
    if total > 0:
        p0c = sum(priorities.get(k, 0) for k in ('P0', 'Smoke'))
        if total < 10 or p0c < 3:
            risk = 'High'
        elif total < 20 or p0c < 5:
            risk = 'Medium'

    rows = ''
    for idx, tc in enumerate(test_cases, 1):
        cid = tc.get('TestCaseID', tc.get('id', '')) or f'TC-{idx:04d}'
        mod = _e(tc.get('Module', ''))
        feat = _e(tc.get('Feature', ''))
        ttl = _e(tc.get('Title', ''))
        tt = tc.get('Type', '')
        pp = tc.get('Priority', '')
        tr = _e(tc.get('Trace', '')[:60])
        pre = _e(tc.get('Preconditions', '')[:100])
        td = _e(tc.get('TestData', '')[:100])
        st = _e(str(tc.get('Steps', ''))[:200])
        ex = _e(str(tc.get('ExpectedResult', ''))[:200])
        asrt = _e(str(tc.get('Assertions', ''))[:150])
        sts = _e(tc.get('Status', ''))
        pc = PRIORITY_COLORS.get(pp, '#6c757d')
        tc_ = TYPE_COLORS.get(tt, '#6c757d')

        rows += f'''<tr>
  <td>{_e(cid)}</td><td>{mod}</td><td>{feat}</td><td>{ttl}</td>
  <td><span class="b" style="background:{tc_}">{_e(tt)}</span></td>
  <td><span class="p" style="background:{pc}">{_e(pp)}</span></td>
  <td>{tr}</td><td class="d">{pre}</td><td class="d">{td}</td>
  <td class="d">{st}</td><td class="d">{ex}</td><td class="d">{asrt}</td>
  <td>{sts}</td></tr>'''

    ts = datetime.now().strftime('%Y-%m-%d %H:%M')
    stb = ''
    for t, c in sorted(types.items(), key=lambda x: -x[1]):
        pct = round(c / max(total,1) * 100, 1)
        cl = TYPE_COLORS.get(t, '#6c757d')
        stb += f'<div class="sbr"><span class="sl">{t}</span><div class="sbb"><div class="sbf" style="width:{pct}%;background:{cl}"></div></div><span class="sc">{c} ({pct}%)</span></div>'
    prb = ''
    for p in ('Smoke','P0','P1','P2','P3'):
        c = priorities.get(p, 0)
        pct = round(c / max(total,1) * 100, 1)
        cl = PRIORITY_COLORS.get(p, '#6c757d')
        prb += f'<div class="sbr"><span class="sl">{p}</span><div class="sbb"><div class="sbf" style="width:{pct}%;background:{cl}"></div></div><span class="sc">{c} ({pct}%)</span></div>'

    risk_cls = 'green' if risk == 'Low' else 'orange' if risk == 'Medium' else 'red'
    type_opts = ''.join(f'<option>{t}</option>' for t in sorted(types.keys()))
    pri_opts = ''.join(f'<option>{p}</option>' for p in ('Smoke','P0','P1','P2','P3') if priorities.get(p,0)>0)

    html = f'''<!DOCTYPE html><html lang="zh-CN"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_e(title)}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,sans-serif;background:#f5f7fa;color:#333;padding:20px}}
.c{{max-width:1400px;margin:0 auto;font-size:13px}}
h1{{font-size:22px;margin-bottom:16px;color:#1a1a2e}}
.dash{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:20px}}
.cd{{background:#fff;border-radius:8px;padding:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.cd h3{{font-size:12px;color:#888;margin-bottom:6px}}
.cd .n{{font-size:26px;font-weight:700}}
.green{{color:#198754}}.orange{{color:#fd7e14}}.red{{color:#dc3545}}.blue{{color:#0d6efd}}
.charts{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:20px}}
.cc{{background:#fff;border-radius:8px;padding:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.cc h3{{font-size:13px;margin-bottom:10px;color:#555}}
.sbr{{display:flex;align-items:center;gap:8px;margin-bottom:5px}}
.sl{{width:90px;font-size:11px;text-align:right;flex-shrink:0}}
.sbb{{flex:1;height:16px;background:#eee;border-radius:4px;overflow:hidden}}
.sbf{{height:100%;border-radius:4px;transition:width .5s}}
.sc{{width:70px;font-size:11px;color:#888;flex-shrink:0}}
.tw{{overflow-x:auto;background:#fff;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
table{{width:100%;border-collapse:collapse;font-size:11px}}
th{{background:#1a1a2e;color:#fff;padding:8px 6px;text-align:left;white-space:nowrap;position:sticky;top:0}}
td{{padding:6px;border-bottom:1px solid #eee;vertical-align:top}}
tr:hover{{background:#f8f9fa}}
.b{{display:inline-block;padding:1px 5px;border-radius:3px;font-size:10px;color:#fff;white-space:nowrap}}
.p{{display:inline-block;padding:1px 6px;border-radius:3px;font-size:10px;color:#fff;font-weight:600}}
.d{{max-width:180px;overflow:hidden;text-overflow:ellipsis;white-space:pre-wrap;word-break:break-all;font-size:10px}}
.fb{{margin-bottom:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}}
.fb input,.fb select{{padding:5px 8px;border:1px solid #ddd;border-radius:4px;font-size:11px}}
.fb input{{flex:1;min-width:150px}}
@media(max-width:768px){{.charts{{grid-template-columns:1fr}}}}
</style></head><body>
<div class="c">
<h1>{_e(title)}</h1>
<div class="dash">
  <div class="cd"><h3>Total Cases</h3><div class="n blue">{total}</div></div>
  <div class="cd"><h3>Modules</h3><div class="n blue">{len(modules)}</div></div>
  <div class="cd"><h3>Risk Level</h3><div class="n {risk_cls}">{risk}</div></div>
  <div class="cd"><h3>Generated</h3><div class="n" style="font-size:13px;font-weight:400">{ts}</div></div>
</div>
<div class="charts">
  <div class="cc"><h3>Coverage by Type</h3>{stb}</div>
  <div class="cc"><h3>Coverage by Priority</h3>{prb}</div>
</div>
<div class="fb">
  <input type="text" id="s" placeholder="Search..." oninput="f()">
  <select id="tf" onchange="f()"><option value="">All Types</option>{type_opts}</select>
  <select id="pf" onchange="f()"><option value="">All Priorities</option>{pri_opts}</select>
  <span style="font-size:11px;color:#888">{total} cases</span>
</div>
<div class="tw">
<table id="t"><thead><tr>
  <th>ID</th><th>Module</th><th>Feature</th><th>Title</th><th>Type</th><th>Priority</th>
  <th>Trace</th><th>Preconditions</th><th>TestData</th><th>Steps</th><th>Expected</th><th>Assertions</th><th>Status</th>
</tr></thead><tbody>{rows}</tbody></table></div></div>
<script>
function f(){{
  var q=document.getElementById('s').value.toLowerCase();
  var t=document.getElementById('tf').value;
  var p=document.getElementById('pf').value;
  var rs=document.querySelectorAll('#t tbody tr');
  for(var i=0;i<rs.length;i++){{
    var tx=rs[i].textContent.toLowerCase();
    var tp=rs[i].cells[4].textContent.trim();
    var pr=rs[i].cells[5].textContent.trim();
    rs[i].style.display=(!q||tx.includes(q))&&(!t||tp===t)&&(!p||pr===p)?'':'none';
  }}
}}
</script></body></html>'''

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'[OK] HTML report: {output_path}')
    print(f'     Total: {total}, Types: {len(types)}, Risk: {risk}')


def _e(text):
    if not text: return '-'
    text = str(text)
    return text.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;').replace('\n','<br>')


def main():
    if len(sys.argv) < 3:
        print('Usage: to_html.py <input_json> <output_html> [--title NAME]')
        sys.exit(1)
    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        test_cases = json.load(f)
    title = 'Test Report'
    if '--title' in sys.argv:
        idx = sys.argv.index('--title')
        if idx + 1 < len(sys.argv):
            title = sys.argv[idx + 1]
    generate_report(test_cases, sys.argv[2], title)


if __name__ == '__main__':
    main()
