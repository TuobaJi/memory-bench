# -*- coding: utf-8 -*-
"""llm.py —— 统一的模型调用层（openai 兼容 /chat/completions，任何供应商都能换）

配置（二选一，别把 key 提交进仓库）：
  export BENCH_API_KEY=sk-...
  export BENCH_BASE_URL=https://.../v1/chat/completions
  export BENCH_MODEL=deepseek-flash
或在同目录放 .linglu_key 文件（一行 key）。
"""
import json
import os
import time
import urllib.request
import urllib.error

BASE = os.path.dirname(os.path.abspath(__file__))


def _key():
    k = os.environ.get('BENCH_API_KEY', '')
    if not k:
        for fn in ('.linglu_key', '.key'):
            p = os.path.join(BASE, fn)
            if os.path.exists(p):
                k = open(p, encoding='utf-8').read().strip()
                break
    return k


KEY = _key()
URL = os.environ.get('BENCH_BASE_URL', 'https://linglulink.com/v1/chat/completions')
MODEL = os.environ.get('BENCH_MODEL', 'deepseek-flash')


def chat(system, user, model=None, temperature=0.2, max_tokens=80, timeout=90, retries=4):
    """返回 (text, meta)。上游偶发 200 但内容是平台报错话术 → 当失败重试。"""
    body = {'model': model or MODEL, 'temperature': temperature, 'max_tokens': max_tokens,
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    BAD = ('请求参数有误', '请检查后重试', 'rate limit', 'Rate limit', 'too many', '服务器繁忙',
           '刚才网络短暂波动', '请直接说一声', '重发刚才')
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST',
                                         headers={'Content-Type': 'application/json',
                                                  'Authorization': 'Bearer ' + KEY})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                j = json.loads(r.read().decode('utf-8'))
            ms = (j.get('choices') or [{}])[0].get('message') or {}
            txt = (ms.get('content') or '').strip()
            if any(b in txt for b in BAD) or not txt:
                if i == retries:
                    return '', {'err': 'bad_content', 'in': 0, 'out': 0, 'model': body['model']}
                time.sleep(2 + i * 2)
                continue
            u = j.get('usage') or {}
            return txt, {'in': int(u.get('prompt_tokens') or 0), 'out': int(u.get('completion_tokens') or 0),
                         'model': j.get('model') or body['model']}
        except Exception as e:
            if i == retries:
                return '', {'err': type(e).__name__ + ':' + str(e)[:60], 'in': 0, 'out': 0,
                            'model': body['model']}
            time.sleep(1.5)
