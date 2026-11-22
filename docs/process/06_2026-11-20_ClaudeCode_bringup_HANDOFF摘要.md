# 06：Claude Code 里的 bring-up（11/20 到 11/21）

- 来源：本地 `SURF/HANDOFF.md`（Claude Code 写，最后更新 2026-11-21）和 `tactile/` 里的脚本、`legtest_result.txt`。这部分不在 claude.ai 的对话里，以 `HANDOFF.md` 原文为准，这里只做摘要。

## 已验证
- 编译：VS Code STM32 bundle（`~/AppData/Local/stm32cube/bundles`，gnu-tools-for-stm32 14.3.1、cmake、ninja）。在 `firmware/` 下 `cmake --preset Debug && cmake --build --preset Debug`。
- 烧录：`STM32_Programmer_CLI -c port=SWD mode=UR -w build/Debug/firmware.elf -v -rst`。ST-Link 只在烧录时插。
- 串口：CH343 = **COM13**，2 Mbaud。Mode 0 流：514 字节帧，无错位。
- 595 链：修了 CLK 短路后正常（mode 4 表笔检查全对）。
- 列映射：U2 QA → c0，U3 QA → c8，U3 QB → c9。列按 SC1..SC32 顺序，不需要重映射。
- 行 0（4067 I0）验证过，其余 15 个 mux 通道在旧板上没验证。

## 旧读出板：行 FPC 故障
- 用 U2 QA 的线碰行 FPC 电极：只有 r5、r7、r8、r9、r10 导通，不连续，不是 FPC 厚度/松动能解释的。
- Thomas 的诊断：FPC1 连接器焊点问题（先焊两角，中间翘起，冷焊）。
- 决定重焊一块新读出板。Mouser 的料用完了，补货在 todo 里（td-5mnf）。

## 新读出板（11/21）
- 已焊，杜邦线修过（A0、D4/D5 对调、D7）。Mux 侧 OK：r0-r11 腿测通过。Sensor 行 FPC 只有 12 pin，r12-r15 不用。
- **32-pin 连接器**：每次返修后约 1/3 的脚开路，最后一次返修掉了两个脚。**FPC 连接器用完了。** `legtest_result.txt` 里 cols 模式 0/32 通过。
- 怀疑的根因（**未验证**）：板子 footprint 是按 BOM 里 LCSC 的料设计的（FFC05001-16SBB124W5M C2856801、THD0515-32CL-SN C283153），实际用的是 Mouser 的 Hirose FH12。板上 FPC2 焊盘 0.3×1.2 mm、0.5 mm pitch，安装焊盘 1.5×1.8 mm，在信号焊盘排后 2.7 mm；FH12（KiCad 库）安装片离信号排 3.25 mm（32-pin），16-pin 差约 0.85 mm。FH12 datasheet 没拿到。
- **决定：用 JLC PCBA 重新下一块读出板**，用 Thomas 的 JLC 料库存。下单文件在 `reference/readout_board_32x16/jlc_order/`（官方 FlexiTac bundle：Gerber 和我们的一样，BOM，CPL；CPL 里 R1 20k 改成 10k）。JLC 预览里检查连接器方向（两个都转了 180°）。Nano header 是通孔，手焊。排期在 todo td-5mnf。
- **等板期间做 vision-only ACT baseline。**

## 新板到了之后的顺序（HANDOFF 原计划）
1. 上电检查，mode 4 表笔查 595 链。
2. 插 FPC 之前：mode 0 + `python tactile/rawview.py COM13 255`，用 U2 QA 的线碰 FPC1 连接器的 1..16 脚，第 k+1 脚应该点亮 c0 的 rk，16 个都要亮。不亮就查 4067 I 脚到连接器的通断（I0-I7 = 4067 pin 9..2，I8-I15 = pin 23..16）。
3. 同样查 FPC2（从 4067 pin 9 / I0 接线碰每个脚，选 row 0）。
4. 插 FPC：单 FPC 电极测试 → 两 FPC 直接接触（不加膜）→ 加 Velostat。
5. Heatmap（`tactile/heatmap.py COM13`），然后调或回退 SETTLE_US / 采样时间。

## Firmware 当前状态
- `Core/Src/tactile_scan.c`：烧的是 `TACTILE_DEBUG 0`（二进制流），`SETTLE_US 20`，ADC 采样 239.5 cycles（在 tactile_init 里设）。测试值，没调过。
- Debug mode 0-4（4 = 595 链表笔检查）。

## 工具脚本（`tactile/`）
- `rawview.py [PORT] [FULL_SCALE]`：实时原始图，无基线无阈值。
- `rawprobe.py [PORT] [SECONDS]`：最大 taxel 和统计，文字输出。
- `heatmap.py [PORT]`：官方 `fast_32_16.py` 加端口参数。
- `legtest.py [PORT] cols|rows [TH]`：腿测，记录哪些脚亮。
