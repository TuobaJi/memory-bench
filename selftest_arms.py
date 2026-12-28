# -*- coding: utf-8 -*-
"""selftest_arms.py —— 盲测管道自检（假输入被拦 + 真输入放行）：python selftest_arms.py → exit 0"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms

U = {'uid': 'x', 'sessions': [[('user', '你好，我叫张三，朋友都叫我小张。'), ('assistant', '嗯'),
                               ('user', '我在长沙当护士。'), ('assistant', '嗯')],
                              [('user', '外面下雨了'), ('assistant', '嗯')],
                              [('user', '其实我换工作了，现在在长沙当店长。')],
                              [('user', '我搬到苏州了，上周刚安的顿。')],
                              [('user', '我同事叫王芳，坐我隔壁。')]]}
mem = arms.build_memory(U)
texts = [m['text'] for m in mem]
sl = arms.build_slots(U)
fails = []


def chk(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        fails.append(name)


chk('名字进记忆', any('张三' in t for t in texts))
chk('闲聊(没我字)不进记忆', not any('外面下雨' in t for t in texts))
chk('city 槽有历史（长沙→苏州）', [v for _, v in sl.get('city', [])] == ['长沙', '苏州'])
chk('job 槽换工作有历史', len(sl.get('job', [])) == 2)
chk('同事槽', sl.get('colleague', [['', '']])[0][1] == '王芳')
p = arms.arm_c(U, '我之前住在哪个城市？')
chk('arm_c prompt 带槽位块', '已知槽位' in p and '长沙' in p and '苏州' in p)
chk('arm_a 含全部历史', '我好累' not in arms.arm_a(U, 'q') and '张三' in arms.arm_a(U, 'q'))
chk('arm_b 有召回片段', '[第' in arms.arm_b(U, '我叫什么名字？'))
print('FAIL %d' % len(fails))
sys.exit(1 if fails else 0)
