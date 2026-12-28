# memory-bench · 长期记忆三组盲测

> 一个能跑、能复现的小基准：**同一个底模，只换「记忆怎么给」**，量一量「长期记忆引擎」到底比把历史塞进上下文、比普通 RAG 好在哪。
> 作者：吴佶　1014174129@qq.com　·　2026-12-28　·　MIT License

## 测什么
- 20 个合成用户，每人 30 天约 118 条消息；埋 14 类事实（姓名/城市/工作/家人/宠物/忌口/爱好/习惯/上月事件/下月行程…），
  加两次「改口」（第17天换工作、第22天搬城市）和两个干扰项（同事、朋友家的狗）；每人 14 道题，共 280 题。
  - 题型：direct（直问）/ paraphrase（换说法）/ update（改口）/ absent（没说过的事，应该答「不知道」）
- 三组只换「记忆怎么给」，底模一样：
  - **A 原生直塞**：把全部历史聊天记录塞进上下文
  - **B 普通 RAG**：按会话切块，字符二元组重合度召回 top3
  - **C 参考引擎**：用户每句 → 原子记忆条目（tag 列表 + 第几天时间戳）→ 槽位（city/job/child/pet/同事）抽取，改口覆盖旧值、旧值仍可答「以前」→ 按需检索 top8

## 结果（v2e，20 人 280 题，err 0，deepseek-flash）
| 组 | 总正确率 | 直问 | 换说法 | 改口 | 没说过 | 输入 token 中位 |
|---|---|---|---|---|---|---|
| A 原生直塞 | 97.1% | 98% | 99% | 98% | 83% | 1416 |
| B 普通 RAG | 67.0% | 87% | 46% | 49% | 88% | 224 |
| C 参考引擎 | **98.6%** | 100% | 100% | 100% | 83% | 348 |

- 配对 bootstrap：A − C = −0.014（95%CI [−0.029, −0.004]，C 显著更高）；C − B = +27.5pp（显著）
- 输入 token：C / A = **24.6%**
- 评分口径放宽（「爬山」vs「爬三次山」算对）后：A 97.5%、C 98.6%，结论不变

## 怎么跑
```bash
export BENCH_API_KEY=sk-...            # 任何 openai 兼容的 /chat/completions 都行
export BENCH_BASE_URL=https://.../v1/chat/completions
export BENCH_MODEL=deepseek-flash

python -X utf8 selftest_arms.py                    # 先自检（假输入被拦 + 真输入放行）
python -X utf8 gen_data_v2.py 20                   # 生成 20 用户 / 280 题（seed 固定）
python -X utf8 run_bench.py --n 20 --data bench_data_v2.json --arms A,C --out results.json --workers 5
python -X utf8 analyze.py results.json              # 分项 + 配对 bootstrap
```
（要跑 B 组就把 `--arms A,B,C`；v1 数据用 `gen_data.py 100`。）

## 文件
| 文件 | 干什么 |
|---|---|
| `gen_data_v2.py` | 造 v2 数据（30 天、多次改口、干扰项） |
| `gen_data.py` | 造 v1 数据（20 条短历史，天花板效应，只当反例） |
| `arms.py` | 三组的提示词构造 + 记忆/槽位抽取 |
| `run_bench.py` | 并发跑题 + 失败自动补跑 |
| `analyze.py` | 分项 + 配对 bootstrap CI |
| `regrade_v2e.py` | 评分口径敏感性 |
| `selftest_arms.py` | 管道自检（必须 exit 0） |
| `bench_data_v2.json` / `results_v2e_n20.json` | 数据与结果 |

## 不吹的三条
1. 题和金标是模板造的，20 个用户/280 题，样本小，不是外部验收。
2. 30 天 118 条消息还撑不爆原生上下文，A 仍很强。引擎真正的空间在更长历史 + token 成本。
3. 「没说过的事」三组都 ~83%（都会乱猜，不会说「不知道」）。
