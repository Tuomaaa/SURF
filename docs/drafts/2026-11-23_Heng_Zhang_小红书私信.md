# 小红书私信草稿：Heng Zhang（张教授的小黑板）

- 状态：草稿，未发。计划 11/23 发（schedule tk-surf-heng）。
- 发之前：等 H1 做完，附一张传感器装在夹爪上的 heatmap 照片。
- 对象：Heng Zhang，TacVLA co-first author。在 Yu She 组做过约半年访问学者，IIT / Genova PhD 毕业，现在 CMU 博后。身份已由他的小红书后记确认。
- 目的：问 soft / learnable gating 是不是坑，他们有没有踩过。Yu She 那封仍 11/30 带结果发。
- 引用的 limitation 原文（arXiv 2603.12665, Sec. V）："the contact-aware gating relies on a binary threshold heuristic, which does not allow gradual or learnable adjustment of modality importance."
- 40% -> 70% 来自 Table III（in-box picking，w/o gating vs TacVLA，各 20 次）。

## 正文

张老师好，冒昧私信。看到您写的在 Yu She 老师组做访问学者的后记，我是 Rose-Hulman ECE 的本科生 Thomas，正准备申请明年 Purdue SURF，想去 Yu She 老师组。

直说吧，我想在套磁前对这个方向有足够的 background，手上也有一个能拿得出手的 work，所以读了您和 Kaidi 的 TacVLA，在自己的 SO-101 + FlexiTac 上搭了一套类似的 in-box picking 平台（附图是传感器装在夹爪上的 heatmap）。论文 limitation 里提到 binary threshold gating 没法做渐进或可学习的调整，这正是我想接着做的点：用 tactile 总压力加 gripper position error 做一个 2-state Bayes filter，输出接触概率 p_t，当 soft gate 用。

想请教两个问题：
1. 你们试过 soft 或 learnable gating 吗？如果试过，主要的坑在哪，比如 pre-contact 噪声漏进来，或者训练时 gate 学塌了？
2. binary gate 已经把 in-box picking 从 40% 提到 70%，如果 soft gate 只再提高一点，一般用什么指标或多少次 trial 来证明区别？

打扰了，谢谢！
