# 小红书私信草稿：Heng Zhang（张教授的小黑板）

- 状态：草稿，未发。计划 11/23 发（schedule tk-surf-heng）。
- 分两条：第一条只说在复现 + 有 gating 的问题想问。他回了再发 follow-up。不回就算了。
- 对象：Heng Zhang，TacVLA co-first author。在 Yu She 组做过约半年访问学者，IIT / Genova PhD 毕业，现在 CMU 博后。身份已由他的小红书后记确认。
- 目的：问 soft / learnable gating 是不是坑，他们有没有踩过。Yu She 那封仍 11/30 带结果发。
- 引用的 limitation 原文（arXiv 2603.12665, Sec. V）："the contact-aware gating relies on a binary threshold heuristic, which does not allow gradual or learnable adjustment of modality importance."
- 40% -> 70% 来自 Table III（in-box picking，w/o gating vs TacVLA，各 20 次）。

## 第一条

张老师好！刷到您在 Yu She 老师组访问的后记，冒昧私信～我是 Rose-Hulman 的本科生，最近在自己的 SO-101 上复现 TacVLA，有几个关于 contact gating 的问题想请教您，方便吗？

## Follow-up（他回复后）

谢谢老师！我打算申请明年 Purdue SURF 去 Yu She 老师组，想先把这个方向摸透、做出点东西再联系老师。

我想在复现的基础上把 binary gate 换成 soft gate：用 tactile 压力和夹爪位置误差跑一个 Bayes filter，把估出来的接触概率当 gate。想问两个问题：
一是你们当时有没有试过 soft 或 learnable 的 gate，踩过什么坑？
二是 binary gate 已经把从纸箱取物这个任务从 40% 提到 70%，soft gate 如果只再好一点，20 次 trial 很难看出区别，你们一般怎么证明这种小提升？
