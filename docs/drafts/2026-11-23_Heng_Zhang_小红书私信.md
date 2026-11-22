# 小红书私信草稿：Heng Zhang（张教授的小黑板）

- 状态：草稿，未发。计划 11/23 发（schedule tk-surf-heng）。
- 发之前：等 H1 做完，附一张传感器装在夹爪上的 heatmap 照片。
- 对象：Heng Zhang，TacVLA co-first author。在 Yu She 组做过约半年访问学者，IIT / Genova PhD 毕业，现在 CMU 博后。身份已由他的小红书后记确认。
- 目的：问 soft / learnable gating 是不是坑，他们有没有踩过。Yu She 那封仍 11/30 带结果发。
- 引用的 limitation 原文（arXiv 2603.12665, Sec. V）："the contact-aware gating relies on a binary threshold heuristic, which does not allow gradual or learnable adjustment of modality importance."
- 40% -> 70% 来自 Table III（in-box picking，w/o gating vs TacVLA，各 20 次）。

## 正文

张老师好！刷到您在 Yu She 老师组访问的后记，冒昧私信一下～

我是 Rose-Hulman ECE 的本科生 Thomas，打算申请明年 Purdue SURF 去 Yu She 老师组。想先把这个方向摸透、手上做出点东西再去联系老师，所以最近在自己的 SO-101 + FlexiTac 上复现 TacVLA 的 in-box picking（附图是夹爪上的 heatmap）。

TacVLA 的 limitation 里提到 binary threshold gate 没法渐进调整，我想接着做这一点：用 tactile 压力加 gripper position error 跑一个 Bayes filter，把接触概率 p_t 当 soft gate 用。

想请教您两个问题：
一是你们当时有没有试过 soft 或 learnable 的 gate，踩过什么坑？
二是 binary gate 已经把成功率从 40% 拉到 70%，soft gate 如果只再好一点，一般怎么证明区别？

谢谢老师！
