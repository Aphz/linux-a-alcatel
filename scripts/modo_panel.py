#!/usr/bin/env python3
"""Simula los registros que escribiría mainline (mtk_dsi per_line_lp + mipi-tx mt8173/mt2701)
para un modo de panel y los compara con el volcado de Android de fábrica.
Uso: python3 modo_panel.py            -> busca el modo y muestra la tabla
     python3 modo_panel.py --test     -> autoprueba
Nada de esto toca la tablet."""
import sys

ANDROID = {  # registros DSI leídos con Android de fábrica (7 dic)
    "MODE_CTRL": 0x3, "TXRX_CTRL": 0x0001003c, "PSCTRL": 0x00030960,
    "VSA_NL": 4, "VBP_NL": 8, "VFP_NL": 8, "VACT_NL": 1280,
    "HSA_WC": 0, "HBP_WC": 400, "HFP_WC": 60,
    "TIMECON0": 0x0f080404, "TIMECON1": 0x18140610, "TIMECON2": 0x0f160000, "TIMECON3": 0x00081803,
    "PLL_CON0.txdiv0": 1, "PLL_CON2": 0x44ec4ec4,
}
LANES, BPP = 4, 3


def phy_mainline(rate):
    m = -(-rate // 1_000_000)
    t = dict(lpx=60 * m // 8000 + 1, prep=(80 * m + 4000) // 8000)
    t["zero"] = (170 * m + 10000) // 8000 + 1 - t["prep"]
    t["trail"] = t["prep"] + 1
    t["exit"] = 2 * t["lpx"] + 1
    cp = 70 * m // 8000
    regs = {
        "TIMECON0": t["lpx"] | t["prep"] << 8 | t["zero"] << 16 | t["trail"] << 24,
        "TIMECON1": (4 * t["lpx"] - 2) | (t["lpx"] + 2) << 8 | (4 * t["lpx"]) << 16 | t["exit"] << 24,
        "TIMECON2": 1 << 8 | (cp * 4) << 16 | cp << 24,
        "TIMECON3": cp | (cp + 8) << 8 | (2 * cp) << 16,
    }
    return t, regs


def phy_android():
    # Mismos campos, decodificados del volcado: lo que habría que forzar para calzar 1:1.
    a = ANDROID
    t = dict(lpx=a["TIMECON0"] & 0xff, prep=a["TIMECON0"] >> 8 & 0xff, zero=a["TIMECON0"] >> 16 & 0xff,
             trail=a["TIMECON0"] >> 24, exit=a["TIMECON1"] >> 24)
    return t, {k: a[k] for k in ("TIMECON0", "TIMECON1", "TIMECON2", "TIMECON3")}


def horiz(hfp, hsync, hbp, t, no_eot=False):
    hsa = (hsync * BPP - 10) & 0xffffffff
    hbp_b = (hbp + hsync) * BPP - 10
    cyc = t["lpx"] + t["prep"] + t["zero"] + t["exit"] + 3
    d = 18 + (0 if no_eot else 2)
    hfp_b = hfp * BPP
    fb = hfp_b + hbp_b
    dpb = cyc * LANES + d
    if fb <= dpb:
        return None
    return hsa, hbp_b - dpb * hbp_b // fb, hfp_b - dpb * hfp_b // fb


def pll(rate):
    txdiv, txdiv0 = (1, 0) if rate >= 500e6 else (2, 1) if rate >= 250e6 else (4, 2)
    return txdiv0, ((rate * 2 * txdiv) << 24) // 26_000_000


def regs_for(clock_khz, hfp, hsync, hbp, vfp, vsync, vbp, phy="mainline"):
    rate = -(-clock_khz * 1000 * 24 // LANES)
    t, r = phy_mainline(rate) if phy == "mainline" else phy_android()
    h = horiz(hfp, hsync, hbp, t)
    if h is None:
        return None
    txdiv0, pcw = pll(rate)
    r.update({"MODE_CTRL": 3, "TXRX_CTRL": (0xf << 2) | 1 << 16, "PSCTRL": 3 << 16 | 800 * BPP,
              "VSA_NL": vsync, "VBP_NL": vbp, "VFP_NL": vfp, "VACT_NL": 1280,
              "HSA_WC": h[0], "HBP_WC": h[1], "HFP_WC": h[2], "PLL_CON0.txdiv0": txdiv0, "PLL_CON2": pcw})
    return r


def best_clock():
    # clock (kHz) entero cuyo PCW queda más cerca del de Android
    return min(range(74000, 75500), key=lambda c: abs(pll(-(-c * 1000 * 24 // LANES))[1] - ANDROID["PLL_CON2"]))


def search(phy):
    clk = best_clock()
    sols = []
    for hsync in range(1, 40):
        for hbp in range(1, 300):
            for hfp in range(1, 200):
                r = regs_for(clk, hfp, hsync, hbp, 8, 4, 8, phy)
                if r and r["HBP_WC"] == 400 and r["HFP_WC"] == 60:
                    sols.append((hfp, hsync, hbp))
    return clk, sols


def table(r):
    out, bad = [], 0
    for k, v in ANDROID.items():
        ok = r[k] == v
        bad += not ok and k != "HSA_WC"  # HSA no se transmite en burst sin sync-pulse
        out.append(f"{k:16} android={v:#010x} mainline={r[k]:#010x} {'OK' if ok else 'DIFIERE'}")
    return "\n".join(out), bad


def test():
    t, r = phy_mainline(448_000_000)
    assert (t["lpx"], t["prep"], t["zero"], t["trail"], t["exit"]) == (4, 4, 7, 5, 9)
    assert pll(448_000_000)[0] == ANDROID["PLL_CON0.txdiv0"]
    assert abs(pll(448_000_000)[1] - ANDROID["PLL_CON2"]) < 1 << 12
    assert phy_android()[0]["exit"] == 24
    print("autoprueba OK")


if __name__ == "__main__":
    if "--test" in sys.argv:
        test(); sys.exit()
    for phy in ("mainline", "android"):
        clk, sols = search(phy)
        print(f"\n== PHY {phy}: clock={clk} kHz, {len(sols)} modos dan HBP_WC=400/HFP_WC=60")
        if not sols:
            continue
        # preferir hsync chico y htotal más parecido al de Android (~957)
        hfp, hsync, hbp = min(sols, key=lambda s: (abs(800 + sum(s) - 957), s[1]))
        print(f"modo: hfp={hfp} hsync={hsync} hbp={hbp} htotal={800+hfp+hsync+hbp} vfp=8 vsync=4 vbp=8")
        txt, bad = table(regs_for(clk, hfp, hsync, hbp, 8, 4, 8, phy))
        print(txt)
        print(f"registros que difieren (sin contar HSA): {bad}")
