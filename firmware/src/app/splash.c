/* SPDX-License-Identifier: GPL-3.0-only */
/* The boot screen (#53): the DIACID wordmark and, under it, HOOC-(CH2)n-COOH as a skeletal formula in a
 * 240 x 56 strip. An acid "bond pulse" runs from the middle of the chain out to both carboxyl groups
 * (gunmetal -> acid), then an H+ (cyan) lifts off each end. Pure drawing: splash_frame(t_ms) draws what
 * the screen shows t_ms after the splash began, from nothing but t_ms. No state, no new global, no heap;
 * the strip is gfx.c's cv_px. Colours are the DIACID tokens directly (diacid_theme.h): boot runs before the
 * project's theme is read. Frames fall every SPLASH_STEP_MS inside SPLASH_ANIM_MS (main_fm1.c's loop); the
 * finished frame then stays on to SPLASH_MS, so the wordmark can be read. */
#define SPLASH_ANIM_MS 300u                 /* the animation: frames 0, 30 .. 270 */
#define SPLASH_MS 1500u                     /* the wait before ui_init: the animation, then its last frame held */
#define SPLASH_STEP_MS 30u                  /* one frame: 10 in the 300 ms */
#define SPL_PULSE_MS 150u                   /* the pulse crosses the chain */
#define SPL_LIFT_MS 120u                    /* then the H+ lift off (done at frame 270; it stays to the end, SPLASH_MS) */
#define SPL_Y0 120u                         /* the strip's screen row: under the wordmark (rows 96-119) */
#define SPL_H 56u                           /* and above the crash notice (rows 176-) */
#define SPL_SUB_Y 220u                      /* the parts line, below the crash notice (rows 176-211) */
#define SPL_HY 40                           /* the OH / HO label's row in the strip */

/* quarter sine, 0..256 in 16 steps: the ease-out of the pulse and of the H+ */
static const uint16_t SPL_EASE[17] = {0, 25, 50, 74, 98, 121, 142, 162, 181, 198, 213, 226, 237, 245, 251, 255, 256};
/* the left half of the chain from its middle: the zigzag's vertices, then the carboxyl's OH bond end */
static const uint8_t SPL_QX[5] = {120, 100, 80, 60, 60};
static const uint8_t SPL_QY[5] = {18, 30, 18, 30, 41};

static uint32_t spl_ease(uint32_t t, uint32_t span)         /* 0..256 */
{
    uint32_t x, i, f;
    if (t >= span)
        return 256u;
    x = t * 256u / span;
    i = x >> 4;
    f = x & 15u;
    return SPL_EASE[i] + (((uint32_t)SPL_EASE[i + 1u] - SPL_EASE[i]) * f >> 4);
}

static uint16_t spl_mix(uint16_t a, uint16_t b, uint32_t w)     /* a -> b, w 0..256, per RGB565 channel */
{
    uint32_t v = 256u - w;
    uint32_t r = ((uint32_t)(a >> 11) * v + (uint32_t)(b >> 11) * w) >> 8;
    uint32_t g = ((uint32_t)((a >> 5) & 63u) * v + (uint32_t)((b >> 5) & 63u) * w) >> 8;
    uint32_t n = ((uint32_t)(a & 31u) * v + (uint32_t)(b & 31u) * w) >> 8;
    return (uint16_t)((r << 11) | (g << 5) | n);
}

/* the right half is the left's mirror (column 239 - x); a bond is two columns wide, toward the middle */
static int32_t spl_mx(uint32_t s, int32_t x) { return s ? 239 - x : x; }

static void spl_bond(uint32_t s, int32_t x0, int32_t y0, int32_t x1, int32_t y1, uint16_t c)
{
    int32_t d = s ? -1 : 1;
    cv_line(spl_mx(s, x0), y0, spl_mx(s, x1), y1, c);
    cv_line(spl_mx(s, x0) + d, y0, spl_mx(s, x1) + d, y1, c);
}

static void spl_text(uint32_t s, int32_t cx, int32_t y, const char *t, uint16_t c)  /* centred on column cx */
{
    cv_text(spl_mx(s, cx) - text_w(&FONT_XS, t) / 2, y, &FONT_XS, t, c);
}

/* one half of the formula: bonds and labels as lit by the pulse (cc[1..4]), the head, the H+ */
static void spl_half(uint32_t s, uint32_t t, uint32_t hp, const uint16_t *cc)
{
    uint32_t j;
    int32_t ow = text_w(&FONT_XS, "O"), hw = text_w(&FONT_XS, "H"), ox, hx, hy;
    uint32_t e = t >= SPL_PULSE_MS ? spl_ease(t - SPL_PULSE_MS, SPL_LIFT_MS) : 0u;
    for (j = 0; j < 3u; j++)
        spl_bond(s, SPL_QX[j], SPL_QY[j], SPL_QX[j + 1u], SPL_QY[j + 1u], cc[j + 1u]);
    spl_bond(s, SPL_QX[3], SPL_QY[3], SPL_QX[4], SPL_QY[4], cc[4]);                 /* C-OH */
    spl_bond(s, 60, 30, 49, 24, cc[4]);                                             /* C=O: two parallel bonds */
    spl_bond(s, 58, 33, 47, 27, cc[4]);
    spl_text(s, 43, 16, "O", cc[4]);
    ox = spl_mx(s, 60) - ow / 2;                                                    /* the OH's O, and its H beside it */
    hx = s ? ox + ow : ox - hw;
    hy = SPL_HY;
    cv_text(ox, SPL_HY, &FONT_XS, "O", cc[4]);
    if (e) {                                                                        /* the H+ lifts off, out and a little up (clear of the C=O) */
        int32_t k = (int32_t)e;
        hx += (s ? 1 : -1) * (36 * k >> 8);
        hy -= 10 * k >> 8;
        cv_text(hx, hy, &FONT_XS, "H", spl_mix(DI_ACID, DI_CYAN, e));
        cv_rect(hx + hw + 1, hy + 4, 5, 1, DI_CYAN);                                /* its + */
        cv_rect(hx + hw + 3, hy + 2, 1, 5, DI_CYAN);
        if (e >= 128u)                                                              /* what it left: O- */
            cv_rect(s ? ox + ow : ox - 5, SPL_HY + 4, 4, 1, DI_ACID);
    } else {
        cv_text(hx, hy, &FONT_XS, "H", cc[4]);
    }
    if (hp && hp < 1024u) {                                                         /* the pulse's head */
        uint32_t d = hp >> 8, f = hp & 255u;
        int32_t px = SPL_QX[d] + ((int32_t)SPL_QX[d + 1u] - SPL_QX[d]) * (int32_t)f / 256;
        int32_t py = SPL_QY[d] + ((int32_t)SPL_QY[d + 1u] - SPL_QY[d]) * (int32_t)f / 256;
        cv_rect(spl_mx(s, px) - 1, py - 1, 3, 3, DI_ACID);
    }
}

static void splash_frame(uint32_t t_ms)
{
    uint32_t hp = spl_ease(t_ms, SPL_PULSE_MS) * 4u, j, s;
    uint16_t cc[5];
    for (j = 1; j <= 4u; j++) {                                                     /* bond j lights as the head crosses it */
        uint32_t lo = (j - 1u) * 256u, w = hp > lo ? hp - lo : 0u;
        cc[j] = spl_mix(DI_GUNMETAL, DI_ACID, w > 256u ? 256u : w);
    }
    if (!t_ms) {                                                                    /* the two text lines: frame 0 only */
        draw_text_box(0, 96, 240, &FONT_M, "DIACID", DI_ACID, 1);
        draw_text_box(0, SPL_SUB_Y, 240, &FONT_S, "303 303 STAB SUB PAD", DI_ASH, 1);   /* as before, now below the formula */
    }
    cv_begin(240, SPL_H, C_BLACK);
    for (s = 0; s < 2u; s++)
        spl_half(s, t_ms, hp, cc);
    cv_rect(90, 6, 1, 35, cc[2]);                                                   /* [ (CH2) ]n around the repeat */
    cv_rect(90, 6, 4, 1, cc[2]);
    cv_rect(90, 40, 4, 1, cc[2]);
    cv_rect(149, 6, 1, 35, cc[2]);
    cv_rect(146, 6, 4, 1, cc[2]);
    cv_rect(146, 40, 4, 1, cc[2]);
    cv_text(153, 30, &FONT_XS, "n", cc[2]);
    cv_blit(0, SPL_Y0);
    lcd_sync();
}
