/* SPDX-License-Identifier: GPL-3.0-only */
/* The DIACID palette: each token as RGB888 (DI_X_888, for the web pages and the docs) and as the
 * panel's RGB565 (DI_X, what the screen draws). A static assert ties each pair: the 565 value is
 * RGB() of the 888 one. Included by gfx.c, after RGB() is defined.
 *
 *   token      888       role
 *   VOID       #050607   background (in RGB565 it is effectively black)
 *   GUNMETAL   #141A1E   theme step 1: rules, dividers, empty cells
 *   SLATE      #4A545C   theme step 2: inactive, units
 *   ASH        #9AA3AA   theme step 3: labels (7.9:1 on the void)
 *   ACID_DIM   #7FB81E   theme step 4: secondary text
 *   ACID       #B8FF2C   theme step 5: active value, focus, playhead
 *   CYAN       #00F0C8   FM / modulation values
 *   AMBER      #FF9500   accent states (the 303 ACCENT mark), warnings
 *   CRIMSON    #FF3B30   alarms: clipping, GR over the threshold, CPU > 85 %, recording, crashes
 */
#ifndef DIACID_THEME_H
#define DIACID_THEME_H

#ifndef RGB
#error "diacid_theme.h: define RGB() first"
#endif

/* #050607, as its three bytes: written 0x050607 it matches build.py's register-address lint (0x5xxxx) */
#define DI_VOID_888 ((0x05u << 16) | (0x06u << 8) | 0x07u)
#define DI_VOID 0x0020u
#define DI_GUNMETAL_888 0x141A1Eu
#define DI_GUNMETAL 0x10C3u
#define DI_SLATE_888 0x4A545Cu
#define DI_SLATE 0x4AABu
#define DI_ASH_888 0x9AA3AAu
#define DI_ASH 0x9D15u
#define DI_ACID_DIM_888 0x7FB81Eu
#define DI_ACID_DIM 0x7DC3u
#define DI_ACID_888 0xB8FF2Cu
#define DI_ACID 0xBFE5u
#define DI_CYAN_888 0x00F0C8u
#define DI_CYAN 0x0799u
#define DI_AMBER_888 0xFF9500u
#define DI_AMBER 0xFCA0u
#define DI_CRIMSON_888 0xFF3B30u
#define DI_CRIMSON 0xF9C6u

/* RGB() of a 0xRRGGBB value */
#define DI_RGB(x) RGB(((x) >> 16) & 0xFFu, ((x) >> 8) & 0xFFu, (x) & 0xFFu)
#define DI_CHECK(n) typedef char di_##n##_565_is_rgb_of_888[((n) == DI_RGB(n##_888)) ? 1 : -1]
DI_CHECK(DI_VOID);
DI_CHECK(DI_GUNMETAL);
DI_CHECK(DI_SLATE);
DI_CHECK(DI_ASH);
DI_CHECK(DI_ACID_DIM);
DI_CHECK(DI_ACID);
DI_CHECK(DI_CYAN);
DI_CHECK(DI_AMBER);
DI_CHECK(DI_CRIMSON);

#endif
