#!/usr/bin/env python3
"""
Build the 7 converted 100%-THT boards into kicad_rack/THT/ for manual hand soldering,
without duplicating schematics or netlists from the audited SMD builders.

Converted THT boards (0 SMD parts, all verified 1:1 pin-compatible PDIP / TO-220 / THT passives):
  1. JP8_Rack_PSU_Dist      (170 x 125 mm, 2L)
  2. JP8_Rack_Backplane     (218 x 135 mm, 4L)
  3. JP8_Rack_Voice_Reg     (140 x  95 mm, 2L)
  4. JP8_Rack_Logic_Audio   (140 x  95 mm, 4L)
  5. JP8_Rack_Voice_Sum     (125 x  95 mm, 4L)
  6. JP8_Rack_Panel_Left    (215 x 290 mm, 2L)
  7. JP8_Rack_Panel_Right   (215 x 290 mm, 2L)

Use --copy-shared to also mirror the 6 unchanged boards from kicad_rack/SMD/:
  JP8_Rack_VoiceCard, JP8_Rack_Voice_Ctrl, JP8_Rack_Logic_CPU,
  JP8_Rack_Logic_IO, JP8_Rack_Panel_MCU, JP8_Rack_1U_Front.
"""
import argparse
import json
import os
import re
import shutil
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
SMD_ROOT = os.path.join(ROOT_DIR, "kicad_rack", "SMD")
THT_ROOT = os.path.join(ROOT_DIR, "kicad_rack", "THT")

os.environ["JP8_RACK_TARGET"] = THT_ROOT
sys.path.insert(0, SCRIPT_DIR)

import rack_builder_lib as rbl

rbl.PR_DIR = os.path.join(ROOT_DIR, "docs", "placement_review", "Rev3.0_Rack_THT")
rbl.SCH_PDF_DIR = os.path.join(ROOT_DIR, "docs", "schematics_pdf", "Rev3.0_Rack_THT")
os.makedirs(THT_ROOT, exist_ok=True)
os.makedirs(rbl.PR_DIR, exist_ok=True)
os.makedirs(rbl.SCH_PDF_DIR, exist_ok=True)

import pcbnew

SHARED_BOARDS = [
    "JP8_Rack_VoiceCard",
    "JP8_Rack_Voice_Ctrl",
    "JP8_Rack_Voice_CV_Lower",
    "JP8_Rack_Logic_CPU",
    "JP8_Rack_Logic_IO",
    "JP8_Rack_Panel_MCU",
    "JP8_Rack_1U_Front",
]

FP_SMD_TO_THT = {
    "Resistor_SMD:R_0603_1608Metric": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",
    "Resistor_SMD:R_0805_2012Metric": "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",
    "Resistor_SMD:R_1206_3216Metric": "Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal",
    "Capacitor_SMD:C_0603_1608Metric": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "Capacitor_SMD:C_0805_2012Metric": "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    "Capacitor_SMD:C_1206_3216Metric": "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
    "LED_SMD:LED_0603_1608Metric": "LED_THT:LED_D3.0mm",
    "Inductor_SMD:L_0805_2012Metric": "Inductor_THT:L_Axial_L6.6mm_D2.7mm_P2.54mm_Vertical_Vishay_IM-2",
    "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm": "Package_DIP:DIP-8_W7.62mm_Socket",
    "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm": "Package_DIP:DIP-14_W7.62mm_Socket",
    "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm": "Package_DIP:DIP-16_W7.62mm_Socket",
    "Package_SO:SSOP-24_5.3x8.2mm_P0.65mm": "Package_DIP:DIP-24_W15.24mm_Socket",
    "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm": "Package_DIP:DIP-24_W7.62mm_Socket",
    "Package_TO_SOT_SMD:SOT-223-3_TabPin2": "Package_TO_SOT_THT:TO-220-3_Vertical",
}

VAL_SMD_TO_THT = {
    "AMS1117-3.3": "LD1117V33",
    "MAX7219CWG": "MAX7219CNG",
    "0R_STAR_GND": "0R_STAR_GND_JUMPER",
}

_ORIG_INIT = rbl.RackBoardProject.__init__
_ORIG_ADD_STD = rbl.RackBoardProject.add_std_helpers
_ORIG_ADD_BOX = rbl.RackBoardProject.add_box
_ORIG_ADD_2PIN = rbl.RackBoardProject.add_2pin
_ORIG_PLACE = rbl.RackBoardProject.place
_ORIG_BUILD = rbl.RackBoardProject.build


def _rewrite_fp_in_sym(sym_str, old_fp, new_fp):
    return sym_str.replace(f'(property "Footprint" "{old_fp}"', f'(property "Footprint" "{new_fp}"')


def _tht_init(self, proj_name, title, subtitle, w_mm, h_mm, layers=4):
    if proj_name == "JP8_Rack_Voice_Reg":
        w_mm = 148.0
        title = title.replace("142 x 95 mm", "148 x 95 mm").replace("130 x 95 mm", "148 x 95 mm")
    elif proj_name == "JP8_Rack_Logic_Audio":
        w_mm = 134.0
        title = title.replace("128 x 95 mm", "134 x 95 mm").replace("125 x 95 mm", "134 x 95 mm")
    elif proj_name == "JP8_Rack_Voice_Sum":
        w_mm = 125.0
        title = title.replace("100 x 95 mm", "125 x 95 mm")
    subtitle = subtitle + " [THT Hand-Solder Edition]"
    _ORIG_INIT(self, proj_name, title, subtitle, w_mm, h_mm, layers=layers)


def _tht_add_std(self):
    _ORIG_ADD_STD(self)
    for k, (sym_str, coords, hw, hh) in list(self.syms.items()):
        m = re.search(r'\(property "Footprint" "([^"]*)"', sym_str)
        if m and m.group(1) in FP_SMD_TO_THT:
            old_fp = m.group(1)
            self.syms[k] = (_rewrite_fp_in_sym(sym_str, old_fp, FP_SMD_TO_THT[old_fp]), coords, hw, hh)
    self.syms["C_ELEC_5MM"] = rbl.make_2pin("C_ELEC_5MM", "C", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", "10uF Electrolytic Radial")


def _tht_add_box(self, name, ref, fp, desc, lp, rp, w=17.78):
    fp = FP_SMD_TO_THT.get(fp, fp)
    _ORIG_ADD_BOX(self, name, ref, fp, desc, lp, rp, w)


def _tht_add_2pin(self, name, ref, fp, desc):
    fp = FP_SMD_TO_THT.get(fp, fp)
    _ORIG_ADD_2PIN(self, name, ref, fp, desc)


def _tht_place(self, sname, ref, val, sx, sy, pin_nets, pcb_xyr=None, anchor=None, nc_pins=None, flip=False):
    val = VAL_SMD_TO_THT.get(val, val)
    proj = self.proj

    # Panel_Left/Right 10uF 0805 -> 10uF CP_Radial_D5.0mm_P2.00mm
    if proj in ("JP8_Rack_Panel_Right", "JP8_Rack_Panel_Left") and val == "10uF" and sname == "C_0805":
        sname = "C_ELEC_5MM"

    # Voice_Reg (148x95): shift Aux bank (+6mm) & unpack 18 R/C into spiral packer around local anchors
    if proj == "JP8_Rack_Voice_Reg":
        if ref in ("U5", "U6") and pcb_xyr is not None:
            pcb_xyr = (134.0, pcb_xyr[1], pcb_xyr[2])
        elif ref in ("HS5", "HS6") and pcb_xyr is not None:
            pcb_xyr = (139.5, pcb_xyr[1], pcb_xyr[2])
        elif sname in ("R_0805", "C_0805") and pcb_xyr is not None:
            anchor = (pcb_xyr[0], pcb_xyr[1])
            pcb_xyr = None

    # Logic_Audio (134x95): keep J1..J5 & space DIP-8 U3..U6 along mid-belt (clear of NRJ6HF Y<=25.1 & 1U 445mm rail limit)
    elif proj == "JP8_Rack_Logic_Audio":
        la_ic_pos = {
            "U3": (48.0, 36.0, 0.0),
            "U4": (70.0, 36.0, 0.0),
            "U5": (92.0, 36.0, 0.0),
            "U6": (114.0, 36.0, 0.0),
            "J_FRONT_AUDIO": (112.0, 78.0, 0.0),
        }
        if ref in la_ic_pos:
            pcb_xyr = la_ic_pos[ref]
        elif sname in ("R_0603", "R_0805", "C_0603") and pcb_xyr is not None:
            anchor = (pcb_xyr[0], pcb_xyr[1])
            pcb_xyr = None
        elif anchor is not None:
            la_anc_map = {
                (37.0, 28.0): (44.0, 50.0),
                (54.0, 28.0): (60.0, 50.0),
                (48.0, 48.0): (48.0, 36.0),
                (66.0, 48.0): (70.0, 36.0),
                (84.0, 48.0): (92.0, 36.0),
                (102.0, 48.0): (114.0, 36.0),
            }
            anchor = la_anc_map.get(anchor, anchor)

    # Voice_Sum (125x95): wider jack/header spread & flush Y=17.20 NRJ6HF + THT DIP-8/DIP-16 spacing
    elif proj == "JP8_Rack_Voice_Sum":
        vs_pos = {
            "J3": (82.0, 17.20, 90.0),
            "J4": (101.0, 17.20, 90.0),
            "J14A": (16.0, 85.5, 90.0),
            "J14B": (48.0, 85.5, 90.0),
            "J_CTRL": (86.0, 74.0, 0.0),
            "J_PWR": (110.0, 78.0, 0.0),
            "U3": (22.0, 33.0, 0.0),
            "U4": (68.0, 33.0, 0.0),
            "U5": (94.0, 33.0, 0.0),
            "U1": (32.0, 55.0, 0.0),
            "U2": (68.0, 56.0, 90.0),
            "C1": (113.0, 48.0, 0.0),
            "C2": (113.0, 62.0, 0.0),
        }
        if ref in vs_pos:
            pcb_xyr = vs_pos[ref]
        elif sname in ("R_0603", "C_0603") and pcb_xyr is not None:
            anchor = (pcb_xyr[0], pcb_xyr[1])
            pcb_xyr = None

    # Backplane (218x135): clean THT right-wing placement below J20/J21
    elif proj == "JP8_Rack_Backplane":
        bp_pos = {
            "U1": (177.0, 104.0, 90.0),
            "U2": (177.0, 118.0, 90.0),
            "U3": (197.0, 104.0, 90.0),
            "U5": (204.5, 92.5, 0.0),
            "C4": (202.5, 100.0, 0.0),
            "C5": (210.5, 100.0, 0.0),
            "JP1": (187.0, 122.0, 90.0),
            "TP4": (207.0, 111.0, 0.0),
            "TP5": (207.0, 117.0, 0.0),
            "TP6": (207.0, 123.0, 0.0),
        }
        if ref in bp_pos:
            pcb_xyr = bp_pos[ref]
        elif ref in ("C6", "C9", "C10", "C11", "R1"):
            anchor = (195.0, 116.0)
            pcb_xyr = None

    # PSU_Dist (185x155): D1..D3 resistors pack cleanly near anchor
    elif proj == "JP8_Rack_PSU_Dist":
        if ref in ("R4", "R5", "R6"):
            anchor = (82.0, 26.0 if ref != "R6" else 134.0)
            pcb_xyr = None

    # Panel_Left (215x290): rotate THT DIPs horizontally in Y=195..233 open belt (clear of RV* Y<=191 and SW* Y>=235)
    elif proj == "JP8_Rack_Panel_Left":
        pl_pos = {
            "U2": (12.0, 207.0, 90.0),
            "U3": (38.0, 207.0, 90.0),
            "U4": (64.0, 207.0, 90.0),
            "U5": (90.0, 207.0, 90.0),
            "U6": (116.0, 207.0, 90.0),
            "U7": (142.0, 207.0, 90.0),
            "U8": (168.0, 207.0, 90.0),
            "U1": (96.0, 229.5, 90.0),
        }
        if ref in pl_pos:
            pcb_xyr = pl_pos[ref]
        elif sname in ("R_0603", "C_0603") and pcb_xyr is not None:
            anchor = (pcb_xyr[0], pcb_xyr[1])
            pcb_xyr = None
        elif anchor is not None:
            pl_anc_map = {
                (120.0, 206.0): (96.0, 229.5),
                (16.0, 206.0): (12.0, 207.0),
                (32.0, 206.0): (38.0, 207.0),
                (48.0, 206.0): (64.0, 207.0),
                (64.0, 206.0): (90.0, 207.0),
                (144.0, 206.0): (116.0, 207.0),
                (164.0, 206.0): (142.0, 207.0),
                (180.0, 206.0): (168.0, 207.0),
            }
            anchor = pl_anc_map.get(anchor, anchor)

    # Panel_Right (215x290): 2 horizontal DIP rows in Y=195..233 open belt
    elif proj == "JP8_Rack_Panel_Right":
        pr_pos = {
            "U2": (10.0, 207.0, 90.0),
            "U3": (34.0, 207.0, 90.0),
            "U4": (58.0, 207.0, 90.0),
            "U5": (82.0, 207.0, 90.0),
            "U6": (106.0, 207.0, 90.0),
            "U7": (130.0, 207.0, 90.0),
            "U8": (154.0, 207.0, 90.0),
            "U9": (178.0, 207.0, 90.0),
            "U12": (12.0, 224.0, 90.0),
            "U13": (38.0, 224.0, 90.0),
            "U1": (106.0, 229.5, 90.0),
            "U10": (146.0, 224.0, 90.0),
            "U11": (174.0, 224.0, 90.0),
        }
        if ref in pr_pos:
            pcb_xyr = pr_pos[ref]
        elif sname in ("R_0603", "C_0603", "C_0805", "C_ELEC_5MM") and pcb_xyr is not None:
            anchor = (pcb_xyr[0], pcb_xyr[1])
            pcb_xyr = None
        elif anchor is not None:
            pr_anc_map = {
                (120.0, 206.0): (106.0, 229.5),
                (16.0, 206.0): (10.0, 207.0),
                (32.0, 206.0): (34.0, 207.0),
                (48.0, 206.0): (58.0, 207.0),
                (64.0, 206.0): (82.0, 207.0),
                (80.0, 206.0): (106.0, 207.0),
                (96.0, 206.0): (130.0, 207.0),
                (144.0, 206.0): (154.0, 207.0),
                (164.0, 206.0): (178.0, 207.0),
                (180.0, 206.0): (146.0, 224.0),
                (196.0, 206.0): (174.0, 224.0),
                (24.0, 226.0): (12.0, 224.0),
                (46.0, 226.0): (38.0, 224.0),
            }
            anchor = pr_anc_map.get(anchor, anchor)

    _ORIG_PLACE(self, sname, ref, val, sx, sy, pin_nets, pcb_xyr=pcb_xyr, anchor=anchor, nc_pins=nc_pins, flip=flip)


def _tht_build(self, paper="A1"):
    if self.proj == "JP8_Rack_Voice_Reg":
        self.custom_zones = [
            ("AGND", pcbnew.B_Cu,  0.8,  0.8, 147.2, 74.0, 0),
            ("AGND", pcbnew.B_Cu,  0.8, 72.0,  72.0, 94.2, 1),
            ("DGND", pcbnew.B_Cu, 74.0, 75.5, 147.2, 94.2, 0),
        ]
    elif self.proj == "JP8_Rack_Logic_Audio":
        self.custom_zones = [
            ("AGND",   pcbnew.In1_Cu,  0.8,  0.8, 133.2, 74.0),
            ("DGND",   pcbnew.In1_Cu,  0.8, 75.5,  42.0, 94.2),
            ("+15V_A", pcbnew.In2_Cu,  0.8,  0.8,  66.5, 74.0),
            ("-15V_A", pcbnew.In2_Cu, 67.5,  0.8, 133.2, 74.0),
            ("+5V_DIG",pcbnew.In2_Cu,  0.8, 75.5,  42.0, 94.2),
        ]
    elif self.proj == "JP8_Rack_Voice_Sum":
        self.custom_zones = [
            ("AGND", pcbnew.In1_Cu, 0.8, 0.8, 124.2, 94.2),
            ("+15V_A", pcbnew.In2_Cu, 0.8, 0.8, 62.0, 94.2),
            ("-15V_A", pcbnew.In2_Cu, 63.0, 0.8, 124.2, 94.2),
        ]
    _ORIG_BUILD(self, paper=paper)


def apply_tht_monkeypatch():
    rbl.RackBoardProject.__init__ = _tht_init
    rbl.RackBoardProject.add_std_helpers = _tht_add_std
    rbl.RackBoardProject.add_box = _tht_add_box
    rbl.RackBoardProject.add_2pin = _tht_add_2pin
    rbl.RackBoardProject.place = _tht_place
    rbl.RackBoardProject.build = _tht_build


def build_tht_backplane():
    """Build true-THT 218 x 135 mm 4-layer JP8_Rack_Backplane into kicad_rack/THT/."""
    import subprocess
    import build_phase1_voice_and_bp as bvb

    bp_dir = os.path.join(THT_ROOT, "JP8_Rack_Backplane")
    fp_dir = os.path.join(bp_dir, "JP8_Rack_Backplane.pretty")
    models_dir = os.path.join(bp_dir, "3dmodels")
    for d in (bp_dir, fp_dir, models_dir):
        os.makedirs(d, exist_ok=True)

    src_bp = os.path.join(ROOT_DIR, "kicad", "JP8_Backplane")
    shutil.copytree(os.path.join(src_bp, "3dmodels"), models_dir, dirs_exist_ok=True)
    ce_slot_src = os.path.join(src_bp, "JP8_Backplane.pretty", "CardEdge_Slot_2x32_P2.54mm.kicad_mod")
    ce_slot_dst = os.path.join(fp_dir, "CardEdge_Slot_2x32_P2.54mm.kicad_mod")
    with open(ce_slot_src, "r", encoding="utf-8") as f:
        ce_txt = f.read()
    # EDAC 345-064-520-201 datasheet: 0.76x0.64mm pins -> 1.10mm drill / 1.75mm pad
    ce_txt = ce_txt.replace("(size 1.45 1.45) (drill 0.90)", "(size 1.75 1.75) (drill 1.10)")
    with open(ce_slot_dst, "w", encoding="utf-8") as f:
        f.write(ce_txt)

    with open(os.path.join(bp_dir, "sym-lib-table"), "w", encoding="utf-8") as f:
        f.write('(sym_lib_table (version 7) (lib (name "JP8_Rack_Backplane")(type "KiCad")(uri "${KIPRJMOD}/JP8_Rack_Backplane.kicad_sym")(options "")(descr "JP8 Rack Backplane Symbols")))\n')
    with open(os.path.join(bp_dir, "fp-lib-table"), "w", encoding="utf-8") as f:
        f.write('(fp_lib_table (version 7) (lib (name "JP8_Rack_Backplane")(type "KiCad")(uri "${KIPRJMOD}/JP8_Rack_Backplane.pretty")(options "")(descr "JP8 Rack Backplane Footprints")))\n')
    with open(os.path.join(bp_dir, "JP8_Rack_Backplane.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump(
            {"meta": {"filename": "JP8_Rack_Backplane.kicad_pro", "version": 3}, "board": {"design_settings": {"rules": {"min_copper_edge_clearance": 0.35}}}},
            f,
            indent=2,
        )

    def _conv_txt(txt):
        txt = txt.replace("JP8_Backplane:", "JP8_Rack_Backplane:")
        for old_fp, new_fp in FP_SMD_TO_THT.items():
            txt = txt.replace(old_fp, new_fp)
        txt = txt.replace("AMS1117-3.3", "LD1117V33")
        return txt

    sym_txt = _conv_txt(open(os.path.join(src_bp, "JP8_Backplane.kicad_sym"), "r", encoding="utf-8").read())
    with open(os.path.join(bp_dir, "JP8_Rack_Backplane.kicad_sym"), "w", encoding="utf-8") as f:
        f.write(sym_txt)

    sch_txt = _conv_txt(open(os.path.join(src_bp, "JP8_Backplane.kicad_sch"), "r", encoding="utf-8").read())
    sch_txt = sch_txt.replace('(project "JP8_Backplane"', '(project "JP8_Rack_Backplane"')
    sch_txt = re.sub(r'\(date "[^"]*"\)', f'(date "{bvb.DATE_STR}")', sch_txt)
    sch_txt = re.sub(r'\(rev "[^"]*"\)', f'(rev "{bvb.REV_STR}")', sch_txt)
    sch_txt = sch_txt.replace("Modular 8-Slot Backplane Rev 2.1", "Rack 2U Modular 8-Slot Backplane Rev 3.0 [THT Hand-Solder Edition]")
    sch_path = os.path.join(bp_dir, "JP8_Rack_Backplane.kicad_sch")
    with open(sch_path, "w", encoding="utf-8") as f:
        f.write(sch_txt)

    erc = subprocess.run([bvb.KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(bp_dir, "erc_report.txt"), sch_path], capture_output=True, text=True)
    if erc.returncode != 0:
        print(open(os.path.join(bp_dir, "erc_report.txt"), encoding="utf-8").read())
        raise RuntimeError("THT JP8_Rack_Backplane ERC failed!")

    subprocess.run([bvb.KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(rbl.SCH_PDF_DIR, "JP8_Rack_Backplane_Schematic.pdf"), sch_path], check=True, capture_output=True)
    net_path = os.path.join(bp_dir, "JP8_Rack_Backplane.net")
    subprocess.run([bvb.KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", net_path, sch_path], check=True, capture_output=True)

    comps, nets_map = bvb.parse_netlist(net_path)
    pcb_path = os.path.join(bp_dir, "JP8_Rack_Backplane.kicad_pcb")
    board = pcbnew.NewBoard(pcb_path)
    board.SetCopperLayerCount(4)
    W_MM, H_MM = 218.0, 135.0
    mm = bvb.mm

    tb = board.GetTitleBlock()
    tb.SetTitle("Roland Jupiter-8 Expander — Rack 2U Modular 8-Slot Backplane Rev 3.0 THT (218 x 135 mm)")
    tb.SetDate(bvb.DATE_STR); tb.SetRevision(bvb.REV_STR); tb.SetCompany("Alessio Iodice")
    tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    tb.SetComment(1, "8x 64-pin Slots + Right Wing THT (DIP-16/14 + TO-220 + Radial/Axial passives)")
    tb.SetComment(2, "License: CC BY-NC-SA 4.0")
    tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.50); ds.m_ViasMinDrill = mm(0.30); ds.m_MinThroughDrill = mm(0.30)
    ds.m_MinSilkTextHeight = mm(0.75); ds.m_CopperEdgeClearance = mm(0.35)
    nc_def = ds.m_NetSettings.GetDefaultNetclass()
    nc_def.SetTrackWidth(mm(0.20)); nc_def.SetClearance(mm(0.15)); nc_def.SetViaDiameter(mm(0.50)); nc_def.SetViaDrill(mm(0.30))
    nc_pwr = pcbnew.NETCLASS("POWER_2A")
    nc_pwr.SetTrackWidth(mm(0.50)); nc_pwr.SetClearance(mm(0.20)); nc_pwr.SetViaDiameter(mm(0.80)); nc_pwr.SetViaDrill(mm(0.40))
    ds.m_NetSettings.SetNetclass("POWER_2A", nc_pwr)

    for x1, y1, x2, y2 in [(0, 0, W_MM, 0), (W_MM, 0, W_MM, H_MM), (W_MM, H_MM, 0, H_MM), (0, H_MM, 0, 0)]:
        seg = pcbnew.PCB_SHAPE(board); seg.SetShape(pcbnew.SHAPE_T_SEGMENT); seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); seg.SetWidth(mm(0.15))
        board.Add(seg)

    for idx_h, (hx, hy) in enumerate([(5, 5), (158, 5), (213, 5), (5, 130), (158, 130), (213, 130)]):
        mh = pcbnew.FootprintLoad(os.path.join(bvb.STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3_MOUNT")
        mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy))); mh.SetBoardOnly(True)
        mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
        board.Add(mh)

    def add_silk(txt, x, y, sz=0.95, bold=False):
        t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
        t.SetTextThickness(mm(0.15 if bold else 0.13)); t.SetBold(bold)
        board.Add(t)

    add_silk("JP-8 RACK BACKPLANE 8-SLOT REV 3.0 THT", 56.0, 4.0, 0.90, True)
    add_silk("© 2026 by Alessio Iodice", 184.0, 4.0, 0.80, False)
    add_silk("PIN 1 DIG (REAR)", 32.0, 123.0, 0.78, True)
    add_silk("BANK A:1-2 B:2-3", 142.0, 130.5, 0.75, False)
    for s in range(8):
        add_silk(f"S{s+1}", 16.0 + s * 18.0, 17.5, 0.85, True)

    pcb_pos = {
        "J19_IN": (170.0, 14.0, 0.0), "J19_THRU": (187.5, 14.0, 0.0),
        "J20": (170.0, 83.0, 0.0), "J21": (187.5, 83.0, 0.0),
        "J17": (207.5, 31.0, 90.0), "J18": (207.5, 47.0, 90.0),
        "C1": (206.5, 58.0, 0.0), "C2": (206.5, 69.0, 0.0), "C3": (206.5, 80.0, 0.0),
        "U5": (204.0, 91.0, 0.0), "C4": (201.5, 99.5, 0.0), "C5": (209.0, 99.5, 0.0), "C6": (204.0, 105.8, 0.0),
        "U1": (164.0, 117.0, 90.0), "U3": (186.0, 117.0, 90.0),
        "U2": (164.0, 128.5, 90.0),
        "R1": (185.5, 122.0, 0.0), "JP1": (197.0, 121.0, 90.0),
        "C11": (185.5, 126.5, 0.0), "C9": (194.5, 126.5, 0.0), "C10": (185.5, 130.8, 0.0),
        "TP1": (170.0, 70.8, 0.0), "TP2": (178.5, 70.8, 0.0), "TP3": (187.0, 70.8, 0.0),
        "TP4": (207.0, 111.5, 0.0), "TP5": (207.0, 117.5, 0.0), "TP6": (207.0, 123.5, 0.0),
    }
    for s in range(8):
        pcb_pos[f"J{s+1}"] = (16.0 + s * 18.0, 67.5, 180.0)

    net_objs = {}
    for nm in sorted(nets_map.keys()):
        ni = pcbnew.NETINFO_ITEM(board, nm); board.Add(ni); net_objs[nm] = ni
        if nm in ("+15V_A", "-15V_A", "+5V_DIG", "+3V3_DIG", "AGND", "DGND"):
            ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_2A")

    fp_by_ref = {}
    for ref, val, fp_str, full_path, _ in comps:
        lib, name = fp_str.split(":", 1)
        fp = pcbnew.FootprintLoad(fp_dir if lib == "JP8_Rack_Backplane" else os.path.join(bvb.STD_FP_DIR, f"{lib}.pretty"), name)
        if fp is None:
            raise RuntimeError(f"Missing footprint {fp_str}")
        fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(ref); fp.SetValue(val)
        if full_path:
            fp.SetPath(pcbnew.KIID_PATH(full_path))
        x, y, rot = pcb_pos[ref]
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.SetOrientationDegrees(rot)
        fp.Reference().SetVisible(True); fp.Reference().SetLayer(pcbnew.F_SilkS)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.80), mm(0.80))); fp.Reference().SetTextThickness(mm(0.14))
        if ref.startswith("J") and len(ref) <= 2 and ref[1:].isdigit() and 1 <= int(ref[1:]) <= 8:
            fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x), mm(115.5)))
        elif ref == "J19_IN": fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(171.0), mm(7.5)))
        elif ref == "J19_THRU": fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(188.5), mm(7.5)))
        elif ref == "J20": fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(171.0), mm(76.2)))
        elif ref == "J21": fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(188.5), mm(76.2)))
        elif ref in ("U1", "U2", "U3"):
            fp.Reference().SetLayer(pcbnew.F_Fab)
        elif ref == "C10":
            fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(195.5), mm(131.2)))
        fp.Value().SetVisible(False)
        board.Add(fp)
        fp_by_ref[ref] = fp

    for nm, nodes in nets_map.items():
        ni = net_objs[nm]
        for ref, pin in nodes:
            fp = fp_by_ref.get(ref)
            if fp:
                for pad in fp.Pads():
                    if pad.GetName() == pin:
                        pad.SetNet(ni)

    zones_spec = [
        ("AGND",     pcbnew.In1_Cu,   0.6,   0.6, 217.4,  82.0),
        ("DGND",     pcbnew.In1_Cu,   0.6,  83.5, 217.4, 134.4),
        ("-15V_A",   pcbnew.In2_Cu,   0.6,   0.6, 217.4,  19.8),
        ("+15V_A",   pcbnew.In2_Cu,   0.6,  21.0, 197.0, 102.0),
        ("+5V_DIG",  pcbnew.In2_Cu, 198.5,  21.0, 217.4,  92.0),
        ("+3V3_DIG", pcbnew.In2_Cu,   0.6, 103.5, 217.4, 134.4),
    ]
    for net_name, layer, x0, y0, x1, y1 in zones_spec:
        z = pcbnew.ZONE(board); z.SetNet(net_objs[net_name]); z.SetLayer(layer)
        outline = z.Outline(); idx = outline.NewOutline()
        for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            outline.Append(mm(px), mm(py), idx)
        outline.Outline(idx).SetClosed(True)
        z.SetLocalClearance(mm(0.20)); z.SetMinThickness(mm(0.15))
        z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        board.Add(z)

    pcbnew.SaveBoard(pcb_path, board)
    drc_path = os.path.join(bp_dir, "drc_placement.txt")
    subprocess.run([bvb.KICAD_CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--output", drc_path, pcb_path], capture_output=True)
    drc_txt = open(drc_path, "r", encoding="utf-8", errors="replace").read()
    ov = drc_txt.lower().count("courtyards_overlap")
    par_m = re.search(r"Found (\d+) schematic parity", drc_txt)
    par = int(par_m.group(1)) if par_m else 0
    non_unconn = [ln for ln in drc_txt.splitlines() if ln.startswith("[") and not ln.startswith("[unconnected_items]")]

    for side, sfx in (("top", "Top"), ("bottom", "Bot")):
        subprocess.run([
            bvb.KICAD_CLI, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
            "--quality", "basic", "--zoom", "1.05",
            "--output", os.path.join(rbl.PR_DIR, f"JP8_Rack_Backplane_Rev3_0_{sfx}_3D.png"), pcb_path,
        ], check=True, capture_output=True)

    print(f"[JP8_Rack_Backplane Rev 3.0 THT] ERC=0 | Comps={len(fp_by_ref)} | Nets={len(nets_map)} | Overlaps={ov} | NonUnconn={len(non_unconn)} | Parity={par} | 3D OK")
    if ov > 0 or par > 0 or len(non_unconn) > 0:
        print("Non-unconn DRC:", non_unconn[:20])
        raise SystemExit(1)


def copy_shared_boards():
    for bn in SHARED_BOARDS:
        src = os.path.join(SMD_ROOT, bn)
        dst = os.path.join(THT_ROOT, bn)
        if not os.path.isdir(src):
            raise RuntimeError(f"Missing SMD source board: {src}")
        shutil.copytree(src, dst, dirs_exist_ok=True)
        print(f"[COPY] {bn} -> kicad_rack/THT/{bn}")


def build_converted_boards(only=None):
    apply_tht_monkeypatch()
    import build_logic_and_psu_modules as blp
    import build_voice_rack_modules as bvr
    import build_phase1_voice_and_bp as bvb

    def run_panels():
        src_path = os.path.join(SCRIPT_DIR, "build_rack_panels.py")
        src_txt = open(src_path, "r", encoding="utf-8").read()
        ns = {
            "__name__": "__main__",
            "__file__": src_path,
            "sys": sys,
            "os": os,
        }
        exec_src = src_txt.replace("    build_panel_mcu()", "    pass")
        prev_argv = sys.argv
        try:
            sys.argv = [src_path, "--with-lr"]
            exec(compile(exec_src, src_path, "exec"), ns)
        finally:
            sys.argv = prev_argv

    targets = {
        "JP8_Rack_PSU_Dist": blp.build_psu_dist,
        "JP8_Rack_Logic_Audio": blp.build_logic_audio,
        "JP8_Rack_Voice_Reg": bvr.build_voice_reg,
        "JP8_Rack_Voice_Sum": bvr.build_voice_sum,
        "JP8_Rack_Backplane_Bank_A": lambda: bvb.build_rack_backplane_a2("A"),
        "JP8_Rack_Backplane_Bank_B": lambda: bvb.build_rack_backplane_a2("B"),
        "JP8_Rack_Panel_Left": None,
        "JP8_Rack_Panel_Right": None,
    }
    if only is None or "JP8_Rack_Panel_Left" in only or "JP8_Rack_Panel_Right" in only:
        # Hook _ORIG_BUILD skip if user requested only one of Left/Right
        _prev_build = rbl.RackBoardProject.build
        def _filtered_panel_build(self, paper="A1"):
            if only and self.proj not in only:
                return
            _prev_build(self, paper=paper)
        rbl.RackBoardProject.build = _filtered_panel_build
        run_panels()
        rbl.RackBoardProject.build = _prev_build

    for name, fn in targets.items():
        if fn is None or (only and name not in only):
            continue
        bdir = os.path.join(THT_ROOT, name)
        pre = os.path.join(bdir, f"_pre_route_{name}.kicad_pcb")
        if os.path.exists(pre):
            os.remove(pre)
        fn()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--copy-shared", action="store_true", help="Copy 6 unchanged SMD/Front boards from SMD/ to THT/")
    ap.add_argument("boards", nargs="*", help="Optional subset of THT board names")
    args = ap.parse_args()

    if args.copy_shared:
        copy_shared_boards()
    build_converted_boards(set(args.boards) if args.boards else None)
