# -*- coding: utf-8 -*-
"""arms.py —— 三组盲测的三种记忆方式

A 原生 API 直塞：把全部历史聊天记录塞进上下文（= 大模型原生长上下文）
B 普通 RAG   ：按会话切块，字符二元组重合度召回 top3，再喂给模型
C 我们引擎   ：把每句用户发言拆成「原子记忆条目」→ 打标签 → 时间戳 → 同标签更新覆盖旧条 → 检索 top5

三组用同一个底模、同一套题、只换「记忆怎么给」这一件事。
"""
import re
from collections import Counter

TRANSCRIPT_HEAD = '你是用户的 AI 伙伴。回答问题时只输出答案本身，不超过 15 个字；没说过的事就回答「不知道」。不要解释。'

TAGS = {
    'job': ['当', '工作', '换工作', '上班', '职业'],
    'city': ['在', '住在', '搬到'],
    'family': ['女儿', '儿子', '孩子', '老婆', '老公', '爸', '妈', '哥', '姐'],
    'pet': ['养了', '宠物', '猫', '狗', '仓鼠'],
    'food': ['不吃', '不能吃', '吃不了'],
    'hobby': ['爱好', '喜欢', '平时', '钓鱼', '爬山', '烘焙', '拍照', '徒步', '拼乐高', '养花', '跑步', '悬疑小说', '咖啡'],
    'event': ['上个月', '出了', '住院', '摔', '丢', '扭', '拔'],
    'plan': ['下个月', '打算', '要去'],
    'habit': ['每天'],
}
SKIP = ['今天好累', '在吗', '该干点什么', '嗯嗯', '谢谢', '有点困了', '天气不错', '好开心',
        '好多了', '还行', '你好，我叫', '你说', '那先', '确实', '好呀', '嗯，我在听',
        '外面下雨', '周末想睡', '刚下班', '刚吃完饭', '今天天气']


def flatten(u):
    lines = []
    for si, s in enumerate(u['sessions']):
        for role, text in s:
            lines.append('【第%d段】%s：%s' % (si + 1, '用户' if role == 'user' else 'AI', text))
    return '\n'.join(lines)


def transcript_only_user(u):
    out = []
    for si, s in enumerate(u['sessions']):
        for role, text in s:
            if role == 'user':
                out.append('[第%d天] %s' % (si + 1, text))
    return '\n'.join(out)


# ---------------- A 原生直塞 ----------------
def arm_a(u, q):
    prompt = TRANSCRIPT_HEAD + '\n\n下面是你们过去的全部聊天记录：\n' + flatten(u) + '\n\n用户现在问：' + q + '\n回答：'
    return prompt


# ---------------- B 普通 RAG ----------------
def bigrams(t):
    t = re.sub(r'[\s，。！？、,.!?:：；;]', '', t)
    return set(t[i:i + 2] for i in range(len(t) - 1)) or {t}


def chunks_of(u):
    out = []
    for si, s in enumerate(u['sessions']):
        txt = ' / '.join('%s：%s' % ('用户' if r == 'user' else 'AI', x) for r, x in s)
        out.append({'i': si, 'text': '[第%d天] %s' % (si + 1, txt)})
    return out


def arm_b(u, q, k=3):
    cs = chunks_of(u)
    qb = bigrams(q)
    for c in cs:
        c['score'] = len(qb & bigrams(c['text'])) / (len(qb) or 1)
    top = sorted(cs, key=lambda x: -x['score'])[:k]
    ctx = '\n'.join(c['text'] for c in top)
    return TRANSCRIPT_HEAD + '\n\n下面是从聊天记录里检索出的相关片段（可能不全）：\n' + ctx + '\n\n用户现在问：' + q + '\n回答：'


# ---------------- C 我们引擎 ----------------
def tag_of(text):
    hits = [t for t, ws in TAGS.items() if any(w in text for w in ws)]
    return hits if hits else ['other']


def is_noise(s):
    if any(n in s for n in SKIP):
        return True
    if '我' not in s:          # 2026-12-28 v2 修：「外面下雨了」这种没有主语的闲聊不是记忆条目
        return True
    return False


def split_sent(text):
    parts = re.split(r'[。！？!?；;]', text)
    return [p.strip() for p in parts if len(p.strip()) >= 4]


def build_memory(u):
    """返回该用户的记忆条目（原子条目 + tag 列表 + 天 + superseded）

    2026-12-28 修两处：
      ① 切成句子时只在 。！？； 切（按逗号切会把「我不吃海鲜」切成半句丢掉）
      ② 「换工作」只作废旧 job 条，且只作废 tags 只有 job 的那条（「我在拉萨当老师」带 city 不能连城市一起丢掉）
    """
    mem = []
    for si, s in enumerate(u['sessions']):
        for role, text in s:
            if role != 'user':
                continue
            text = text.replace('你好，', '').replace('对了，', '')
            for sent in split_sent(text):
                if is_noise(sent):
                    continue
                tgs = tag_of(sent)
                if '我叫' in sent and 'name' not in tgs:
                    tgs.append('name')
                item = {'text': sent, 'tags': tgs, 'day': si + 1, 'superseded': False}
                if '换工作' in sent or '现在在' in sent:
                    for m in mem:
                        if m['tags'] == ['job'] and not m['superseded']:
                            m['superseded'] = True
                    if 'job' not in item['tags']:
                        item['tags'].append('job')
                mem.append(item)
    return mem


SLOT_PAT = [
    ('name', r'(?<!都)(?<!别)我叫([^，。]{1,6})'),
    ('city', r'(?<!现)在([^，。]{2,4}?)当'),
    ('city', r'搬到([^，。]{2,4}?)[了，]'),
    ('job', r'当([^，。]{2,10})'),
    ('child', r'女儿叫([^，。]{1,4})'),
    ('pet', r'(?:猫|狗|仓鼠)[，,]?叫([^，。]{1,4})'),
    ('colleague', r'同事叫([^，。]{1,4})'),
    ('friend_dog', r'狗[，,]叫([^，。]{1,4})'),
]


def build_slots(u):
    """槽位抽取（2026-12-28 v2 修）：把「在X当Y」「搬到X」抽成 city/job 槽，保留历史值。
    没有这一层，问「我之前住在哪个城市」模型不敢从「在潮州当司机」推回「住潮州」。"""
    slots = {}
    for si, s in enumerate(u['sessions']):
        for role, text in s:
            if role != 'user':
                continue
            text = text.replace('你好，', '').replace('对了，', '')
            for name, pat in SLOT_PAT:
                if name == 'pet' and '朋友' in text:
                    continue          # 「我朋友养了只狗，叫阿福」不是我的宠物
                m = re.search(pat, text)
                if not m:
                    continue
                val = m.group(1).strip('，。 ')
                if len(val) < 2:
                    continue
                seq = slots.setdefault(name, [])
                if not seq or seq[-1][1] != val:
                    seq.append((si + 1, val))
    return slots


def arm_c(u, q, mem=None, k=8):
    mem = mem if mem is not None else build_memory(u)
    sl = build_slots(u)
    qb = bigrams(q)
    qt = set(tag_of(q))
    cands = [m for m in mem if not m['superseded']]
    for m in cands:
        ov = len(qb & bigrams(m['text'])) / (len(qb) or 1)
        tg = len(qt & set(m['tags'])) / (len(qt) or 1) if qt else 0
        m['_s'] = ov * 2 + tg * 1.2 + m['day'] * 0.005
    top = sorted(cands, key=lambda x: -x['_s'])[:k]
    top = sorted(top, key=lambda x: x['day'], reverse=True)
    ctx = '\n'.join('-（第%d天）%s' % (m['day'], m['text']) for m in top)
    slot_lines = []
    for name, seq in sl.items():
        slot_lines.append('- %s：%s' % (name, ' → '.join('%s（第%d天）' % (v, d) for d, v in seq)))
    slot_block = ''
    if slot_lines:
        slot_block = ('\n\n已知槽位（含历史：箭头前面是旧的，最后一个是现在）：\n' + '\n'.join(slot_lines)
                      + '\n（问「现在」用最后一个；问「以前/之前」用箭头前面的旧值）')
    return (TRANSCRIPT_HEAD + '\n\n下面是关于用户的记忆条目（按时间从新到旧，旧条已被新说法覆盖的不列）：\n' + ctx
            + slot_block + '\n\n用户现在问：' + q + '\n回答：')


ARMS = {'A': arm_a, 'B': arm_b, 'C': arm_c}
