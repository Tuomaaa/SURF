# 小红书私信草稿：Heng Zhang（张教授的小黑板）

- 状态：草稿，未发。计划 11/23 发（schedule tk-surf-heng）。
- 分两条：第一条短，只说方向 + 一个具体问题，不附图。他回了再发 follow-up。
- 对象：Heng Zhang，TacVLA co-first author。在 Yu She 组做过约半年访问学者，IIT / Genova PhD 毕业，现在 CMU 博后。身份已由他的小红书后记确认。
- 目的：问 soft / learnable gating 是不是坑，他们有没有踩过。Yu She 那封仍 11/30 带结果发。
- 引用的 limitation 原文（arXiv 2603.12665, Sec. V）："the contact-aware gating relies on a binary threshold heuristic, which does not allow gradual or learnable adjustment of modality importance."
- 40% -> 70% 来自 Table III（in-box picking，w/o gating vs TacVLA，各 20 次）。

## 第一条

张老师好！刷到您在 Yu She 老师组访问的后记，冒昧私信～我是 Rose-Hulman 的本科生，在自己的 SO-101 上沿着 TacVLA 做一个小改进：把 binary contact gate 换成 Bayes filter 估出来的接触概率，当 soft gate 用。想问下你们当时有没有试过 soft 或 learnable 的 gate，踩过什么坑吗？

## Follow-up（他回复后）

谢谢老师！补充一下背景：我打算申请明年 Purdue SURF 去 Yu She 老师组，想先把这个方向摸透、做出点东西再联系老师。现在用的是 FlexiTac 传感器，任务和论文里一样，从纸箱里取东西放进碗里。filter 的输入是 tactile 压力和夹爪的位置误差。

还有个问题想请教：binary gate 已经把这个任务从 40% 提到 70%，soft gate 如果只再好一点，20 次 trial 很难看出区别。你们一般怎么证明这种小提升？
