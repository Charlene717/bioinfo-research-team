# -*- coding: utf-8 -*-
"""把 shell.html + charts.js + views.js + data.json 組成單一個 index.html。

用法：
    python3 build.py [輸出檔名]

成品是一個檔，離線可開、可直接寄出去。
不要去改組好的那個 HTML——下次重建就蓋掉了。
"""
import io, os, sys

out = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
here = os.path.dirname(os.path.abspath(__file__))
read = lambda n: io.open(os.path.join(here, n), encoding='utf-8').read()

tpl = read('shell.html')
for mark, fname in (('/*__CHARTS__*/', 'charts.js'),
                    ('/*__VIEWS__*/',  'views.js'),
                    ('/*__DATA__*/',   'data.json')):
    assert mark in tpl, 'shell.html 少了置換標記 %s' % mark
    tpl = tpl.replace(mark, read(fname))

io.open(out, 'w', encoding='utf-8').write(tpl)
print('%s：%.2f MB' % (out, len(tpl.encode('utf-8')) / 1048576))
