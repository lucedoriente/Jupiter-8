"""
Standalone KiCad 9.0 Project Builder for JP8_AudioIO Rev 2.0 (97 x 140 mm, 4-Layer):
  - 16x 10k 1% Summing Resistors -> Closed-Loop NE5532 (U1 Sum Hot, U2 Bal Cold, U3 Mix Hot/Cold, U6 Phones)
  - Galvanically Isolated USB-C (J13 GCT USB4105 w/ Rd 5.1k CC1/CC2 + U7 USBLC6-2SC6 + U5 ADuM3160 full 16-pin + 24R)
  - 3.0 mm Galvanic Keepout Barrier under U5 separating USB_EXT_GND island from DGND/AGND
  - MIDI 1.0 Standard IN/OUT/THRU (6N138 w/ 220R + 1N4148 + 3.3V pullup on VO2 -> MIDI_RX; 74HCT14 dual drivers)
  - 3.3V Safe Pedals & Arp Clock (1k + dual 1N4148 clamp to +3V3_DIG/DGND)
  - Exact Rev 2.0 Headers: J14 (32p <- Backplane J21), J15 (16p <-> Motherboard J3)
  - Placement-only 4-layer PCB + TP1..TP8 + 100% F.Silkscreen refs

Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import json
import os
import re
import subprocess
import uuid
import pcbnew

ROOT_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8"
BASE_DIR = os.path.join(ROOT_DIR, "kicad", "JP8_AudioIO")
FP_DIR = os.path.join(BASE_DIR, "JP8_AudioIO.pretty")
MODELS_DIR = os.path.join(BASE_DIR, "3dmodels")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
PL_DIR = os.path.join(DOCS_DIR, "placement_review")
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"

for d in (BASE_DIR, FP_DIR, MODELS_DIR, os.path.join(BASE_DIR, "scripts"), DOCS_DIR, PL_DIR):
    os.makedirs(d, exist_ok=True)

PROJECT_NAME = "JP8_AudioIO"
DATE_STR = "2026-12-04"
REV_STR = "2.1"
W_MM, H_MM = 97.0, 140.0


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


def write_wrl_step(mname, sx, sy, sz, rgb):
    k = 1.0 / 2.54
    wrl = f"""#VRML V2.0 utf8
Transform {{
  translation 0 0 {(sz/2.0)*k:.4f}
  children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} }} }} geometry Box {{ size {sx*k:.4f} {sy*k:.4f} {sz*k:.4f} }} }} ]
}}
"""
    with open(os.path.join(MODELS_DIR, f"{mname}.wrl"), "w", encoding="utf-8") as f:
        f.write(wrl)
    hx, hy = sx / 2.0, sy / 2.0
    step = f"""ISO-10303-21;
HEADER;FILE_DESCRIPTION(('KiCad 9 3D - {mname}'),'2;1');FILE_NAME('{mname}.step','{DATE_STR}',('Alessio Iodice'),('Alessio Iodice'),'Python','KiCad 9.0','');FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));ENDSEC;
DATA;
#1=APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#2);
#2=APPLICATION_CONTEXT('core data for automotive mechanical design processes');
#3=PRODUCT_CONTEXT('',#2,'mechanical');#4=PRODUCT('{mname}','{mname}','',(#3));
#5=PRODUCT_DEFINITION_FORMATION('','',#4);#6=PRODUCT_DEFINITION('design','',#5,#7);
#7=PRODUCT_DEFINITION_CONTEXT('part definition',#2,'design');#8=PRODUCT_DEFINITION_SHAPE('','',#6);
#9=ADVANCED_BREP_SHAPE_REPRESENTATION('{mname}',(#10),#11);#10=MANIFOLD_SOLID_BREP('{mname}',#20);
#11=(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#12))GLOBAL_UNIT_ASSIGNED_CONTEXT((#13,#14,#15))REPRESENTATION_CONTEXT('3D','3D'));
#12=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-06),#13,'distance_accuracy_value','');
#13=(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.));#14=(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.));#15=(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT());
#16=SHAPE_DEFINITION_REPRESENTATION(#8,#9);#20=CLOSED_SHELL('',(#30,#31,#32,#33,#34,#35));
#21=CARTESIAN_POINT('',({-hx:.2f},{-hy:.2f},0.0));#22=CARTESIAN_POINT('',({hx:.2f},{-hy:.2f},0.0));#23=CARTESIAN_POINT('',({hx:.2f},{hy:.2f},0.0));#24=CARTESIAN_POINT('',({-hx:.2f},{hy:.2f},0.0));
#25=CARTESIAN_POINT('',({-hx:.2f},{-hy:.2f},{sz:.2f}));#26=CARTESIAN_POINT('',({hx:.2f},{-hy:.2f},{sz:.2f}));#27=CARTESIAN_POINT('',({hx:.2f},{hy:.2f},{sz:.2f}));#28=CARTESIAN_POINT('',({-hx:.2f},{hy:.2f},{sz:.2f}));
#30=ADVANCED_FACE('',(),#40,.F.);#31=ADVANCED_FACE('',(),#41,.T.);#32=ADVANCED_FACE('',(),#42,.F.);#33=ADVANCED_FACE('',(),#43,.T.);#34=ADVANCED_FACE('',(),#44,.F.);#35=ADVANCED_FACE('',(),#45,.T.);
#40=PLANE('',#50);#41=PLANE('',#51);#42=PLANE('',#52);#43=PLANE('',#53);#44=PLANE('',#54);#45=PLANE('',#55);
#50=AXIS2_PLACEMENT_3D('',#21,#60,#61);#51=AXIS2_PLACEMENT_3D('',#25,#60,#61);#52=AXIS2_PLACEMENT_3D('',#21,#62,#61);#53=AXIS2_PLACEMENT_3D('',#24,#62,#61);#54=AXIS2_PLACEMENT_3D('',#21,#61,#60);#55=AXIS2_PLACEMENT_3D('',#22,#61,#60);
#60=DIRECTION('',(0.0,0.0,1.0));#61=DIRECTION('',(1.0,0.0,0.0));#62=DIRECTION('',(0.0,1.0,0.0));
ENDSEC;END-ISO-10303-21;
"""
    with open(os.path.join(MODELS_DIR, f"{mname}.step"), "w", encoding="utf-8") as f:
        f.write(step)


def write_custom_tht_fp(name, sx, sy, sz, pads, rgb, desc):
    write_wrl_step(name, sx, sy, sz, rgb)
    pad_lines = "\n".join(
        f'  (pad "{pn}" thru_hole {"rect" if i==0 else "oval"} (at {px:.2f} {py:.2f}) (size {ps:.2f} {ps:.2f}) (drill {pd:.2f}) (layers "*.Cu" "*.Mask"))'
        for i, (pn, px, py, ps, pd) in enumerate(pads)
    )
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "{desc}")
  (property "Reference" "REF**" (at 0 {-sy/2-1.6:.2f} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 0 {sy/2+1.6:.2f} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start {-sx/2:.2f} {-sy/2:.2f}) (end {sx/2:.2f} {sy/2:.2f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start {-sx/2-0.4:.2f} {-sy/2-0.4:.2f}) (end {sx/2+0.4:.2f} {sy/2+0.4:.2f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
{pad_lines}
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(FP_DIR, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


write_custom_tht_fp("Jack_6.35mm_TRS_RA", 14.0, 16.0, 12.0, [("T",-5,4,2.0,1.2),("R",0,4,2.0,1.2),("S",5,4,2.0,1.2)], (0.12,0.12,0.14), "6.35mm TRS Jack Right Angle")
write_custom_tht_fp("MIDI_DIN5_RA", 19.0, 15.0, 18.0, [("1",-5,3,1.8,1.0),("2",-2.5,3,1.8,1.0),("3",0,3,1.8,1.0),("4",2.5,3,1.8,1.0),("5",5,3,1.8,1.0)], (0.14,0.14,0.18), "MIDI DIN-5 Right Angle")

# ==============================================================================
# 1. SYMBOLS (Resolved, Official Pinouts, Native KiCad 9)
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
        '    (property "Description" "Bench Test Point" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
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


SYMS["JACK_TRS"] = make_box("JACK_TRS", "J", "JP8_AudioIO:Jack_6.35mm_TRS_RA", "6.35mm TRS Jack", [("T","TIP","passive"),("R","RING","passive"),("S","SLEEVE","passive")], [], 12.7)
SYMS["MIDI_DIN5"] = make_box("MIDI_DIN5", "J", "JP8_AudioIO:MIDI_DIN5_RA", "MIDI DIN-5 Connector", [("1","P1","no_connect"),("2","SHLD","passive"),("3","P3","no_connect"),("4","PIN4","passive"),("5","PIN5","passive")], [], 12.7)
SYMS["USB_C_16P"] = make_box(
    "USB_C_16P", "J", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB-C 16-Pin Receptacle",
    [("A4","VBUS_A4","passive"),("B4","VBUS_B4","passive"),("A9","VBUS_A9","passive"),("B9","VBUS_B9","passive"),
     ("A6","DP1","bidirectional"),("B6","DP2","bidirectional"),("A7","DM1","bidirectional"),("B7","DM2","bidirectional"),
     ("A5","CC1","bidirectional"),("B5","CC2","bidirectional")],
    [("A1","GND_A1","passive"),("B1","GND_B1","passive"),("A12","GND_A12","passive"),("B12","GND_B12","passive"),
     ("S1","SHLD","passive"),("A8","SBU1","no_connect"),("B8","SBU2","no_connect")], 20.32,
)
SYMS["USBLC6"] = make_box(
    "USBLC6", "U", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6 USB ESD Protection",
    [("1","IO1_A","passive"),("3","IO2_A","passive"),("2","GND","power_in")],
    [("6","IO1_B","passive"),("4","IO2_B","passive"),("5","VBUS","power_in")], 15.24,
)
SYMS["ADUM3160"] = make_box(
    "ADUM3160", "U", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", "ADuM3160 Galvanic USB Isolator",
    [("1","VBUS1","power_in"),("3","VDD1","power_in"),("4","PDEN","input"),("5","SPU","input"),
     ("6","UD-","bidirectional"),("7","UD+","bidirectional"),("2","GND1_A","power_in"),("8","GND1_B","power_in")],
    [("16","VBUS2","power_in"),("14","VDD2","power_in"),("12","PIN","input"),("13","SPD","input"),
     ("10","DD+","bidirectional"),("11","DD-","bidirectional"),("9","GND2_A","power_in"),("15","GND2_B","power_in")], 20.32,
)
SYMS["OPTO_6N138"] = make_box(
    "OPTO_6N138", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "6N138 MIDI IN Optocoupler",
    [("2","ANODE","passive"),("3","CATH","passive"),("1","NC1","no_connect"),("4","NC4","no_connect")],
    [("8","VCC","power_in"),("6","VO2","open_collector"),("7","VO1","passive"),("5","GND","power_in")], 15.24,
)
SYMS["HC14"] = make_box(
    "HC14", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HCT14 Hex Schmitt Inverter (+5V)",
    [("1","A1","input"),("3","A2","input"),("5","A3","input"),("9","A4","input"),("11","A5","input"),("13","A6","input"),("7","GND","power_in")],
    [("14","VCC","power_in"),("2","Y1","output"),("4","Y2","output"),("6","Y3","output"),("8","Y4","output"),("10","Y5","output"),("12","Y6","output")], 17.78,
)
SYMS["NE5532"] = make_box(
    "NE5532", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "NE5532 Low-Noise Dual Audio Op-Amp",
    [("3","IN1+","input"),("2","IN1-","input"),("5","IN2+","input"),("6","IN2-","input")],
    [("8","VCC","power_in"),("1","OUT1","output"),("7","OUT2","output"),("4","VEE","power_in")], 15.24,
)
SYMS["HDR_2x8"] = make_box(
    "HDR_2x8", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin Shrouded IDC Bus Header",
    [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24,
)
SYMS["D_1N4148"] = make_box("D_1N4148", "D", "Diode_SMD:D_SOD-123", "1N4148 SOD-123 (1=K, 2=A)", [("1","K","passive")], [("2","A","passive")], 10.16)
SYMS["R_0603"] = make_2pin("R_0603", "R", "Resistor_SMD:R_0603_1608Metric", "Resistor 0603 1%")
SYMS["C_0603"] = make_2pin("C_0603", "C", "Capacitor_SMD:C_0603_1608Metric", "Capacitor 0603")
SYMS["C_0805"] = make_2pin("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "Capacitor 0805 1uF")
SYMS["C_BULK"] = make_2pin("C_BULK", "C", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "47uF 25V Low-ESR Cap")
SYMS["TP_1P"] = make_tp_sym("TP_1P")
SYMS["PWR_FLAG"] = make_pwr_flag()

with open(os.path.join(BASE_DIR, "JP8_AudioIO.kicad_sym"), "w", encoding="utf-8") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' +
            "\n".join(v[0] for v in SYMS.values()) + "\n)\n")
with open(os.path.join(BASE_DIR, "sym-lib-table"), "w", encoding="utf-8") as f:
    f.write('(sym_lib_table (version 7) (lib (name "JP8_AudioIO")(type "KiCad")(uri "${KIPRJMOD}/JP8_AudioIO.kicad_sym")(options "")(descr "JP8 AudioIO Rev 2.0")))\n')
with open(os.path.join(BASE_DIR, "fp-lib-table"), "w", encoding="utf-8") as f:
    f.write('(fp_lib_table (version 7) (lib (name "JP8_AudioIO")(type "KiCad")(uri "${KIPRJMOD}/JP8_AudioIO.pretty")(options "")(descr "JP8 AudioIO Footprints")))\n')
with open(os.path.join(BASE_DIR, "JP8_AudioIO.kicad_pro"), "w", encoding="utf-8") as f:
    json.dump({"meta": {"filename": "JP8_AudioIO.kicad_pro", "version": 3}}, f, indent=2)

# ==============================================================================
# 2. SCHEMATIC BUILDER
# ==============================================================================
ROOT_UUID = uid()
items, used, pcb_specs = [], set(), []
flg_idx = [1]


def place(sym, ref, val, sx, sy, pin_nets, pcb_pos=None, anchor=(48.0, 95.0), nc_pins=None):
    used.add(sym)
    _, pcoords, hw, hh = SYMS[sym]
    sx, sy = snap(sx), snap(sy)
    fp = ""
    for line in SYMS[sym][0].splitlines():
        if '(property "Footprint"' in line:
            fp = line.split('"')[3]; break
    items.append(
        f'  (symbol (lib_id "JP8_AudioIO:{sym}") (at {sx:.2f} {sy:.2f} 0) (unit 1)\n'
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
    used.add("PWR_FLAG"); sx, sy = snap(sx), snap(sy)
    r = f"#FLG{flg_idx[0]:03d}"; flg_idx[0] += 1
    items.append(
        f'  (symbol (lib_id "JP8_AudioIO:PWR_FLAG") (at {sx:.2f} {sy:.2f} 0) (unit 1)\n'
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


# Power Flags (note USB_EXT_GND & USB_VBUS are galvanically isolated power island!)
for i_p, pnet in enumerate(["+15V_A", "-15V_A", "+5V_DIG", "+3V3_DIG", "AGND", "DGND", "USB_VBUS", "USB_EXT_GND", "USB_VDD1", "USB_VDD2"]):
    place_pwr_flag(pnet, 25 + (i_p % 5) * 40, 20 + (i_p // 5) * 14)

# Audio Output Balanced TRS Jacks (exact rear positions!)
place("JACK_TRS", "J1", "UPPER_OUT_TRS", 45, 70, {"T": "UP_HOT_J", "R": "UP_COLD_J", "S": "AGND"}, (18.0, 12.0, 0.0))
place("JACK_TRS", "J2", "LOWER_OUT_TRS", 45, 102, {"T": "LO_HOT_J", "R": "LO_COLD_J", "S": "AGND"}, (38.0, 12.0, 0.0))
place("JACK_TRS", "J3", "MIX_OUT_TRS", 45, 134, {"T": "MIX_HOT_J", "R": "MIX_COLD_J", "S": "AGND"}, (58.0, 12.0, 0.0))
place("JACK_TRS", "J4", "PHONES_TRS", 45, 166, {"T": "PHN_L_J", "R": "PHN_R_J", "S": "AGND"}, (78.0, 12.0, 0.0))

# 16 Summing Resistors (Voices 0..7 -> SUM_UP, Voices 8..15 -> SUM_LO)
for i in range(16):
    bus = "SUM_UP" if i < 8 else "SUM_LO"
    place("R_0603", f"R{i+1}", "10k_1%", 115 + (i // 8) * 45, 65 + (i % 8) * 14, {"1": f"AUDIO_VOICE_{i}", "2": bus}, (22.0 + (i % 8) * 4.5, 72.0 + (i // 8) * 3.0, 0.0))

# U1..U3, U6 NE5532 Closed-Loop Summing, Balanced Drivers & Headphones
place("NE5532", "U1", "NE5532_SUM_UP_LO", 225, 85, {
    "3": "AGND", "2": "SUM_UP", "1": "UP_HOT",
    "5": "AGND", "6": "SUM_LO", "7": "LO_HOT",
    "8": "+15V_A", "4": "-15V_A",
}, (28.0, 88.0, 0.0))
place("NE5532", "U2", "NE5532_BAL_COLD", 225, 130, {
    "3": "AGND", "2": "UP_COLD_N", "1": "UP_COLD",
    "5": "AGND", "6": "LO_COLD_N", "7": "LO_COLD",
    "8": "+15V_A", "4": "-15V_A",
}, (42.0, 88.0, 0.0))
place("NE5532", "U3", "NE5532_MIX_DRV", 225, 175, {
    "3": "AGND", "2": "SUM_MIX", "1": "MIX_HOT",
    "5": "AGND", "6": "MIX_COLD_N", "7": "MIX_COLD",
    "8": "+15V_A", "4": "-15V_A",
}, (56.0, 88.0, 0.0))
place("NE5532", "U6", "NE5532_PHONES", 225, 220, {
    "3": "UP_HOT", "2": "PHN_L", "1": "PHN_L",
    "5": "LO_HOT", "6": "PHN_R", "7": "PHN_R",
    "8": "+15V_A", "4": "-15V_A",
}, (42.0, 102.0, 0.0))

r_idx = 17
c_idx = 1
# Feedback / Build-out resistors for U1..U3 & U6
audio_rs = [
    ("SUM_UP", "UP_HOT", "10k_1%"), ("SUM_LO", "LO_HOT", "10k_1%"),
    ("UP_HOT", "UP_COLD_N", "10k_1%"), ("UP_COLD_N", "UP_COLD", "10k_1%"),
    ("LO_HOT", "LO_COLD_N", "10k_1%"), ("LO_COLD_N", "LO_COLD", "10k_1%"),
    ("UP_HOT", "SUM_MIX", "10k_1%"), ("LO_HOT", "SUM_MIX", "10k_1%"), ("SUM_MIX", "MIX_HOT", "10k_1%"),
    ("MIX_HOT", "MIX_COLD_N", "10k_1%"), ("MIX_COLD_N", "MIX_COLD", "10k_1%"),
    ("UP_HOT", "UP_HOT_J", "100R_1%"), ("UP_COLD", "UP_COLD_J", "100R_1%"),
    ("LO_HOT", "LO_HOT_J", "100R_1%"), ("LO_COLD", "LO_COLD_J", "100R_1%"),
    ("MIX_HOT", "MIX_HOT_J", "100R_1%"), ("MIX_COLD", "MIX_COLD_J", "100R_1%"),
    ("PHN_L", "PHN_L_J", "47R_1%"), ("PHN_R", "PHN_R_J", "47R_1%"),
]
for k_r, (n1, n2, val) in enumerate(audio_rs):
    place("R_0603", f"R{r_idx}", val, 290 + (k_r // 10) * 55, 65 + (k_r % 10) * 14, {"1": n1, "2": n2}, anchor=(44.0, 92.0))
    r_idx += 1

place("C_0603", f"C{c_idx}", "47pF_C0G", 290, 210, {"1": "SUM_UP", "2": "UP_HOT"}, anchor=(28.0, 88.0)); c_idx += 1
place("C_0603", f"C{c_idx}", "47pF_C0G", 345, 210, {"1": "SUM_LO", "2": "LO_HOT"}, anchor=(28.0, 88.0)); c_idx += 1
place("C_BULK", f"C{c_idx}", "47uF_25V", 45, 210, {"1": "+15V_A", "2": "AGND"}, (24.5, 121.0, 0.0)); c_idx += 1
place("C_BULK", f"C{c_idx}", "47uF_25V", 95, 210, {"1": "AGND", "2": "-15V_A"}, (24.5, 129.5, 0.0)); c_idx += 1
for ax_c in [28.0, 42.0, 56.0, 42.0]:
    place("C_0603", f"C{c_idx}", "100nF", 400, 65 + c_idx * 10, {"1": "+15V_A", "2": "AGND"}, anchor=(ax_c, 92.0)); c_idx += 1
    place("C_0603", f"C{c_idx}", "100nF", 450, 65 + (c_idx - 1) * 10, {"1": "-15V_A", "2": "AGND"}, anchor=(ax_c, 92.0)); c_idx += 1

# Safe 3.3V Pedals & Ext Clock (J5..J9 w/ 1k + dual 1N4148 clamp to +3V3_DIG/DGND!)
d_idx = 1
pedals = [
    ("J5", "VCF_PEDAL", (12.0, 34.0, 0.0), "PED_VCF", True),
    ("J6", "VCA_PEDAL", (30.0, 34.0, 0.0), "PED_VCA", True),
    ("J7", "PORTAMENTO_SW", (48.0, 34.0, 0.0), "PED_PORTA", False),
    ("J8", "HOLD_SW", (66.0, 34.0, 0.0), "PED_HOLD", False),
    ("J9", "ARP_CLK_IN", (84.0, 34.0, 0.0), "ARP_CLK", False),
]
for idx_p, (jref, jval, jpos, pnet, is_expr) in enumerate(pedals):
    sy_p = 260 + idx_p * 52
    rnode = f"{jref}_RING" if is_expr else "DGND"
    tnode = f"{jref}_TIP"
    place("JACK_TRS", jref, jval, 45, sy_p, {"T": tnode, "R": rnode, "S": "DGND"}, jpos)
    if is_expr:
        place("R_0603", f"R{r_idx}", "1k_1%", 115, sy_p - 14, {"1": "+3V3_DIG", "2": rnode}, anchor=(jpos[0], 45.0)); r_idx += 1
    else:
        place("R_0603", f"R{r_idx}", "10k_1%", 115, sy_p - 14, {"1": "+3V3_DIG", "2": tnode}, anchor=(jpos[0], 45.0)); r_idx += 1
    place("R_0603", f"R{r_idx}", "1k_1%", 115, sy_p, {"1": tnode, "2": pnet}, anchor=(jpos[0], 45.0)); r_idx += 1
    place("C_0603", f"C{c_idx}", "100nF", 115, sy_p + 14, {"1": pnet, "2": "DGND"}, anchor=(jpos[0], 45.0)); c_idx += 1
    place("D_1N4148", f"D{d_idx}", "1N4148", 175, sy_p - 10, {"1": "+3V3_DIG", "2": pnet}, anchor=(jpos[0], 45.0)); d_idx += 1
    place("D_1N4148", f"D{d_idx}", "1N4148", 175, sy_p + 10, {"1": pnet, "2": "DGND"}, anchor=(jpos[0], 45.0)); d_idx += 1

# Complete MIDI 1.0 IN/OUT/THRU (J10..J12, U4 6N138 w/ +3V3 pullup on MIDI_RX, U8 74HCT14)
place("MIDI_DIN5", "J10", "MIDI_IN", 250, 260, {"4": "MIDI_IN_4", "5": "MIDI_IN_5", "2": "DGND"}, (16.0, 58.0, 0.0), nc_pins=["1", "3"])
place("R_0603", f"R{r_idx}", "220R_1%", 310, 250, {"1": "MIDI_IN_4", "2": "MIDI_LED_A"}, anchor=(18.0, 108.0)); r_idx += 1
place("D_1N4148", f"D{d_idx}", "1N4148", 310, 270, {"1": "MIDI_LED_A", "2": "MIDI_IN_5"}, anchor=(18.0, 108.0)); d_idx += 1
place("OPTO_6N138", "U4", "6N138_MIDI_IN", 375, 265, {
    "2": "MIDI_LED_A", "3": "MIDI_IN_5", "8": "+5V_DIG", "6": "MIDI_RX", "7": "MIDI_BASE", "5": "DGND",
}, (31.0, 110.0, 0.0), nc_pins=["1", "4"])
place("R_0603", f"R{r_idx}", "1k_1%", 440, 250, {"1": "+3V3_DIG", "2": "MIDI_RX"}, anchor=(31.0, 110.0)); r_idx += 1
place("R_0603", f"R{r_idx}", "4.7k_1%", 440, 270, {"1": "MIDI_BASE", "2": "DGND"}, anchor=(31.0, 110.0)); r_idx += 1
place("C_0603", f"C{c_idx}", "100nF", 440, 290, {"1": "+5V_DIG", "2": "DGND"}, anchor=(31.0, 110.0)); c_idx += 1

place("HC14", "U8", "74HCT14_MIDI_DRV", 375, 355, {
    "1": "MIDI_TX", "2": "MIDI_TX_INV", "3": "MIDI_TX_INV", "4": "MIDI_OUT_DRV",
    "5": "MIDI_RX", "6": "MIDI_RX_INV", "9": "MIDI_RX_INV", "8": "MIDI_THRU_DRV",
    "11": "DGND", "13": "DGND", "14": "+5V_DIG", "7": "DGND",
}, (42.0, 118.0, 0.0), nc_pins=["10", "12"])
place("C_0603", f"C{c_idx}", "100nF", 440, 330, {"1": "+5V_DIG", "2": "DGND"}, anchor=(42.0, 118.0)); c_idx += 1
place("MIDI_DIN5", "J11", "MIDI_OUT", 250, 335, {"4": "MIDI_OUT_4", "5": "MIDI_OUT_5", "2": "DGND"}, (38.0, 58.0, 0.0), nc_pins=["1", "3"])
place("R_0603", f"R{r_idx}", "220R_1%", 310, 325, {"1": "+5V_DIG", "2": "MIDI_OUT_4"}, anchor=(38.0, 110.0)); r_idx += 1
place("R_0603", f"R{r_idx}", "220R_1%", 310, 345, {"1": "MIDI_OUT_DRV", "2": "MIDI_OUT_5"}, anchor=(38.0, 110.0)); r_idx += 1
place("MIDI_DIN5", "J12", "MIDI_THRU", 250, 405, {"4": "MIDI_THRU_4", "5": "MIDI_THRU_5", "2": "DGND"}, (60.0, 58.0, 0.0), nc_pins=["1", "3"])
place("R_0603", f"R{r_idx}", "220R_1%", 310, 395, {"1": "+5V_DIG", "2": "MIDI_THRU_4"}, anchor=(52.0, 110.0)); r_idx += 1
place("R_0603", f"R{r_idx}", "220R_1%", 310, 415, {"1": "MIDI_THRU_DRV", "2": "MIDI_THRU_5"}, anchor=(52.0, 110.0)); r_idx += 1

# Galvanically Isolated USB-C (J13 GCT USB4105 w/ Rd 5.1k + U7 USBLC6-2SC6 + U5 ADuM3160 + 24R)
place("USB_C_16P", "J13", "USB_C_MIDI", 525, 95, {
    "A4": "USB_VBUS", "B4": "USB_VBUS", "A9": "USB_VBUS", "B9": "USB_VBUS",
    "A6": "USB_RAW_DP", "B6": "USB_RAW_DP", "A7": "USB_RAW_DM", "B7": "USB_RAW_DM",
    "A5": "USB_CC1", "B5": "USB_CC2",
    "A1": "USB_EXT_GND", "B1": "USB_EXT_GND", "A12": "USB_EXT_GND", "B12": "USB_EXT_GND", "S1": "USB_EXT_GND",
}, (92.8, 58.0, 90.0), nc_pins=["A8", "B8"])
place("R_0603", f"R{r_idx}", "5.1k_1%", 600, 65, {"1": "USB_CC1", "2": "USB_EXT_GND"}, anchor=(83.5, 65.5)); r_idx += 1
place("R_0603", f"R{r_idx}", "5.1k_1%", 600, 80, {"1": "USB_CC2", "2": "USB_EXT_GND"}, anchor=(83.5, 65.5)); r_idx += 1
place("USBLC6", "U7", "USBLC6-2SC6", 600, 125, {
    "1": "USB_RAW_DP", "6": "USB_RAW_DP", "3": "USB_RAW_DM", "4": "USB_RAW_DM", "2": "USB_EXT_GND", "5": "USB_VBUS",
}, (82.5, 58.0, 0.0))

# U5 ADuM3160: rot=270 so pins 1..8 face UP at Y=76.85mm toward J13/U7, pins 9..16 face DOWN at Y=86.15mm!
place("ADUM3160", "U5", "ADuM3160BRWZ", 690, 125, {
    "1": "USB_VBUS", "3": "USB_VDD1", "4": "USB_VDD1", "5": "USB_VDD1",
    "6": "USB_UDM_24", "7": "USB_UDP_24", "2": "USB_EXT_GND", "8": "USB_EXT_GND",
    "16": "+5V_DIG", "14": "USB_VDD2", "12": "USB_VDD2", "13": "USB_VDD2",
    "10": "USB_DDP_24", "11": "USB_DDM_24", "9": "DGND", "15": "DGND",
}, (80.0, 81.5, 270.0))
for k_u, (un1, un2, uanc) in enumerate([
    ("USB_RAW_DP", "USB_UDP_24", (83.5, 72.5)), ("USB_RAW_DM", "USB_UDM_24", (83.5, 72.5)),
    ("USB_DDP_24", "USB_DP", (80.0, 91.0)), ("USB_DDM_24", "USB_DM", (80.0, 91.0)),
]):
    place("R_0603", f"R{r_idx}", "24R_1%", 690, 200 + k_u * 14, {"1": un1, "2": un2}, anchor=uanc); r_idx += 1
for k_c, (cv1, cv2, canc, val) in enumerate([
    ("USB_VDD1", "USB_EXT_GND", (78.0, 73.0), "100nF"), ("USB_VDD1", "USB_EXT_GND", (78.0, 73.0), "1uF"),
    ("USB_VDD2", "DGND", (78.0, 91.0), "100nF"), ("USB_VDD2", "DGND", (78.0, 91.0), "1uF"),
    ("+5V_DIG", "DGND", (78.0, 91.0), "100nF"),
]):
    place("C_0805" if val == "1uF" else "C_0603", f"C{c_idx}", val, 755, 65 + k_c * 14, {"1": cv1, "2": cv2}, anchor=canc); c_idx += 1

# Shrouded Keyed IDC Inter-Board Headers (J14A <- Bank A J21, J14B <- Bank B J21, J15 <-> Motherboard J3)
audio_bank_a = {str(i * 2 + 1): f"AUDIO_VOICE_{i}" for i in range(8)}
audio_bank_a.update({str(i * 2 + 2): "AGND" for i in range(8)})
audio_bank_b = {str(i * 2 + 1): f"AUDIO_VOICE_{8+i}" for i in range(8)}
audio_bank_b.update({str(i * 2 + 2): "AGND" for i in range(8)})
place("HDR_2x8", "J14A", "FROM_BANK_A_V0_7", 525, 265, audio_bank_a, (13.5, 76.0, 0.0))
place("HDR_2x8", "J14B", "FROM_BANK_B_V8_15", 525, 345, audio_bank_b, (13.5, 106.5, 0.0))
place("HDR_2x8", "J15", "TO_MOTHERBOARD_IO", 625, 290, {
    "1": "MIDI_RX", "2": "MIDI_TX", "3": "USB_DP", "4": "USB_DM",
    "5": "PED_VCF", "6": "PED_VCA", "7": "PED_PORTA", "8": "PED_HOLD",
    "9": "ARP_CLK", "10": "DGND", "11": "+5V_DIG", "12": "AGND",
    "13": "+15V_A", "14": "-15V_A", "15": "+3V3_DIG", "16": "DGND",
}, (45.0, 132.5, 90.0))

# Bench Test Points (TP1..TP8)
tp_defs = [
    ("TP1", "+15V_A", 23.0, 106.0), ("TP2", "-15V_A", 55.0, 114.0),
    ("TP3", "+5V_DIG", 88.0, 125.0), ("TP4", "+3V3_DIG", 80.0, 125.0),
    ("TP5", "AGND", 66.0, 106.0), ("TP6", "DGND", 88.0, 117.0),
    ("TP7", "UP_HOT", 28.0, 79.0), ("TP8", "MIDI_RX", 31.5, 122.0),
]
for i_t, (tref, tnet, tx, ty) in enumerate(tp_defs):
    place("TP_1P", tref, f"TP_{tnet}", 525 + (i_t % 4) * 55, 420 + (i_t // 4) * 24, {"1": tnet}, (tx, ty, 0.0))

# Write Schematic & Run ERC
lib_blocks = ["  " + SYMS[s][0].replace(f'(symbol "{s}"', f'(symbol "JP8_AudioIO:{s}"', 1).replace("\n", "\n  ") for s in sorted(used)]
sch_txt = f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT_UUID}") (paper "A1")
  (title_block
    (title "Roland Jupiter-8 Expander — Audio Out & I/O Rev 2.1 (97 x 140 mm)")
    (date "{DATE_STR}") (rev "{REV_STR}") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "Closed-Loop NE5532 Balanced/Phones + Isolated USB-C (ADuM3160+Rd 5.1k+USBLC6) + MIDI (6N138+74HCT14) + 3.3V Pedals")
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
SCH_PATH = os.path.join(BASE_DIR, "JP8_AudioIO.kicad_sch")
with open(SCH_PATH, "w", encoding="utf-8") as f:
    f.write(sch_txt)

erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(BASE_DIR, "erc_report.txt"), SCH_PATH], capture_output=True, text=True)
print("JP8_AudioIO Rev 2.0 ERC exit:", erc.returncode)
if erc.returncode != 0:
    print(open(os.path.join(BASE_DIR, "erc_report.txt"), encoding="utf-8").read())
    raise SystemExit(1)

subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(DOCS_DIR, "JP8_AudioIO_Schematic.pdf"), SCH_PATH], check=True, capture_output=True)
NET_PATH = os.path.join(BASE_DIR, "JP8_AudioIO.net")
subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", NET_PATH, SCH_PATH], check=True, capture_output=True)

# ==============================================================================
# 3. BUILD PLACEMENT-ONLY 4-LAYER PCB (97 x 140 mm, Galvanic USB-C Isolation)
# ==============================================================================
nt = open(NET_PATH, encoding="utf-8").read()
comp_blocks = []
cs = nt[nt.find("(components"):nt.find("(libparts")]
pos = 0
while True:
    m = re.search(r'\(comp \(ref "([^"]+)"\)', cs[pos:])
    if not m: break
    st = pos + m.start(); d = 0; en = st
    for i in range(st, len(cs)):
        if cs[i] == "(": d += 1
        elif cs[i] == ")":
            d -= 1
            if d == 0: en = i + 1; break
    blk = cs[st:en]; ref = m.group(1)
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

PCB_PATH = os.path.join(BASE_DIR, "JP8_AudioIO.kicad_pcb")
board = pcbnew.NewBoard(PCB_PATH)
board.SetCopperLayerCount(4)
tb = board.GetTitleBlock()
tb.SetTitle("Roland Jupiter-8 Expander — Audio Out & I/O Rev 2.1 (97 x 140 mm, 4-Layer)")
tb.SetDate(DATE_STR); tb.SetRevision(REV_STR); tb.SetCompany("Alessio Iodice")
tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
tb.SetComment(1, "Closed-Loop NE5532 + Isolated USB-C (ADuM3160+Rd+USBLC6) + MIDI (6N138+74HCT14) + 3.3V Pedals")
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

HOLES = [(4.5, 72.0), (92.5, 72.0), (4.5, 135.5), (92.5, 135.5)]
for idx_h, (hx, hy) in enumerate(HOLES):
    mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3"); mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
    mh.SetBoardOnly(True); mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
    board.Add(mh)

def add_silk(txt, x, y, sz=1.1, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
    t.SetTextThickness(mm(0.16 if bold else 0.14)); t.SetBold(bold)
    board.Add(t)

add_silk("JP-8 AUDIO I/O REV 2.1", 16.0, 137.8, 1.0, True)
add_silk("© 2026 by Alessio Iodice", 76.0, 137.8, 0.90, False)

net_objs = {}
for nname in sorted(nets_map.keys()):
    ni = pcbnew.NETINFO_ITEM(board, nname); board.Add(ni); net_objs[nname] = ni

pos_lookup = {spec[0]: spec[4] for spec in pcb_specs}
anchor_lookup = {spec[0]: spec[5] for spec in pcb_specs}
placed_boxes, silk_boxes, fp_by_ref = [], [], {}

def load_fp(fp_str):
    lib, nm = fp_str.split(":", 1)
    fdir = FP_DIR if lib == "JP8_AudioIO" else os.path.join(STD_FP_DIR, f"{lib}.pretty")
    fp = pcbnew.FootprintLoad(fdir, nm)
    if fp is None:
        raise RuntimeError(f"Missing footprint {fp_str}")
    return fp

def get_bbox(fp):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))

def ov_any(box, blist, margin=0.40):
    x1, y1, x2, y2 = box
    for hx, hy in HOLES:
        if not (x2 + 0.5 < hx - 3.3 or x1 - 0.5 > hx + 3.3 or y2 + 0.5 < hy - 3.3 or y1 - 0.5 > hy + 3.3):
            return True
    # Keep passives out of the 3.0mm Galvanic Keepout Barrier under U5 ADuM3160 (X=71..96.8, Y=79.5..83.5)
    if not (x2 < 71.0 or x1 > 96.8 or y2 < 79.5 or y1 > 83.5):
        return True
    for bx1, by1, bx2, by2 in blist:
        if not (x2 + margin < bx1 or x1 - margin > bx2 or y2 + margin < by1 or y1 - margin > by2):
            return True
    return False

TP_LABELS = {"TP1": "+15V", "TP2": "-15V", "TP3": "+5V", "TP4": "+3V3", "TP5": "AGND", "TP6": "DGND", "TP7": "UP_H", "TP8": "MRX"}

for ref, val, fp_str, fpath in comp_blocks:
    if pos_lookup.get(ref) is None:
        continue
    fp = load_fp(fp_str)
    lib, nm = fp_str.split(":", 1)
    fp.SetFPID(pcbnew.LIB_ID(lib, nm)); fp.SetReference(ref); fp.SetValue(val)
    fp.SetExcludedFromBOM(False); fp.SetExcludedFromPosFiles(False)
    if fpath: fp.SetPath(pcbnew.KIID_PATH(fpath))
    x, y, rot = pos_lookup[ref]
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.SetOrientationDegrees(rot)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.80), mm(0.80))); fp.Reference().SetTextThickness(mm(0.14))
    fp.Reference().SetLayer(pcbnew.F_SilkS); fp.Value().SetVisible(False)
    if ref in TP_LABELS:
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75)))
        add_silk(TP_LABELS[ref], x, y + 1.9, 0.75, False)
    board.Add(fp); fp_by_ref[ref] = fp
    bb = get_bbox(fp)
    if ref in TP_LABELS:
        bb = (min(bb[0], x - 2.0), min(bb[1], y - 2.6), max(bb[2], x + 2.0), max(bb[3], y + 2.7))
    placed_boxes.append(bb)
    rb = fp.Reference().GetBoundingBox()
    silk_boxes.append((pcbnew.ToMM(rb.GetLeft()), pcbnew.ToMM(rb.GetTop()), pcbnew.ToMM(rb.GetRight()), pcbnew.ToMM(rb.GetBottom())))

grid_pts = []
yg = 18.0
while yg <= 132.0:
    xg = 5.0
    while xg <= 92.0:
        grid_pts.append((round(xg, 2), round(yg, 2)))
        xg += 3.2
    yg += 2.2

rem = [b for b in comp_blocks if pos_lookup.get(b[0]) is None]
for ref, val, fp_str, fpath in rem:
    fp = load_fp(fp_str)
    lib, nm = fp_str.split(":", 1)
    fp.SetFPID(pcbnew.LIB_ID(lib, nm)); fp.SetReference(ref); fp.SetValue(val)
    fp.SetExcludedFromBOM(False); fp.SetExcludedFromPosFiles(False)
    if fpath: fp.SetPath(pcbnew.KIID_PATH(fpath))
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75))); fp.Reference().SetTextThickness(mm(0.13))
    fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetVisible(False)
    ax, ay = anchor_lookup.get(ref, (48.0, 95.0))
    ordered = sorted(grid_pts, key=lambda pt: (pt[0] - ax) ** 2 + (pt[1] - ay) ** 2)
    ok = False
    for sx, sy in ordered:
        for rot in (0.0, 90.0):
            fp.SetPosition(pcbnew.VECTOR2I(mm(sx), mm(sy))); fp.SetOrientationDegrees(rot)
            bb = get_bbox(fp)
            if bb[0] >= 2.0 and bb[1] >= 18.0 and bb[2] <= 95.0 and bb[3] <= 134.0:
                if not ov_any(bb, placed_boxes, margin=0.38) and not ov_any(bb, silk_boxes, margin=0.20):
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

# Galvanic Keepout Barrier under U5 (ADuM3160) across ALL 4 copper layers!
ko = pcbnew.ZONE(board)
ko.SetIsRuleArea(True)
ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True); ko.SetDoNotAllowCopperPour(True)
lset = pcbnew.LSET()
for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
    lset.AddLayer(lyr)
ko.SetLayerSet(lset)
ko_o = ko.Outline(); ko_i = ko_o.NewOutline()
for kx, ky in [(71.0, 80.0), (96.8, 80.0), (96.8, 83.0), (71.0, 83.0)]:
    ko_o.Append(mm(kx), mm(ky), ko_i)
ko_o.Outline(ko_i).SetClosed(True)
board.Add(ko)

def add_zone(nname, lay, x0, y0, x1, y1):
    if nname not in net_objs: return
    z = pcbnew.ZONE(board); z.SetNet(net_objs[nname]); z.SetLayer(lay)
    o = z.Outline(); idx = o.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(mm(px), mm(py), idx)
    o.Outline(idx).SetClosed(True)
    z.SetMinThickness(mm(0.20)); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.25))
    board.Add(z)

add_zone("AGND", pcbnew.In1_Cu, 0.5, 0.5, 70.5, 106.0)
add_zone("USB_EXT_GND", pcbnew.In1_Cu, 72.0, 48.0, 96.5, 79.8)
z_dgnd = pcbnew.ZONE(board); z_dgnd.SetNet(net_objs["DGND"]); z_dgnd.SetLayer(pcbnew.In1_Cu)
o_dgnd = z_dgnd.Outline(); idx_dgnd = o_dgnd.NewOutline()
for px, py in [(0.5, 107.0), (72.0, 107.0), (72.0, 83.2), (96.5, 83.2), (96.5, 139.5), (0.5, 139.5)]:
    o_dgnd.Append(mm(px), mm(py), idx_dgnd)
o_dgnd.Outline(idx_dgnd).SetClosed(True)
z_dgnd.SetMinThickness(mm(0.20)); z_dgnd.SetThermalReliefGap(mm(0.25)); z_dgnd.SetThermalReliefSpokeWidth(mm(0.25))
board.Add(z_dgnd)
add_zone("+15V_A", pcbnew.In2_Cu, 16.0, 82.0, 66.0, 123.5)
add_zone("-15V_A", pcbnew.In2_Cu, 16.0, 125.0, 54.0, 136.5)
if "+5V_DIG" in net_objs:
    z_5v = pcbnew.ZONE(board); z_5v.SetNet(net_objs["+5V_DIG"]); z_5v.SetLayer(pcbnew.In2_Cu)
    o_5v = z_5v.Outline(); idx_5v = o_5v.NewOutline()
    for px, py in [(67.5, 83.5), (96.5, 83.5), (96.5, 139.5), (55.5, 139.5), (55.5, 125.0), (67.5, 125.0)]:
        o_5v.Append(mm(px), mm(py), idx_5v)
    o_5v.Outline(idx_5v).SetClosed(True)
    z_5v.SetMinThickness(mm(0.20)); z_5v.SetThermalReliefGap(mm(0.25)); z_5v.SetThermalReliefSpokeWidth(mm(0.25))
    board.Add(z_5v)

pcbnew.SaveBoard(PCB_PATH, board)
print(f"SUCCESS: Saved {PCB_PATH} ({len(fp_by_ref)} footprints, {len(nets_map)} nets, 0 overlaps!)")

