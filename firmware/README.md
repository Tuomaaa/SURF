# F103 readout firmware (port of 32_16_fast.ino)

Untested on hardware. Drop `tactile_scan.c/.h` into a CubeMX project.

## CubeMX
- RCC: HSE crystal. Clock: SYSCLK 72 MHz, APB2 72 MHz, ADC prescaler /6 (12 MHz).
- SYS: Debug = Serial Wire.
- ADC1: IN0 (PA0). Single conversion, software trigger, sampling time 55.5 cycles.
- USART1: Asynchronous, 2000000 baud, 8N1 (PA9 TX, PA10 RX). BRR = 72M/(16*2M) = 2.25, exact. Add DMA request USART1_TX (normal mode), enable its interrupt and the USART1 global interrupt.
- GPIO output, push-pull, speed high: PB10 (SER), PB11 (SRCLK/RCLK), PB12-PB15 (mux S0-S3), PB1 (mux E#).

- Optional: PC13 GPIO_Output, User Label `LED` (onboard blue LED blinks in every mode).

## Bring-up / debug modes (`#define TACTILE_DEBUG` at top of tactile_scan.c, default 1)
1. `1`: text `alive N adc=...` at 5 Hz. Serial terminal at 2000000. Checks flash, clock, UART, ADC.
2. `2`: one taxel (DBG_ROW, DBG_COL) at 10 Hz. Press it, value should jump.
3. `3`: full scan, prints max taxel (row, col, adc). Press spots one at a time to check mapping.
4. `0`: normal binary stream for fast_32_16.py heatmap.

## main.c
```c
/* USER CODE BEGIN Includes */
#include "tactile_scan.h"
/* USER CODE BEGIN 2 */
tactile_init();
/* inside while(1), USER CODE BEGIN 3 */
tactile_loop();
```

## Wiring (Nano header -> F103)
| Header | Function | F103 |
|---|---|---|
| +5V | board VCC | 3.3V |
| GND | GND | GND |
| D2 | 595 SER | PB10 |
| D3 | 595 SRCLK+RCLK | PB11 |
| D4-D7 | mux S0-S3 | PB12-PB15 |
| D8 | mux E# | PB1 |
| A0 | analog out | PA0 |

PA9 (TX) -> USB-TTL RX, GND shared. Adapter must do 2 Mbaud (CH340 / FT232R yes, plain CP2102 no).

### This board (STM32F103C8T6 core board, Type-C on native USB PA11/PA12, no onboard USB-UART)
Verified against the FlexiTac readout schematic (Nano D2=SER, D3=SRCLK+RCLK tied, D4-D7=S0-S3, D8=E#, A0=COMMON w/ 20k pulldown; board VCC net is on the Nano **+5V** pin, 3V3 pin is unconnected).
| Signal | F103 | Header pin |
|---|---|---|
| readout +5V pin | VCC3V3 | P3-18 or P4-1 |
| GND | GND | P3-19/20, P4-2 |
| SER | PB10 | P3-15 |
| CLK | PB11 | P3-16 |
| S0..S3 | PB12..PB15 | P4-20, 19, 18, 17 |
| E# | PB1 | P3-14 |
| A0 | PA0 | P3-5 |
| CH343 RX | PA9 | P4-15 |
| CH343 TX (optional) | PA10 | P4-14 |

CH343 IO level = 3.3V. Power from exactly one source: CH343 3.3V out -> VCC3V3, OR Type-C, never both; when flashing with ST-Link connect only SWDIO/SWCLK/GND (P2).
Later option: USB CDC over the Type-C instead of CH343 (needs D+ 1.5k pull-up on board; unverified).

## Host
`fast_32_16.py` (set `PORT = "COMx"`, BAUD already 2_000_000) or `flexitac-heatmap --port COMx`.

## Rough timing
ADC 12 MHz, 55.5 + 12.5 cycles = 5.7 us/sample, x512 = ~2.9 ms/frame, plus HAL overhead. Expect a few hundred Hz; measure with `flexitac-stream`.
