# -*- coding: utf-8 -*-
"""run_bench.py —— 三组盲测跑数（同一底模、同一套题、只换记忆给法）

用法：
  python -X utf8 run_bench.py --n 20 --out results_v1.json      # 小规模 smoke（200 题×3 组）
  python -X utf8 run_bench.py --n 100 --out results_full.json
"""
import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import llm
import arms


def norm(s):
    return re.sub(r'[\s，。！？、,.!?:：；;「」“”"\'（）()]', '', s or '').lower()


def grade(answer, golds):
    na = norm(answer)
    if not na:
        return False
    return any(norm(g) in na for g in golds)


def one(args):
    u, q, arm = args
    prompt = arms.ARMS[arm](u, q['q'])
    t0 = time.time()
    txt, meta = llm.chat('你是严格答题的助手。', prompt, max_tokens=400)
    dt = time.time() - t0
    return {'uid': u['uid'], 'q': q['q'], 'kind': q['kind'], 'arm': arm,
            'ans': txt[:200], 'ok': grade(txt, q['gold']), 'dt': round(dt, 2),
            'in': meta.get('in', 0), 'out': meta.get('out', 0), 'err': meta.get('err', '')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=20)
    ap.add_argument('--out', default='results_v1.json')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--arms', default='A,B,C')
    ap.add_argument('--data', default='bench_data.json')
    a = ap.parse_args()
    data = json.load(open(os.path.join(BASE, a.data), encoding='utf-8'))
    users = data['users'][:a.n]
    todo = []
    for u in users:
        for q in u['questions']:
            for arm in a.arms.split(','):
                todo.append((u, q, arm))
    print('跑 %d 题 × %d 组 = %d 次调用，workers=%d' % (sum(len(u['questions']) for u in users), len(a.arms.split(',')), len(todo), a.workers))
    t0 = time.time()
    res = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for i, r in enumerate(ex.map(one, todo)):
            res.append(r)
            if (i + 1) % 60 == 0:
                print('  %d/%d  %.0fs' % (i + 1, len(todo), time.time() - t0), flush=True)
    # 补跑：上游偶发「网络波动」话术会让某些行 err → 最多补 2 轮，补到没有 err 或轮数用完
    umap = {u['uid']: u for u in users}
    for rd in range(2):
        bad = [i for i, r in enumerate(res) if r['err']]
        if not bad:
            break
        print('  补跑第 %d 轮：%d 条 err' % (rd + 1, len(bad)), flush=True)
        qmap = {}
        for u in users:
            for q in u['questions']:
                qmap[(u['uid'], q['q'])] = q
        jobs = [(umap[res[i]['uid']], qmap[(res[i]['uid'], res[i]['q'])], res[i]['arm']) for i in bad]
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            for i, r2 in zip(bad, ex.map(one, jobs)):
                res[i] = r2
    out = os.path.join(BASE, a.out)
    json.dump({'meta': {'n_users': len(users), 'model': llm.MODEL, 'ts': time.strftime('%Y-%m-%d %H:%M:%S'),
                        'workers': a.workers}, 'rows': res},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 汇总
    print('\n=== 汇总 ===')
    for arm in a.arms.split(','):
        rs = [r for r in res if r['arm'] == arm and not r['err']]
        errs = sum(1 for r in res if r['arm'] == arm and r['err'])
        n = len(rs)
        if not n:
            continue
        acc = sum(1 for r in rs if r['ok']) / n
        byk = {}
        for k in ('direct', 'paraphrase', 'update', 'absent'):
            kk = [r for r in rs if r['kind'] == k]
            if kk:
                byk[k] = '%d/%d %.0f%%' % (sum(1 for r in kk if r['ok']), len(kk), 100 * sum(1 for r in kk if r['ok']) / len(kk))
        print('  %s 总 %d/%d = %.1f%% | 平均 %.1fs | in %.0f out %.0f | err %d' % (
            arm, sum(1 for r in rs if r['ok']), n, acc * 100, sum(r['dt'] for r in rs) / n,
            sum(r['in'] for r in rs) / n, sum(r['out'] for r in rs) / n, errs))
        print('    分项:', byk)
    print('→', out, ' %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
