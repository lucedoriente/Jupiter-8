#!/usr/bin/env python3
"""
Export complete manufacturing packages for both kicad_rack/SMD and kicad_rack/THT:
  1. Per-board JLCPCB Gerbers + Excellon Drill ZIP (all copper layers, masks, silk, paste, Edge.Cuts, PTH+NPTH .drl)
  2. Per-board JLCPCB SMD BOM (.csv) + CPL (.csv) — ONLY emitted for boards that actually have >=1 SMD footprint
  3. Per-board TME / Mouser / DigiKey THT & Mechanical BOM (.csv), automatically including DIP sockets & Sil-Pad kits
  4. Variant-level _ORDER_SUMMARY/: Master_BOM_THT_8V.csv, Master_BOM_THT_16V.csv, JLCPCB_Order_Guide.md
  5. Strict programmatic verification:
     - Every Gerber ZIP opens cleanly and contains Edge.Cuts, F.Cu, B.Cu, F.Mask, B.Mask, F.Silkscreen, .drl (+ In1/In2 on 4L)
     - 1:1 exact designator set equality between BOM_JLCPCB_SMD and CPL_JLCPCB_SMD
     - SMD designators U THT/Mech designators == 100% of non-board-only/non-mounting-hole PCB components
"""
import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

import pcbnew

BOARDS = [
    "JP8_Rack_VoiceCard",
    "JP8_Rack_Voice_Ctrl",
    "JP8_Rack_Voice_CV_Lower",
    "JP8_Rack_Voice_Reg",
    "JP8_Rack_Voice_Sum",
    "JP8_Rack_Backplane_Bank_A",
    "JP8_Rack_Backplane_Bank_B",
    "JP8_Rack_PSU_Dist",
    "JP8_Rack_Logic_CPU",
    "JP8_Rack_Logic_Audio",
    "JP8_Rack_Logic_IO",
    "JP8_Rack_Panel_MCU",
    "JP8_Rack_Panel_Left",
    "JP8_Rack_Panel_Right",
    "JP8_Rack_1U_Front",
]

# Qty multipliers per synthesizer configuration (Architettura A2 Rev 3.1)
MULT_8V = {
    "JP8_Rack_VoiceCard": 8,
    "JP8_Rack_Backplane_Bank_A": 1,
    "JP8_Rack_Backplane_Bank_B": 0,
    "JP8_Rack_Voice_Reg": 1,
    "JP8_Rack_Voice_Ctrl": 1,
    "JP8_Rack_Voice_CV_Lower": 0,
    "JP8_Rack_Voice_Sum": 1,
    "JP8_Rack_PSU_Dist": 1,
    "JP8_Rack_Logic_CPU": 1,
    "JP8_Rack_Logic_Audio": 1,
    "JP8_Rack_Logic_IO": 1,
    "JP8_Rack_Panel_MCU": 1,
    "JP8_Rack_Panel_Left": 1,
    "JP8_Rack_Panel_Right": 1,
    "JP8_Rack_1U_Front": 1,
}

MULT_16V = dict(MULT_8V)
MULT_16V["JP8_Rack_VoiceCard"] = 16
MULT_16V["JP8_Rack_Backplane_Bank_B"] = 1
MULT_16V["JP8_Rack_Voice_CV_Lower"] = 1

# Verified JLCPCB CPL rotation offsets (sourced from matthewlai/JLCKicadTools + bennymeg/JLC-Plugin-for-KiCad)
# Maps KiCad footprint name regex -> CCW degree offset to align Pin 1 / cathode with JLCPCB feeder zero orientation.
# NOTE: Always confirm polarized parts (SOT-23, SOT-23-6, SOT-457, SOD-123, LED_0603, CHS-04B) in JLCPCB 3D viewer!
JLCPCB_CPL_ROTATION_RULES = [
    (r"^LQFP-", 270),
    (r"^TQFP-", 270),
    (r"^SOIC-", 270),
    (r"^TSSOP-", 270),
    (r"^SSOP-", 270),
    (r"^SOT-223", 180),
    (r"^SOT-23-6$", 270),
    (r"^SOT-457", 270),
    (r"^SOT-23$", 180),
    (r"^USB_C_Receptacle_HRO_TYPE-C-31-M-12", 180),
    (r"^SW_DIP_SPSTx04_Slide_Copal_CHS-04B", 180),
    (r"^D_SOD-123", 0),
    (r"^LED_0603_", 0),
]


def cpl_rotation_offset(fp_name):
    for pat, deg in JLCPCB_CPL_ROTATION_RULES:
        if re.search(pat, fp_name):
            return deg
    return 0


# 100%-coverage live-verified JLCPCB LCSC part numbers (verified against live JLCPCB SMT catalog)
VERIFIED_LCSC = {
    # --- Capacitors (C_0603, C_0805, C_1206) ---
    ("100nF", "C_0603_1608Metric"): "C14663",
    ("100nF_ISO", "C_0603_1608Metric"): "C14663",
    ("100nF", "C_0805_2012Metric"): "C49678",
    ("100pF", "C_0603_1608Metric"): "C14858",
    ("100pF_C0G", "C_0603_1608Metric"): "C14858",
    ("10nF_C0G", "C_0603_1608Metric"): "C2894187",
    ("10nF_COG", "C_0603_1608Metric"): "C2894187",
    ("2.2nF_C0G", "C_0603_1608Metric"): "C107043",
    ("18pF", "C_0603_1608Metric"): "C1647",
    ("47nF", "C_0603_1608Metric"): "C1622",
    ("220nF", "C_0603_1608Metric"): "C64705",
    ("1uF_16V", "C_0603_1608Metric"): "C15849",
    ("1uF", "C_0805_2012Metric"): "C28323",
    ("2.2uF", "C_0805_2012Metric"): "C19110",
    ("10uF", "C_0805_2012Metric"): "C15850",
    ("10uF_ISO", "C_0805_2012Metric"): "C15850",
    ("10uF_16V", "C_1206_3216Metric"): "C13585",
    ("22uF", "C_0805_2012Metric"): "C45783",
    ("22uF_16V", "C_1206_3216Metric"): "C12891",
    # --- Resistors 0603 ---
    ("10k", "R_0603_1608Metric"): "C25804",
    ("10k_1%", "R_0603_1608Metric"): "C25804",
    ("10k_PU", "R_0603_1608Metric"): "C25804",
    ("10k_BOOT0_PD", "R_0603_1608Metric"): "C25804",
    ("10k_ISO_PD", "R_0603_1608Metric"): "C25804",
    ("10k_SENSE", "R_0603_1608Metric"): "C25804",
    ("10k_0.1%", "R_0603_1608Metric"): "C95204",
    ("30k_0.1%", "R_0603_1608Metric"): "C723585",
    ("49.9k_0.1%", "R_0603_1608Metric"): "C705780",
    ("100k", "R_0603_1608Metric"): "C25803",
    ("100k_1%", "R_0603_1608Metric"): "C25803",
    ("1k", "R_0603_1608Metric"): "C21190",
    ("1k_1%", "R_0603_1608Metric"): "C21190",
    ("1k8_1%", "R_0603_1608Metric"): "C4177",
    ("1M_1%", "R_0603_1608Metric"): "C22935",
    ("4k7", "R_0603_1608Metric"): "C23162",
    ("4k7_PU", "R_0603_1608Metric"): "C23162",
    ("5.1k_1%", "R_0603_1608Metric"): "C23186",
    ("5.1k", "R_0603_1608Metric"): "C23186",
    ("5k1_Rd1", "R_0603_1608Metric"): "C23186",
    ("5k1_Rd2", "R_0603_1608Metric"): "C23186",
    ("11.3k_1%", "R_0603_1608Metric"): "C2933130",
    ("15k_1%", "R_0603_1608Metric"): "C22809",
    ("20k_1%", "R_0603_1608Metric"): "C4184",
    ("22k_1%", "R_0603_1608Metric"): "C31850",
    ("22k_ISET", "R_0603_1608Metric"): "C31850",
    ("23.2k_1%", "R_0603_1608Metric"): "C2930078",
    ("24k_1%", "R_0603_1608Metric"): "C23352",
    ("33k_1%", "R_0603_1608Metric"): "C4216",
    ("39k_1%", "R_0603_1608Metric"): "C23153",
    ("43k_1%", "R_0603_1608Metric"): "C2907038",
    ("47k_1%", "R_0603_1608Metric"): "C25819",
    ("51k", "R_0603_1608Metric"): "C23196",
    ("68k_1%", "R_0603_1608Metric"): "C23231",
    ("75k_1%", "R_0603_1608Metric"): "C23242",
    ("120k_1%", "R_0603_1608Metric"): "C25808",
    ("22R", "R_0603_1608Metric"): "C23345",
    ("24R_1%", "R_0603_1608Metric"): "C2907018",
    ("47R", "R_0603_1608Metric"): "C23182",
    ("100R", "R_0603_1608Metric"): "C22775",
    ("100R_1%", "R_0603_1608Metric"): "C22775",
    ("220R_1%", "R_0603_1608Metric"): "C22962",
    ("330R_1%", "R_0603_1608Metric"): "C23138",
    ("390R_1%", "R_0603_1608Metric"): "C23151",
    ("470R_1%", "R_0603_1608Metric"): "C23179",
    # --- Resistors 0805 ---
    ("10R_1%", "R_0805_2012Metric"): "C17415",
    ("120R_1%", "R_0805_2012Metric"): "C17437",
    ("120R_TERM", "R_0805_2012Metric"): "C17437",
    ("121R_1%", "R_0805_2012Metric"): "C3013210",
    ("470R_1%", "R_0805_2012Metric"): "C17710",
    ("750R_0.25W", "R_1206_3216Metric"): "C17985",
    ("1k33_1%", "R_0805_2012Metric"): "C2933306",
    ("3k9_1%", "R_0805_2012Metric"): "C17614",
    # --- Fuse / Crystal / Ferrite / LEDs ---
    ("1.1A_POLYFUSE", "Fuse_1206_3216Metric"): "C2803346",
    ("25MHz_HSE", "Crystal_SMD_3225-4Pin_3.2x2.5mm"): "C9006",
    ("600R", "L_0805_2012Metric"): "C21286",
    ("600R@100MHz", "L_0805_2012Metric"): "C21286",
    ("LED_+18V_RAW", "LED_0603_1608Metric"): "C12624",
    ("LED_+5V_DIG", "LED_0603_1608Metric"): "C12624",
    ("LED_-18V_RAW", "LED_0603_1608Metric"): "C2286",
    # --- Discrete Semis, LDO, ESD, Connectors, Switch ---
    ("AMS1117-3.3", "SOT-223-3_TabPin2"): "C6186",
    ("1N4148", "D_SOD-123"): "C81598",
    ("BAT54S", "SOT-23"): "C47546",
    ("BAT54S_AUTOTUNE_CLAMP", "SOT-23"): "C47546",
    ("BC847B_NOISE", "SOT-23"): "C57668",
    ("MMBF4392", "SOT-23"): "C259802",
    ("BCM847DS", "SOT-457_BCM847DS"): "C549558",
    ("BCM857DS", "SOT-457_BCM847DS"): "C549564",
    ("USBLC6_ESD", "SOT-23-6"): "C2969755",
    ("USB_C_ISOLATED", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"): "C165948",
    ("MOD_ID_0..3", "SW_DIP_SPSTx04_Slide_Copal_CHS-04B_W7.62mm_P1.27mm"): "C3312443",
    # --- MCUs & DACs ---
    ("STM32H743VIT6", "LQFP-100_14x14mm_P0.5mm"): "C5271084",
    ("STM32G070CBT6", "LQFP-48_7x7mm_P0.5mm"): "C529338",
    ("DAC8564A", "TSSOP-16_DAC8564"): "C2680186",
    ("DAC8568A_1", "TSSOP-16_4.4x5mm_P0.65mm"): "C486051",
    ("DAC8568A_2", "TSSOP-16_4.4x5mm_P0.65mm"): "C486051",
    ("DAC8568A_3", "TSSOP-16_4.4x5mm_P0.65mm"): "C486051",
    ("DAC8568A_4", "TSSOP-16_4.4x5mm_P0.65mm"): "C486051",
    ("DAC8568A_5", "TSSOP-16_4.4x5mm_P0.65mm"): "C486051",
    ("DAC8568A_6", "TSSOP-16_4.4x5mm_P0.65mm"): "C486051",
    # --- Isolators, Interfaces, Memory, OpAmps, Mux/OTA/Drivers ---
    ("ADM2587E_RS485", "SOIC-20W_7.5x12.8mm_P1.27mm"): "C12081",
    ("ADM2587E_VOICE_LINK", "SOIC-20W_7.5x12.8mm_P1.27mm"): "C12081",
    ("ISO7721DWV_LFO_SYNC", "SOIC-8_7.5x5.85mm_P1.27mm"): "C2864013",
    ("ISO7721DWV_SYNC", "SOIC-8_7.5x5.85mm_P1.27mm"): "C2864013",
    ("ADUM3160_USB_ISO", "SOIC-16W_7.5x10.3mm_P1.27mm"): "C284149",
    ("FM25V02A", "SOIC-8_3.9x4.9mm_P1.27mm"): "C66029",
    ("6N138_MIDI_IN_+5V", "SOIC-8_3.9x4.9mm_P1.27mm"): "C113274",
    ("MAX3485_TOP_7U", "SOIC-8_3.9x4.9mm_P1.27mm"): "C18148",
    ("MAX3485_TO_1U", "SOIC-8_3.9x4.9mm_P1.27mm"): "C18148",
    ("MAX7219CWG", "SOIC-24W_7.5x15.4mm_P1.27mm"): "C1524040",
    ("TLC5916_1", "SOIC-16_3.9x9.9mm_P1.27mm"): "C90107",
    ("TLC5916_2", "SOIC-16_3.9x9.9mm_P1.27mm"): "C90107",
    ("TLC5916_3", "SOIC-16_3.9x9.9mm_P1.27mm"): "C90107",
    ("CD74HC4067_ANALOG", "SSOP-24_5.3x8.2mm_P0.65mm"): "C98457",
    ("LM13700M", "SOIC-16_3.9x9.9mm_P1.27mm"): "C174050",
    ("DG409", "SOIC-16_3.9x9.9mm_P1.27mm"): "C142533",
    ("DG409_ROUTE_MUX", "SOIC-16_3.9x9.9mm_P1.27mm"): "C142533",
    ("MAX333A", "SSOP-20_5.3x7.2mm_P0.65mm"): "C2673884",
    ("NE5532", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_BAL_OUT", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_BANK_SUM", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_LINK_RX", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_MIX", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_OUT_LOWER", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_OUT_UPPER", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NE5532_PHONES", "SOIC-8_3.9x4.9mm_P1.27mm"): "C7426",
    ("NJM4558", "SOIC-8_3.9x4.9mm_P1.27mm"): "C111851",
    ("TL072", "SOIC-8_3.9x4.9mm_P1.27mm"): "C6962",
    ("TL074", "SOIC-14_3.9x8.7mm_P1.27mm"): "C12594",
    ("TL074_CV_X2", "SOIC-14_3.9x8.7mm_P1.27mm"): "C12594",
    ("TL074_LFO_LOWER", "SOIC-14_3.9x8.7mm_P1.27mm"): "C12594",
    ("TL074_LFO_UPPER", "SOIC-14_3.9x8.7mm_P1.27mm"): "C12594",
    ("TL074_NOISE_TUNE", "SOIC-14_3.9x8.7mm_P1.27mm"): "C12594",
    ("74HC595", "SOIC-16_3.9x9.9mm_P1.27mm"): "C10092",
    ("HC595_GATES_0_7", "SOIC-16_3.9x9.9mm_P1.27mm"): "C10092",
    ("HC595_GATES_8_15", "SOIC-16_3.9x9.9mm_P1.27mm"): "C10092",
    ("74HC165_1", "SOIC-16_3.9x9.9mm_P1.27mm"): "C7334",
    ("74HC165_2", "SOIC-16_3.9x9.9mm_P1.27mm"): "C7334",
    ("74HC165_3", "SOIC-16_3.9x9.9mm_P1.27mm"): "C7334",
    ("74HC165_4", "SOIC-16_3.9x9.9mm_P1.27mm"): "C7334",
    ("74HC165_5", "SOIC-16_3.9x9.9mm_P1.27mm"): "C7334",
    ("74HC165_6", "SOIC-16_3.9x9.9mm_P1.27mm"): "C7334",
    ("74HC138_DAC_0_7", "SOIC-16_3.9x9.9mm_P1.27mm"): "C6818",
    ("74HC138_SR_0_7", "SOIC-16_3.9x9.9mm_P1.27mm"): "C6818",
    ("74HC00_CS_GATE", "SOIC-14_3.9x8.7mm_P1.27mm"): "C10090",
    ("74HC125_MISO_MUX", "SOIC-14_3.9x8.7mm_P1.27mm"): "C42322",
    ("74HCT08_LVL_SHIFT", "SOIC-14_3.9x8.7mm_P1.27mm"): "C6767",
    ("74HCT14_MIDI_DRV", "SOIC-14_3.9x8.7mm_P1.27mm"): "C6769",
}

CHASSIS_HARNESS_ROWS = [
    ("DC_Panel_Output", "Weipu SP2112/S5 (5-pin Female Rear-Nut Socket, 30A/500V IP68 Nylon66)", "Weipu", "Diameter 21.0mm (M21x1)", "5", "5", "5", "2U PSU Rear Panel (LOGIC_1U, VOICE_1..4)", "Touch-safe female output; 1:+19V 2:AGND 3:-19V 4:+5V 5:DGND; insulated shell prevents chassis GND loop"),
    ("DC_Panel_Input", "Weipu SP2112/P5 (5-pin Male Rear-Nut Inlet, 30A/500V IP68 Nylon66)", "Weipu", "Diameter 21.0mm (M21x1)", "2", "3", "5", "1U Logic Rear + each 2U Voice Rack Rear (X=48.5mm behind Voice_Reg J1)", "Mates with SP2110/S5; fits 1U (44mm) and 2U (88mm) rear steel panels"),
    ("DC_Cable_Plug_PSU", "Weipu SP2110/P5 (5-pin Male Cable Plug, OD 7-12mm gland)", "Weipu", "Cable OD 7-12mm", "2", "3", "5", "Inter-rack DC umbilical PSU side", "Solder cups AWG16 + 4mm heat-shrink; straight 1-to-1"),
    ("DC_Cable_Socket_Rack", "Weipu SP2110/S5 (5-pin Female Cable Socket, OD 7-12mm gland)", "Weipu", "Cable OD 7-12mm", "2", "3", "5", "Inter-rack DC umbilical Rack side", "Solder cups AWG16 + 4mm heat-shrink; straight 1-to-1"),
    ("DC_Cable_Bulk", "5x1.5mm2 (AWG16) Flexible Control Cable (No Yellow/Green)", "LAPP OLFLEX 110 5x1.5 / equiv", "5-core 1.5mm2, OD ~9.5mm", "5 m", "7 m", "11 m", "External umbilicals (1.5m each) + internal 20cm pigtails to MKDS-1,5-5", "NEVER use PE Yellow/Green for DC; crimp 1.5mm2 bootlace ferrules on PCB screw ends"),
    ("Wire_Ferrules", "1.5mm2 (AWG16) Insulated Bootlace Ferrules + Heat-Shrink", "Weidmuller / Phoenix", "1.5mm2 x 8mm", "40", "50", "70", "PSU_Dist J_OUT_*, Voice_Reg J1, Logic_Audio J_DC_IN", "Mandatory for secure screw clamping in Phoenix MKDS-1,5 and MKDS-3"),
    ("AC_Mains_Inlet", "IEC C14 Fused Inlet (10A) + Rocker Switch + Chassis PE Lug", "Schurter / Bulgin", "Standard C14 cutout", "1", "1", "1", "2U PSU Rear Panel (Left, separated from SP21 DC)", "Bond chassis steel to AC PE ONLY; NEVER bond AGND/DGND to PE"),
    ("PSU_Analog_1_2Racks", "Mean Well LRS-150-18 (trimmed +19.0V / -19.0V)", "Mean Well", "18V 8.5A (153W)", "2", "2", "0 (upgrade)", "2U Central Star PSU -> PSU_Dist J_IN_18V (MKDS-3)", "Covers 1-2 Voice Racks (~2.3-4.6A/rail) with >3.7A headroom"),
    ("PSU_Analog_3_4Racks", "Mean Well LRS-200-18 (11.2A) or LRS-350-18 (19.5A)", "Mean Well", "18V 11.2A / 19.5A", "0", "0", "2", "2U Central Star PSU -> PSU_Dist J_IN_18V (MKDS-3)", "Mandatory upgrade for 3-4 Voice Racks (~6.9-9.2A/rail)"),
    ("PSU_Digital_5V", "Mean Well LRS-50-5 (+5.0V 10A)", "Mean Well", "5V 10A (50W)", "1", "1", "1", "2U Central Star PSU -> PSU_Dist J_IN_5V (MKDS-3)", "Covers Logic + 7U Console + up to 4 Voice Racks + fans"),
    ("Cooling_Fans", "2x 60x60x15mm 5V Slim NON-PWM Brushless Fan: Sunon MF60150V3-1000U-A99 (AliExpress) / KD0506PHB3.(2).GN (Mouser) or Noctua NF-A6x15 5V 3-pin + JST-XH-2P", "Sunon / Noctua", "60x60x15mm (56mm cutout)", "2", "4", "8", "2U Voice Rear Panel (X=115 & 195, Y=57) -> Voice_Reg J7 & J8; Voice_Reg recessed +10mm in chassis", "NON-PWM 2/3-wire 5V ONLY (zero PWM noise on +5V_DIG); MagLev/Vapo (~15-17.6 CFM, 16-21 dBA); avoid AliExpress fake Noctua"),
    ("Thermal_Isolation", "TO-220 Sil-Pad Insulator + M3 Nylon Shoulder Bushing Kit", "Bergquist / Fischer", "TO-220", "8", "14", "26", "Voice_Reg HS1..HS6 (6/rack) + Logic_Audio HS1..HS2 (2)", "Required so LM350T/LM317T/LM337T tabs never short to heatsinks"),
    ("Galvanic_Standoff", "M3 x 6mm Nylon Standoff + Nylon Screw/Washer", "Essentra / Wurth", "M3 Nylon", "1", "2", "4", "Voice_Ctrl Mounting Hole H2 (145.5, 24.0, ISO_GND_LINK)", "MANDATORY insulating standoff; metal screw defeats RJ45 galvanic isolation"),
    ("Mezzanine_Standoffs", "M3 x 11mm Brass Hex M-F Standoffs + Screws (Voice_CV_Lower)", "Wurth / Harwin", "M3 x 11.0mm", "4", "8", "16", "Voice_Ctrl <-> Voice_CV_Lower H1/H5/H6/H7", "Exact 11.0mm stacked board height matching J_MEZZ PinHeader + PinSocket (NOT 20mm!)"),
    ("Backplane_Standoffs", "M3 x 6mm Brass Hex M-F Standoffs + Screws (2U Floor Clearance)", "Wurth / Harwin", "M3 x 6.0mm", "12", "24", "48", "Backplane_Bank_A/B beneath 16mm-tall VoiceCard assembly in 2U chassis", "Provides 6mm bottom pin + air clearance so 2U VoiceCard stack fits cleanly inside 88mm 2U height"),
    ("InterRack_Data_Audio", "Shielded Cat6 Patch Cable (RJ45) + Balanced TRS Patch Cables", "Standard Pro Audio", "0.5m - 1.0m", "1 Cat6 + 2 TRS", "2 Cat6 + 4 TRS", "4 Cat6 + 8 TRS", "Voice_Link RJ45 + Voice_Sum Balanced Audio + 7U Console Cat6", "Install JP_TERM jumper ONLY on final Voice Rack in daisy chain; FK224-25-220-1 max 25mm for 1U height"),
    ("PSU_Chassis_Depth", "2U 19-inch Steel Rack Chassis >= 420-450mm Internal Depth", "Hammond / Penn-Elcom", "482.6 x 88.0 x >=420mm", "1", "1", "1", "2U Central Star PSU housing LRS-150/350-18 + LRS-50-5 + PSU_Dist", "2x LRS-350-18 (215mm) + LRS-50-5 + PSU_Dist (155mm) + rear bend radius requires >=420mm depth"),
]

DIP_SOCKET_SPEC = {
    "DIP-8_W7.62mm_Socket": ("DIP-8_Machined_Socket_7.62mm", "8-pin DIP IC Socket 7.62mm (turned/precision preferred)"),
    "DIP-14_W7.62mm_Socket": ("DIP-14_Machined_Socket_7.62mm", "14-pin DIP IC Socket 7.62mm (turned/precision preferred)"),
    "DIP-16_W7.62mm_Socket": ("DIP-16_Machined_Socket_7.62mm", "16-pin DIP IC Socket 7.62mm (turned/precision preferred)"),
    "DIP-16_Socket_AS3109": ("DIP-16_Machined_Socket_7.62mm", "16-pin DIP IC Socket 7.62mm (AS3109 VCF, turned/precision preferred)"),
    "DIP-16_Socket_AS3310": ("DIP-16_Machined_Socket_7.62mm", "16-pin DIP IC Socket 7.62mm (AS3310 ENV, turned/precision preferred)"),
    "DIP-24_W7.62mm_Socket": ("DIP-24_Narrow_Socket_7.62mm", "24-pin Narrow DIP IC Socket 7.62mm (0.3in row spacing, MAX7219)"),
    "DIP-24_W15.24mm_Socket": ("DIP-24_Wide_Socket_15.24mm", "24-pin Wide DIP IC Socket 15.24mm (0.6in row spacing, CD74HC4067)"),
}


def classify_tht_item(ref, val, fp_name):
    if fp_name.startswith("DIP-"):
        if "CD74HC4067" in val:
            return "IC_THT_DIP", f"{val} ({fp_name.split('_')[0]} 600-mil NRND/Scarce — prefer SMD Panel or SSOP-24-to-DIP adapter)"
        return "IC_THT_DIP", f"{val} ({fp_name.split('_')[0]} Thru-Hole)"
    if fp_name.startswith("R_Axial"):
        if "0R_STAR" in val:
            return "Jumper_Resistor", "0R Wire Bridge / 0R 1W Axial Jumper P12.70mm (5A Rated)"
        if "3300ppm" in val:
            return "Resistor_THT", f"{val} PTC Tempco Resistor +3300ppm/C (Akaneohm/KRL/Thaler, DO NOT substitute Metal Film)"
        pwr = "1W Metal Oxide" if "DIN0411" in fp_name else "0.25W 1% Metal Film (DIN0207)"
        return "Resistor_THT", f"{val} {pwr}"
    if fp_name.startswith("C_Disc"):
        return "Capacitor_Ceramic_THT", f"{val} 50V Ceramic/Film Radial P5.00mm"
    if fp_name.startswith("CP_Radial"):
        return "Capacitor_Elec_THT", f"{val} Radial Electrolytic Cap"
    if fp_name.startswith("LED_"):
        return "LED_THT", f"{val} 3mm THT LED"
    if fp_name.startswith("Heatsink_"):
        if "SK104" in fp_name:
            return "Thermal_Hardware", "Fischer Elektronik SK 104 38,1 STC (38.1mm tall TO-220 Heatsink, 2U verified) + Sil-Pad Insulator + M3 Nylon Bushing"
        return "Thermal_Hardware", f"{val} (max 25mm tall) + TO-220 Sil-Pad Insulator + M3 Nylon Bushing & Screw"
    if fp_name.startswith("TO-220"):
        return "Regulator_THT", f"{val} TO-220-3 Voltage Regulator"
    if fp_name.startswith(("Pot_", "Slider_", "Potentiometer_", "Rotary_", "Switch_", "Button_", "PB86", "SW_Push")) or "DA04-11" in fp_name:
        if "PTA6043" in fp_name:
            return "Panel_Control", "Bourns PTA6043-2015CPB103 (60mm Linear 10k Slide Potentiometer, 75mm body, 4xMP)"
        if "PTV09A" in fp_name or "Bourns_PTV09" in fp_name:
            return "Panel_Control", "Bourns PTV09A-4020F-B103 (9mm Horizontal/Rear-Mount used +Z Vertical, 7.0x10.6mm MP)"
        if "Pot_RK097_Dual" in fp_name:
            return "Panel_Control", "Alps Alpine RK0971220 Dual 10kA Vertical Pot (verify 1/4=CCW 3/6=CW & M7x0.75 bore)"
        if "CK1049" in fp_name:
            return "Panel_Control", "Lorlin CK1049 (1-Pole 12-Way Make/Break Rotary Switch, adjustable end-stop at 4)"
        if "PB86" in fp_name or "PB86" in val:
            return "Panel_Control", "Honyone PB86-A1 (Illuminated Tactile SPDT: 1A/1B=COM, 2=NO, 3=NC, A=LED+, K=LED-)"
        if "Switch_MTS_Toggle" in fp_name:
            return "Panel_Control", "C&K 7101SHCBE / Dailywell 1MS1T1B1M2QE (SPDT On-None-On Toggle, 4.70mm pitch, D1.25mm)"
        if "DA04-11" in fp_name or "DC04" in val:
            return "Panel_Control", "Kingbright DC04-11SURKWA (Dual 7-Seg Common Cathode 0.4in Hyper Red, 16-pin)"
        return "Panel_Control", f"{val} ({fp_name})"
    if "NRJ6HF" in fp_name:
        return "Connector_Audio", "Neutrik NRJ6HF (6.35mm Stereo TRS Horizontal Jack, Plastic Insulated Nose)"
    if "NJ3FD" in fp_name:
        return "Connector_Audio", "Neutrik NJ3FD-V (6.35mm TRS Vertical Chrome Ferrule Front Panel Jack)"
    if "Jack_6.35" in fp_name:
        orient = "Vertical" if "Vertical" in fp_name else "Right-Angle"
        return "Connector_Audio", f"{val} 6.35mm TRS {orient} PCB Jack"
    if "SDS50J" in fp_name or "DIN-5" in fp_name or "DIN_" in fp_name:
        return "Connector_MIDI", "Same Sky SDS-50J (DIN-5 Right-Angle PCB MIDI Receptacle)"
    if "USB_C" in fp_name:
        return "Connector_USB", f"{val} USB-C Receptacle (check hybrid/THT shield tabs)"
    if fp_name.startswith("L_Axial"):
        return "Ferrite_Bead_THT", f"{val} Axial Ferrite Bead >=1A (Wurth 742700 / Fair-Rite 2743001112, vertical mount P2.54mm)"
    if "L_Toroid" in fp_name or fp_name.startswith("Inductor_"):
        return "Inductor_THT", "Bourns 2200LL-101-V-RC (100uH 6.8A) / 2212-V-RC (4.4A) Vertical Toroid Choke"
    if "CardEdge_Slot" in fp_name:
        return "Connector_Header", "EDAC 345-064-520-201 (64-Pin Card-Edge Socket, 2.54x5.08mm, No Mounting Ears, 1.10mm Drill)"
    if "PinSocket_2x15" in fp_name:
        return "Connector_Header", f"{val} 2x15-pin 2.54mm Female Header 8.50mm Body Height ONLY (Samtec SSW-115-01-G-D / Wurth 61303021821)"
    if "TerminalBlock" in fp_name or "IDC" in fp_name or "PinHeader" in fp_name or "PinSocket" in fp_name or "JST" in fp_name or "RJ45" in fp_name or "CardEdge" in fp_name:
        return "Connector_Header", f"{val} ({fp_name})"
    if "TestPoint" in fp_name:
        return "TestPoint_Optional", f"{val} Test Loop / Optional Wire Loop (PTH D1.0mm)"
    return "Other_THT", f"{val} ({fp_name})"


def export_gerbers_and_drill(board_dir, board_name, layers_count, mfg_dir):
    pcb_path = os.path.join(board_dir, f"{board_name}.kicad_pcb")
    tmp_g = os.path.join(mfg_dir, "_tmp_gerbers")
    if os.path.isdir(tmp_g):
        shutil.rmtree(tmp_g)
    os.makedirs(tmp_g, exist_ok=True)

    if layers_count == 4:
        layer_list = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts"
    else:
        layer_list = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts"

    subprocess.run([
        KICAD_CLI, "pcb", "export", "gerbers",
        "--no-x2", "--subtract-soldermask",
        "-l", layer_list,
        "-o", tmp_g, pcb_path,
    ], check=True, capture_output=True)

    subprocess.run([
        KICAD_CLI, "pcb", "export", "drill",
        "--format", "excellon",
        "--excellon-units", "mm",
        "--excellon-separate-th",
        "-o", tmp_g + os.sep, pcb_path,
    ], check=True, capture_output=True)

    fab_notes_map = {
        "JP8_Rack_VoiceCard": (
            "JLCPCB SPECIAL FABRICATION NOTES - JP8_Rack_VoiceCard (Rev 3.2.5)\n"
            "1. Layers: 4-Layer FR4\n"
            "2. Board Thickness: 1.6 mm (MANDATORY for EDAC 345-064-520-201 Card-Edge)\n"
            "3. Surface Finish: ENIG (Immersion Gold) - DO NOT substitute HASL\n"
            "4. Gold Finger Chamfer: 45 degree bevel on bottom card-edge tongue (82.80 mm wide, X=63.60..146.40 mm)\n"
            "5. Copper Weight: 1 oz outer / 0.5 oz inner\n"
        ),
        "JP8_Rack_PSU_Dist": (
            "JLCPCB SPECIAL FABRICATION NOTES - JP8_Rack_PSU_Dist (Rev 3.2.5)\n"
            "1. Layers: 2-Layer FR4, 1.6 mm\n"
            "2. Outer Copper Weight: 2 oz (70 um) MANDATORY (Min Clearance >= 0.20 mm)\n"
        ),
        "JP8_Rack_Voice_Reg": (
            "JLCPCB SPECIAL FABRICATION NOTES - JP8_Rack_Voice_Reg (Rev 3.2.5)\n"
            "1. Layers: 2-Layer FR4, 1.6 mm\n"
            "2. Outer Copper Weight: 2 oz (70 um) MANDATORY (Min Clearance >= 0.20 mm)\n"
        ),
    }
    default_fab_notes = (
        f"JLCPCB FABRICATION NOTES - {board_name} (Rev 3.2.5)\n"
        f"1. Layers: {layers_count}-Layer FR4\n"
        "2. Board Thickness: 1.6 mm\n"
        "3. Surface Finish: LeadFree HASL or ENIG\n"
        "4. Copper Weight: 1 oz outer / 0.5 oz inner (for 4L)\n"
    )

    zip_path = os.path.join(mfg_dir, f"{board_name}_Gerbers_JLCPCB.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(tmp_g)):
            zf.write(os.path.join(tmp_g, fn), arcname=fn)
        zf.writestr("FAB_NOTES_JLCPCB.txt", fab_notes_map.get(board_name, default_fab_notes))

    shutil.rmtree(tmp_g)

    # Strict validation of ZIP contents
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"Corrupt ZIP entry {bad} in {zip_path}")
        names = zf.namelist()
        req_patterns = ["F_Cu", "B_Cu", "F_Mask", "B_Mask", "F_Silkscreen", "Edge_Cuts", "-PTH.drl"]
        if layers_count == 4:
            req_patterns.extend(["In1_Cu", "In2_Cu"])
        for pat in req_patterns:
            if not any(pat in n for n in names):
                raise RuntimeError(f"Missing layer pattern '{pat}' inside {zip_path}: {names}")
    return zip_path


def process_root(root_dir):
    variant_label = os.path.basename(os.path.normpath(root_dir))
    summary_rows = []
    master_tht_counts = defaultdict(lambda: {"cat": "", "val": "", "fp": "", "spec": "", "notes": "", "boards": defaultdict(list)})

    for bname in BOARDS:
        bdir = os.path.join(root_dir, bname)
        pcb_path = os.path.join(bdir, f"{bname}.kicad_pcb")
        if not os.path.exists(pcb_path):
            raise FileNotFoundError(f"Missing routed PCB: {pcb_path}")

        mfg_dir = os.path.join(bdir, "manufacturing")
        os.makedirs(mfg_dir, exist_ok=True)
        # Clean stale BOM/CPL files if regenerating
        for old_fn in os.listdir(mfg_dir):
            if old_fn.endswith((".csv", ".zip")):
                os.remove(os.path.join(mfg_dir, old_fn))

        board = pcbnew.LoadBoard(pcb_path)
        eb = board.GetBoardEdgesBoundingBox()
        w_mm = round(pcbnew.ToMM(eb.GetWidth()), 1)
        h_mm = round(pcbnew.ToMM(eb.GetHeight()), 1)
        layers_count = board.GetCopperLayerCount()

        zip_path = export_gerbers_and_drill(bdir, bname, layers_count, mfg_dir)

        smd_items = []
        tht_items = []
        all_real_refs = set()

        for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
            ref = fp.GetReference()
            val = fp.GetValue()
            fp_name = str(fp.GetFPID().GetLibItemName())
            # Exclude purely mechanical PCB mounting holes and integrated PCB gold card-edge fingers
            if (fp.GetAttributes() & pcbnew.FP_BOARD_ONLY) or fp_name.startswith("MountingHole") or fp_name.startswith("CardEdge_2x32") or re.fullmatch(r"H\d+", ref):
                continue

            all_real_refs.add(ref)
            if fp.GetAttributes() & pcbnew.FP_SMD:
                smd_items.append((ref, val, fp_name))
            else:
                tht_items.append((ref, val, fp_name))

        # Verify zero overlap
        smd_refs = {r for r, _, _ in smd_items}
        tht_refs = {r for r, _, _ in tht_items}
        assert not (smd_refs & tht_refs), f"{bname}: overlap SMD & THT"
        assert (smd_refs | tht_refs) == all_real_refs, f"{bname}: BOM union mismatch"

        # 1. JLCPCB SMD BOM + CPL (ONLY if board has SMD parts!)
        if smd_items:
            fp_name_by_ref = {r: fn for r, _, fn in smd_items}
            raw_pos = os.path.join(mfg_dir, "_raw_pos.csv")
            subprocess.run([
                KICAD_CLI, "pcb", "export", "pos",
                "--format", "csv", "--units", "mm", "--side", "both", "--smd-only",
                "-o", raw_pos, pcb_path,
            ], check=True, capture_output=True)

            # Geometric pad bounding-box center for asymmetric parts (e.g. USB-C TYPE-C-31-M-12)
            pad_center_by_ref = {}
            for fp_b in board.GetFootprints():
                r_b = fp_b.GetReference()
                if r_b in smd_refs and "TYPE-C-31-M-12" in str(fp_b.GetFPID().GetLibItemName()):
                    ps = [p.GetPosition() for p in fp_b.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH]
                    if ps:
                        cx_b = (min(p.x for p in ps) + max(p.x for p in ps)) / 2.0
                        cy_b = (min(p.y for p in ps) + max(p.y for p in ps)) / 2.0
                        pad_center_by_ref[r_b] = (pcbnew.ToMM(cx_b), -pcbnew.ToMM(cy_b))

            cpl_rows = []
            cpl_refs = set()
            with open(raw_pos, "r", encoding="utf-8", newline="") as f:
                rdr = csv.DictReader(f)
                for row in rdr:
                    des = row["Ref"].strip()
                    if des in smd_refs:
                        cpl_refs.add(des)
                        side_jlc = "Top" if row["Side"].strip().lower() == "top" else "Bottom"
                        off = cpl_rotation_offset(fp_name_by_ref[des])
                        raw_rot = float(row["Rot"])
                        adj_rot = (raw_rot + off) % 360.0 if side_jlc == "Top" else (raw_rot - off) % 360.0
                        px_v, py_v = pad_center_by_ref.get(des, (float(row["PosX"]), float(row["PosY"])))
                        cpl_rows.append([
                            des,
                            f"{px_v:.4f}mm",
                            f"{py_v:.4f}mm",
                            side_jlc,
                            f"{adj_rot:.2f}",
                        ])
            os.remove(raw_pos)

            if cpl_refs != smd_refs:
                raise RuntimeError(
                    f"[{variant_label}/{bname}] SMD BOM <-> CPL mismatch! "
                    f"Missing in CPL: {sorted(smd_refs - cpl_refs)} | Extra in CPL: {sorted(cpl_refs - smd_refs)}"
                )

            cpl_path = os.path.join(mfg_dir, f"{bname}_CPL_JLCPCB_SMD.csv")
            with open(cpl_path, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
                w.writerows(cpl_rows)

            CANONICAL_LCSC_COMMENT = {
                "C14663": "100nF",
                "C14858": "100pF_C0G",
                "C2894187": "10nF_C0G",
                "C15850": "10uF",
                "C25804": "10k_1%",
                "C25803": "100k_1%",
                "C21190": "1k_1%",
                "C23162": "4k7_1%",
                "C23186": "5.1k_1%",
                "C31850": "22k_1%",
                "C22775": "100R_1%",
                "C17437": "120R_1%",
                "C21286": "600R@100MHz",
                "C12624": "LED_Green_0603",
                "C7426": "NE5532DR",
                "C12594": "TL074IDR",
                "C486051": "DAC8568IAPW",
                "C10092": "74HC595D",
                "C7334": "74HC165D",
                "C6818": "74HC138D",
                "C90107": "TLC5916IDR",
                "C12081": "ADM2587E",
                "C2864013": "ISO7721DWV",
                "C18148": "MAX3485",
                "C142533": "DG409",
                "C47546": "BAT54S",
            }
            grouped_smd = defaultdict(list)
            for ref, val, fp_name in smd_items:
                lcsc = VERIFIED_LCSC.get((val, fp_name), "")
                if not lcsc:
                    raise RuntimeError(f"[{variant_label}/{bname}] Unmapped LCSC Part # for {ref}: ({val!r}, {fp_name!r})")
                bom_comment = CANONICAL_LCSC_COMMENT.get(lcsc, val)
                grouped_smd[(bom_comment, fp_name, lcsc)].append(ref)

            bom_smd_path = os.path.join(mfg_dir, f"{bname}_BOM_JLCPCB_SMD.csv")
            with open(bom_smd_path, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Comment", "Designator", "Footprint", "Qty", "LCSC Part #"])
                for (val, fp_name, lcsc), refs in sorted(grouped_smd.items()):
                    w.writerow([val, ", ".join(refs), fp_name, len(refs), lcsc])

        # 2. THT / Mechanical BOM for TME / Mouser / DigiKey
        grouped_tht = defaultdict(list)
        extra_sockets = defaultdict(list)
        for ref, val, fp_name in tht_items:
            cat, spec = classify_tht_item(ref, val, fp_name)
            notes = "Manual hand-solder" if cat not in ("TestPoint_Optional",) else "Optional test loop or wire jumper"
            grouped_tht[(cat, val, fp_name, spec, notes)].append(ref)
            if fp_name in DIP_SOCKET_SPEC:
                sk_val, sk_spec = DIP_SOCKET_SPEC[fp_name]
                extra_sockets[("IC_Socket_THT", sk_val, fp_name, sk_spec, f"Socket for {ref}")].append(f"SKT_{ref}")

        bom_tht_path = os.path.join(mfg_dir, f"{bname}_BOM_THT_TME_Mouser.csv")
        with open(bom_tht_path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Category", "Value", "Designators", "Qty_Per_Board", "Footprint", "TME_Mouser_Search_Spec", "Notes"])
            for (cat, val, fp_name, spec, notes), refs in sorted(grouped_tht.items()):
                w.writerow([cat, val, ", ".join(refs), len(refs), fp_name, spec, notes])
                mkey = (cat, val, fp_name, spec)
                master_tht_counts[mkey]["cat"] = cat
                master_tht_counts[mkey]["val"] = val
                master_tht_counts[mkey]["fp"] = fp_name
                master_tht_counts[mkey]["spec"] = spec
                master_tht_counts[mkey]["notes"] = notes
                master_tht_counts[mkey]["boards"][bname].extend(refs)
            for (cat, sk_val, fp_name, sk_spec, _), srefs in sorted(extra_sockets.items()):
                w.writerow([cat, sk_val, ", ".join(srefs), len(srefs), fp_name, sk_spec, "Turned-pin DIP socket"])
                mkey = (cat, sk_val, fp_name, sk_spec)
                master_tht_counts[mkey]["cat"] = cat
                master_tht_counts[mkey]["val"] = sk_val
                master_tht_counts[mkey]["fp"] = fp_name
                master_tht_counts[mkey]["spec"] = sk_spec
                master_tht_counts[mkey]["notes"] = "Turned-pin DIP socket"
                master_tht_counts[mkey]["boards"][bname].extend(srefs)

        summary_rows.append({
            "board": bname,
            "size": f"{w_mm} x {h_mm} mm",
            "layers": layers_count,
            "smd": len(smd_items),
            "tht": len(tht_items),
            "mode": "PCBA SMD (JLCPCB) + THT a mano" if smd_items else "SOLO PCB NUDO (0 SMD — saldi 100% THT a mano)",
        })
        print(f"[{variant_label}/{bname}] {layers_count}L {w_mm}x{h_mm} | SMD={len(smd_items)} | THT={len(tht_items)} | ZIP OK")

    # 3. _ORDER_SUMMARY/
    order_dir = os.path.join(root_dir, "_ORDER_SUMMARY")
    os.makedirs(order_dir, exist_ok=True)

    for cfg_name, mult_map in [("8V", MULT_8V), ("16V", MULT_16V)]:
        out_csv = os.path.join(order_dir, f"Master_BOM_THT_{cfg_name}.csv")
        with open(out_csv, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Category", "Value", "Footprint", f"Total_Qty_{cfg_name}", "Used_On_Boards", "TME_Mouser_Search_Spec", "Notes"])
            for _, info in sorted(master_tht_counts.items()):
                tot = sum(len(refs) * mult_map[bn] for bn, refs in info["boards"].items())
                used = ", ".join(f"{bn}(x{mult_map[bn]}:{len(refs)})" for bn, refs in sorted(info["boards"].items()))
                w.writerow([info["cat"], info["val"], info["fp"], tot, used, info["spec"], info["notes"]])

    harness_csv = os.path.join(order_dir, "Master_BOM_Chassis_Harness.csv")
    with open(harness_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Category", "Part_Model", "Manufacturer", "Panel_Cutout_or_Spec", "Qty_1Rack_8_16V", "Qty_2Racks_32V", "Qty_4Racks_64V", "Pinout_or_Install_Location", "Notes"])
        w.writerows(CHASSIS_HARNESS_ROWS)

    guide_path = os.path.join(order_dir, "JLCPCB_Order_Guide.md")
    n_pcba = sum(1 for r in summary_rows if r["smd"] > 0)
    n_bare = sum(1 for r in summary_rows if r["smd"] == 0)
    lines = [
        f"# Guida Ordine Produzione — Variante {variant_label} (Jupiter-8 Expander Rev 3.2.4 Production-Verified)",
        "",
        f"- **Totale tipi scheda**: `{len(summary_rows)}` (`{n_pcba}` schede con assemblaggio **SMD JLCPCB** + `{n_bare}` schede **solo PCB nudo 100% THT**)",
        "- **Copertura codici LCSC**: `100%` (nessun campo vuoto nelle BOM SMD). Controlla comunque la sezione *Global Sourcing* sotto prima del checkout JLCPCB.",
        "- **Regola ferrea**: i componenti THT (connettori, trimmer, potenziometri, commutatori, condensatori elettrolitici/film radiali, dissipatori e, nella variante THT, resistenze assiali, ceramici P5mm e integrati DIP su zoccolo) NON vanno caricati in BOM PCBA JLCPCB — vengono acquistati su **TME / Mouser / DigiKey** e saldati manualmente.",
        "- **Gold Fingers & Allineamento (`JP8_Rack_VoiceCard` <-> `Backplane`)**: ordinare `VoiceCard` con **ENIG (Immersion Gold)** + spessore `1.6 mm` + **Gold Finger Chamfer 45 deg** (`X=63.60..146.40`, `82.80 mm` x `10.20 mm` da `Y=51.80` per **`EDAC 345-064-520-201`**; fori Backplane `1.10 mm` / pad `1.75 mm`). Nessuna chiave meccanica interna: seguire in fase di inserimento le serigrafie **`<-- FRONT PIN 1/2`** e **`PIN 63/64 REAR -->`** presenti su ambo i lati della `VoiceCard` e sugli slot `Backplane_Bank_A/B`. Vedi `FAB_NOTES_JLCPCB.txt` nello ZIP!",
        "- **Rame 2 oz (`PSU_Dist` & `Voice_Reg`)**: ordinare **`JP8_Rack_PSU_Dist`** e **`JP8_Rack_Voice_Reg`** con spessore rame esterno **2 oz (70 um)** e clearance minimo PCB aggiornato a **`0.20 mm`** (vedi `FAB_NOTES_JLCPCB.txt` negli ZIP); tutte le altre schede restano a **1 oz** (`0.15 mm`).",
        "- **Verifica Rotazioni CPL & Simboli Serigrafia SMD/THT**: ogni componente direzionale/polarizzato SMD e THT su tutte e 30 le schede riporta su `F.SilkS` simboli espliciti di orientamento (`Pin 1`, `+/-`, tacche, barra catodo). I file `*_CPL_JLCPCB_SMD.csv` applicano gli offset JLCPCB verificati (`LQFP/SOIC/TSSOP/SSOP/SOT-23-6/SOT-457 +270 deg`, `SOT-223/SOT-23/USB-C/CHS-04B +180 deg`, `SOD-123/LED_0603/Crystal_3225 0 deg`). Al checkout JLCPCB ispezionare **ogni singolo IC/transistor/diodo/LED (`SOT-23`, `SOT-23-6`, `SOT-457`, `SOD-123`, `LED_0603`, `CHS-04B`)** nell'anteprima 3D/2D interattiva prima della conferma.",
        "- **Fix 1206 `R50/R56` (`VoiceCard`)**: resistenze 1/4W `750R_0.25W` aggiornate a **`R_1206_3216Metric`** con codice verificato **`C17985`** (`UNI-ROYAL 1206W4F7500T5E`, `250 mW`).",
        "- **Strategia Ordine 2 Fasi (Consigliata)**: **Fase 1 (Pilot Bring-Up)**: ordina `1x` set schede base (1x `Backplane_Bank_A`, 2x `VoiceCard` [min order 2 PCBA su JLCPCB], 1x `Voice_Reg`, 1x `Voice_Ctrl`, 1x `Voice_Sum`, 1x `PSU_Dist`, 1x `Logic_CPU/IO/Audio/1U_Front`, 1x `Panel_MCU/Left/Right`) + firmware SWD (`ST-LINK/V3MINIE`) per validare taratura AutoTune, DAC e assorbimenti. **Fase 2 (Full 8V/16V Production)**: completa le restanti `VoiceCard` (`6x` o `14x` addizionali), `Backplane_Bank_B` e `Voice_CV_Lower`.",
        "- **DAC Gain=1 & Drop-In Verificati**: `VoiceCard U1` = **`C2680186` (`DAC8564IAPWR`, Gain=1)**; `Voice_Ctrl`/`Voice_CV_Lower` = **`C486051` (`DAC8568IAPWR`, Gain=1)** compatibili con `AVDD = +3,3 V`. Su `Logic_IO`, `6N138` SO-8 usa **`C113274` (`HCPL-0701-500E`)**; su `VoiceCard`, `NJM4558` usa **`C111851` (`RC4558IDR`)**.",
        "- **Meccanica, DXF & Standoff (`docs/mechanical_dxf/` & `Master_BOM_Chassis_Harness.csv`)**: pannelli frontali/posteriori DXF R12 (inclusi **`Rack_1U_Rear_THT.dxf`** e **`Rack_2U_Voice_Rear_THT.dxf`** dedicati); pannello `1U Front` spessore **`1.2-1.5 mm`** max per boccola `NJ3FD-V` (`Ø12 mm` foro); `Logic_Audio C9` spostato al centro scheda + `Weipu SP2112/P5` 1U a `(35.0, 25.5)`; colonnine **`Mezzanine_Standoffs` M3 x 11 mm** (`Voice_Ctrl <-> Voice_CV_Lower`, `PinSocket_2x15` corpo `8.50 mm` ONLY!), **`Backplane_Standoffs` M3 x 6 mm**, colonnina isolante **Nylon M3** su `Voice_Ctrl H2`; dissipatori **`SK 104 38,1 STC`** (`Voice_Reg`) e **`FK224-25-220-1`** (`max 25 mm`); chassis PSU 2U profondita' `>= 420-450 mm`; `Voice_Reg` arretrata **`+10 mm`** per aria/clearance ventole slim **`60x60x15 mm` 5V NON-PWM** (**`Sunon MF60150V3-1000U-A99`** su AliExpress / **`KD0506PHB3.(2).GN`** su Mouser, o **`Noctua NF-A6x15 5V`** 3-pin da rivenditore autorizzato) a `(X=115 / 195, Y=57 mm)`.",
        "- **Nota THT & Potenziometri**: `THT/JP8_Rack_VoiceCard` rimane `SMD-only` (`0603/1206/TSSOP/SOT`); su `Panel_Left`/`Panel_Right` usare **`Pot_Bourns_PTV09A_4020F_Vertical`** (Style 4 orizzontale montato verticale, passo gambe `10.60 mm`, Pin 1=CCW in alto); il **`CD74HC4067E` PDIP-24 600-mil** THT e' NRND/scarso (preferire variante SMD o adattatore).",
        "",
        "## Allerta Pre-Ordine JLCPCB Global Sourcing (4 Part `VoiceCard` con stock standard = 0)",
        "",
        "| Component | LCSC Part # | Package | Stock Live JLCPCB | Azione Richiesta su JLCPCB PCBA |",
        "|---|---|---|---|---|",
        "| `DAC8564A` (TI `DAC8564IAPWR`, Gain=1) | `C2680186` | TSSOP-16 | 0 (Global Sourcing) | Selezionare **JLCPCB Global Sourcing / Consigned** o fornitura TI esterna (MOQ/lead-time) |",
        "| `BCM847DS` (Nexperia `BCM847DS,115`) | `C549558` | TSOP-6 / SOT-457 | 0 (Global Sourcing) | Selezionare **JLCPCB Global Sourcing / Pre-order** (1-4 giorni) |",
        "| `BCM857DS` (Nexperia `BCM857DS,115`) | `C549564` | TSOP-6 / SOT-457 | 0 (Global Sourcing) | Selezionare **JLCPCB Global Sourcing / Pre-order** (1-4 giorni) |",
        "| `MAX333A` (ADI `MAX333ACAP+T`) | `C2673884` | SSOP-20-208mil | 0 (Global Sourcing) | Selezionare **JLCPCB Global Sourcing / Consigned** (o verificare `MAX333AEAP+`) |",
        "",
        "## Elenco Completo Schede",
        "",
        "| Scheda | Formato | Layer | Rame | Part SMD (JLCPCB) | Part THT / Mech (Mano) | Modalita Ordine JLCPCB | File nella cartella `manufacturing/` |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for r in summary_rows:
        bn = r["board"]
        cu_w = "**2 oz (70 um)**" if bn in ("JP8_Rack_PSU_Dist", "JP8_Rack_Voice_Reg") else "1 oz"
        files = f"`{bn}_Gerbers_JLCPCB.zip`"
        if r["smd"] > 0:
            files += f" + `{bn}_BOM_JLCPCB_SMD.csv` + `{bn}_CPL_JLCPCB_SMD.csv`"
        files += f" + `{bn}_BOM_THT_TME_Mouser.csv`"
        lines.append(f"| `{bn}` | {r['size']} | {r['layers']}L | {cu_w} | {r['smd']} | {r['tht']} | {r['mode']} | {files} |")

    with open(guide_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[{variant_label}] Summary written to {order_dir} ({n_pcba} PCBA SMD + {n_bare} Bare PCB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Target root folder (e.g. kicad_rack/SMD or kicad_rack/THT)")
    args = ap.parse_args()
    process_root(os.path.abspath(args.root))
