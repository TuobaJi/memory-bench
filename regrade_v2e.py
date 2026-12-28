# -*- coding: utf-8 -*-
"""regrade_v2e.py —— 评分口径敏感性：严格子串 vs 允许小间隔子序列（爬山 vs 爬三次山）"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(BASE, 'results_v2e_n20.json'), encoding='utf-8'))


def norm(s):
    return re.sub(r'[\s，。！？、,.!?:：；;「」“”"\'（）()]', '', s or '').lower()


def subseq_ok(ans, gold, maxgap=2):
    a, g = norm(ans), norm(gold)
    if g in a:
        return True
    # 贪心子序列 + 每段间隔 <= maxgap
    pos = 0
    for ch in g:
        i = a.find(ch, pos)
        if i < 0:
            return False
        if i - pos > maxgap and pos > 0:
            return False
        pos = i + 1
    return True


# 需要 gold 才能宽松判 → 从 bench_data_v2.json 取 gold
bd = json.load(open(os.path.join(BASE, 'bench_data_v2.json'), encoding='utf-8'))
gq = {}
for u in bd['users']:
    for q in u['questions']:
        gq[(u['uid'], q['q'])] = q['gold']

for arm in ('A', 'C'):
    rs = [r for r in d['rows'] if r['arm'] == arm]
    strict = sum(1 for r in rs if r['ok'])
    loose = 0
    for r in rs:
        g = gq.get((r['uid'], r['q']), [])
        if r['ok'] or any(subseq_ok(r['ans'], x) for x in g):
            loose += 1
    print('%s 严格 %d/%d = %.1f%% | 宽松 %d/%d = %.1f%%' % (arm, strict, len(rs), 100 * strict / len(rs), loose, len(rs), 100 * loose / len(rs)))
