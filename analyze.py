# -*- coding: utf-8 -*-
"""analyze.py —— 读 run_bench 的结果 json，出：分组成绩 + 分项 + token 中位数 + 配对 bootstrap CI

用法：python -X utf8 analyze.py results_v2_n20.json
"""
import json
import os
import random
import statistics
import sys

BASE = os.path.dirname(os.path.abspath(__file__))


def main(fn):
    d = json.load(open(os.path.join(BASE, fn), encoding='utf-8'))
    rows = d['rows']
    arms = sorted(set(r['arm'] for r in rows))
    # 配对表
    key = {}
    for r in rows:
        key.setdefault((r['uid'], r['q']), {})[r['arm']] = r
    keys = [k for k, v in key.items() if all(a in v for a in arms)]

    def wl(k, arm):
        return 1 if k[arm]['ok'] else 0

    print('== %s | %s | n_users=%s | 配对题 %d ==' % (fn, d['meta'].get('model'), d['meta'].get('n_users'), len(keys)))
    for a in arms:
        rs = [r for r in rows if r['arm'] == a and not r['err']]
        acc = sum(1 for r in rs if r['ok']) / max(1, len(rs))
        byk = {}
        for k in ('direct', 'paraphrase', 'update', 'absent'):
            kk = [r for r in rs if r['kind'] == k]
            if kk:
                byk[k] = '%d/%d %.0f%%' % (sum(1 for r in kk if r['ok']), len(kk), 100 * sum(1 for r in kk if r['ok']) / len(kk))
        print('%s 总 %.1f%% (%d/%d) | 分项 %s' % (a, acc * 100, sum(1 for r in rs if r['ok']), len(rs), byk))
        print('   in_tok 中位 %.0f | out 中位 %.0f | 延迟中位 %.1fs | err %d' % (
            statistics.median([r['in'] for r in rs]), statistics.median([r['out'] for r in rs]),
            statistics.median([r['dt'] for r in rs]), sum(1 for r in rows if r['arm'] == a and r['err'])))
    # 配对差 + bootstrap CI
    print('-- 配对差（bootstrap 2000 次，95% CI） --')
    random.seed(1)
    for i in range(len(arms)):
        for j in range(i + 1, len(arms)):
            a, b = arms[i], arms[j]
            diffs = [wl(key[k], a) - wl(key[k], b) for k in keys]
            mean = sum(diffs) / len(diffs)
            bs = sorted(sum(random.choice(diffs) for _ in diffs) / len(diffs) for _ in range(2000))
            lo, hi = bs[int(0.025 * 2000)], bs[int(0.975 * 2000) - 1]
            print('  %s - %s = %+.3f  95%%CI [%+.3f, %+.3f]%s' % (
                a, b, mean, lo, hi, '  *显著' if lo > 0 or hi < 0 else ''))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'results_v2_n20.json')
