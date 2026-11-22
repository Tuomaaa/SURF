/*
 * FlexiTac 32x16 readout board -> STM32F103, port of 32_16_fast.ino
 * Output: USART1 TX (PA9) via DMA, 2 Mbaud 8N1, frame = 0xAA 0x55 + 512 bytes (8-bit),
 *         same as official firmware, so fast_32_16.py / flexitac should work unchanged
 *         through a USB-TTL adapter that supports 2 Mbaud (CH340 / FT232R ok, plain CP2102 no).
 *
 * Pin map (Nano header -> F103):
 *   D2  595 SER            -> PB10
 *   D3  595 SRCLK+RCLK     -> PB11
 *   D4..D7 mux S0..S3      -> PB12..PB15
 *   D8  mux E# (active low)-> PB1
 *   A0  analog out         -> PA0 (ADC1_IN0)
 *   +5V (board VCC)        -> 3.3V
 *   GND                    -> GND
 *
 * NOT TESTED ON HARDWARE.
 */
#include "main.h"
#include "tactile_scan.h"
#include <stdio.h>

/* ---------- debug modes ----------
 * 0 = normal binary stream (0xAA 0x55 + 512 bytes) for fast_32_16.py
 * 1 = text: heartbeat + raw ADC on PA0 (row 0 / col 0 selected), 5 Hz.
 *     Checks: flashing, clock, UART at 2M, ADC alive.
 * 2 = text: one fixed taxel DBG_ROW / DBG_COL, 10 Hz. Press it, value should jump.
 * 3 = text: full scan, print the max taxel (row, col, value), 10 Hz.
 *     Press one spot at a time to check the row/col mapping.
 * 4 = slow 595 test for a multimeter: SER held high, SRCLK/RCLK toggles
 *     every 1 s, row 0 selected. QA..QH fill with 1 one per second.
 * Open any serial terminal at 2000000 baud for modes 1-4.
 * If PC13 is set up in CubeMX as GPIO_Output with User Label "LED",
 * the onboard LED blinks in every mode. */
#ifndef TACTILE_DEBUG
#define TACTILE_DEBUG 0
#endif
#define DBG_ROW 0
#define DBG_COL 0

extern ADC_HandleTypeDef hadc1;
extern UART_HandleTypeDef huart1;

#define ROWS        16
#define COLS        32
#define FRAME_LEN   (2 + ROWS * COLS)

#define SER_PIN     GPIO_PIN_10   /* PB10 */
#define CLK_PIN     GPIO_PIN_11   /* PB11 */
#define EN_PIN      GPIO_PIN_1    /* PB1, mux E# */
#define MUX_SHIFT   12            /* S0..S3 = PB12..PB15 */

/* Extra wait after each column shift before sampling, in us. 0 = none.
 * Tune later: increase until readings stop changing. */
#define SETTLE_US   20

static uint8_t frame[2][FRAME_LEN];
static int cur = 0;

/* ---------- helpers ---------- */

static inline void short_wait(void)
{
    /* 74HC595 at 3.3V needs a clock pulse of roughly tens of ns; pad a bit. */
    __NOP(); __NOP(); __NOP(); __NOP(); __NOP(); __NOP(); __NOP(); __NOP();
}

static void delay_us(uint32_t us)
{
    uint32_t start = DWT->CYCCNT;
    uint32_t ticks = us * (SystemCoreClock / 1000000U);
    while ((DWT->CYCCNT - start) < ticks) { }
}

static inline void set_ser(int v)
{
    GPIOB->BSRR = v ? SER_PIN : ((uint32_t)SER_PIN << 16);
}

static inline void clk_pulse(void)
{
    GPIOB->BSRR = CLK_PIN;
    short_wait();
    GPIOB->BSRR = (uint32_t)CLK_PIN << 16;
    short_wait();
}

/* Same as shiftColumn() in the .ino. SRCLK and RCLK are tied, so the
 * storage register lags by one clock; that's why the original clocks twice
 * before the first read. Keep the exact sequence. */
static inline void shift_column(int is_first)
{
    if (is_first) set_ser(1);
    short_wait();
    clk_pulse();
    if (is_first) set_ser(0);
}

static inline void set_row(uint32_t r)
{
    uint32_t bits = r & 0xF;
    GPIOB->BSRR = (bits << MUX_SHIFT) | (((~bits) & 0xF) << (MUX_SHIFT + 16));
}

static inline uint16_t read_adc(void)
{
    HAL_ADC_Start(&hadc1);
    HAL_ADC_PollForConversion(&hadc1, 1);
    return (uint16_t)HAL_ADC_GetValue(&hadc1);
}

/* ---------- debug helpers ---------- */

static void dbg_print(const char *buf, int n)
{
    while (huart1.gState != HAL_UART_STATE_READY) { }
    HAL_UART_Transmit(&huart1, (uint8_t *)buf, (uint16_t)n, 100);
}

static void led_toggle(void)
{
#ifdef LED_Pin
    HAL_GPIO_TogglePin(LED_GPIO_Port, LED_Pin);
#endif
}

/* Select one taxel and leave it selected. */
static void select_taxel(uint32_t r, uint32_t c)
{
    set_row(r);
    shift_column(1);
    shift_column(0);
    for (uint32_t i = 0; i < c; i++) shift_column(0);
}

/* ---------- public ---------- */

void tactile_init(void)
{
    /* DWT cycle counter for delay_us */
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;

    HAL_ADCEx_Calibration_Start(&hadc1);

    /* Longest sampling time: sensor + 20k pulldown is a high-impedance source. */
    ADC_ChannelConfTypeDef ch = {0};
    ch.Channel = ADC_CHANNEL_0;
    ch.Rank = ADC_REGULAR_RANK_1;
    ch.SamplingTime = ADC_SAMPLETIME_239CYCLES_5;
    HAL_ADC_ConfigChannel(&hadc1, &ch);

    set_ser(0);
    GPIOB->BSRR = (uint32_t)CLK_PIN << 16;
    /* Only one mux on this board: keep it enabled (E# low) the whole time. */
    GPIOB->BSRR = (uint32_t)EN_PIN << 16;
}

void tactile_loop(void)
{
#if TACTILE_DEBUG == 1
    static uint32_t n = 0;
    char buf[64];
    select_taxel(0, 0);
    uint16_t v = read_adc();
    int len = snprintf(buf, sizeof buf, "alive %lu  adc=%u\r\n", (unsigned long)n++, v);
    dbg_print(buf, len);
    led_toggle();
    HAL_Delay(200);
    return;
#elif TACTILE_DEBUG == 2
    char buf[64];
    select_taxel(DBG_ROW, DBG_COL);
    if (SETTLE_US) delay_us(SETTLE_US);
    uint16_t v = read_adc();
    int len = snprintf(buf, sizeof buf, "r%d c%d adc=%u\r\n", DBG_ROW, DBG_COL, v);
    dbg_print(buf, len);
    led_toggle();
    HAL_Delay(100);
    return;
#elif TACTILE_DEBUG == 3
    char buf[64];
    uint16_t best = 0; uint32_t br = 0, bc = 0;
    for (uint32_t r = 0; r < ROWS; r++) {
        set_row(r);
        shift_column(1);
        shift_column(0);
        for (uint32_t c = 0; c < COLS; c++) {
            if (SETTLE_US) delay_us(SETTLE_US);
            uint16_t v = read_adc();
            if (v > best) { best = v; br = r; bc = c; }
            shift_column(0);
        }
    }
    int len = snprintf(buf, sizeof buf, "max r%lu c%lu adc=%u\r\n",
                       (unsigned long)br, (unsigned long)bc, best);
    dbg_print(buf, len);
    led_toggle();
    HAL_Delay(100);
    return;
#elif TACTILE_DEBUG == 4
    static int clk = 0;
    static uint32_t n = 0;
    char buf[64];
    set_row(0);
    set_ser(1);
    clk ^= 1;
    GPIOB->BSRR = clk ? CLK_PIN : ((uint32_t)CLK_PIN << 16);
    int len = snprintf(buf, sizeof buf, "t=%lu SER=1 CLK=%d adc=%u\r\n",
                       (unsigned long)n++, clk, read_adc());
    dbg_print(buf, len);
    HAL_Delay(1000);
    return;
#endif

    uint8_t *f = frame[cur];
    int k = 2;
    f[0] = 0xAA;
    f[1] = 0x55;

    for (uint32_t r = 0; r < ROWS; r++) {
        set_row(r);
        shift_column(1);
        shift_column(0);
        for (uint32_t c = 0; c < COLS; c++) {
            if (SETTLE_US) delay_us(SETTLE_US);
            /* 12-bit -> 8-bit. VCC = ADC ref = 3.3V, so scale matches the
             * Nano (5V VCC, 5V ref): the readout is ratiometric. */
            f[k++] = (uint8_t)(read_adc() >> 4);
            shift_column(0);
        }
    }

    /* Send via DMA. Wait for the previous frame to finish; double buffer
     * lets the next scan run while this one is going out.
     * 514 bytes at 2 Mbaud = ~2.6 ms, shorter than one scan. */
    while (huart1.gState != HAL_UART_STATE_READY) { }
    HAL_UART_Transmit_DMA(&huart1, f, FRAME_LEN);
    cur ^= 1;
}
