# 对话 3：Velistat 手工版（milestone 重排、砍铜箔 pad、任务改 in-box picking）

- 时间：2026-10-30 晚到 10-31
- 链接：https://claude.ai/chat/55d4ab97-201e-4f8d-870c-040b4261b58b
- 作用：Amazon 料到了之后讨论怎么做手工 pad，结果一路砍掉：TPU 手指、铜箔 pad、离线延迟测量、"问 chunk 长度"。确定发邮件前只做 B（检测对比，camera 标真值），policy 用 cluster 同步推理，任务改成箱内抓取，tactile policy 用 SmolVLA。
- 这次 Claude 犯错很多（没查记录就回答、猜尺寸、编测试方法），Thomas 很不满，之后要求 Claude 积极记 memory、回答前先查记录。

## 过程

### 1. "flexitac 东西好像都到了 咋做啊"
- Claude 先按 V2 FPC 成品板写了四步（做 pad、PyFlexiTac 刷 firmware、桌面 bring-up、装 SO-101 用 LeFlexiTac Moving Jaw + Wrist Roll）。
- **Thomas："我要做 velistat 手工版"。** Claude 误以为是 3D-ViTac V1 的导电线版（16×16、3 mm、Arduino AVR、ASCII 协议无时间戳），讲了一堆 5×5 cm、16×16 的细节。
- Thomas 问"为啥 5×5，不是按爪子形状吗"，Claude 承认是 demo 默认尺寸。
- Thomas 问 LeFlexiTac 是啥：LeRobot/SO-10X 的 FlexiTac 集成（作者含 Binghao Huang、Yunzhu Li），提供 Moving Jaw + Wrist Roll STL、lerobot_tactile fork、文档。按 V2 FPC 设计。
- **Thomas："等一下，我做手工 V1 的意义是什么来着？"** Claude 查记录后承认：手工 pad 原计划是铜箔 15×8 + F411，等 FPC 期间跑通软件，不是导电线 V1，前面那些不适用。
- **Thomas：只有亚马逊到了。**

### 2. 砍掉 TPU 手指
- **Thomas 决定：TPU 手指砍了，只会增加不确定性扰动。** 问要不要用"SO101 的 tac 手指"。
- Claude 提了"硬 jaw + pad + 硅胶片"的"折中"，还说 LeFlexiTac jaw 和 pad "不一定放得下"，又扯可比性。
- **Thomas 怒斥：**"折中"本来就是他的方案；Claude 根本不知道尺寸就说放不下，是瞎猜；他不需要换手指；和 TacVLA 软手指本来就不可比（TPU 参数未知、夹爪不同），**和自己的 baseline 比**。Claude 全部认错。
- （后来对话 4 里确认：pad 装 LeFlexiTac 的 tactile Moving Jaw，不是原装 jaw。Thomas 认为这很显然。）
- **Thomas：铜箔 pad 不用贴上去，只是测试软件用。**
- **Thomas：FPC 肯定在官方控制板上跑，他只是用杜邦线飞线到给 Arduino Nano 留的针脚上，pull-down 不用他管，settling/crosstalk 应该有例程。**
- Claude 读 `32_16_fast.ino`：没有 delay，settling 靠 Nano 慢盖过去（ADC CLK/16，analogRead 约 13 µs + 串口）；crosstalk 代码没处理。Claude 推测"F411 太快会让相邻列糊在一起"。

### 3. Settling 和 crosstalk 是不是瞎猜
- **Thomas："有没有可能就是没有 settling、没有 crosstalk？你猜的还是确实有？"**
- Claude：两者物理上一定存在，大不大不知道；"糊在一起"是推测，说重了。
  - Settling 有 datasheet 依据（F4 ADC sample-and-hold，最大外部阻抗公式）：
    $$R_{AIN} = \frac{k - 0.5}{f_{ADC}\, C_{ADC}\, \ln(2^{N+2})} - R_{ADC}$$
    解决：采样时间设长。
  - Crosstalk：595 主动拉低未选中列，标准抑制 ghosting；剩下是 Velostat 横向导电。
- **Thomas 纠正 crosstalk 测法：按一个点旁边有读数是压力扩散，不是 crosstalk；crosstalk 是键盘冲突那种。** Claude 认同：正确测法是**按三个远离的点摆成 L 形，看第四个角有没有读数**（ghosting）。
- Thomas：settling 给多频率掉，给少抓 transient。Claude 补充：给低时误差和前一个点相关（反转扫描顺序看拖尾方向能验证）；给高掉帧率（粗算 512 点，$T = 512(k+12)/25\text{MHz}$）；先定目标帧率再尽量给长。
- Claude 提"帧内时间差对 temporal resolution 研究有影响"，**Thomas："我研究的是这个吗？"** Claude 收回，几 ms 对 100 ms 无影响。

### 4. Milestone 重排（关键）
- **Thomas：看下上个 chat，确定了 interrupt 打断 action chunk 不是创新，要不要重新规划 milestone。**
- Claude 一开始误解成"readout 不是创新"，又提"F411 降为可选、官方 Nano firmware 够用"。（注意：Thomas 没有 Nano，这条路不成立，见对话 4。）
- **Thomas 的推理：** TacVLA 只用 10 Hz 是因为 VLA chunk 10 Hz 就够；提早知道也没用，还是要等下一个 chunk。延迟显然是问题，测它多大没意义，现成方案（打断）已经有，直接套然后测新的就行。
- Claude 部分同意，但说"要证明打断有用还是要测不打断的表现作为对照"。
- **Thomas 纠正：证明打断有用，是带打断的模型和不带打断的模型比，和测多少延迟没关系。** Claude 认同。
- **决定：离线延迟测量砍掉，不作为 milestone。**
- Claude 又说"发邮件前只做 B，不用 camera；问 chunk 长度；打断实验放 SURF 期间做"。
- **Thomas 三条反驳：** 为啥不用 camera；问通讯作者细节没用；别搞得像已经被录取了，放到期间做要等 6 个月。
- 修正后：
  - **Camera 要用**：接触时刻 ground truth 必须独立于 filter 输入（位置误差是输入，不能当真值）。一个 camera 拍夹爪即可。
  - **不在邮件里问 chunk 长度。**
  - **打断实验发完邮件接着做，不等 SURF 结果。**
- **Thomas："B 到底要干嘛？"** Claude 复述：二状态 Bayes filter 代替 TacVLA 二值 gate，
  $$\bar p_t = a\,p_{t-1} + b\,(1-p_{t-1}),\qquad p_t = \frac{L_1(o_t)\bar p_t}{L_1(o_t)\bar p_t + L_0(o_t)(1-\bar p_t)}$$
  观测 = tactile 总压力 + 夹爪位置误差；发邮件前实验 = 同一批数据跑三种检测器（TacVLA 原版阈值 / 改进版阈值 / Bayes filter），camera 标真值，比检测延迟、自由空间误报、长时间夹持漂移。之后 $\log p_t$ 做 soft gate，再加滑移状态、NN 观测模型。
- **Thomas："为啥不直接跑 policy？"** Claude 先说算力不够（错，没查记录），后来承认：**Thomas 已经在学校集群训过 ACT**，pipeline 已有，直接跑可行；先做检测的唯一理由是 filter 参数要先拟合，几天，可以和采 demo 并行。
- **Thomas："我懒得回复你了……你没有聊天记忆。"** → 要求积极记 memory，这条偏好本身也记下（写进了 Project 的 preferences.md）。

### 5. Policy 部署
- **Thomas：无触觉 baseline 是 ACT 还是 SmolVLA？** Claude：之前定的是 ACT；但正式对比时 baseline 必须和 tactile 版同模型同 demo。
- **Thomas：** 记得 SmolVLA 在他 GPU 上勉强能部署但不理想；之前测过 cluster 通信延迟约 300 ms，偶尔 spike 到 1 s；只比成功率，卡就卡了；全部部署到 cluster 上更好。
- 之前的考虑：借同学 RTX 4070 笔记本，但 pi0.5 在 4070 上要量化，不理想；以前觉得远程推理卡顿不值得。
- **决定：policy 推理在学校 cluster 上跑，同步执行，不借 4070 笔记本。**
- Thomas 以为异步是因为算力不够。Claude 纠正：异步是为了**把推理延迟藏起来**（不管是算得慢还是网络慢）；同步每个 chunk 之间停约 300 ms（偶尔 1 s），但观测新鲜，比成功率最干净。每次推理记录延迟，以便排查 spike。
- SmolVLA 要点：fine-tune（`pip install -e ".[smolvla]"`，`--policy.path=lerobot/smolvla_base`，450M，20k steps 一张 A100 约 4 h）；要写任务描述（推理用同一句）；约 50 条 episode（25 条明显不行）；cluster 推理用 LeRobot async inference（policy server + robot client），`chunk_size_threshold` 接近 0 退化为同步；tactile 怎么接进 SmolVLA 要自己读代码。如果 tactile 版是 SmolVLA，baseline 也得是 SmolVLA。

### 6. 任务设计
- Thomas 打算简单的 pick-place 放碗，并以为可以直接改 TacVLA 代码。
- Claude：普通 pick-place 靠视觉就能做，三组比不出差别；TacVLA tactile 收益最大的是 in-box picking（遮挡下约 2.1 倍）。TacVLA 代码只写了 "will be released"，没找到 repo，而且是 Pi0.5 不是 SmolVLA → **要在 SmolVLA 上自己复现 tactile encoder（MLP → tactile tokens）+ contact gating**。
- **Thomas 决定：改成 TacVLA 式箱内抓取，大纸箱里抓一个东西放碗里；单个物体、一句固定指令；不做颜色/物体区分**（已经依赖 tactile 的时候不可能指望相机去分）。
- Claude 起初纠结"分颜色靠腕部相机不靠 tactile"，Thomas 反驳后 Claude 认同：设计本身就是让视觉在箱内不可靠。
- 要保证的前提：箱子够深、里面够暗，腕部相机看不清箱底；SO-101 够得到箱底、不撞箱壁。

### 7. 砍铜箔 pad
- **Thomas："感觉没啥意义，直接等 FPC 吧。"决定跳过手工铜箔 + Velostat pad。**
- 等货期间可做：搭箱子场景（够得到、灯光）；在 cluster 上把 SmolVLA fine-tune + async（同步模式）跑通；先录夹爪位置误差看噪声；写 filter 代码和录制脚本用假数据测。正式 demo 等 FPC 到了再录。铜箔材料留作备用。

## 这次对话里 Thomas 的纠正（多）
- "手工版"是铜箔 + F411 的测试平台，不是 3D-ViTac 导电线 V1。
- "折中方案"就是他的方案；不知道尺寸就别说放不下；不需要和 TacVLA 软手指可比，和自己 baseline 比。
- Crosstalk 不是"按一个点旁边有读数"，是 ghosting。
- 他研究的不是帧内时间差。
- 证明打断有用 = 带打断 vs 不带打断的模型比，不需要先测延迟。
- 要用 camera；别问通讯作者细节；别假设被录取、别把事推到 SURF 期间。
- 已经在 cluster 训过 ACT，别问"有没有 GPU"。回答前先查记录。
