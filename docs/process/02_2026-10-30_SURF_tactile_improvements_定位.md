# 对话 2：SURF tactile improvements（贡献定位）

- 时间：2026-10-30
- 链接：https://claude.ai/chat/6d356155-4c3e-455d-b595-eee95040df0a
- 作用：把"到底改进了什么"想清楚。A（时间）从"方法"降级成"测量"，B（Bayes filter）成为主贡献，定下发邮件前的 milestone 和之后的 next steps。还讨论了 drift/creep、soft gate 泄漏、USB 带宽。
- 注意：A 的"离线降采样测量"在对话 3 里又被 Thomas 去掉了（认为没必要）。

## 过程

### 1. Improvement 到底是什么
- Thomas："我们做的 improvement 主要是增加触觉分辨率和改二值 filter 变成学出来的 bayesian filter 是吗，还是 gaussian"。
- Claude：空间分辨率不是贡献；是 binary Bayes filter（两状态 HMM 前向滤波，离散），高斯只出现在似然参数化里。
- **Thomas 纠正：分辨率我的意思是频率 + interrupt**（时间分辨率）。→ 就是主线 A。
- Claude 提醒：采样频率本身不是贡献（FlexiTac 已 100 Hz）；interrupt 后还有推理延迟；中途换 chunk 可能抖动。邮件里用 "event-triggered re-inference"，别只写 "interrupt"（会被理解成 MCU 硬件中断）。
- **Thomas："TacVLA 不是 100hz 啊"** → Claude 澄清 100 Hz 是 FlexiTac readout；TacVLA 的 tactile 跟着 10 Hz 推理管线。TacVLA 慢的瓶颈在管线不在 sensor。

### 2. re-inference 会不会卡
- 同步会卡（idle frames）；异步不卡，LeRobot 已有 async inference（policy server 算下一个 chunk 时机器人继续动，queue 降到阈值时发 observation，重叠部分 weighted_average）。
- 异步代价：反应下限是推理延迟；平滑 vs 反应速度互相拉扯。RTC（Black, Galliker, Levine，NeurIPS 2025）解决 chunk 边界问题，但只适用于 diffusion/flow policy，ACT（CVAE）不能直接用。

### 3. Thomas 的两个"chunk 中途接触"方案
- 方案 1：改 VLA 本体，同时输出"如果中途接触我会怎么改"（Thomas 自己觉得扯淡）。
- 方案 2：小模型实时预测"如果下 50 ms 接触 policy 会变成什么样"，直到大 VLA 算出带接触信息的新 chunk。
- Claude 查到：slow-fast 已经很成熟。**RDP**（Reactive Diffusion Policy，RSS 2025，上交，快模型 <1 ms，peeling 扰动下 0.80 vs DP+tactile 0.15）；**FAVLA**（2026-02，快 action expert 用高频 force）；**VT-Bridge**（高频 residual adapter）；**LIFT**（2026-07，reactive 分支嫁接 VLA，chunk 内更新）。方案 2 不能当 idea。
- 方案 2 预测"假想接触"没必要（快模型 <1 ms 直接算实测即可）；方案 1 本质是 contingency planning，问题在分支爆炸和反事实分支无监督。
- Claude 当时提的"快模型放 MCU"后来被 Thomas 反驳（见 7）。

### 4. TacVLA 到底重要在哪
- **Thomas："有那么多 existing stuff，why is TacVLA even important？创新点是什么？"**
- Claude：TacVLA 创新点小，是 IROS 工程工作。两个点：(1) 经验发现：tactile token 直接拼进去反而变差（71.25% vs gating 83.75% vs 纯视觉 63.75%），即 modality interference；(2) 简单解法：contact-aware gating（阈值）。
- TacVLA 回答"什么时候该用 tactile"；RDP/FAVLA/LIFT 回答"tactile 来了多快反应"。
- 结论：**B 打在 TacVLA 自己的贡献上，切入干净；A 只是指出不足，而 FAVLA/RDP/LIFT 已在解决，新意弱。** 邮件以 B 为主，A 降级为测量。
- 选 TacVLA 的原因：套磁要点评一篇近期论文，它是组里最新的 tactile + learning 工作。project description 没提 VLA，邮件里别写"我想做 VLA"，写 contact state estimation 以及它怎么进 policy。

### 5. Project description 的四个子项目和对应
- B 的 Bayes filter ≈ (2) "从 tactile 估计 contact state"，最直接对口；$p_t$ soft gate ≈ (3)；接 ACT/VLA ≈ (4)；自己做 readout ≈ (1)。
- **Thomas：Bayesian gate 最后还是输出 touch or not，只是不 binary；他想要的可能是"怎么握着东西"（手指还是手掌）。**
- Claude：$p_t$ 确实比 (2) 窄；但"手指还是手掌"是 Thomas 自己读出来的，description 没有，TacVLA 用的平行夹爪没手掌。核心直觉对：状态空间可以扩成多状态，比如 {无接触, 稳定接触, 初始滑移, 滑移}，转移矩阵 2×2 → 4×4。
- 滑移比接触更吃采样率 → 高频 readout 有了不可替代的用途。硬伤：Velostat 只测法向压力，滑移只能靠间接特征（压力中心移动、面积变化、高频振动），标签难拿。

### 6. 是否要改计划
- Thomas 的总结：10 Hz 这个问题仍然重要，"提高分辨率"不那么核心。
- Claude：不大改，A 从"提出方法"改成"做测量"：**离线降采样**（高频录，电脑上降到 10 Hz，比接触检测延迟、快事件丢失）。（对话 3 里被去掉。）
- Thomas：contact state 听起来像 CNN，卷积看压力往边缘跑可以判断滑向边缘。
- Claude：CNN 管空间，filter 管时间；**单帧压力偏边缘 ≠ 正在滑**，滑移是动态的，要帧差或多帧。CNN 作为观测模型 $g_\phi(o_t)$：
  $$p(z_t \mid o_{1:t}) \propto g_\phi(o_t)[z_t] \sum_{z_{t-1}} T_{z_{t-1}z_t}\, p(z_{t-1}\mid o_{1:t-1})$$
  阵列小，CNN 不一定比手工特征强，必须有手工特征 baseline。TacVLA 的 tactile encoder 是 MLP，不显式用空间结构（邮件里说成"好奇空间结构有没有用"）。
- 两个零成本改动：**存完整原始压力图，不只存总量**；采数据时顺手录几段滑移。
- **Thomas 定 milestone：** (1) 10 Hz 会带来多少延迟；(2) 用两状态 Bayes 代替 binary，这是发给 Yu She 前的目标。有时间再做：加状态；CNN vs MLP（他判断手工 pad 上没意义，FPC 上可能有）。
- Claude 修正：B 的区别不在状态数（阈值也是两状态），而在**确定性阈值 vs 概率估计**，邮件写 "a probabilistic contact estimate instead of a hard threshold"。FlexiTac V2 FPC 是 32×12（对应控制板读 32×16，其中 12 行有电极）。CNN vs MLP 还取决于数据量，要变训练数据量；要有手工特征 baseline。

### 7. 为什么要 Bayes filter（Thomas 让 Claude 回忆）
- 二值阈值的问题：被 drift/hysteresis/弯折伪影骗；阈值附近抖；只有一种证据；不可学习（作者 limitation）；全开或全关。
- Bayes filter 的好处：$L_0$ 见过伪影；Markov 先验自带 hysteresis；融合位置误差；参数可学；连续概率可做 soft gate；计算小。
- **关键：别打稻草人。** 前几个问题工程手段能解决（基线自动校准、Schmitt trigger 双阈值、加位置误差）。实验要三个对比：**TacVLA 原始阈值 / 改进版阈值 / Bayes filter**。Bayes 真正不可替代的只有：输出概率（soft gate）和可学习。打平也是诚实结论。
- Thomas：NN 的作用其实是支撑更多状态，不是更好。Claude 同意：二状态用高斯够了；多状态才需要 learned 观测模型；CNN vs MLP 只是次要 ablation。优先级：加状态（先手工特征 + 高斯）→ 不够换小 MLP → CNN vs MLP 可选、只在 32×12 上做。

### 8. Thomas 反驳"estimator 放 MCU 上"
- **Thomas：没必要放 edge 上，甚至不如 raw data 全丢进 VLA。**
- Claude 同意第一半并收回：USB + 调度 ms 级，推理 100 ms 级，不是瓶颈；带宽 32×12×200 Hz×2 B ≈ 150 KB/s 轻松。MCU 只采集，原始数据全传主机，$p_t$ 在主机算。
- 第二半不同意：TacVLA 消融说明 raw data 直接进（71.25%）不如 gating（83.75%）。更强版本是喂高频 tactile 历史，但 50 条 demo 很可能学不好，可当 baseline。

### 9. 长任务里的 drift/creep
- 基线校准只解决两次接触之间的漂移（张开时刷新）。解决不了：长时间持续接触时没法校准（creep，对滑移检测致命）；松手后 hysteresis；基线依赖夹爪角度 $b_{ij}(\theta)$。
- 卖点：把基线当缓慢隐状态和接触状态一起估（小 KF 跟踪基线）。但单靠 tactile 分不清 creep 和力真的在变（identifiability），必须有第二种证据（位置误差/舵机电流）。
- 建议在 drift 实验里加"长时间夹持"（恒定夹力几分钟，看 creep 和松手后回基线时间）。
- **Thomas："所以是 KF + sensor fusion 可以解决飘移？"** → 部分能：fusion 让漂移从不可观测变成部分可观测。局限：第二种证据粗；creep 大致随时间对数变化、hysteresis 依赖历史，不是随机游走（应先标定 creep 曲线做确定性过程模型）；区分 creep 和滑移仍难。

### 10. Soft gate 会不会丢掉二值 gate 的"无接触零干扰"
- 用 $\log p_t$ 做 attention bias 时 tactile token 权重
  $$w_k = \frac{p_t e^{\ell_k}}{\sum_{j\notin tac} e^{\ell_j} + p_t \sum_{j\in tac} e^{\ell_j}}$$
  大约按 $p_t$ 缩小。风险在中间值（自由空间 $p_t=0.2$ 会漏 20%）。
- 二值 gate 判断对时零干扰，判断错时全干扰；soft 始终少量泄漏但出错退化平缓。
- 折中：下限 $\varepsilon$，$p_t<\varepsilon$ 硬 mask。实验对比硬 gate / 纯 soft / 带 $\varepsilon$ 混合，重点看自由空间阶段。

### 11. USB 带宽（2 个 teleop 舵机板 + 2 camera + 1 tactile）
- 粗算：舵机板 ~0.1 MB/s ×2；camera MJPEG 1-4 MB/s ×2（YUYV ~18 MB/s ×2 会接近上限）；tactile ~0.15 MB/s。USB 2.0 实际 35-40 MB/s。MJPEG 够。
- 坑：UVC isochronous 按模式预留带宽（单开正常一起开报错）；tactile 是 bulk，**时间戳要在 MCU 硬件定时器打**；供电用带外接电源的 hub/dock。
- Thomas：口不够，试 dock。Claude：可以；一个 camera 直插笔记本，其他进 dock；接显示器后 dock USB 可能退化成 2.0；选外接电源的。换口前用 `lsusb -t` 看是不是不同 Bus。

## 这次对话里 Thomas 的纠正
- "分辨率"指时间分辨率（频率 + interrupt），不是 taxel 数。
- TacVLA 不是 100 Hz。
- 质疑 TacVLA 的重要性，逼出"B 是主贡献、A 新意弱"。
- 反驳 estimator 放 MCU：没必要。
