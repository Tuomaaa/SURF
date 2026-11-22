# 对话 4：Project folder init（建 SURF 文件夹、改 F103、下载 FlexiTac 资料、firmware 初稿）

- 时间：2026-11-18 晚到 11-19 凌晨
- 链接：https://claude.ai/chat/886de270-47d4-48ef-b504-5a6816251d4d
- 作用：把本地 SURF 文件夹连上并建 `CLAUDE.md`；更正状态（板子已到已焊、SURF 的 ACT baseline 没做）；确认 readout MCU 是 **F103**（没有 Nano）；下载 FlexiTac 读出板原理图/BOM/Gerber；确认 3.3V 供电可行；写 F103 firmware 初稿（当时是 USB CDC，后来改成 USART1 + CH343）；确认 pad 装 LeFlexiTac Moving Jaw、只贴一边。
- 这次 Claude 又多次把自己以前的建议当成 Thomas 的决定（Nano、原装 jaw、"买的 FPC"），Thomas 非常生气。

## 过程

### 1. 建文件夹
- 当时 SURF Project 没有 doc，本地也没授权文件夹。Thomas 授权了 `C:\Users\panh3\Documents\ROSE\Personal Project\SURF`（当时是空的），让 Claude init。
- Claude 写了 `CLAUDE.md`（Goal / Milestones / Task / Hardware / Compute / Conventions，建议目录 `firmware/ tactile/ policy/ data/ experiments/ docs/`）。

### 2. 状态更正
- **Thomas：板子到了焊好了，baseline 没搞。**
- Claude 说 10/30 记录里写的是"已经在 cluster 训 ACT"，Thomas 要原文；Claude 查到那句话是 Claude 自己说的，不是 Thomas 的原话。
- **Thomas 澄清：那是普通的 ACT，只是说明可以在 cluster 上训，不是 SURF 的 baseline。** 记录改为：训过普通 ACT（cluster 能用），SURF 的 vision-only ACT baseline 还没训。

### 3. "你别急"，以及 Nano / F411 / F103 的混乱
- Claude 一下跳到"F411 能读到数据了吗"，**Thomas：刚焊完，中间还有很多步骤，怎么直接跳到这？**
- Claude 随口说"上电看电流"，Thomas 骂。Claude 反问下一步，Thomas："背景你都知道，步骤你自己列。"
- Claude 列步骤，里面写了"如果手上有 Nano，先插 Nano 跑官方 firmware"。**Thomas："我有 Nano 干嘛折腾 F411？而且 F411 早就说过不用了，要换了。"**
- Claude 又误读成"有 Nano，用官方方案"，改了记录；**Thomas："我什么时候跟你说过用 Nano？"**
- Claude 承认"Nano 够用"是自己 10/30 的建议，被当成了决定。
- **Thomas：换 F103。没有 Nano 才要用 STM32。** 记录写明：F103 跳线接 Nano header，没有 Nano，以后别再提 Nano 方案。

### 4. 3.3V 能不能带动
- Claude 说要"确认供电，板上其他器件"。**Thomas：板上不就两种 74HC 吗（一颗大的 4067、四颗 595）？你说都能工作，到底在担心什么？**
- Claude：只在板子 5V 供电时有问题（74HC 5V 下高电平阈值约 3.5V；ADC 过压）。3.3V 供电两个问题都没有。
- **Thomas：你对这块板什么都不知道，自己下载一下。**
- Claude 下载到 `SURF/reference/`：FlexiTac_Hardware_Repo 的 zip（`readme.md`、`32_16_fast.ino`、`fast_32_16.py`、`image.png`），hardware guide 的 txt/html 导出，读出板 `tactile_reading_board_32x16.pdf`（原理图）、`BOM_32x16.csv`、`Gerber_16_32.zip`。
- **读出板结论：** 4×SN74HC595 级联驱动 32 列（SC1-32），1×CD74HC4067 从 16 行（SR1-16）选一行到 A0，A0 上一个下拉电阻 R1（原理图 20k，BOM 10k）。没有别的有源器件。VCC 网络接 Nano header 的 +5V 引脚。D2 = 595 SER，D3 = SRCLK+RCLK（连在一起），D4-D7 = mux S0-S3，D8 = mux E#（低有效），A0 = 模拟输出；D9 不用；#OE 接 GND，#SRCLR 接 VCC。官方 firmware 2 Mbaud，帧 = 0xAA 0x55 + 512 字节（8-bit）。
- **Thomas："3.3 供电没啥炸的可能。"** Claude 同意，提醒别接 F103 的 5V 引脚。

### 5. F103 firmware 初稿
- Thomas 的 F103 是"别的最小系统板"；开发环境：**CubeMX template + VS Code 插件**。
- Claude 写了 `firmware/tactile_scan.c/.h` + `README.md`（当时：USB CDC 输出，帧格式同官方，`SETTLE_US 0`，12-bit 右移 4 位成 8-bit，ratiometric）。引脚：PB10 SER、PB11 CLK、PB12-15 S0-S3、PB1 E#、PA0 ADC，板子 +5V 引脚接 3.3V。未在硬件上测试。
- Thomas 打"？"，又问"你觉得最小系统板上有 ch340 吗"、"STM32 最小系统板不一般都是 USB 只供电吗"。
- Claude：常见 F103 板 USB D+/D- 接 PA12/PA11，硬件能传数据，只是出厂 bootloader 不走 USB 所以看起来只供电。
- Thomas 发了板子原理图：Type-C D-/D+ 各串 22Ω（UR2、UR3）到 PA11/PA12，D+ 有上拉（UR5，阻值看不清，规范要 1.5k），8 MHz 晶振 Y2，LED PC13，P2 是 SWD（3V3、SWDIO、SWCLK、GND），芯片标 C6T6/C8T6（C6 只有 32KB flash，要确认）。
- （后来在对话 5 里改成 USART1 + CH343，2 Mbaud；见 HANDOFF.md。）

### 6. Pad 组装和安装
- **Thomas：FPC 中间要垫那个黑的压敏材料（Velostat），夹一层再用胶带缠，是吧？** Claude：对。官方流程：两片 FPC 先各自贴到冷裱过塑膜上对齐、露铜电极面朝里；Velostat 剪得比感应区略大；四边 Kapton 封住。没有过塑膜只用 Kapton 也能先用。
- **Thomas：装 SO-101 上两边都要还是一边？** Claude：一边够（TacVLA 也是一根手指；filter 用总压力 + 位置误差）。代价：接触只先碰到没贴 pad 的一侧时 tactile 会晚。
- Claude 说"贴固定爪，要量接触面"，**Thomas："怎么又扯到固定爪能不能放下？"** Claude 又说"10/30 定了原装硬 jaw"，**Thomas："怎么会是原装硬 jaw 呢……"**
- Claude 查到"原装硬 jaw"也是 Claude 自己的总结。**Thomas：LeFlexiTac 那个，很明显。** 记录：pad 装 **LeFlexiTac tactile Moving Jaw**（+ 它的 Wrist Roll），只贴这一边，不是原装 jaw。LeFlexiTac 文档确认：只有一块 pad，在 moving jaw 上；Wrist Roll 替换原装 SO10X wrist。
- **Thomas："怎么又变成我买 FPC 了？"** → 不是买的，是拿 FlexiTac 开源 Gerber 自己在 JLC 打样的（中间因 "no drill in your file" 被取消过）。

## 这次对话里 Thomas 的纠正
- 普通 ACT ≠ SURF baseline；SURF baseline 没训。
- 刚焊完别跳步。
- 没有 Nano；F411 → F103；别再提 Nano 方案。
- 板上只有 74HC 两种芯片，别凭空担心"其他器件"；资料自己下载。
- Pad 装 LeFlexiTac Moving Jaw（显然），不是原装 jaw，也不是固定爪。
- FPC 是自己打样的，不是买的。
