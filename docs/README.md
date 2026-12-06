# SURF docs

Purdue SURF 2027（Yu She 组）tactile 项目的整理记录。来源：SURF Project 里的全部 5 个 claude.ai 对话、本地 `HANDOFF.md`（Claude Code）和本次对话。整理于 2026-11-22。

## 先看哪个
1. `00_决策总表.md`：现在有效的所有决定，以及已放弃的方案。
2. `01_现状与下一步.md`：卡在哪、下一步、申请时间线、未决问题。
3. `02_参考资料与链接.md`：论文、repo、官网、原始对话链接。
4. `03_cluster注意事项.md`：cluster 连接、数据中转（Ubuntu 不能直连）、Slurm 和环境的坑。
5. `process/`：每个对话的完整过程记录（谁提了什么、Thomas 怎么纠正、为什么改）。

## 一句话现状
贡献 = 用 learned Bayes filter 代替 TacVLA 的二值接触 gate；硬件是 FlexiTac FPC + 官方读出板 + F103 + CH343；F103 链路已通；列 FPC 用拆来的座子，列测试 31/32（11/23）；座子压盖丢了，等 Mouser 11/27 到货；baseline 是 SmolVLA vision-only；12/7 给 Yu She 发邮件（硬线）；推荐人是 Berry（一封）。草稿在 `drafts/`。

## 维护
- 有新决定时更新 `00_决策总表.md`，旧的挪进"已放弃"。
- 每次长对话结束，在 `process/` 加一份过程记录。
- `CLAUDE.md`（根目录）是给 Claude 的简版上下文；`HANDOFF.md` 是硬件 bring-up 的工作日志。
