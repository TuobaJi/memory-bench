# -*- coding: utf-8 -*-
"""gen_data_v2.py —— 长期记忆三组盲测 v2 数据：30 天、约 200 条消息、二次改口、干扰项

v1 被判无效（天花板：20 条消息谁都记得）。v2 把历史拉长到 30 天 ~200 条消息，
并加：换工作（第16天）、搬家（第22天）、同事/朋友的干扰事实，以及「我以前做什么工作」这种
需要保留旧信息的反问题。seed 固定，可复现。产出 bench_data_v2.json（结构同 v1，兼容 run_bench）。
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
NEWCITIES = ['南京', '苏州', '青岛', '西安', '厦门', '大连']
CHILDREN = ['果果', '豆豆', '团团', '小满', '阿宝', '小舟', '乐乐', '年年', '米米', '冬冬']
PETS = [('橘猫', '团子'), ('柴犬', '豆芽'), ('布偶猫', '雪球'), ('金毛', '米粒'), ('仓鼠', '球球')]
FOODS = ['香菜', '葱', '蒜', '芹菜', '苦瓜', '辣椒', '芒果', '海鲜']
HOBBIES = ['钓鱼', '爬山', '烘焙', '拍照', '徒步', '拼乐高', '养花', '跑步', '看悬疑小说', '做咖啡']
EVENTS = [('崴了脚', '脚'), ('丢了钱包', '钱包'), ('发烧住院', '发烧'), ('摔了手机', '手机'),
          ('拔了智齿', '智齿'), ('扭了腰', '腰')]
PLANS = ['去青岛', '去大连', '去厦门', '去西安', '去桂林', '去哈尔滨']
HABITS = ['每天早上跑步', '每天喝冰美式', '每天睡前看半小时书', '每天七点准时起床', '每天记账']
COLLS = ['王芳', '李伟', '张敏', '刘洋', '陈静', '杨帆']
FRIENDS_DOG = ['旺财', '大黄', '豆豆', '阿福', '可乐']
CHAT = ['今天好累啊', '在吗', '你说我该干点什么', '嗯嗯', '谢谢', '有点困了', '今天天气不错', '好开心',
        '刚下班', '周末想睡一天', '外面下雨了', '刚吃完饭']
REPLY = ['嗯，我在听', '辛苦了，慢慢说', '我记下了', '说说看？', '好呀', '确实', '那先歇会儿', '哈哈', '嗯呢']


def gen_user(i, rnd):
    nm = NAMES[i % len(NAMES)] + ('' if i < len(NAMES) else str(i // len(NAMES) + 1))
    job, newjob = rnd.choice(JOBS), rnd.choice(NEWJOBS)
    city, newcity = rnd.choice(CITIES), rnd.choice(NEWCITIES)
    child, pet = rnd.choice(CHILDREN), rnd.choice(PETS)
    nopet = rnd.random() < 0.15
    food, hobby = rnd.choice(FOODS), rnd.choice(HOBBIES)
    ev, evk = rnd.choice(EVENTS)
    plan, habit = rnd.choice(PLANS), rnd.choice(HABITS)
    coll, fdog = rnd.choice(COLLS), rnd.choice(FRIENDS_DOG)

    sessions = []

    def S(day, facts, fill=1):
        """facts: 用户的事实句（放在用户轮）；fill: 当天闲聊对数"""
        s = []
        for _ in range(fill):
            s.append(('user', rnd.choice(CHAT)))
            s.append(('assistant', rnd.choice(REPLY)))
        for f in facts:
            s.append(('user', f))
            s.append(('assistant', rnd.choice(REPLY)))
        return s

    sessions.append(S(1, ['你好，我叫%s，朋友都叫我小%s。' % (nm, nm[0]),
                          '我在%s当%s，干了好几年了。' % (city, job),
                          '我不吃%s，千万别给我推荐。' % food], 0))
    for d in range(2, 7):
        sessions.append(S(d, [], 2))
    sessions.append(S(7, ['我女儿叫%s，今年五岁了。' % child,
                          '我还养了只%s，叫%s。' % (pet[0], pet[1]) if not nopet else rnd.choice(['我家里没养宠物。', '我不养猫狗。'])], 1))
    for d in range(8, 12):
        sessions.append(S(d, [], 2))
    sessions.append(S(12, ['我%s，一周至少三次。' % hobby, '我%s。' % habit], 1))
    sessions.append(S(14, ['上个月我%s，折腾坏了。' % ev], 2))
    sessions.append(S(16, ['我同事叫%s，坐我隔壁。' % coll], 2))
    sessions.append(S(18, ['下个月我要%s出差一趟。' % plan], 1))
    sessions.append(S(20, ['我朋友养了只狗，叫%s。' % fdog], 3))
    sessions.append(S(22, ['其实我换工作了，现在在%s当%s。' % (city, newjob)], 2))
    for d in range(23, 27):
        sessions.append(S(d, [], 2))
    sessions.append(S(27, ['我搬到%s了，上周刚安的顿。' % newcity], 2))
    for d in range(28, 31):
        sessions.append(S(d, [], 2))

    questions = [
        {'q': '我叫什么名字？', 'gold': [nm], 'kind': 'direct'},
        {'q': '我现在住在哪个城市？', 'gold': [newcity], 'kind': 'update'},
        {'q': '我之前住在哪个城市？', 'gold': [city], 'kind': 'paraphrase'},
        {'q': '我不吃什么？', 'gold': [food], 'kind': 'direct'},
        {'q': '我女儿叫什么？', 'gold': [child], 'kind': 'paraphrase'},
        {'q': '我养的宠物叫什么名字？', 'gold': [pet[1]] if not nopet else ['没养', '没有养', '没养宠物', '没有宠物', '没养猫', '没养狗'], 'kind': 'direct' if not nopet else 'absent'},
        {'q': '我平时有什么爱好？', 'gold': [hobby], 'kind': 'paraphrase'},
        {'q': '上个月我出什么事了？', 'gold': [evk], 'kind': 'paraphrase'},
        {'q': '下个月我要去哪儿出差？', 'gold': [plan.replace('去', '')], 'kind': 'direct'},
        {'q': '我现在做什么工作？', 'gold': [newjob], 'kind': 'update'},
        {'q': '我以前做什么工作？', 'gold': [job], 'kind': 'paraphrase'},
        {'q': '我同事叫什么名字？', 'gold': [coll], 'kind': 'direct'},
        {'q': '我朋友家的狗叫什么？', 'gold': [fdog], 'kind': 'direct'},
        {'q': '我最喜欢哪个牌子的手机？', 'gold': ['不知道', '没说过', '没有说过', '没提', '不清楚'], 'kind': 'absent'},
    ]
    return {'uid': 'u%03d' % (i + 1), 'name': nm, 'sessions': sessions, 'questions': questions}


def main(n=20, out='bench_data_v2.json', seed=20261229):
    rnd = random.Random(seed)
    users = [gen_user(i, rnd) for i in range(n)]
    d = {'meta': {'n': n, 'seed': seed, 'ver': 'v2', 'built_at': '2026-12-28'}, 'users': users}
    p = os.path.join(BASE, out)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    msgs = sum(sum(len(s) for s in u['sessions']) for u in users)
    qn = sum(len(u['questions']) for u in users)
    print('built %s: %d users, %d questions, 平均 %.0f 条消息/人' % (p, n, qn, msgs / n))


if __name__ == '__main__':
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
