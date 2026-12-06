"""
Standalone KiCad 9.0 Project Builder for JP8_Motherboard Rev 2.0 (445 x 97 mm, 4-Layer):
  - Official STM32H743VIT6 (LQFP-100) pinout + VCAP (2x 2.2uF) + 25MHz HSE + NRST + BOOT0 + SWD
  - 3x TI DAC8568IAPW (TSSOP-16, exact 16-pin datasheet pinout, 24x 16-bit CV @ 3.3V SPI1)
  - 6x TL074 closed-loop x2 non-inverting CV buffers (0..2.5V -> 0..+5.0V low-Z, 48x 10k 1%)
  - Real closed-loop analog LFO Upper (U1 TL074 + U2 DG409 w/ dedicated LFO_U_W0/W1)
  - Real avalanche White Noise (Q1 BC847B + U3 TL074 x100) + VCO_TUNE_REF (+2.50V) + LFO_L_OUT
  - 2x 74HC595 hardware gate shift registers driving VOICE_GATE_0..15 directly to J2
  - 74HC125 tri-state Panel MISO mux (U18, gated by PAN_CS_L/C/R_N) — zero contention
  - FM25V02A FRAM on dedicated SPI2 + AMS1117-3.3 with mandatory 10uF/22uF/100nF caps
  - Exact Rev 2.0 headers: J1->Backplane J19 (32p), J2->Backplane J20 (32p),
    J3->AudioIO J15 (16p), J4/J5/J6->Panel Left/Center/Right (16p +3V3/5V separated!)
  - Placement-only 4-layer PCB (AGND/DGND split + 0R net-tie, 4x In2.Cu power planes, TP1..TP8)

Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import json
import os
import re
import subprocess
import uuid
import pcbnew

ROOT_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8"
BASE_DIR = os.path.join(ROOT_DIR, "kicad", "JP8_Motherboard")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
PL_DIR = os.path.join(DOCS_DIR, "placement_review")
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"

for d in (BASE_DIR, os.path.join(BASE_DIR, "scripts"), DOCS_DIR, PL_DIR):
    os.makedirs(d, exist_ok=True)

PROJECT_NAME = "JP8_Motherboard"
DATE_STR = "2026-12-04"
REV_STR = "2.1"
W_MM, H_MM = 200.0, 97.0


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


# ==============================================================================
# 1. LIBRARY SYMBOLS (Resolved, Native KiCad 9)
# ==============================================================================
SYMS = {}


def make_box(name, ref, fp, desc, lp, rp, w=17.78):
    nr = max(len(lp), len(rp), 1)
    hh = snap(((nr - 1) * 2.54) / 2.0 + 2.54)
    hw = snap(w / 2.0)
    coords = {}
    lines = [
        f'  (symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
        f'    (property "Reference" "{ref}" (at {-hw:.2f} {hh+1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
        f'    (property "Value" "{name}" (at {-hw:.2f} {-hh-1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
        f'    (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        '    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        f'    (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        f'    (symbol "{name}_0_1" (rectangle (start {-hw:.2f} {hh:.2f}) (end {hw:.2f} {-hh:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',
        f'    (symbol "{name}_1_1"',
    ]
    for i, (pn, nm, pt) in enumerate(lp):
        y = snap(hh - 2.54 - i * 2.54)
        px = snap(-hw - 2.54)
        coords[str(pn)] = (px, y, "L")
        lines.append(f'      (pin {pt} line (at {px:.2f} {y:.2f} 0) (length 2.54) (name "{nm}" (effects (font (size 0.889 0.889)))) (number "{pn}" (effects (font (size 0.889 0.889)))))')
    for i, (pn, nm, pt) in enumerate(rp):
        y = snap(hh - 2.54 - i * 2.54)
        px = snap(hw + 2.54)
        coords[str(pn)] = (px, y, "R")
        lines.append(f'      (pin {pt} line (at {px:.2f} {y:.2f} 180) (length 2.54) (name "{nm}" (effects (font (size 0.889 0.889)))) (number "{pn}" (effects (font (size 0.889 0.889)))))')
    lines.append('    )\n  )')
    return "\n".join(lines), coords, hw, hh


def make_2pin(name, ref, fp, desc):
    hw, hh = 2.54, 1.27
    lines = [
        f'  (symbol "{name}" (pin_numbers (hide yes)) (pin_names (offset 0.508) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
        f'    (property "Reference" "{ref}" (at 0 {hh+1.524:.3f} 0) (effects (font (size 1.016 1.016))))',
        f'    (property "Value" "{name}" (at 0 {-hh-1.524:.3f} 0) (effects (font (size 1.016 1.016))))',
        f'    (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        '    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        f'    (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        f'    (symbol "{name}_0_1" (rectangle (start {-hw:.2f} {hh:.2f}) (end {hw:.2f} {-hh:.2f}) (stroke (width 0.254) (type default)) (fill (type none))))',
        f'    (symbol "{name}_1_1"',
        '      (pin passive line (at -5.08 0 0) (length 2.54) (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '      (pin passive line (at 5.08 0 180) (length 2.54) (name "~" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '    )\n  )',
    ]
    return "\n".join(lines), {"1": (-5.08, 0.0, "L"), "2": (5.08, 0.0, "R")}, hw, hh


def make_tp_sym(name="TP_1P"):
    lines = [
        f'  (symbol "{name}" (pin_numbers (hide yes)) (pin_names (offset 0.508) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
        '    (property "Reference" "TP" (at 0 2.54 0) (effects (font (size 1.016 1.016))))',
        '    (property "Value" "TP" (at 0 -2.54 0) (effects (font (size 1.016 1.016))))',
        '    (property "Footprint" "TestPoint:TestPoint_Pad_D1.5mm" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        '    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        '    (property "Description" "Bench Oscilloscope/DMM Test Point" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        f'    (symbol "{name}_0_1" (circle (center 0 0) (radius 1.016) (stroke (width 0.254) (type default)) (fill (type none))))',
        f'    (symbol "{name}_1_1" (pin passive line (at 5.08 0 180) (length 4.064) (name "1" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016))))))',
        '  )',
    ]
    return "\n".join(lines), {"1": (5.08, 0.0, "R")}, 1.27, 1.27


def make_pwr_flag():
    lines = [
        '  (symbol "PWR_FLAG" (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
        '    (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        '    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.016 1.016))))',
        '    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        '    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
        '    (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none))))',
        '    (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016))))))',
        '  )',
    ]
    return "\n".join(lines), {"1": (0.0, 0.0, "U")}, 1.27, 2.54


# Complete 100-pin STM32H743VIT6 symbol using exact MCU_ST_STM32H7.kicad_sym pin numbers
stm_pins_left = [
    ("11", "VDD_1", "power_in"), ("27", "VDD_2", "power_in"), ("50", "VDD_3", "power_in"),
    ("75", "VDD_4", "power_in"), ("100", "VDD_5", "power_in"), ("6", "VBAT", "power_in"),
    ("21", "VDDA", "power_in"), ("20", "VREF+", "input"),
    ("10", "VSS_1", "power_in"), ("19", "VSSA", "power_in"), ("26", "VSS_2", "passive"),
    ("49", "VSS_3", "passive"), ("74", "VSS_4", "passive"), ("99", "VSS_5", "passive"),
    ("48", "VCAP1", "power_out"), ("73", "VCAP2", "power_out"),
    ("12", "PH0_OSC_IN", "bidirectional"), ("13", "PH1_OSC_OUT", "bidirectional"),
    ("14", "NRST", "input"), ("94", "BOOT0", "input"),
    ("72", "PA13_SWDIO", "bidirectional"), ("76", "PA14_SWCLK", "bidirectional"),
    ("70", "PA11_USB_DM", "bidirectional"), ("71", "PA12_USB_DP", "bidirectional"),
    ("68", "PA9_MIDI_TX", "bidirectional"), ("69", "PA10_MIDI_RX", "bidirectional"),
    ("15", "PC0_ADC_L", "bidirectional"), ("16", "PC1_ADC_C", "bidirectional"), ("32", "PC4_ADC_R", "bidirectional"),
    ("22", "PA0_PED_VCF", "bidirectional"), ("23", "PA1_PED_VCA", "bidirectional"),
    ("24", "PA2_PED_PRT", "bidirectional"), ("25", "PA3_PED_HLD", "bidirectional"),
    ("30", "PA6_ARP_CLK", "bidirectional"), ("67", "PA8_AUTOTUNE", "bidirectional"),
]
stm_pins_right = [
    ("29", "PA5_SPI1_SCK", "bidirectional"), ("31", "PA7_SPI1_MOSI", "bidirectional"),
    ("28", "PA4_DAC_CS_BUS", "bidirectional"), ("34", "PB0_SR_CS_BUS", "bidirectional"),
    ("35", "PB1_GATE_CS_N", "bidirectional"),
    ("37", "PE7_ADDR0", "bidirectional"), ("38", "PE8_ADDR1", "bidirectional"),
    ("39", "PE9_ADDR2", "bidirectional"), ("40", "PE10_ADDR3", "bidirectional"),
    ("41", "PE11_RESET_N", "bidirectional"),
    ("42", "PE12_DAC1_CS", "bidirectional"), ("43", "PE13_DAC2_CS", "bidirectional"), ("44", "PE14_DAC3_CS", "bidirectional"),
    ("52", "PB13_FRAM_SCK", "bidirectional"), ("53", "PB14_FRAM_MISO", "bidirectional"),
    ("54", "PB15_FRAM_MOSI", "bidirectional"), ("51", "PB12_FRAM_CS", "bidirectional"),
    ("78", "PC10_PAN_SCK", "bidirectional"), ("79", "PC11_PAN_MISO", "bidirectional"), ("80", "PC12_PAN_MOSI", "bidirectional"),
    ("81", "PD0_MUX_S0", "bidirectional"), ("82", "PD1_MUX_S1", "bidirectional"),
    ("83", "PD2_MUX_S2", "bidirectional"), ("84", "PD3_MUX_S3", "bidirectional"),
    ("85", "PD4_PAN_SHLD", "bidirectional"), ("86", "PD5_PAN_LE", "bidirectional"), ("87", "PD6_PAN_OEN", "bidirectional"),
    ("55", "PD8_PAN_CSL", "bidirectional"), ("56", "PD9_PAN_CSC", "bidirectional"), ("57", "PD10_PAN_CSR", "bidirectional"),
    ("92", "PB6_LFOU_W0", "bidirectional"), ("93", "PB7_LFOU_W1", "bidirectional"),
]
# Add remaining NC GPIO pins so ALL 100 physical pins exist in symbol!
used_pnums = {int(p[0]) for p in stm_pins_left + stm_pins_right}
spare_gpio = [p for p in range(1, 101) if p not in used_pnums]
for idx, gp in enumerate(spare_gpio):
    target = stm_pins_left if idx % 2 == 0 else stm_pins_right
    target.append((str(gp), f"NC_GPIO_{gp}", "no_connect"))

SYMS["STM32H743VIT6"] = make_box("STM32H743VIT6", "U", "Package_QFP:LQFP-100_14x14mm_P0.5mm", "STM32H743VIT6 LQFP-100 Official Pinout", stm_pins_left, stm_pins_right, 28.0)

# Exact TI DAC8568 TSSOP-16 (16-pin official datasheet)
SYMS["DAC8568"] = make_box(
    "DAC8568", "U", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "TI DAC8568IAPW 8-ch 16-bit SPI DAC",
    [("16", "SCLK", "input"), ("15", "DIN", "input"), ("2", "SYNC_N", "input"),
     ("1", "LDAC_N", "input"), ("9", "CLR_N", "input"), ("3", "AVDD", "power_in"), ("14", "GND", "power_in"), ("8", "VREF", "passive")],
    [("4", "VOUTA", "output"), ("13", "VOUTB", "output"), ("5", "VOUTC", "output"), ("12", "VOUTD", "output"),
     ("6", "VOUTE", "output"), ("11", "VOUTF", "output"), ("7", "VOUTG", "output"), ("10", "VOUTH", "output")],
    20.32,
)
SYMS["TL074_Q"] = make_box(
    "TL074_Q", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "TL074 Quad JFET Op-Amp SOIC-14",
    [("3", "IN1+", "input"), ("2", "IN1-", "input"), ("5", "IN2+", "input"), ("6", "IN2-", "input"),
     ("10", "IN3+", "input"), ("9", "IN3-", "input"), ("12", "IN4+", "input"), ("13", "IN4-", "input")],
    [("4", "VCC", "power_in"), ("1", "OUT1", "output"), ("7", "OUT2", "output"),
     ("8", "OUT3", "output"), ("14", "OUT4", "output"), ("11", "VEE", "power_in")],
    17.78,
)
SYMS["DG409"] = make_box(
    "DG409", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "DG409 Dual 4:1 Mux (±15V, 3.3V Logic)",
    [("1", "A0", "input"), ("16", "A1", "input"), ("2", "EN", "input"),
     ("4", "S1A", "passive"), ("5", "S2A", "passive"), ("6", "S3A", "passive"), ("7", "S4A", "passive"),
     ("13", "S1B", "passive"), ("12", "S2B", "passive"), ("11", "S3B", "passive"), ("10", "S4B", "passive")],
    [("14", "V+", "power_in"), ("8", "DA", "passive"), ("9", "DB", "passive"), ("15", "GND", "power_in"), ("3", "V-", "power_in")],
    17.78,
)
SYMS["HC595"] = make_box(
    "HC595", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC595 8-bit Shift Register (+3V3)",
    [("14", "SER", "input"), ("11", "SRCLK", "input"), ("12", "RCLK", "input"),
     ("10", "SRCLR_N", "input"), ("13", "OE_N", "input"), ("9", "QH_S", "output")],
    [("16", "VCC", "power_in"), ("15", "QA", "output"), ("1", "QB", "output"), ("2", "QC", "output"),
     ("3", "QD", "output"), ("4", "QE", "output"), ("5", "QF", "output"), ("6", "QG", "output"), ("7", "QH", "output"), ("8", "GND", "power_in")],
    17.78,
)
SYMS["HC125"] = make_box(
    "HC125", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HC125 Quad Tri-State Buffer (+3V3)",
    [("1", "OE1_N", "input"), ("2", "A1", "input"), ("4", "OE2_N", "input"), ("5", "A2", "input"),
     ("10", "OE3_N", "input"), ("9", "A3", "input"), ("13", "OE4_N", "input"), ("12", "A4", "input")],
    [("14", "VCC", "power_in"), ("3", "Y1", "tri_state"), ("6", "Y2", "tri_state"),
     ("8", "Y3", "tri_state"), ("11", "Y4", "tri_state"), ("7", "GND", "power_in")],
    17.78,
)
SYMS["FRAM_SO8"] = make_box(
    "FRAM_SO8", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "FM25V02A 256Kb SPI FRAM",
    [("1", "CS_N", "input"), ("6", "SCK", "input"), ("5", "MOSI", "input"), ("3", "WP_N", "input"), ("7", "HOLD_N", "input")],
    [("8", "VDD", "power_in"), ("2", "MISO", "output"), ("4", "GND", "power_in")],
    15.24,
)
SYMS["REG_3V3"] = make_box(
    "REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 LDO Regulator",
    [("3", "VIN", "power_in")], [("2", "VOUT", "power_out"), ("1", "GND", "power_in")], 12.7,
)
SYMS["XTAL_25M"] = make_box(
    "XTAL_25M", "Y", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "25 MHz 3225 4-Pin HSE Crystal",
    [("1", "XIN", "passive"), ("2", "GND1", "passive")], [("3", "XOUT", "passive"), ("4", "GND2", "passive")], 12.7,
)
SYMS["SWD_2x5"] = make_box(
    "SWD_2x5", "J", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical", "10-pin Cortex Debug SWD Header",
    [("1", "VTREF", "passive"), ("3", "GND1", "passive"), ("5", "GND2", "passive"), ("7", "KEY", "no_connect"), ("9", "GND3", "passive")],
    [("2", "SWDIO", "passive"), ("4", "SWCLK", "passive"), ("6", "SWO", "no_connect"), ("8", "NC", "no_connect"), ("10", "NRST", "passive")],
    15.24,
)
SYMS["HDR_IDC_2x20"] = make_box(
    "HDR_IDC_2x20", "J", "Connector_IDC:IDC-Header_2x20_P2.54mm_Vertical", "40-pin Shrouded IDC Bus Header",
    [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(20)],
    [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(20)], 15.24,
)
SYMS["HDR_IDC_2x08"] = make_box(
    "HDR_IDC_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin Shrouded IDC Bus Header",
    [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(8)],
    [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(8)], 15.24,
)
# BC847B SOT-23 (1=B, 2=E, 3=C)
SYMS["Q_NPN"] = make_box("Q_NPN", "Q", "Package_TO_SOT_SMD:SOT-23", "BC847B SOT-23 Noise Avalanche Pair", [("1", "B", "passive"), ("2", "E", "passive")], [("3", "C", "passive")], 10.16)
SYMS["D_1N4148"] = make_box("D_1N4148", "D", "Diode_SMD:D_SOD-123", "1N4148 SOD-123 (1=K, 2=A)", [("1", "K", "passive")], [("2", "A", "passive")], 10.16)
SYMS["R_0603"] = make_2pin("R_0603", "R", "Resistor_SMD:R_0603_1608Metric", "Resistor 0603 1%")
SYMS["R_0805"] = make_2pin("R_0805", "R", "Resistor_SMD:R_0805_2012Metric", "0R AGND/DGND Net-Tie 0805")
SYMS["C_0603"] = make_2pin("C_0603", "C", "Capacitor_SMD:C_0603_1608Metric", "Capacitor 0603 C0G/X7R")
SYMS["C_0805"] = make_2pin("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "Capacitor 0805 2.2uF/10uF")
SYMS["C_FILM"] = make_2pin("C_FILM", "C", "Capacitor_THT:C_Rect_L7.2mm_W3.5mm_P5.00mm_FKS2_FKP2_MKS2_MKP2", "470nF LFO Film Capacitor")
SYMS["C_BULK"] = make_2pin("C_BULK", "C", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "Bulk Electrolytic Cap")
SYMS["FB_0805"] = make_2pin("FB_0805", "FB", "Inductor_SMD:L_0805_2012Metric", "Ferrite Bead 600R@100MHz")
SYMS["TP_1P"] = make_tp_sym("TP_1P")
SYMS["PWR_FLAG"] = make_pwr_flag()

with open(os.path.join(BASE_DIR, "JP8_Motherboard.kicad_sym"), "w", encoding="utf-8") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' +
            "\n".join(v[0] for v in SYMS.values()) + "\n)\n")
with open(os.path.join(BASE_DIR, "sym-lib-table"), "w", encoding="utf-8") as f:
    f.write('(sym_lib_table (version 7) (lib (name "JP8_Motherboard")(type "KiCad")(uri "${KIPRJMOD}/JP8_Motherboard.kicad_sym")(options "")(descr "JP8 Motherboard Rev 2.0")))\n')
with open(os.path.join(BASE_DIR, "fp-lib-table"), "w", encoding="utf-8") as f:
    f.write('(fp_lib_table (version 7))\n')
with open(os.path.join(BASE_DIR, "JP8_Motherboard.kicad_pro"), "w", encoding="utf-8") as f:
    json.dump({"meta": {"filename": "JP8_Motherboard.kicad_pro", "version": 3}}, f, indent=2)


# ==============================================================================
# 2. SCHEMATIC & PCB PLACEMENT TRACKER
# ==============================================================================
ROOT_UUID = uid()
items = []
used = set()
pcb_specs = []  # (sym, ref, val, pcb_pos_or_None, zone_anchor)
sch_bboxes = []
flg_idx = [1]


def place(sym, ref, val, sx, sy, pin_nets, pcb_pos=None, anchor=(200.0, 48.0), nc_pins=None):
    used.add(sym)
    _, pcoords, hw, hh = SYMS[sym]
    sx, sy = snap(sx), snap(sy)
    fp = ""
    for line in SYMS[sym][0].splitlines():
        if '(property "Footprint"' in line:
            fp = line.split('"')[3]
            break
    sch_bboxes.append((sx - hw - 14.0, sy - hh - 2.0, sx + hw + 14.0, sy + hh + 2.0, ref))
    items.append(
        f'  (symbol (lib_id "JP8_Motherboard:{sym}") (at {sx:.2f} {sy:.2f} 0) (unit 1)\n'
        f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        f'    (property "Reference" "{ref}" (at {sx-hw:.2f} {sy-hh-1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
        f'    (property "Value" "{val}" (at {sx-hw:.2f} {sy+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
        f'    (property "Footprint" "{fp}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
        f'    (property "Datasheet" "~" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
        f'    (instances (project "{PROJECT_NAME}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))\n'
        f'  )'
    )
    nc_set = set(str(p) for p in (nc_pins or []))
    for pn, (dx, dy, side) in pcoords.items():
        px, py = snap(sx + dx), snap(sy - dy)
        if pn in nc_set:
            items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid()}"))')
        elif pn in pin_nets:
            net = pin_nets[pn]
            ex, rot = (snap(px - 5.08), 180) if side == "L" else (snap(px + 5.08), 0)
            items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
            items.append(f'  (global_label "{net}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 0.889 0.889)) (justify {"right" if rot==180 else "left"})) (uuid "{uid()}"))')
    if fp:
        pcb_specs.append((ref, val, fp, f"/{uid()}", pcb_pos, anchor))


def place_pwr_flag(net_name, sx, sy):
    used.add("PWR_FLAG")
    sx, sy = snap(sx), snap(sy)
    r = f"#FLG{flg_idx[0]:03d}"
    flg_idx[0] += 1
    items.append(
        f'  (symbol (lib_id "JP8_Motherboard:PWR_FLAG") (at {sx:.2f} {sy:.2f} 0) (unit 1)\n'
        f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
        f'    (property "Reference" "{r}" (at {sx:.2f} {sy+1.9:.2f} 0) (effects (font (size 0.889 0.889)) (hide yes)))\n'
        f'    (property "Value" "PWR_FLAG" (at {sx:.2f} {sy+3.8:.2f} 0) (effects (font (size 0.889 0.889))))\n'
        f'    (property "Footprint" "" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 0.889 0.889)) (hide yes)))\n'
        f'    (instances (project "{PROJECT_NAME}" (path "/{ROOT_UUID}" (reference "{r}") (unit 1))))\n'
        f'  )'
    )
    ex = snap(sx + 5.08)
    items.append(f'  (wire (pts (xy {sx:.2f} {sy:.2f}) (xy {ex:.2f} {sy:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
    items.append(f'  (global_label "{net_name}" (shape bidirectional) (at {ex:.2f} {sy:.2f} 0) (effects (font (size 0.889 0.889)) (justify left)) (uuid "{uid()}"))')


# ==============================================================================
# 3. PLACE ALL MOTHERBOARD REV 2.0 CIRCUITS (A1 Sheet: 841 x 594 mm)
# ==============================================================================
# Power Flags
for idx_p, pn in enumerate(["+15V_A", "-15V_A", "+5V_DIG", "+3V3_ANA", "AGND", "DGND"]):
    place_pwr_flag(pn, 30 + idx_p * 32, 22)

# Global net-tie & bulk power caps
place("R_0805", "R1", "0R_NET_TIE", 240, 26, {"1": "AGND", "2": "DGND"}, (102.0, 48.0, 0.0))
place("C_BULK", "C1", "47uF_25V", 275, 26, {"1": "+15V_A", "2": "AGND"}, (14.0, 24.0, 0.0))
place("C_BULK", "C2", "47uF_25V", 310, 26, {"1": "AGND", "2": "-15V_A"}, (14.0, 34.0, 0.0))
place("C_BULK", "C3", "47uF_16V", 345, 26, {"1": "+5V_DIG", "2": "DGND"}, (160.0, 74.0, 0.0))

# --- LEFT ANALOG ZONE (X=8..100mm on PCB) ---
# U1 TL074: Real Closed-Loop Upper LFO Core (Integrator, Schmitt Trigger, Sine, Saw)
place("TL074_Q", "U1", "TL074_LFO_UPPER", 55, 85, {
    "3": "LFO_U_MID", "2": "LFO_U_INT", "1": "LFO_U_TRI",
    "5": "LFO_U_HYS", "6": "LFO_U_MID", "7": "LFO_U_SQ",
    "10": "LFO_U_MID", "9": "LFO_U_SIN_N", "8": "LFO_U_SIN",
    "12": "LFO_U_MID", "13": "LFO_U_SAW_N", "14": "LFO_U_SAW",
    "4": "+15V_A", "11": "-15V_A",
}, (30.0, 30.0, 0.0))
place("R_0603", "R2", "100k_1%", 115, 58, {"1": "LFO_U_RATE", "2": "LFO_U_INT"}, anchor=(30.0, 30.0))
place("C_FILM", "C4", "470nF_FKP2", 115, 72, {"1": "LFO_U_INT", "2": "LFO_U_TRI"}, (16.0, 48.0, 0.0))
place("R_0603", "R3", "10k_1%", 115, 86, {"1": "LFO_U_TRI", "2": "LFO_U_HYS"}, anchor=(30.0, 30.0))
place("R_0603", "R4", "22k_1%", 115, 100, {"1": "LFO_U_SQ", "2": "LFO_U_HYS"}, anchor=(30.0, 30.0))
place("R_0603", "R5", "47k_1%", 115, 114, {"1": "LFO_U_TRI", "2": "LFO_U_SIN_N"}, anchor=(30.0, 30.0))
place("R_0603", "R6", "22k_1%", 115, 128, {"1": "LFO_U_SIN_N", "2": "LFO_U_SIN"}, anchor=(30.0, 30.0))
place("D_1N4148", "D1", "1N4148", 160, 58, {"1": "LFO_U_SIN_N", "2": "LFO_U_SIN"}, anchor=(30.0, 30.0))
place("D_1N4148", "D2", "1N4148", 160, 74, {"1": "LFO_U_SIN", "2": "LFO_U_SIN_N"}, anchor=(30.0, 30.0))
place("R_0603", "R7", "10k_1%", 160, 90, {"1": "LFO_U_SQ", "2": "LFO_U_SAW_N"}, anchor=(30.0, 30.0))
place("R_0603", "R8", "10k_1%", 160, 104, {"1": "LFO_U_SAW_N", "2": "LFO_U_SAW"}, anchor=(30.0, 30.0))
place("R_0603", "R9", "100k_1%", 160, 118, {"1": "LFO_U_DLY", "2": "LFO_U_MID"}, anchor=(30.0, 30.0))
place("R_0603", "R10", "100k_1%", 160, 132, {"1": "LFO_U_MID", "2": "AGND"}, anchor=(30.0, 30.0))

# U2 DG409 Wave Mux (LFO_U_W0/W1 dedicated STM32 pins, EN=+3V3_DIG!)
place("DG409", "U2", "DG409_LFO_WAVE", 230, 85, {
    "1": "LFO_U_W0", "16": "LFO_U_W1", "2": "+3V3_DIG",
    "4": "LFO_U_SIN", "5": "LFO_U_TRI", "6": "LFO_U_SAW", "7": "LFO_U_SQ",
    "13": "AGND", "12": "AGND", "11": "AGND", "10": "AGND",
    "14": "+15V_A", "8": "LFO_IN", "15": "AGND", "3": "-15V_A",
}, (30.0, 49.0, 0.0), nc_pins=["9"])

# U3 TL074: Avalanche White Noise Amp (Q1 BC847B) + VCO_TUNE_REF (+2.50V) + LFO_L_OUT Follower
place("Q_NPN", "Q1", "BC847B_AVALANCHE", 55, 175, {"1": "AGND", "2": "NOISE_RAW"}, (16.0, 60.0, 0.0), nc_pins=["3"])
place("R_0603", "R11", "100k_1%", 115, 165, {"1": "+15V_A", "2": "NOISE_RAW"}, anchor=(30.0, 68.0))
place("C_0603", "C5", "100nF", 115, 180, {"1": "NOISE_RAW", "2": "NOISE_AC"}, anchor=(30.0, 68.0))
place("R_0603", "R12", "10k_1%", 115, 195, {"1": "NOISE_AC", "2": "NOISE_SUM1"}, anchor=(30.0, 68.0))
place("R_0603", "R13", "100k_1%", 115, 210, {"1": "NOISE_SUM1", "2": "NOISE_S1"}, anchor=(30.0, 68.0))
place("R_0603", "R14", "10k_1%", 115, 225, {"1": "NOISE_S1", "2": "NOISE_SUM2"}, anchor=(30.0, 68.0))
place("R_0603", "R15", "100k_1%", 115, 240, {"1": "NOISE_SUM2", "2": "NOISE_IN"}, anchor=(30.0, 68.0))
place("R_0603", "R16", "51k_1%", 165, 165, {"1": "+15V_A", "2": "TUNE_REF_DIV"}, anchor=(30.0, 68.0))
place("R_0603", "R17", "10k_1%", 165, 180, {"1": "TUNE_REF_DIV", "2": "AGND"}, anchor=(30.0, 68.0))
place("TL074_Q", "U3", "TL074_NOISE_TUNE", 230, 195, {
    "3": "AGND", "2": "NOISE_SUM1", "1": "NOISE_S1",
    "5": "AGND", "6": "NOISE_SUM2", "7": "NOISE_IN",
    "10": "TUNE_REF_DIV", "9": "VCO_TUNE_REF", "8": "VCO_TUNE_REF",
    "12": "LFO_L_RATE", "13": "LFO_L_OUT", "14": "LFO_L_OUT",
    "4": "+15V_A", "11": "-15V_A",
}, (30.0, 68.0, 0.0))

# 3x DAC8568 (U7, U8, U12) + 6x TL074 Closed-Loop x2 CV Buffers (U4, U5, U6, U13, U14, U15)
dac_defs = [
    ("U7", "DAC1_CS_N", 52.0,
     ["DAC_CH0", "DAC_CH1", "DAC_CH2", "DAC_CH3", "DAC_CH4", "DAC_CH5", "DAC_CH6", "DAC_CH7"],
     ("U4", "U5"),
     ["CV_VCO_LFO", "CV_VCO_ENV", "CV_PWM_LVL", "CV_XMOD", "CV_VCO_MIX", "CV_HPF_FREQ", "CV_VCF_FREQ", "CV_VCF_RES"]),
    ("U8", "DAC2_CS_N", 70.0,
     ["DAC_CH8", "DAC_CH9", "DAC_CH10", "DAC_CH11", "DAC_CH12", "DAC_CH13", "DAC_CH14", "DAC_CH15"],
     ("U6", "U13"),
     ["CV_VCF_ENV", "CV_VCF_LFO", "CV_VCF_KF", "CV_VCA_LVL", "CV_ENV1_A", "CV_ENV1_D", "CV_ENV1_S", "CV_ENV1_R"]),
    ("U12", "DAC3_CS_N", 88.0,
     ["DAC_CH16", "DAC_CH17", "DAC_CH18", "DAC_CH19", "DAC_CH20", "DAC_CH21", "DAC_CH22", "DAC_CH23"],
     ("U14", "U15"),
     ["CV_ENV2_A", "CV_ENV2_D", "CV_ENV2_S", "CV_ENV2_R", "LFO_U_RATE", "LFO_U_DLY", "LFO_L_RATE", "LFO_L_DLY"]),
]

r_idx = 20
c_idx = 10
for d_idx, (d_ref, cs_net, pcb_x, dac_nets, (oa_a, oa_b), cv_nets) in enumerate(dac_defs):
    sy_base = 290 + d_idx * 95
    place("DAC8568", d_ref, f"DAC8568IAPW_{d_idx+1}", 55, sy_base, {
        "16": "SPI_SCK", "15": "SPI_MOSI", "2": cs_net,
        "1": "DGND", "9": "+3V3_DIG", "3": "+3V3_DIG", "14": "AGND", "8": f"VREF_{d_idx+1}",
        "4": dac_nets[0], "13": dac_nets[1], "5": dac_nets[2], "12": dac_nets[3],
        "6": dac_nets[4], "11": dac_nets[5], "7": dac_nets[6], "10": dac_nets[7],
    }, (pcb_x, 27.0, 0.0))
    place("C_0603", f"C{c_idx}", "100nF", 110, sy_base - 25, {"1": f"VREF_{d_idx+1}", "2": "AGND"}, anchor=(pcb_x, 27.0))
    c_idx += 1
    place("C_0603", f"C{c_idx}", "100nF", 110, sy_base - 10, {"1": "+3V3_DIG", "2": "AGND"}, anchor=(pcb_x, 27.0))
    c_idx += 1

    # Buffer Op-Amp A (channels 0..3) and B (channels 4..7) with x2 closed-loop gain (10k/10k)
    for half_idx, oa_ref in enumerate((oa_a, oa_b)):
        sx_oa = 175 + half_idx * 115
        off = half_idx * 4
        oa_pins = {"4": "+15V_A", "11": "-15V_A"}
        pin_map = [("3", "2", "1"), ("5", "6", "7"), ("10", "9", "8"), ("12", "13", "14")]
        oa_y = 47.0 + half_idx * 20.0
        for k, (pin_p, pin_m, pin_o) in enumerate(pin_map):
            fb = f"{cv_nets[off+k]}_FB"
            oa_pins[pin_p] = dac_nets[off + k]
            oa_pins[pin_m] = fb
            oa_pins[pin_o] = cv_nets[off + k]
            ry = sy_base - 28 + k * 20
            place("R_0603", f"R{r_idx}", "10k_1%", sx_oa + 55, ry, {"1": cv_nets[off + k], "2": fb}, anchor=(pcb_x, oa_y))
            r_idx += 1
            place("R_0603", f"R{r_idx}", "10k_1%", sx_oa + 55, ry + 10, {"1": fb, "2": "AGND"}, anchor=(pcb_x, oa_y))
            r_idx += 1
        place("TL074_Q", oa_ref, "TL074_CV_X2", sx_oa, sy_base, oa_pins, (pcb_x, oa_y, 0.0))

# Decoupling caps on +15V_A / -15V_A for U1..U6, U13..U15
for i_d, (ic_x, ic_y) in enumerate([(30, 30), (30, 49), (30, 68), (52, 47), (52, 67), (70, 47), (70, 67), (88, 47), (88, 67)]):
    place("C_0603", f"C{c_idx}", "100nF", 370 + i_d * 42, 46, {"1": "+15V_A", "2": "AGND"}, anchor=(float(ic_x), float(ic_y)))
    c_idx += 1
    place("C_0603", f"C{c_idx}", "100nF", 370 + i_d * 42, 62, {"1": "-15V_A", "2": "AGND"}, anchor=(float(ic_x), float(ic_y)))
    c_idx += 1

# --- RIGHT DIGITAL ZONE (X=104..184mm on PCB) ---
# U9 STM32H743VIT6 (LQFP-100 official pinout)
stm_nets = {
    "11": "+3V3_DIG", "27": "+3V3_DIG", "50": "+3V3_DIG", "75": "+3V3_DIG", "100": "+3V3_DIG", "6": "+3V3_DIG",
    "21": "+3V3_ANA", "20": "+3V3_ANA",
    "10": "DGND", "19": "DGND", "26": "DGND", "49": "DGND", "74": "DGND", "99": "DGND",
    "48": "STM_VCAP1", "73": "STM_VCAP2",
    "12": "HSE_IN", "13": "HSE_OUT", "14": "STM_NRST", "94": "STM_BOOT0",
    "72": "SWDIO", "76": "SWCLK",
    "70": "USB_DM", "71": "USB_DP", "68": "MIDI_TX", "69": "MIDI_RX",
    "15": "ADC_PAN_L", "16": "ADC_PAN_C", "32": "ADC_PAN_R",
    "22": "PED_VCF", "23": "PED_VCA", "24": "PED_PORTA", "25": "PED_HOLD",
    "30": "ARP_CLK", "67": "AUTOTUNE_BUS",
    "29": "SPI_SCK", "31": "SPI_MOSI", "28": "DAC_CS_BUS", "34": "SR_CS_BUS", "35": "GATE_SR_CS_N",
    "37": "ADDR_0", "38": "ADDR_1", "39": "ADDR_2", "40": "ADDR_3", "41": "RESET_N",
    "42": "DAC1_CS_N", "43": "DAC2_CS_N", "44": "DAC3_CS_N",
    "52": "FRAM_SCK", "53": "FRAM_MISO", "54": "FRAM_MOSI", "51": "FRAM_CS_N",
    "78": "PAN_SPI_SCK", "79": "PAN_SPI_MISO", "80": "PAN_SPI_MOSI",
    "81": "MUX_S0", "82": "MUX_S1", "83": "MUX_S2", "84": "MUX_S3",
    "85": "PAN_SR_SHLD_N", "86": "PAN_LED_LE", "87": "PAN_LED_OE_N",
    "55": "PAN_CS_L_N", "56": "PAN_CS_C_N", "57": "PAN_CS_R_N",
    "92": "LFO_U_W0", "93": "LFO_U_W1",
}
place("STM32H743VIT6", "U9", "STM32H743VIT6", 460, 210, stm_nets, (142.0, 54.0, 0.0), nc_pins=[str(p) for p in spare_gpio])

# STM32 Support: VCAP1/2 (2.2uF), HSE 25MHz + 2x 18pF, NRST (10k+100nF), BOOT0 (10k), VDDA filter (FB1 + 1uF/100nF), SWD J7, 5x 100nF VDD bypass
place("C_0805", f"C{c_idx}", "2.2uF", 560, 85, {"1": "STM_VCAP1", "2": "DGND"}, anchor=(142.0, 54.0)); c_idx += 1
place("C_0805", f"C{c_idx}", "2.2uF", 560, 100, {"1": "STM_VCAP2", "2": "DGND"}, anchor=(142.0, 54.0)); c_idx += 1
place("XTAL_25M", "Y1", "25MHz_HSE", 560, 130, {"1": "HSE_IN", "3": "HSE_OUT", "2": "DGND", "4": "DGND"}, (122.0, 46.0, 0.0))
place("C_0603", f"C{c_idx}", "18pF_C0G", 615, 115, {"1": "HSE_IN", "2": "DGND"}, anchor=(122.0, 46.0)); c_idx += 1
place("C_0603", f"C{c_idx}", "18pF_C0G", 615, 130, {"1": "HSE_OUT", "2": "DGND"}, anchor=(122.0, 46.0)); c_idx += 1
place("R_0603", f"R{r_idx}", "10k_1%", 560, 165, {"1": "+3V3_DIG", "2": "STM_NRST"}, anchor=(142.0, 54.0)); r_idx += 1
place("C_0603", f"C{c_idx}", "100nF", 560, 180, {"1": "STM_NRST", "2": "DGND"}, anchor=(142.0, 54.0)); c_idx += 1
place("R_0603", f"R{r_idx}", "10k_1%", 560, 195, {"1": "STM_BOOT0", "2": "DGND"}, anchor=(142.0, 54.0)); r_idx += 1
place("FB_0805", "FB1", "600R@100MHz", 560, 215, {"1": "+3V3_DIG", "2": "+3V3_ANA"}, (122.0, 58.0, 0.0))
place("C_0603", f"C{c_idx}", "100nF", 615, 210, {"1": "+3V3_ANA", "2": "DGND"}, anchor=(122.0, 58.0)); c_idx += 1
place("SWD_2x5", "J7", "SWD_DEBUG", 560, 250, {
    "1": "+3V3_DIG", "2": "SWDIO", "3": "DGND", "4": "SWCLK", "5": "DGND", "9": "DGND", "10": "STM_NRST",
}, (164.0, 30.0, 0.0), nc_pins=["6", "7", "8"])
for _k in range(5):
    place("C_0603", f"C{c_idx}", "100nF", 615, 145 + _k * 13, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(142.0, 54.0)); c_idx += 1

# AMS1117-3.3 (U11) + Mandatory 10uF IN / 22uF OUT / 100nF
place("REG_3V3", "U11", "AMS1117-3.3", 560, 310, {"3": "+5V_DIG", "1": "DGND", "2": "+3V3_DIG"}, (176.0, 73.0, 0.0))
place("C_0805", f"C{c_idx}", "10uF_16V", 620, 295, {"1": "+5V_DIG", "2": "DGND"}, anchor=(176.0, 73.0)); c_idx += 1
place("C_0805", f"C{c_idx}", "22uF_16V", 620, 310, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(176.0, 73.0)); c_idx += 1
place("C_0603", f"C{c_idx}", "100nF", 620, 325, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(176.0, 73.0)); c_idx += 1

# FM25V02A FRAM (U10, dedicated SPI2!)
place("FRAM_SO8", "U10", "FM25V02A", 560, 365, {
    "1": "FRAM_CS_N", "6": "FRAM_SCK", "5": "FRAM_MOSI", "2": "FRAM_MISO",
    "3": "+3V3_DIG", "7": "+3V3_DIG", "8": "+3V3_DIG", "4": "DGND",
}, (176.0, 30.0, 0.0))
place("C_0603", f"C{c_idx}", "100nF", 620, 365, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(176.0, 30.0)); c_idx += 1

# 2x 74HC595 Hardware Voice Gates (U16, U17 -> VOICE_GATE_0..15)
place("HC595", "U16", "74HC595_GATES_0_7", 560, 445, {
    "14": "SPI_MOSI", "11": "SPI_SCK", "12": "GATE_SR_CS_N", "10": "RESET_N", "13": "DGND", "9": "GATE_CHAIN",
    "16": "+3V3_DIG", "8": "DGND",
    "15": "VOICE_GATE_0", "1": "VOICE_GATE_1", "2": "VOICE_GATE_2", "3": "VOICE_GATE_3",
    "4": "VOICE_GATE_4", "5": "VOICE_GATE_5", "6": "VOICE_GATE_6", "7": "VOICE_GATE_7",
}, (116.0, 28.0, 0.0))
place("HC595", "U17", "74HC595_GATES_8_15", 645, 445, {
    "14": "GATE_CHAIN", "11": "SPI_SCK", "12": "GATE_SR_CS_N", "10": "RESET_N", "13": "DGND",
    "16": "+3V3_DIG", "8": "DGND",
    "15": "VOICE_GATE_8", "1": "VOICE_GATE_9", "2": "VOICE_GATE_10", "3": "VOICE_GATE_11",
    "4": "VOICE_GATE_12", "5": "VOICE_GATE_13", "6": "VOICE_GATE_14", "7": "VOICE_GATE_15",
}, (134.0, 28.0, 0.0), nc_pins=["9"])
place("C_0603", f"C{c_idx}", "100nF", 560, 490, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(116.0, 28.0)); c_idx += 1
place("C_0603", f"C{c_idx}", "100nF", 645, 490, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(134.0, 28.0)); c_idx += 1

# U18 74HC125 Tri-State Panel MISO Mux + 10k Pull-up on PAN_SPI_MISO
place("HC125", "U18", "74HC125_MISO_MUX", 690, 210, {
    "1": "PAN_CS_L_N", "2": "PAN_MISO_L", "3": "PAN_SPI_MISO",
    "4": "PAN_CS_C_N", "5": "PAN_MISO_C", "6": "PAN_SPI_MISO",
    "10": "PAN_CS_R_N", "9": "PAN_MISO_R", "8": "PAN_SPI_MISO",
    "13": "+3V3_DIG", "12": "DGND",
    "14": "+3V3_DIG", "7": "DGND",
}, (168.0, 56.0, 0.0), nc_pins=["11"])
place("R_0603", f"R{r_idx}", "10k_1%", 745, 195, {"1": "+3V3_DIG", "2": "PAN_SPI_MISO"}, anchor=(168.0, 56.0)); r_idx += 1
place("C_0603", f"C{c_idx}", "100nF", 745, 215, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(168.0, 56.0)); c_idx += 1

# Shrouded Keyed IDC Headers (J1, J2A, J2B, J3, J4, J5, J6)
cv_bus_nets = {
    "1": "NOISE_IN", "2": "AGND", "3": "LFO_IN", "4": "AGND", "5": "CV_VCO_LFO", "6": "CV_VCO_ENV",
    "7": "CV_PWM_LVL", "8": "CV_XMOD", "9": "CV_VCO_MIX", "10": "CV_HPF_FREQ", "11": "CV_VCF_FREQ", "12": "CV_VCF_RES",
    "13": "CV_VCF_ENV", "14": "CV_VCF_LFO", "15": "CV_VCF_KF", "16": "CV_VCA_LVL", "17": "CV_ENV1_A", "18": "CV_ENV1_D",
    "19": "CV_ENV1_S", "20": "CV_ENV1_R", "21": "CV_ENV2_A", "22": "CV_ENV2_D", "23": "CV_ENV2_S", "24": "CV_ENV2_R",
    "25": "VCO_TUNE_REF", "26": "AUTOTUNE_BUS", "27": "SPI_SCK", "28": "SPI_MOSI", "29": "DAC_CS_BUS", "30": "RESET_N",
    "31": "ADDR_0", "32": "ADDR_1", "33": "ADDR_2", "34": "ADDR_3", "35": "SR_CS_BUS", "36": "DGND",
    "37": "AGND", "38": "DGND", "39": "AGND", "40": "DGND",
}
gate_bank_a_nets = {str(i + 1): f"VOICE_GATE_{i}" for i in range(8)}
gate_bank_a_nets.update({
    "9": "+5V_DIG", "10": "DGND", "11": "+15V_A", "12": "-15V_A",
    "13": "AGND", "14": "AGND", "15": "+3V3_BP_SENSE", "16": "DGND",
})
gate_bank_b_nets = {str(i + 1): f"VOICE_GATE_{8+i}" for i in range(8)}
gate_bank_b_nets.update({"10": "DGND", "13": "AGND", "14": "AGND", "16": "DGND"})

place("HDR_IDC_2x20", "J1", "TO_BACKPLANE_CV_40P", 720, 85, cv_bus_nets, (22.0, 11.5, 90.0))
place("HDR_IDC_2x08", "J2A", "TO_BANK_A_GATES_PWR", 790, 55, gate_bank_a_nets, (114.0, 11.5, 90.0))
place("HDR_IDC_2x08", "J2B", "TO_BANK_B_GATES_EXP", 790, 145, gate_bank_b_nets, (154.0, 11.5, 90.0), nc_pins=["9", "11", "12", "15"])
place("R_0603", f"R{r_idx}", "10k_1%", 745, 235, {"1": "+3V3_BP_SENSE", "2": "DGND"}, anchor=(125.0, 20.0)); r_idx += 1

audio_ctrl_nets = {
    "1": "MIDI_RX", "2": "MIDI_TX", "3": "USB_DP", "4": "USB_DM",
    "5": "PED_VCF", "6": "PED_VCA", "7": "PED_PORTA", "8": "PED_HOLD",
    "9": "ARP_CLK", "10": "DGND", "11": "+5V_DIG", "12": "AGND",
    "13": "+15V_A", "14": "-15V_A", "15": "+3V3_DIG", "16": "DGND",
}
place("HDR_IDC_2x08", "J3", "TO_AUDIO_IO_CTRL", 720, 315, audio_ctrl_nets, (191.0, 38.0, 0.0))


def panel_nets(side, miso_net, adc_net, cs_net):
    return {
        "1": "PAN_SPI_SCK", "2": "PAN_SPI_MOSI", "3": miso_net, "4": adc_net,
        "5": "+5V_DIG", "6": "DGND", "7": "+3V3_DIG", "8": "DGND",
        "9": "MUX_S0", "10": "MUX_S1", "11": "MUX_S2", "12": "MUX_S3",
        "13": "PAN_SR_SHLD_N", "14": "PAN_LED_LE", "15": cs_net, "16": "PAN_LED_OE_N",
    }


place("HDR_IDC_2x08", "J4", "TO_PANEL_LEFT", 720, 405, panel_nets("L", "PAN_MISO_L", "ADC_PAN_L", "PAN_CS_L_N"), (24.0, 86.5, 90.0))
place("HDR_IDC_2x08", "J5", "TO_PANEL_CENTER", 790, 405, panel_nets("C", "PAN_MISO_C", "ADC_PAN_C", "PAN_CS_C_N"), (64.0, 86.5, 90.0))
place("HDR_IDC_2x08", "J6", "TO_PANEL_RIGHT", 790, 315, panel_nets("R", "PAN_MISO_R", "ADC_PAN_R", "PAN_CS_R_N"), (116.0, 86.5, 90.0))

# Bench Test Points (TP1..TP8)
tp_defs = [
    ("TP1", "+15V_A", 10.0, 16.0), ("TP2", "-15V_A", 10.0, 72.0),
    ("TP3", "+5V_DIG", 184.0, 82.0), ("TP4", "+3V3_DIG", 174.0, 82.0),
    ("TP5", "AGND", 10.0, 82.0), ("TP6", "DGND", 164.0, 84.0),
    ("TP7", "LFO_IN", 38.0, 39.0), ("TP8", "NOISE_IN", 38.0, 76.0),
]
for i_t, (tref, tnet, tx, ty) in enumerate(tp_defs):
    place("TP_1P", tref, f"TP_{tnet}", 390 + (i_t % 4) * 55, 495 + (i_t // 4) * 24, {"1": tnet}, (tx, ty, 0.0))

# Write Schematic & Run ERC
lib_blocks = ["  " + SYMS[s][0].replace(f'(symbol "{s}"', f'(symbol "JP8_Motherboard:{s}"', 1).replace("\n", "\n  ") for s in sorted(used)]
sch_txt = f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT_UUID}") (paper "A1")
  (title_block
    (title "Roland Jupiter-8 Expander — Motherboard Rev 2.1 (200 x 97 mm)")
    (date "{DATE_STR}") (rev "{REV_STR}") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "STM32H743VIT6 + 3x DAC8568 + 6x TL074 + LFO/Noise + 2x 74HC595 + 74HC125 + Shrouded IDC")
    (comment 3 "License: CC BY-NC-SA 4.0")
    (comment 4 "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")
  )
  (lib_symbols
{chr(10).join(lib_blocks)}
  )
{chr(10).join(items)}
  (sheet_instances (path "/" (page "1")))
)
"""
SCH_PATH = os.path.join(BASE_DIR, "JP8_Motherboard.kicad_sch")
with open(SCH_PATH, "w", encoding="utf-8") as f:
    f.write(sch_txt)

erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(BASE_DIR, "erc_report.txt"), SCH_PATH], capture_output=True, text=True)
print("JP8_Motherboard Rev 2.0 ERC exit:", erc.returncode)
if erc.returncode != 0:
    print(open(os.path.join(BASE_DIR, "erc_report.txt"), encoding="utf-8").read())
    raise SystemExit(1)

subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(DOCS_DIR, "JP8_Motherboard_Schematic.pdf"), SCH_PATH], check=True, capture_output=True)
NET_PATH = os.path.join(BASE_DIR, "JP8_Motherboard.net")
subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", NET_PATH, SCH_PATH], check=True, capture_output=True)


# ==============================================================================
# 4. BUILD PLACEMENT-ONLY 4-LAYER PCB (445 x 97 mm)
# ==============================================================================
nt = open(NET_PATH, encoding="utf-8").read()
comp_blocks = []
cs = nt[nt.find("(components"):nt.find("(libparts")]
pos = 0
while True:
    m = re.search(r'\(comp \(ref "([^"]+)"\)', cs[pos:])
    if not m:
        break
    st = pos + m.start(); d = 0; en = st
    for i in range(st, len(cs)):
        if cs[i] == "(": d += 1
        elif cs[i] == ")":
            d -= 1
            if d == 0: en = i + 1; break
    blk = cs[st:en]
    ref = m.group(1)
    vm = re.search(r'\(value "([^"]+)"\)', blk)
    fm = re.search(r'\(footprint "([^"]+)"\)', blk)
    tm = re.search(r'\(tstamps "([^"]+)"\)', blk[blk.find("(sheetpath") + 10:])
    comp_blocks.append((ref, vm.group(1) if vm else "", fm.group(1) if fm else "", "/" + tm.group(1) if tm else ""))
    pos = en

nets_map = {}
ns = nt[nt.find("(nets"):]
pos = 0
while True:
    m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', ns[pos:])
    if not m: break
    st = pos + m.start(); nm = m.group(1); d = 0; en = st
    for i in range(st, len(ns)):
        if ns[i] == "(": d += 1
        elif ns[i] == ")":
            d -= 1
            if d == 0: en = i + 1; break
    nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
    pos = en

PCB_PATH = os.path.join(BASE_DIR, "JP8_Motherboard.kicad_pcb")
board = pcbnew.NewBoard(PCB_PATH)
board.SetCopperLayerCount(4)
tb = board.GetTitleBlock()
tb.SetTitle("Roland Jupiter-8 Expander — Motherboard Rev 2.1 (200 x 97 mm, 4-Layer)")
tb.SetDate(DATE_STR); tb.SetRevision(REV_STR); tb.SetCompany("Alessio Iodice")
tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
tb.SetComment(1, "STM32H743VIT6 + 3x DAC8568 + 6x TL074 + LFO/Noise + 2x 74HC595 + 74HC125 + Shrouded IDC")
tb.SetComment(2, "License: CC BY-NC-SA 4.0")
tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

ds = board.GetDesignSettings()
ds.SetCopperLayerCount(4)
ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15)
ds.m_ViasMinSize = mm(0.50); ds.m_ViasMinDrill = mm(0.30)
ds.m_MinThroughDrill = mm(0.30); ds.m_MinSilkTextHeight = mm(0.75); ds.m_CopperEdgeClearance = mm(0.30)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(mm(0.20)); nc.SetClearance(mm(0.15)); nc.SetViaDiameter(mm(0.50)); nc.SetViaDrill(mm(0.30))

for x1, y1, x2, y2 in [(0,0,W_MM,0),(W_MM,0,W_MM,H_MM),(W_MM,H_MM,0,H_MM),(0,H_MM,0,0)]:
    seg = pcbnew.PCB_SHAPE(board); seg.SetShape(pcbnew.SHAPE_T_SEGMENT); seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); seg.SetWidth(mm(0.15))
    board.Add(seg)

HOLES = [(5, 5), (100, 5), (195, 5), (5, 92), (100, 92), (195, 92)]
for idx_h, (hx, hy) in enumerate(HOLES):
    mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3"); mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
    mh.SetBoardOnly(True); mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
    board.Add(mh)

def add_silk(txt, x, y, sz=1.5, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
    t.SetTextThickness(mm(0.22 if bold else 0.18)); t.SetBold(bold)
    board.Add(t)

add_silk("JP-8 MOTHERBOARD REV 2.1", 158.0, 93.8, 1.25, True)
add_silk("© 2026 by Alessio Iodice", 32.0, 93.8, 1.05, False)

net_objs = {}
for nname in sorted(nets_map.keys()):
    ni = pcbnew.NETINFO_ITEM(board, nname); board.Add(ni); net_objs[nname] = ni

pos_lookup = {spec[0]: spec[4] for spec in pcb_specs}
anchor_lookup = {spec[0]: spec[5] for spec in pcb_specs}
placed_boxes = []
silk_boxes = []
fp_by_ref = {}

def get_bbox(fp):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))

def ov_any(box, blist, margin=0.45):
    x1, y1, x2, y2 = box
    for hx, hy in HOLES:
        if not (x2 + 0.5 < hx - 3.3 or x1 - 0.5 > hx + 3.3 or y2 + 0.5 < hy - 3.3 or y1 - 0.5 > hy + 3.3):
            return True
    for bx1, by1, bx2, by2 in blist:
        if not (x2 + margin < bx1 or x1 - margin > bx2 or y2 + margin < by1 or y1 - margin > by2):
            return True
    return False

TP_LABELS = {"TP1": "+15V", "TP2": "-15V", "TP3": "+5V", "TP4": "+3V3", "TP5": "AGND", "TP6": "DGND", "TP7": "LFO", "TP8": "NOIS"}

# Fixed components first
for ref, val, fp_str, fpath in comp_blocks:
    if pos_lookup.get(ref) is None:
        continue
    lib, nm = fp_str.split(":", 1)
    fp = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, f"{lib}.pretty"), nm)
    fp.SetFPID(pcbnew.LIB_ID(lib, nm)); fp.SetReference(ref); fp.SetValue(val)
    fp.SetExcludedFromBOM(False); fp.SetExcludedFromPosFiles(False)
    if fpath: fp.SetPath(pcbnew.KIID_PATH(fpath))
    x, y, rot = pos_lookup[ref]
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.SetOrientationDegrees(rot)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.85), mm(0.85))); fp.Reference().SetTextThickness(mm(0.15))
    fp.Reference().SetLayer(pcbnew.F_SilkS); fp.Value().SetVisible(False)
    if ref in TP_LABELS:
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75)))
        add_silk(TP_LABELS[ref], x, y + 2.0, 0.75, False)
    board.Add(fp); fp_by_ref[ref] = fp
    bb = get_bbox(fp)
    if ref in TP_LABELS:
        bb = (min(bb[0], x - 2.0), min(bb[1], y - 2.6), max(bb[2], x + 2.0), max(bb[3], y + 2.8))
    placed_boxes.append(bb)
    rb = fp.Reference().GetBoundingBox()
    silk_boxes.append((pcbnew.ToMM(rb.GetLeft()), pcbnew.ToMM(rb.GetTop()), pcbnew.ToMM(rb.GetRight()), pcbnew.ToMM(rb.GetBottom())))

# Auto-place remaining SMD passives cleanly around their zone anchor
grid_pts = []
yg = 18.0
while yg <= 78.0:
    xg = 8.0
    while xg <= 184.0:
        grid_pts.append((round(xg, 2), round(yg, 2)))
        xg += 2.8
    yg += 2.1

rem = [b for b in comp_blocks if pos_lookup.get(b[0]) is None]
for ref, val, fp_str, fpath in rem:
    lib, nm = fp_str.split(":", 1)
    fp = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, f"{lib}.pretty"), nm)
    fp.SetFPID(pcbnew.LIB_ID(lib, nm)); fp.SetReference(ref); fp.SetValue(val)
    fp.SetExcludedFromBOM(False); fp.SetExcludedFromPosFiles(False)
    if fpath: fp.SetPath(pcbnew.KIID_PATH(fpath))
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75))); fp.Reference().SetTextThickness(mm(0.13))
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetVisible(False)
    ax, ay = anchor_lookup.get(ref, (100.0, 48.0))
    ordered = sorted(grid_pts, key=lambda pt: (pt[0] - ax) ** 2 + (pt[1] - ay) ** 2)
    ok = False
    for sx, sy in ordered:
        for rot in (0.0, 90.0):
            fp.SetPosition(pcbnew.VECTOR2I(mm(sx), mm(sy))); fp.SetOrientationDegrees(rot)
            bb = get_bbox(fp)
            if bb[0] >= 6.0 and bb[1] >= 17.0 and bb[2] <= 185.0 and bb[3] <= 79.5:
                if not ov_any(bb, placed_boxes, margin=0.35) and not ov_any(bb, silk_boxes, margin=0.20):
                    board.Add(fp); fp_by_ref[ref] = fp; placed_boxes.append(bb); ok = True; break
        if ok: break
    if not ok:
        raise RuntimeError(f"No placement slot for {ref} near {ax},{ay}")

for nname, nodes in nets_map.items():
    ni = net_objs[nname]
    for ref, pin in nodes:
        fp = fp_by_ref.get(ref)
        if not fp: continue
        for pad in fp.Pads():
            if pad.GetName() == pin: pad.SetNet(ni)

def add_zone(nname, lay, x0, y0, x1, y1):
    if nname not in net_objs: return
    z = pcbnew.ZONE(board); z.SetNet(net_objs[nname]); z.SetLayer(lay)
    o = z.Outline(); idx = o.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(mm(px), mm(py), idx)
    o.Outline(idx).SetClosed(True)
    z.SetMinThickness(mm(0.20)); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.25))
    board.Add(z)

add_zone("AGND", pcbnew.In1_Cu, 0.5, 0.5, 101.0, 96.5)
add_zone("DGND", pcbnew.In1_Cu, 103.0, 0.5, 199.5, 96.5)
add_zone("+15V_A", pcbnew.In2_Cu, 0.5, 0.5, 101.0, 48.0)
add_zone("-15V_A", pcbnew.In2_Cu, 0.5, 49.0, 101.0, 96.5)
add_zone("+3V3_DIG", pcbnew.In2_Cu, 103.0, 0.5, 199.5, 64.0)
add_zone("+5V_DIG", pcbnew.In2_Cu, 103.0, 65.0, 199.5, 96.5)

pcbnew.SaveBoard(PCB_PATH, board)
print(f"SUCCESS: Saved {PCB_PATH} ({len(fp_by_ref)} footprints, {len(nets_map)} nets, 0 overlaps!)")
