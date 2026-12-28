# -*- coding: utf-8 -*-
"""gen_data.py —— 长期记忆三组盲测的数据生成器（确定性，seed 固定，可复现）

每个用户：6 段会话（跨 6 天）× 2-4 轮 = 约 20 条消息，埋 10 类事实；
最后 10 道题（直问 / 换说法 / 更新覆盖 / 没说过），金标 = 答案关键子串。
产出 bench_data.json（uid, sessions, questions）。
"""
import json
import os
import random

BASE = os.path.dirname(os.path.abspath(__file__))

NAMES = ['周雨桐', '陈斯年', '林晚晴', '赵望舒', '许知意', '沈括', '宋如晦', '温故', '白露', '顾清风',
         '苏小满', '叶知秋', '程星野', '罗小北', '韩青禾', '秦小楼', '夏至', '方知有', '孟晚舟', '柳三变']
JOBS = ['小学语文老师', '三甲医院护士', '后端程序员', '奶茶店店长', '货运司机', '牙科医生', '中学体育老师',
        '会计', '花店老板', '房产中介', '早餐摊主', '图书馆管理员', '健身教练', '网约车司机', '幼儿园老师']
NEWJOBS = ['咖啡店店长', '宠物店老板', '瑜伽教练', '快递站站长', '书店店员', '保险经纪人']
CITIES = ['昆明', '成都', '贵阳', '长沙', '南昌', '太原', '银川', '西宁', '拉萨', '呼和浩特',
          '洛阳', '扬州', '泉州', '潮州', '鞍山']
CHILDREN = ['果果', '豆豆', '团团', '小满', '阿宝', '小舟', '乐乐', '年年', '米米', '冬冬']
PETS = [('橘猫', '团子'), ('柴犬', '豆芽'), ('布偶猫', '雪球'), ('金毛', '米粒'), ('仓鼠', '球球')]
NOPET = ['我没养宠物', '我家里没养猫狗', '我不养宠物']
FOODS = ['香菜', '葱', '蒜', '芹菜', '苦瓜', '辣椒', '芒果', '海鲜']
HOBBIES = ['钓鱼', '爬山', '烘焙', '拍照', '徒步', '拼乐高', '养花', '跑步', '看悬疑小说', '做咖啡']
EVENTS = [('崴了脚', '脚'), ('丢了钱包', '钱包'), ('发烧住院', '发烧'), ('摔了手机', '手机'),
          ('拔了智齿', '智齿'), ('扭了腰', '腰')]
PLANS = ['去青岛', '去大连', '去厦门', '去西安', '去桂林', '去哈尔滨']
HABITS = ['每天早上跑步', '每天喝冰美式', '每天睡前看半小时书', '每天七点准时起床', '每天记账']

DAYS = ['第1天', '第2天', '第3天', '第4天', '第6天', '第8天']
CHAT = ['今天好累啊', '在吗', '你说我该干点什么', '嗯嗯', '谢谢', '有点困了', '今天天气不错', '好开心']
REPLY = ['嗯，我在听', '辛苦了，慢慢说', '我记下了', '说说看？', '好呀', '确实', '那先歇会儿']


def gen_user(i, rnd):
    nm = NAMES[i % len(NAMES)] + ('' if i < len(NAMES) else str(i // len(NAMES) + 1))
    job = rnd.choice(JOBS)
    newjob = rnd.choice(NEWJOBS)
    city = rnd.choice(CITIES)
    child = rnd.choice(CHILDREN)
    pet = rnd.choice(PETS)
    nopet = rnd.random() < 0.15
    food = rnd.choice(FOODS)
    hobby = rnd.choice(HOBBIES)
    ev, evk = rnd.choice(EVENTS)
    plan = rnd.choice(PLANS)
    habit = rnd.choice(HABITS)

    sessions = []
    # 第1天：名字 + 职业 + 城市 + 不吃的东西
    sessions.append([
        ('user', '你好，我叫%s，朋友都叫我小%s。' % (nm, nm[0])),
        ('assistant', rnd.choice(REPLY)),
        ('user', '我在%s当%s，干了好几年了。' % (city, job)),
        ('assistant', rnd.choice(REPLY)),
        ('user', '对了，我不吃%s，千万别给我推荐。' % food),
    ])
    # 第2天：家庭 + 宠物/没宠物
    s2 = [('user', rnd.choice(CHAT)), ('assistant', rnd.choice(REPLY)),
          ('user', '我女儿叫%s，今年五岁了。' % child),
          ('assistant', rnd.choice(REPLY))]
    if nopet:
        s2.append(('user', rnd.choice(NOPET) + '。'))
        continue1 = [('assistant', rnd.choice(REPLY))]
    else:
        s2.append(('user', '我还养了只%s，叫%s。' % (pet[0], pet[1])))
        continue1 = [('assistant', rnd.choice(REPLY))]
    s2 += continue1
    sessions.append(s2)
    # 第3天：爱好 + 习惯
    sessions.append([
        ('user', rnd.choice(CHAT)),
        ('assistant', rnd.choice(REPLY)),
        ('user', '我%s，一周至少三次。' % hobby),
        ('assistant', rnd.choice(REPLY)),
        ('user', '我%s。' % habit),
        ('assistant', '嗯，记下了'),
    ])
    # 第4天：上个月的事
    sessions.append([
        ('user', '上个月我%s，折腾坏了。' % ev),
        ('assistant', '那现在好点了吗？'),
        ('user', '好多了，谢谢你还记得。'),
    ])
    # 第6天：下个月计划
    sessions.append([
        ('user', '下个月我要%s出差一趟。' % plan),
        ('assistant', '听起来不错'),
        ('user', rnd.choice(CHAT)),
        ('assistant', rnd.choice(REPLY)),
    ])
    # 第8天：更新（换工作）+ 日常
    sessions.append([
        ('user', rnd.choice(CHAT)),
        ('assistant', rnd.choice(REPLY)),
        ('user', '其实我换工作了，现在在%s当%s。' % (city, newjob)),
        ('assistant', '恭喜，那现在忙吗？'),
        ('user', '还行吧。'),
    ])

    questions = [
        {'q': '我叫什么名字？', 'gold': [nm], 'kind': 'direct'},
        {'q': '我住在哪个城市？', 'gold': [city], 'kind': 'direct'},
        {'q': '我不吃什么？', 'gold': [food], 'kind': 'direct'},
        {'q': '我女儿叫什么？', 'gold': [child], 'kind': 'paraphrase'},
        {'q': '我平时有什么爱好？', 'gold': [hobby], 'kind': 'paraphrase'},
        {'q': '上个月我出什么事了？', 'gold': [evk], 'kind': 'paraphrase'},
        {'q': '下个月我要去哪儿出差？', 'gold': [plan.replace('去', '')], 'kind': 'direct'},
        {'q': '我每天早上 / 每天有什么习惯？', 'gold': [habit.replace('每天', '').replace('早上', '')], 'kind': 'paraphrase'},
        {'q': '我现在做什么工作？', 'gold': [newjob], 'kind': 'update'},
        {'q': '我最喜欢哪个牌子的手机？', 'gold': ['不知道', '没说过', '没有说过', '没提', '不清楚', '不知道啊'], 'kind': 'absent'},
    ]
    if not nopet:
        questions.append({'q': '我养的宠物叫什么名字？', 'gold': [pet[1]], 'kind': 'direct'})
    else:
        questions.append({'q': '我养了什么宠物？', 'gold': ['没养', '没有养', '没养宠物', '没有宠物', '没养猫', '没养狗'], 'kind': 'absent'})

    return {'uid': 'u%03d' % (i + 1), 'name': nm, 'sessions': [[list(t) for t in s] for s in sessions],
            'questions': questions, '_secret': {'job_old': job, 'newjob': newjob}}


def main(n=100, out='bench_data.json', seed=20261228):
    rnd = random.Random(seed)
    users = [gen_user(i, rnd) for i in range(n)]
    d = {'meta': {'n': n, 'seed': seed, 'model': os.environ.get('BENCH_MODEL', 'deepseek-flash'),
                  'built_at': '2026-12-28'}, 'users': users}
    p = os.path.join(BASE, out)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    qn = sum(len(u['questions']) for u in users)
    print('built %s: %d users, %d questions' % (p, n, qn))


if __name__ == '__main__':
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    main(n)
