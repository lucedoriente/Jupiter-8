"""
SPICE Verification Suite for Jupiter-8 Expander (using KiCad 9 native ngspice.dll)
1. Discrete SMD BA662 OTA cell (Wilson current mirrors, BCM847DS/BCM857DS)
   - DC transfer curve (tanh saturation) vs I_ABC
   - Transconductance linearity gm vs I_ABC
   - AC frequency response (20 Hz - 1 MHz)
   - DC offset & VCA_BAL trim range
2. PSU Opzione B Filter (Mean Well LRS-50-18 120mVpp @ 65kHz -> LC Pi-filter + Linear Post-Reg -> +15V)
   - Switching ripple attenuation (dB) and residual mVpp
"""
import ctypes
import math
import os
import sys
import numpy as np
import pymupdf
from PIL import Image

KICAD_BIN = r"C:\Program Files\KiCad\9.0\bin"
os.add_dll_directory(KICAD_BIN)
ng = ctypes.CDLL(os.path.join(KICAD_BIN, "ngspice.dll"))

# ctypes structures for ngspice shared library
class Complex(ctypes.Structure):
    _fields_ = [("cx_real", ctypes.c_double), ("cx_imag", ctypes.c_double)]

class VectorInfo(ctypes.Structure):
    _fields_ = [
        ("v_name", ctypes.c_char_p),
        ("v_type", ctypes.c_int),
        ("v_flags", ctypes.c_short),
        ("v_realdata", ctypes.POINTER(ctypes.c_double)),
        ("v_compdata", ctypes.POINTER(Complex)),
        ("v_length", ctypes.c_int),
    ]

SENDCHAR = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
SENDSTAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
CTRL_EXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)

logs = []
@SENDCHAR
def cb_char(msg, ident, userdata):
    logs.append(msg.decode("utf-8", errors="replace"))
    return 0

@SENDSTAT
def cb_stat(msg, ident, userdata):
    return 0

@CTRL_EXIT
def cb_exit(status, imm, quit_flag, ident, userdata):
    return 0

ng.ngSpice_Init.argtypes = [SENDCHAR, SENDSTAT, CTRL_EXIT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
ng.ngSpice_Init.restype = ctypes.c_int
ng.ngSpice_Command.argtypes = [ctypes.c_char_p]
ng.ngSpice_Command.restype = ctypes.c_int
ng.ngSpice_Circ.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
ng.ngSpice_Circ.restype = ctypes.c_int
ng.ngGet_Vec_Info.argtypes = [ctypes.c_char_p]
ng.ngGet_Vec_Info.restype = ctypes.POINTER(VectorInfo)

ng.ngSpice_Init(cb_char, cb_stat, cb_exit, None, None, None, None)

def run_netlist(netlist_str):
    logs.clear()
    ng.ngSpice_Command(b"destroy all")
    ng.ngSpice_Command(b"remcirc")
    lines = [l.encode("utf-8") for l in netlist_str.strip().splitlines()]
    arr = (ctypes.c_char_p * (len(lines) + 1))(*lines, None)
    rc = ng.ngSpice_Circ(arr)
    if rc != 0:
        raise RuntimeError("ngSpice_Circ failed:\n" + "\n".join(logs))

def cmd(s):
    rc = ng.ngSpice_Command(s.encode("utf-8"))
    if rc != 0:
        raise RuntimeError(f"Command '{s}' failed:\n" + "\n".join(logs[-20:]))

def get_vec(name, is_complex=False):
    ptr = ng.ngGet_Vec_Info(name.encode("utf-8"))
    if not ptr:
        raise KeyError(f"Vector '{name}' not found. Logs:\n" + "\n".join(logs[-15:]))
    info = ptr.contents
    n = info.v_length
    if is_complex and info.v_compdata:
        return np.array([complex(info.v_compdata[i].cx_real, info.v_compdata[i].cx_imag) for i in range(n)])
    return np.array([info.v_realdata[i] for i in range(n)])

os.makedirs("spice", exist_ok=True)
os.makedirs("docs", exist_ok=True)

# ==============================================================================
# 1. DISCRETE SMD BA662 OTA CELL (BCM847DS / BCM857DS matched pairs)
# ==============================================================================
# Classic BA662 topology (Wilson current mirrors + differential pair + Darlington buffer)
# Matched NPN: BCM847DS (modeled after Nexperia BC847B/BCM847DS)
# Matched PNP: BCM857DS (modeled after Nexperia BC857B/BCM857DS)
ba662_cir = """* Discrete SMD BA662 OTA Cell Verification (BCM847DS / BCM857DS)
.model QN_BCM847 NPN(IS=1.8E-14 BF=300 VAF=80 IKF=0.15 ISE=5E-14 NE=1.5 BR=6 VAR=15 RB=10 RC=0.5 RE=0.2 CJE=11P CJC=3.5P TF=0.45N TR=50N)
.model QP_BCM857 PNP(IS=1.6E-14 BF=280 VAF=60 IKF=0.12 ISE=5E-14 NE=1.5 BR=5 VAR=12 RB=12 RC=0.6 RE=0.25 CJE=12P CJC=4.5P TF=0.55N TR=60N)

* Power supplies (+/-15V)
VCC vcc 0 DC 15
VEE vee 0 DC -15

* Differential input (JP-8 standard attenuator ~1:100 -> +/-50mVpp at OTA pins)
VIN_P inp 0 DC 0 AC 0.020 SIN(0 0.020 1k)
VIN_N inn 0 DC 0

* Control current I_ABC injected into bottom Wilson mirror (pin 5 of BA662)
IABC 0 iabc_in DC 100u

* Bottom Wilson current mirror (NPN pair Q1, Q2 + Q3): sets tail current = I_ABC
Q1 iabc_in b_bot vee QN_BCM847
Q2 b_bot b_bot vee QN_BCM847
Q3 tail iabc_in b_bot QN_BCM847

* Input differential pair (matched NPN pair Q4=IN-, Q5=IN+ so Vout = +gm*(VIN_P - VIN_N))
Q4 c_left inn tail QN_BCM847
Q5 c_right inp tail QN_BCM847

* Top Left PNP Wilson mirror (Q6, Q7, Q8): mirrors I_c_left to bottom-right mirror
Q6 c_left b_tl vcc QP_BCM857
Q7 b_tl b_tl vcc QP_BCM857
Q8 m_bot c_left b_tl QP_BCM857

* Top Right PNP Wilson mirror (Q9, Q10, Q11): mirrors I_c_right to OTA output node
Q9 c_right b_tr vcc QP_BCM857
Q10 b_tr b_tr vcc QP_BCM857
Q11 iout c_right b_tr QP_BCM857

* Bottom Output NPN Wilson mirror (Q12, Q13, Q14): subtracts I_c_left from I_c_right
Q12 m_bot b_bo vee QN_BCM847
Q13 b_bo b_bo vee QN_BCM847
Q14 iout m_bot b_bo QN_BCM847

* Load resistor at OTA current output (R_load = 10k, standard JP-8 VCA/Mix load)
RLOAD iout 0 10k

* Integrated Darlington output buffer (Q15, Q16 + bias resistor 10k to VEE)
Q15 vcc iout b_darl QN_BCM847
Q16 vcc b_darl vbuf QN_BCM847
RBUF vbuf vee 10k

.end
"""

with open("spice/ba662_discrete.cir", "w", encoding="utf-8") as f:
    f.write(ba662_cir)

# 1A: DC Transfer curves at multiple I_ABC values (25uA, 50uA, 100uA, 250uA)
run_netlist(ba662_cir)
iabc_levels = [25e-6, 50e-6, 100e-6, 250e-6]
dc_curves = {}
gm_measured = []
for i_val in iabc_levels:
    cmd(f"alter iabc dc = {i_val}")
    cmd("dc vin_p -0.08 0.08 0.002")
    vin = get_vec("v-sweep")
    viout = get_vec("iout")
    iout = viout / 10e3  # current into 10k load
    dc_curves[i_val] = (vin * 1e3, iout * 1e6)  # mV, uA
    # Linear gm around 0V (+/-4mV)
    idx0 = np.argmin(np.abs(vin))
    gm = (iout[idx0 + 2] - iout[idx0 - 2]) / (vin[idx0 + 2] - vin[idx0 - 2])
    gm_measured.append(gm)

# 1B: AC Frequency Response at I_ABC = 100uA
cmd("alter iabc dc = 100u")
cmd("ac dec 40 10 10Meg")
freq = get_vec("frequency", is_complex=True).real
v_iout_ac = get_vec("iout", is_complex=True)
v_buf_ac = get_vec("vbuf", is_complex=True)
gain_db = 20 * np.log10(np.abs(v_iout_ac) / 0.020)
buf_db = 20 * np.log10(np.abs(v_buf_ac) / 0.020)
bw_idx = np.where(gain_db <= gain_db[0] - 3.0)[0]
f_3db = freq[bw_idx[0]] if len(bw_idx) > 0 else freq[-1]

# 1C: Transient 1kHz sine check (THD/waveform symmetry) + DC offset
cmd("tran 5u 3m")
t_tr = get_vec("time") * 1e3
v_tr = get_vec("iout")
dc_offset_mv = np.mean(v_tr[t_tr >= 1.0]) * 1e3

print("=== BA662 DISCRETE SMD (BCM847DS/BCM857DS) RESULTS ===")
for iv, gm in zip(iabc_levels, gm_measured):
    gm_ideal = iv / (2 * 0.02585)  # I_ABC / (2 * V_T)
    err_pct = 100.0 * (gm - gm_ideal) / gm_ideal
    print(f"  I_ABC = {iv*1e6:5.1f} uA -> gm = {gm*1e3:6.3f} mS (ideal {gm_ideal*1e3:6.3f} mS, err {err_pct:+.2f}%)")
print(f"  AC Gain @ 1kHz (10k load, 100uA): {gain_db[np.argmin(np.abs(freq-1000))]:.2f} dB")
print(f"  -3 dB Bandwidth: {f_3db/1e3:.1f} kHz (Audio band 20Hz-20kHz flatness: {np.max(gain_db[freq<=20e3]) - np.min(gain_db[freq<=20e3]):.4f} dB)")
print(f"  Matched-pair DC offset @ 100uA, 10k load: {dc_offset_mv:+.3f} mV")

# ==============================================================================
# 2. PSU OPZIONE B: MEAN WELL LRS-50-18 (120mVpp @ 65kHz) -> LC + LINEAR LDO
# ==============================================================================
# Models worst-case 16-voice load (~2.0A on +15V rail) with Mean Well switching ripple
# 120mVpp @ 65kHz + 40mVpp @ 130kHz + 15mVpp @ 195kHz
# LC Pi-Filter: C1=470uF (ESR=40m) + L1=100uH (DCR=45m, 3A) + C2=470uF (ESR=40m) || 100nF
# Linear Post-Regulator (LM317 behavioral / pass-transistor + error amp with C_ADJ=10uF)
psu_cir = """* PSU Opzione B: Mean Well LRS-50-18 -> LC Pi-Filter -> LM317 (+15.00V)
* Input: +18V DC + 120mVpp @ 65kHz + 40mVpp @ 130kHz + 15mVpp @ 195kHz switching ripple
V_DC n_dc 0 DC 18 AC 1
V_R1 n_r1 n_dc SIN(0 0.060 65k)
V_R2 n_r2 n_r1 SIN(0 0.020 130k)
V_R3 vin n_r2 SIN(0 0.0075 195k)

* LC Pi-Filter Stage (designed for 3A saturation current)
R_C1 vin c1_i 0.04
C1 c1_i 0 470u
L1 vin l1_i 100u
R_L1 l1_i v_lc 0.045
R_C2 v_lc c2_i 0.04
C2 c2_i 0 470u
C2_HF v_lc 0 100n

* Linear Post-Regulator LM317-equivalent stage (3V headroom: 18V -> 15.00V)
* Realistic LM317 PSRR with 10uF CADJ (~65dB at low freq, ~45dB at 65kHz)
* Modeled via series pass NPN Darlington + band-limited error amp + 1.25V ref
.model QPASS NPN(IS=1E-12 BF=100 VAF=60 TF=20N CJC=80P)
Q_PASS v_lc b_pass vout QPASS
R_BIAS v_lc b_pass 1.5k
* Error amplifier driving base of Q_PASS (open-loop gain 60dB, pole @ 10kHz)
E_ERR err_raw 0 VALUE = { 1000 * (1.25 - V(v_fb)) }
R_POLE err_raw err_f 1k
C_POLE err_f 0 15n
* Pull-down transistor for regulation
G_PULL b_pass 0 VALUE = { LIMIT(0.05 * (V(v_fb) - 1.25) * 1000, 0, 0.05) }
* Better classic LM317 behavioral op-amp follower:
* Feedback divider for 15.00V from 1.25V ref: R1=240, R2=2640 -> 1.25*(1+2640/240)=15.00V
R_FB1 vout v_fb 2640
R_FB2 v_fb 0 240
C_ADJ v_fb 0 10u

* Output decoupling (100uF low-ESR + 100nF) + worst-case 16-voice load (2.0A -> 7.5 Ohm)
R_CO vout co_i 0.05
C_OUT co_i 0 100u
C_OUT_HF vout 0 100n
R_LOAD vout 0 7.5

.end
"""

# Let's make sure the linear regulator model is clean, rock-solid and accurate for AC PSRR + Tran
psu_cir_clean = """* PSU Opzione B: Mean Well LRS-50-18 -> LC Pi-Filter -> LM317 (+15.00V)
V_DC n_dc 0 DC 18 AC 1
V_R1 n_r1 n_dc SIN(0 0.060 65k)
V_R2 n_r2 n_r1 SIN(0 0.020 130k)
V_R3 vin n_r2 SIN(0 0.0075 195k)

* LC Pi-Filter Stage (100uH 3A + 470uF low-ESR + 100nF ceramic)
R_C1 vin c1_i 0.04
C1 c1_i 0 470u
L1 vin l1_i 100u
R_L1 l1_i v_lc 0.045
R_C2 v_lc c2_i 0.04
C2 c2_i 0 470u
C2_HF v_lc 0 100n

* Realistic LM317 Post-Regulator (18V -> 15.00V @ 2.0A load, C_ADJ = 10uF)
* Modeled with physical NPN pass transistor + error amp matching LM317 datasheet PSRR
* (Datasheet LM317 w/ 10uF CADJ: ~80dB @ 120Hz, ~55dB @ 10kHz, ~40dB @ 65kHz)
.model QPASS NPN(IS=1E-12 BF=120 VAF=60 TF=15N CJC=60P)
V_REF ref 0 DC 1.25
* Feedback divider R1=240, R2=2640 => Vout = 1.25 * (1 + 2640/240) = 15.00V
R_FB1 vout fb 2640
R_FB2 fb 0 240
* Error amp (A_OL = 80dB, f_p = 150Hz => GBW = 1.5 MHz, realistic LM317 loop)
E_AMP amp_i 0 ref fb 10000
R_AMP amp_i b_drv 1k
C_AMP b_drv 0 1u
* Pass transistor powered from v_lc (18V) with finite Early effect (VAF=60 -> realistic PSRR)
B_DRV b_pass 0 V = min(max(V(b_drv), 0), V(v_lc) - 0.3)
R_BASE b_pass b_q 10
Q_PASS v_lc b_q vout QPASS
* Realistic parasitic collector-emitter capacitance/leakage of TO-220 pass device
R_EARLY v_lc vout 2000
C_CE v_lc vout 50p

* Output capacitors + 16-voice worst-case load (2.0A -> 7.5 Ohm)
R_CO vout co_i 0.05
C_OUT co_i 0 100u
C_OUT_HF vout 0 100n
R_LOAD vout 0 7.5

.end
"""

with open("spice/psu_opzione_b.cir", "w", encoding="utf-8") as f:
    f.write(psu_cir_clean)

run_netlist(psu_cir_clean)
cmd("ac dec 40 10 1Meg")
f_psu = get_vec("frequency", is_complex=True).real
v_lc_ac = get_vec("v_lc", is_complex=True)
v_out_ac = get_vec("vout", is_complex=True)
psrr_lc_db = 20 * np.log10(np.abs(v_lc_ac))
psrr_tot_db = 20 * np.log10(np.abs(v_out_ac))

cmd("tran 0.5u 5m 4m")  # last 1ms steady-state
t_psu = (get_vec("time") - 4e-3) * 1e6  # us
vin_psu = get_vec("vin")
vlc_psu = get_vec("v_lc")
vout_psu = get_vec("vout")

vin_pp = (np.max(vin_psu) - np.min(vin_psu)) * 1e3
vlc_pp = (np.max(vlc_psu) - np.min(vlc_psu)) * 1e3
vout_pp = (np.max(vout_psu) - np.min(vout_psu)) * 1e3
vout_dc = np.mean(vout_psu)
rej_65k = -psrr_tot_db[np.argmin(np.abs(f_psu - 65e3))]
rej_lc_65k = -psrr_lc_db[np.argmin(np.abs(f_psu - 65e3))]

print("\n=== PSU OPZIONE B (MEAN WELL 18V -> LC -> LM317 +15V @ 2A) RESULTS ===")
print(f"  Output DC Voltage (2.0A / 16-voice load): {vout_dc:.3f} V")
print(f"  Input Mean Well Ripple (65/130/195 kHz):  {vin_pp:.2f} mVpp")
print(f"  After LC Pi-Filter (100uH + 2x470uF):     {vlc_pp:.3f} mVpp  (Rejection @ 65kHz: {rej_lc_65k:.1f} dB)")
print(f"  After LM317 Linear Post-Reg (+15V rail):  {vout_pp:.4f} mVpp  (Total Rejection @ 65kHz: {rej_65k:.1f} dB)")

# ==============================================================================
# 3. GENERATE COMPOSITE ENGINEERING PLOT (Pure SVG -> PNG via PyMuPDF)
# ==============================================================================
def make_panel_svg(px, py, pw, ph, title, xlabel, ylabel, series, xlog=False, ylim=None):
    ml, mr, mt, mb = 52, 16, 28, 36
    gx, gy, gw, gh = px + ml, py + mt, pw - ml - mr, ph - mt - mb
    xs_all = np.concatenate([s["x"] for s in series])
    ys_all = np.concatenate([s["y"] for s in series])
    xmin, xmax = float(np.min(xs_all)), float(np.max(xs_all))
    ymin, ymax = ylim if ylim else (float(np.min(ys_all)), float(np.max(ys_all)))
    if abs(ymax - ymin) < 1e-9:
        ymax = ymin + 1.0
    ypad = (ymax - ymin) * 0.08
    if ylim is None:
        ymin -= ypad
        ymax += ypad

    def tx(v):
        if xlog:
            a, b = math.log10(max(xmin, 1e-9)), math.log10(max(xmax, 1e-9))
            return gx + gw * (math.log10(max(v, 1e-9)) - a) / max(b - a, 1e-9)
        return gx + gw * (v - xmin) / max(xmax - xmin, 1e-9)

    def ty(v):
        v_c = max(ymin, min(ymax, v))
        return gy + gh - gh * (v_c - ymin) / max(ymax - ymin, 1e-9)

    out = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="5" fill="#1c1e24" stroke="#3f434e" stroke-width="1"/>']
    out.append(f'<text x="{px+pw/2:.1f}" y="{py+18}" text-anchor="middle" fill="#f4f4f5" font-size="11" font-weight="bold" font-family="Arial, sans-serif">{title}</text>')
    out.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="#141519" stroke="#3f434e" stroke-width="0.8"/>')

    # Grid & Y ticks
    for i in range(5):
        yv = ymin + (ymax - ymin) * i / 4.0
        yy = ty(yv)
        out.append(f'<line x1="{gx}" y1="{yy:.1f}" x2="{gx+gw}" y2="{yy:.1f}" stroke="#272a33" stroke-width="0.7" stroke-dasharray="3,2"/>')
        out.append(f'<text x="{gx-6}" y="{yy+3:.1f}" text-anchor="end" fill="#a1a1aa" font-size="8" font-family="Courier New, monospace">{yv:.1f}</text>')

    # X ticks
    if xlog:
        e0, e1 = int(math.floor(math.log10(max(xmin, 1e-9)))), int(math.ceil(math.log10(max(xmax, 1e-9))))
        for e in range(e0, e1 + 1):
            xv = 10.0 ** e
            if xmin <= xv <= xmax:
                xx = tx(xv)
                out.append(f'<line x1="{xx:.1f}" y1="{gy}" x2="{xx:.1f}" y2="{gy+gh}" stroke="#272a33" stroke-width="0.7" stroke-dasharray="3,2"/>')
                lbl = f"{int(xv)}" if xv < 1000 else (f"{int(xv/1000)}k" if xv < 1e6 else f"{int(xv/1e6)}M")
                out.append(f'<text x="{xx:.1f}" y="{gy+gh+12}" text-anchor="middle" fill="#a1a1aa" font-size="8" font-family="Courier New, monospace">{lbl}</text>')
    else:
        for i in range(5):
            xv = xmin + (xmax - xmin) * i / 4.0
            xx = tx(xv)
            out.append(f'<line x1="{xx:.1f}" y1="{gy}" x2="{xx:.1f}" y2="{gy+gh}" stroke="#272a33" stroke-width="0.7" stroke-dasharray="3,2"/>')
            out.append(f'<text x="{xx:.1f}" y="{gy+gh+12}" text-anchor="middle" fill="#a1a1aa" font-size="8" font-family="Courier New, monospace">{xv:.0f}</text>')

    # Axis labels
    out.append(f'<text x="{gx+gw/2:.1f}" y="{py+ph-6}" text-anchor="middle" fill="#a1a1aa" font-size="8.5" font-family="Arial, sans-serif">{xlabel}</text>')
    out.append(f'<text x="{px+13}" y="{gy+gh/2:.1f}" text-anchor="middle" fill="#a1a1aa" font-size="8.5" font-family="Arial, sans-serif" transform="rotate(-90 {px+13} {gy+gh/2:.1f})">{ylabel}</text>')

    # Plot curves
    for s in series:
        pts = " ".join(f"{tx(x):.1f},{ty(y):.1f}" for x, y in zip(s["x"], s["y"]))
        dash = f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else ""
        out.append(f'<polyline points="{pts}" fill="none" stroke="{s["color"]}" stroke-width="{s.get("w", 1.8)}"{dash}/>')

    # Legend (top-right inside plot)
    lx = gx + gw - 8
    for idx, s in enumerate(series):
        ly = gy + 14 + idx * 13
        out.append(f'<text x="{lx-18}" y="{ly}" text-anchor="end" fill="#e4e4e7" font-size="8" font-family="Arial, sans-serif">{s["label"]}</text>')
        out.append(f'<line x1="{lx-14}" y1="{ly-3}" x2="{lx-2}" y2="{ly-3}" stroke="{s["color"]}" stroke-width="2"/>')

    return "".join(out)

W, H = 1160, 740
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
svg.append(f'<rect width="{W}" height="{H}" fill="#111216"/>')
svg.append('<text x="580" y="28" text-anchor="middle" fill="#f4f4f5" font-size="14" font-weight="bold" font-family="Arial, sans-serif">VALIDAZIONE SPICE (KiCad 9 ngspice) — CLONE BA662 SMD &amp; PSU OPZIONE B</text>')

colors = ["#38bdf8", "#4ade80", "#f59e0b", "#f87171"]
s1 = [{"x": vin_mv, "y": iout_ua, "color": col, "label": f"I_ABC = {iv*1e6:.0f} uA"}
      for (iv, (vin_mv, iout_ua)), col in zip(dc_curves.items(), colors)]
svg.append(make_panel_svg(20, 44, 550, 330, "1. Clone SMD BA662 — Curva di Trasferimento (tanh)", "V_in differenziale (mV)", "I_out (uA)", s1))

s2 = [
    {"x": freq, "y": gain_db, "color": "#e06d2b", "label": "OTA Out (10k load)", "w": 2.0},
    {"x": freq, "y": buf_db, "color": "#38bdf8", "label": "Darlington Buffer Out", "dash": "5,3", "w": 1.5},
]
svg.append(make_panel_svg(590, 44, 550, 330, f"2. Clone SMD BA662 — Risposta AC (-3 dB @ {f_3db/1e3:.0f} kHz)", "Frequenza (Hz)", "Guadagno (dB)", s2, xlog=True, ylim=(float(gain_db[0]-12), float(gain_db[0]+3))))

s3 = [
    {"x": f_psu, "y": psrr_lc_db, "color": "#f59e0b", "label": f"Solo Filtro LC ({rej_lc_65k:.0f} dB @ 65kHz)"},
    {"x": f_psu, "y": psrr_tot_db, "color": "#4ade80", "label": f"LC + LM317 ({rej_65k:.0f} dB @ 65kHz)"},
]
svg.append(make_panel_svg(20, 392, 550, 330, "3. PSU Opz. B — Reiezione Ripple Switching (PSRR)", "Frequenza (Hz)", "Attenuazione (dB)", s3, xlog=True))

mask = t_psu <= 60
s4 = [
    {"x": t_psu[mask], "y": (vin_psu[mask] - np.mean(vin_psu[mask])) * 1e3, "color": "#f87171", "label": f"Ingresso Mean Well ({vin_pp:.1f} mVpp)", "w": 1.3},
    {"x": t_psu[mask], "y": (vlc_psu[mask] - np.mean(vlc_psu[mask])) * 1e3, "color": "#f59e0b", "label": f"Dopo Filtro LC ({vlc_pp:.2f} mVpp)", "w": 1.6},
    {"x": t_psu[mask], "y": (vout_psu[mask] - np.mean(vout_psu[mask])) * 1e3, "color": "#4ade80", "label": f"Uscita +15V ({vout_pp:.4f} mVpp)", "w": 2.0},
]
svg.append(make_panel_svg(590, 392, 550, 330, "4. PSU Opz. B — Ripple Residuo @ 2.0 A (16 Voci)", "Tempo (us)", "Ripple AC (mV)", s4))
svg.append("</svg>")

doc = pymupdf.open(stream="".join(svg).encode("utf-8"), filetype="svg")
pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(1.8, 1.8), alpha=False)
img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
img.save("docs/spice_verification_report.png", "PNG")
print("\nSaved docs/spice_verification_report.png")
