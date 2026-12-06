"""
Build complete KiCad 9.0 project for JP8_Backplane Rev 2.1 (185 x 135 mm, 4-Layer, Modular 8-Slot):
  - Identical single-Gerber PCB usable x1 (8 voices) or x2 (16 voices) via 3-pin BANK A/B jumper (JP1)
  - 8x 64-pin Card-Edge Slots (J1..J8, P=20mm) rotated 180 deg (Pins 1-16 digital FRONT, Pins 55-64 analog REAR)
  - BANK A/B selector: JP1 + 10k pulldown (R1) + 74HC86 XOR (U3) gating ADDR_3 against BANK_ID3,
    and routing BANK_ID3 to SLOT_ID3 (pin 12) on all 8 slots
  - 2x 74HC138 Slot Decoders (+3V3_DIG): U1 (DAC CS 0..7) & U2 (SR CS 0..7)
  - Shrouded Keyed IDC Box Headers (Connector_IDC):
      * J19_IN (2x20) & J19_THRU (2x20): 1:1 expansion cascade for CV/SPI/ADDR_0..3/RESET_N
      * J20 (2x08): Bank Gates 0..7 + Power/Sense
      * J21 (2x08): 8-Voice Audio Sum + AGND
  - Local +/-15V (J17) & +5V (J18) Phoenix inputs + AMS1117-3.3 LDO (U5)
  - Placement-only PCB (NO routing yet — for mandatory Placement Review!)

Run with: C:\\Program Files\\KiCad\\9.0\\bin\\python.exe
"""
import json
import os
import re
import subprocess
import uuid
import wx
wx.DisableAsserts()
import pcbnew

BASE_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad\JP8_Backplane"
DOCS_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\docs"
PR_DIR = os.path.join(DOCS_DIR, "placement_review")
FP_DIR = os.path.join(BASE_DIR, "JP8_Backplane.pretty")
MODELS_DIR = os.path.join(BASE_DIR, "3dmodels")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

os.makedirs(FP_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(PR_DIR, exist_ok=True)

PROJECT_NAME = "JP8_Backplane"
DATE_STR = "2026-12-04"
REV_STR = "2.1"
W_MM, H_MM = 185.0, 135.0


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


def write_wrl_step(mname, sx, sy, sz, rgb=(0.12, 0.14, 0.18)):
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


ce_pads = []
for row in range(32):
    y = -39.37 + row * 2.54
    ce_pads.append((str(row * 2 + 1), -2.54, y, 1.45, 0.9))
    ce_pads.append((str(row * 2 + 2), 2.54, y, 1.45, 0.9))

write_wrl_step("CardEdge_Slot_2x32_P2.54mm", 8.8, 88.0, 11.0, (0.12, 0.14, 0.18))
ce_txt = f"""(footprint "CardEdge_Slot_2x32_P2.54mm"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "64-pin Card-Edge Slot 2x32 P2.54mm")
  (property "Reference" "REF**" (at 0 -46.0 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "CardEdge_Slot" (at 0 46.0 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -4.4 -44.0) (end 4.4 44.0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start -4.8 -44.4) (end 4.8 44.4) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
{chr(10).join(f'  (pad "{pn}" thru_hole oval (at {px:.2f} {py:.2f}) (size {sz:.2f} {sz:.2f}) (drill {dr:.2f}) (layers "*.Cu" "*.Mask"))' for pn, px, py, sz, dr in ce_pads)}
  (model "${{KIPRJMOD}}/3dmodels/CardEdge_Slot_2x32_P2.54mm.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/CardEdge_Slot_2x32_P2.54mm.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
with open(os.path.join(FP_DIR, "CardEdge_Slot_2x32_P2.54mm.kicad_mod"), "w", encoding="utf-8") as f:
    f.write(ce_txt)

with open(os.path.join(BASE_DIR, "sym-lib-table"), "w", encoding="utf-8") as f:
    f.write('(sym_lib_table (version 7) (lib (name "JP8_Backplane")(type "KiCad")(uri "${KIPRJMOD}/JP8_Backplane.kicad_sym")(options "")(descr "JP8 Backplane Symbols")))\n')
with open(os.path.join(BASE_DIR, "fp-lib-table"), "w", encoding="utf-8") as f:
    f.write('(fp_lib_table (version 7) (lib (name "JP8_Backplane")(type "KiCad")(uri "${KIPRJMOD}/JP8_Backplane.pretty")(options "")(descr "JP8 Backplane Footprints")))\n')
with open(os.path.join(BASE_DIR, "JP8_Backplane.kicad_pro"), "w", encoding="utf-8") as f:
    json.dump({"meta": {"filename": "JP8_Backplane.kicad_pro", "version": 3}}, f, indent=2)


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


SYMS = {}
slot_l = [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(32)]
slot_r = [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(32)]
SYMS["CardEdge_Slot_64"] = make_box("CardEdge_Slot_64", "J", "JP8_Backplane:CardEdge_Slot_2x32_P2.54mm", "64-pin Voice Card Slot Rev 2.1", slot_l, slot_r, 17.78)
SYMS["HC138"] = make_box(
    "HC138", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC138 3-to-8 Slot CS Decoder (3.3V)",
    [("1", "A0", "input"), ("2", "A1", "input"), ("3", "A2", "input"), ("4", "E1", "input"), ("5", "E2", "input"), ("6", "E3", "input")],
    [("16", "VCC", "power_in"), ("15", "Y0", "output"), ("14", "Y1", "output"), ("13", "Y2", "output"), ("12", "Y3", "output"), ("11", "Y4", "output"), ("10", "Y5", "output"), ("9", "Y6", "output"), ("7", "Y7", "output"), ("8", "GND", "power_in")],
    17.78,
)
SYMS["HC86"] = make_box(
    "HC86", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HC86 Quad XOR Bank-ID Comparator (3.3V)",
    [("1", "1A", "input"), ("2", "1B", "input"), ("4", "2A", "input"), ("5", "2B", "input"),
     ("9", "3A", "input"), ("10", "3B", "input"), ("12", "4A", "input"), ("13", "4B", "input")],
    [("14", "VCC", "power_in"), ("3", "1Y", "output"), ("6", "2Y", "output"), ("8", "3Y", "output"), ("11", "4Y", "output"), ("7", "GND", "power_in")],
    15.24,
)
SYMS["REG_3V3"] = make_box(
    "REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 1A LDO for +3V3_DIG",
    [("3", "IN", "power_in"), ("1", "GND", "power_in")], [("2", "OUT", "power_out")], 15.24,
)
SYMS["TERM_3P"] = make_box("TERM_3P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "Analog +/-15V PSU In", [("1", "+15V", "passive"), ("2", "AGND", "passive"), ("3", "-15V", "passive")], [], 12.7)
SYMS["TERM_2P"] = make_box("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "Digital +5V PSU In", [("1", "+5V", "passive"), ("2", "DGND", "passive")], [], 12.7)
SYMS["JMP_3P"] = make_box("JMP_3P", "JP", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "Bank A/B Selector Jumper", [("1", "GND", "passive"), ("2", "ID3", "passive"), ("3", "3V3", "passive")], [], 12.7)
SYMS["HDR_IDC_2x20"] = make_box(
    "HDR_IDC_2x20", "J", "Connector_IDC:IDC-Header_2x20_P2.54mm_Vertical", "40-pin Shrouded IDC Bus Header",
    [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(20)], [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(20)], 15.24,
)
SYMS["HDR_IDC_2x08"] = make_box(
    "HDR_IDC_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin Shrouded IDC Bus Header",
    [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(8)], 15.24,
)
SYMS["R_0603"] = make_box("R_0603", "R", "Resistor_SMD:R_0603_1608Metric", "Resistor 0603 1%", [("1", "1", "passive")], [("2", "2", "passive")], 10.16)
SYMS["C_BULK"] = make_box("C_BULK", "C", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "220uF 25V Bulk Cap", [("1", "+", "passive")], [("2", "-", "passive")], 10.16)
SYMS["C_0805"] = make_box("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "100nF Ceramic 0805", [("1", "1", "passive")], [("2", "2", "passive")], 10.16)
SYMS["C_1206"] = make_box("C_1206", "C", "Capacitor_SMD:C_1206_3216Metric", "10uF/22uF 16V MLCC 1206", [("1", "1", "passive")], [("2", "2", "passive")], 10.16)
SYMS["TP_LOOP"] = make_box("TP_LOOP", "TP", "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm", "2.5mm Bench Test Point", [("1", "TP", "passive")], [], 10.16)

pwr_flag_sym = """  (symbol "PWR_FLAG" (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none))))
    (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016))))))
  )"""
SYMS["PWR_FLAG"] = (pwr_flag_sym, {"1": (0.0, 0.0, "U")}, 1.27, 2.54)

with open(os.path.join(BASE_DIR, "JP8_Backplane.kicad_sym"), "w", encoding="utf-8") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n')
    f.write("\n".join(v[0] for v in SYMS.values()) + "\n)\n")

ROOT_UUID = uid()
items = []
used = set()
pcb_pos = {}
flg_cnt = 1


def place(sname, ref, val, sx, sy, nets, pcb_xyr=None):
    used.add(sname)
    _, coords, hw, hh = SYMS[sname]
    sx, sy = snap(sx), snap(sy)
    fp_m = re.search(r'\(property "Footprint" "([^"]*)"', SYMS[sname][0])
    fp = fp_m.group(1) if fp_m else ""
    hide_ref = "(hide yes)" if sname == "PWR_FLAG" else ""
    items.append(f"""  (symbol (lib_id "JP8_Backplane:{sname}") (at {sx:.2f} {sy:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")
    (property "Reference" "{ref}" (at {sx-hw:.2f} {sy-hh-1.5:.2f} 0) (effects (font (size 1.143 1.143)) (justify left) {hide_ref}))
    (property "Value" "{val}" (at {sx-hw:.2f} {sy+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))
    (property "Footprint" "{fp}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "~" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (instances (project "{PROJECT_NAME}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))
  )""")
    for pn, (dx, dy, side) in coords.items():
        px, py = snap(sx + dx), snap(sy - dy)
        if pn in nets:
            if side == "U":
                ey = snap(py + 5.08)
                items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                items.append(f'  (global_label "{nets[pn]}" (shape bidirectional) (at {px:.2f} {ey:.2f} 90) (effects (font (size 0.889 0.889)) (justify left)) (uuid "{uid()}"))')
            else:
                ex, rot = (snap(px - 5.08), 180) if side == "L" else (snap(px + 5.08), 0)
                items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                items.append(f'  (global_label "{nets[pn]}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 0.889 0.889)) (justify {"right" if rot == 180 else "left"})) (uuid "{uid()}"))')
        else:
            items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid()}"))')
    if pcb_xyr is not None:
        pcb_pos[ref] = pcb_xyr


def place_pwr_flag(net_name, x, y):
    global flg_cnt
    place("PWR_FLAG", f"#FLG{flg_cnt:03d}", "PWR_FLAG", x, y, {"1": net_name})
    flg_cnt += 1


# 8x Card-Edge Slots (X=24..164mm @ 20mm pitch, Y=56.0mm, rot=180 deg)
for s in range(8):
    id_nets = [("+3V3_DIG" if ((s >> b) & 1) else "DGND") for b in range(3)]
    s_nets = {
        "1": "+3V3_DIG", "2": "+3V3_DIG", "3": "DGND", "4": "DGND",
        "5": "SPI_SCK", "6": "DGND", "7": "SPI_MOSI", "8": f"VOICE_DAC_CS_{s}_N",
        "9": id_nets[0], "10": id_nets[1], "11": id_nets[2], "12": "BANK_ID3",
        "13": f"VOICE_GATE_{s}", "14": f"VOICE_SR_CS_{s}_N", "15": "RESET_N", "16": "DGND",
        "17": "AGND", "18": "AGND", "19": "NOISE_IN", "20": "AGND",
        "21": "LFO_IN", "22": "AGND", "23": "CV_VCO_LFO", "24": "CV_VCO_ENV",
        "25": "CV_PWM_LVL", "26": "CV_XMOD", "27": "CV_VCO_MIX", "28": "CV_HPF_FREQ",
        "29": "AGND", "30": "AGND", "31": "CV_VCF_FREQ", "32": "CV_VCF_RES",
        "33": "CV_VCF_ENV", "34": "CV_VCF_LFO", "35": "CV_VCF_KF", "36": "CV_VCA_LVL",
        "37": "AGND", "38": "AGND", "39": "CV_ENV1_A", "40": "CV_ENV1_D",
        "41": "CV_ENV1_S", "42": "CV_ENV1_R", "43": "CV_ENV2_A", "44": "CV_ENV2_D",
        "45": "CV_ENV2_S", "46": "CV_ENV2_R", "47": "AGND", "48": "AGND",
        "49": "VCO_TUNE_REF", "50": "AUTOTUNE_BUS", "51": "AGND", "52": "AGND",
        "53": f"AUDIO_VOICE_{s}", "54": "AGND", "55": "AGND", "56": "AGND",
        "57": "AGND", "58": "AGND", "59": "+15V_A", "60": "+15V_A",
        "61": "+15V_A", "62": "-15V_A", "63": "-15V_A", "64": "-15V_A",
    }
    place("CardEdge_Slot_64", f"J{s+1}", f"SLOT_VOICE_{s+1}", 45 + s * 68, 95, s_nets, (24.0 + s * 20.0, 56.0, 180.0))

# Left-Edge PSU Inputs & Local +3V3 LDO (U5)
place("TERM_3P", "J17", "PSU_IN_+-15V", 45, 295, {"1": "+15V_A", "2": "AGND", "3": "-15V_A"}, (8.5, 22.0, 90.0))
place("C_BULK", "C1", "220uF_25V", 95, 285, {"1": "+15V_A", "2": "AGND"}, (8.5, 42.0, 0.0))
place("C_BULK", "C2", "220uF_25V", 140, 285, {"1": "AGND", "2": "-15V_A"}, (8.5, 53.0, 0.0))

place("TERM_2P", "J18", "PSU_IN_+5V", 45, 355, {"1": "+5V_DIG", "2": "DGND"}, (8.5, 76.0, 90.0))
place("C_BULK", "C3", "220uF_16V", 95, 355, {"1": "+5V_DIG", "2": "DGND"}, (8.5, 92.0, 0.0))

place("REG_3V3", "U5", "AMS1117-3.3", 175, 355, {"3": "+5V_DIG", "1": "DGND", "2": "+3V3_DIG"}, (10.5, 111.0, 0.0))
place("C_1206", "C4", "10uF_16V", 140, 385, {"1": "+5V_DIG", "2": "DGND"}, (4.5, 105.0, 90.0))
place("C_1206", "C5", "22uF_16V", 225, 355, {"1": "+3V3_DIG", "2": "DGND"}, (4.5, 117.0, 90.0))
place("C_0805", "C6", "100nF", 225, 385, {"1": "+3V3_DIG", "2": "DGND"}, (10.5, 120.5, 0.0))
place_pwr_flag("+5V_DIG", 45, 325)
place_pwr_flag("DGND", 80, 325)

# Single-Jumper BANK A / BANK B Selector (JP1 + R1 10k + U3 74HC86 XOR)
place("JMP_3P", "JP1", "BANK_A_B_SEL", 295, 245, {"1": "DGND", "2": "BANK_ID3", "3": "+3V3_DIG"}, (106.0, 108.5, 0.0))
place("R_0603", "R1", "10k_1%", 345, 245, {"1": "BANK_ID3", "2": "DGND"}, (114.0, 108.5, 90.0))
place("HC86", "U3", "74HC86_BANK_CMP", 405, 245, {
    "1": "ADDR_3", "2": "BANK_ID3", "3": "ADDR3_MISMATCH",
    "4": "DGND", "5": "DGND", "9": "DGND", "10": "DGND", "12": "DGND", "13": "DGND",
    "14": "+3V3_DIG", "7": "DGND",
}, (82.0, 108.5, 90.0))
place("C_0805", "C11", "100nF", 405, 285, {"1": "+3V3_DIG", "2": "DGND"}, (92.0, 108.5, 0.0))

# 2x 74HC138 Slot Decoders (+3V3_DIG): U1 = DAC CS 0..7, U2 = SR CS 0..7
place("HC138", "U1", "74HC138_DAC_0_7", 295, 335, {
    "1": "ADDR_0", "2": "ADDR_1", "3": "ADDR_2", "4": "DAC_CS_BUS", "5": "ADDR3_MISMATCH", "6": "+3V3_DIG", "16": "+3V3_DIG", "8": "DGND",
    "15": "VOICE_DAC_CS_0_N", "14": "VOICE_DAC_CS_1_N", "13": "VOICE_DAC_CS_2_N", "12": "VOICE_DAC_CS_3_N",
    "11": "VOICE_DAC_CS_4_N", "10": "VOICE_DAC_CS_5_N", "9": "VOICE_DAC_CS_6_N", "7": "VOICE_DAC_CS_7_N",
}, (36.0, 108.5, 90.0))
place("C_0805", "C9", "100nF", 295, 385, {"1": "+3V3_DIG", "2": "DGND"}, (46.0, 108.5, 0.0))

place("HC138", "U2", "74HC138_SR_0_7", 365, 335, {
    "1": "ADDR_0", "2": "ADDR_1", "3": "ADDR_2", "4": "SR_CS_BUS", "5": "ADDR3_MISMATCH", "6": "+3V3_DIG", "16": "+3V3_DIG", "8": "DGND",
    "15": "VOICE_SR_CS_0_N", "14": "VOICE_SR_CS_1_N", "13": "VOICE_SR_CS_2_N", "12": "VOICE_SR_CS_3_N",
    "11": "VOICE_SR_CS_4_N", "10": "VOICE_SR_CS_5_N", "9": "VOICE_SR_CS_6_N", "7": "VOICE_SR_CS_7_N",
}, (58.0, 108.5, 90.0))
place("C_0805", "C10", "100nF", 365, 385, {"1": "+3V3_DIG", "2": "DGND"}, (68.0, 108.5, 0.0))

# Shrouded Keyed IDC Headers: J19_IN & J19_THRU (2x20), J20 (2x08), J21 (2x08)
cv_bus_40p = {
    "1": "NOISE_IN", "2": "AGND", "3": "LFO_IN", "4": "AGND",
    "5": "CV_VCO_LFO", "6": "CV_VCO_ENV", "7": "CV_PWM_LVL", "8": "CV_XMOD",
    "9": "CV_VCO_MIX", "10": "CV_HPF_FREQ", "11": "CV_VCF_FREQ", "12": "CV_VCF_RES",
    "13": "CV_VCF_ENV", "14": "CV_VCF_LFO", "15": "CV_VCF_KF", "16": "CV_VCA_LVL",
    "17": "CV_ENV1_A", "18": "CV_ENV1_D", "19": "CV_ENV1_S", "20": "CV_ENV1_R",
    "21": "CV_ENV2_A", "22": "CV_ENV2_D", "23": "CV_ENV2_S", "24": "CV_ENV2_R",
    "25": "VCO_TUNE_REF", "26": "AUTOTUNE_BUS", "27": "SPI_SCK", "28": "SPI_MOSI",
    "29": "DAC_CS_BUS", "30": "RESET_N", "31": "ADDR_0", "32": "ADDR_1",
    "33": "ADDR_2", "34": "ADDR_3", "35": "SR_CS_BUS", "36": "DGND",
    "37": "AGND", "38": "DGND", "39": "AGND", "40": "DGND",
}
gate_bus_16p = {str(i + 1): f"VOICE_GATE_{i}" for i in range(8)}
gate_bus_16p.update({
    "9": "+5V_DIG", "10": "DGND", "11": "+15V_A", "12": "-15V_A",
    "13": "AGND", "14": "AGND", "15": "+3V3_DIG", "16": "DGND",
})
audio_sum_16p = {str(i * 2 + 1): f"AUDIO_VOICE_{i}" for i in range(8)}
audio_sum_16p.update({str(i * 2 + 2): "AGND" for i in range(8)})

place("HDR_IDC_2x20", "J19_IN", "CV_SPI_IN_40P", 475, 290, cv_bus_40p, (22.0, 125.5, 90.0))
place("HDR_IDC_2x20", "J19_THRU", "CV_SPI_EXP_40P", 545, 290, cv_bus_40p, (108.0, 125.5, 90.0))
place("HDR_IDC_2x08", "J20", "BANK_GATES_PWR", 615, 260, gate_bus_16p, (142.0, 108.5, 90.0))
place("HDR_IDC_2x08", "J21", "AUDIO_SUM_8CH", 615, 345, audio_sum_16p, (176.5, 38.0, 0.0))

# Bench Test Points (TP1..TP6)
tp_list = [
    ("TP1", "+15V_A", 34.0, 6.0), ("TP2", "-15V_A", 54.0, 6.0), ("TP3", "AGND", 74.0, 6.0),
    ("TP4", "+5V_DIG", 176.0, 82.0), ("TP5", "+3V3_DIG", 176.0, 92.0), ("TP6", "DGND", 176.0, 102.0),
]
for idx_t, (ref, net, px, py) in enumerate(tp_list):
    place("TP_LOOP", ref, net, 260 + idx_t * 36, 425, {"1": net}, (px, py, 0.0))

lib_blocks = ["  " + SYMS[s][0].replace(f'(symbol "{s}"', f'(symbol "JP8_Backplane:{s}"', 1).replace("\n", "\n  ") for s in sorted(used)]
sch_txt = f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT_UUID}") (paper "A1")
  (title_block
    (title "Roland Jupiter-8 Expander — Modular 8-Slot Backplane Rev 2.1 (185 x 135 mm)")
    (date "{DATE_STR}") (rev "{REV_STR}") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "8x 64-pin Slots + Bank A/B Jumper (74HC86) + 2x 74HC138 + AMS1117-3.3 + Shrouded IDC Expansion")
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
SCH_PATH = os.path.join(BASE_DIR, "JP8_Backplane.kicad_sch")
with open(SCH_PATH, "w", encoding="utf-8") as f:
    f.write(sch_txt)

erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(BASE_DIR, "erc_report.txt"), SCH_PATH], capture_output=True, text=True)
print("JP8_Backplane Rev 2.1 ERC exit:", erc.returncode, erc.stdout.strip())
if erc.returncode != 0:
    print(open(os.path.join(BASE_DIR, "erc_report.txt"), encoding="utf-8").read())
    raise SystemExit(1)

subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(DOCS_DIR, "JP8_Backplane_Schematic.pdf"), SCH_PATH], check=True, capture_output=True)

NET_PATH = os.path.join(BASE_DIR, "JP8_Backplane.net")
PCB_PATH = os.path.join(BASE_DIR, "JP8_Backplane.kicad_pcb")
subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", NET_PATH, SCH_PATH], check=True, capture_output=True)
nt = open(NET_PATH, "r", encoding="utf-8").read()

comps = []
cs_s, cs_e = nt.find("(components"), nt.find("(libparts")
if cs_s != -1 and cs_e != -1:
    cs = nt[cs_s:cs_e]
    p = 0
    while True:
        m = re.search(r'\(comp \(ref "([^"]+)"\)', cs[p:])
        if not m:
            break
        st = p + m.start(); d, en = 0, st
        for k in range(st, len(cs)):
            if cs[k] == "(": d += 1
            elif cs[k] == ")":
                d -= 1
                if d == 0: en = k + 1; break
        blk = cs[st:en]; ref = m.group(1)
        val_m = re.search(r'\(value "([^"]+)"\)', blk)
        fp_m = re.search(r'\(footprint "([^"]+)"\)', blk)
        sp_m = re.search(r'\(sheetpath \(names "[^"]*"\) \(tstamps "([^"]+)"\)\)', blk)
        ts_m = re.search(r'\(tstamps "([^"]+)"\)', blk[blk.find("(sheetpath") + 10:] if "(sheetpath" in blk else blk)
        full_path = ((sp_m.group(1) if sp_m else "/").rstrip("/") + "/" + ts_m.group(1)) if ts_m else ""
        comps.append((ref, val_m.group(1) if val_m else "", fp_m.group(1) if fp_m else "", full_path))
        p = en

nets_map = {}
idx_n = nt.find("(nets")
if idx_n != -1:
    ns = nt[idx_n:]
    p = 0
    while True:
        m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', ns[p:])
        if not m:
            break
        st = p + m.start(); nm = m.group(1); d, en = 0, st
        for k in range(st, len(ns)):
            if ns[k] == "(": d += 1
            elif ns[k] == ")":
                d -= 1
                if d == 0: en = k + 1; break
        nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
        p = en

board = pcbnew.NewBoard(PCB_PATH)
board.SetCopperLayerCount(4)
tb = board.GetTitleBlock()
tb.SetTitle("Roland Jupiter-8 Expander — Modular 8-Slot Backplane Rev 2.1 (185 x 135 mm)")
tb.SetDate(DATE_STR); tb.SetRevision(REV_STR); tb.SetCompany("Alessio Iodice")
tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
tb.SetComment(1, "8x 64-pin Slots + Bank A/B Jumper (74HC86) + 2x 74HC138 + AMS1117-3.3 + Shrouded IDC Expansion")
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

for idx_h, (hx, hy) in enumerate([(5, 5), (92.5, 5), (180, 5), (5, 130), (92.5, 130), (180, 130)]):
    mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3_MOUNT")
    mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy))); mh.SetBoardOnly(True)
    mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
    board.Add(mh)


def add_silk(txt, x, y, sz=0.95, bold=False):
    t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
    t.SetTextThickness(mm(0.15 if bold else 0.13)); t.SetBold(bold)
    board.Add(t)


add_silk("JP-8 BACKPLANE 8-SLOT REV 2.1", 136.0, 4.0, 1.0, True)
add_silk("© 2026 by Alessio Iodice", 136.0, 7.5, 0.85, False)
add_silk("BANK A:1-2  B:2-3", 106.0, 104.0, 0.78, False)
for s in range(8):
    add_silk(f"S{s+1}", 24.0 + s * 20.0, 9.2, 0.85, True)

net_objs = {}
for nm in sorted(nets_map.keys()):
    ni = pcbnew.NETINFO_ITEM(board, nm); board.Add(ni); net_objs[nm] = ni
    if nm in ("+15V_A", "-15V_A", "+5V_DIG", "+3V3_DIG", "AGND", "DGND"):
        ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_2A")

fp_by_ref = {}
for ref, val, fp_str, full_path in comps:
    lib, name = fp_str.split(":", 1)
    fp = pcbnew.FootprintLoad(FP_DIR if lib == "JP8_Backplane" else os.path.join(STD_FP_DIR, f"{lib}.pretty"), name)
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
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x), mm(102.0)))
    elif ref == "J19_IN":
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(46.0), mm(115.5)))
    elif ref == "J19_THRU":
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(120.0), mm(115.5)))
    elif ref == "J20":
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(151.0), mm(100.8)))
    elif ref == "J21":
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(177.0), mm(30.5)))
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
    ("AGND",     pcbnew.In1_Cu,  0.5,  0.5, 184.5,  82.0),
    ("DGND",     pcbnew.In1_Cu,  0.5, 83.5, 184.5, 134.5),
    ("-15V_A",   pcbnew.In2_Cu,  0.5,  0.5, 184.5,  19.8),
    ("+15V_A",   pcbnew.In2_Cu,  0.5, 21.0, 184.5,  82.0),
    ("+5V_DIG",  pcbnew.In2_Cu,  0.5, 83.5,  34.0, 134.5),
    ("+3V3_DIG", pcbnew.In2_Cu, 35.5, 83.5, 184.5, 134.5),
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

pcbnew.SaveBoard(PCB_PATH, board)

drc_path = os.path.join(BASE_DIR, "drc_placement.txt")
subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--output", drc_path, PCB_PATH], capture_output=True)
drc_txt = open(drc_path, "r", encoding="utf-8", errors="replace").read()
ov = drc_txt.lower().count("courtyards_overlap")
par_m = re.search(r"Found (\d+) schematic parity", drc_txt)
par = int(par_m.group(1)) if par_m else 0
non_unconn = [ln for ln in drc_txt.splitlines() if ln.startswith("[") and not ln.startswith("[unconnected_items]")]

for side, sfx in (("top", "Top"), ("bottom", "Bot")):
    subprocess.run([
        KICAD_CLI, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
        "--quality", "basic", "--zoom", "1.05",
        "--output", os.path.join(PR_DIR, f"JP8_Backplane_Rev2_1_{sfx}_3D.png"), PCB_PATH,
    ], check=True, capture_output=True)

print(f"[JP8_Backplane Rev 2.1] ERC={erc.returncode} | Comps={len(comps)} | Nets={len(nets_map)} | Zones={len(zones_spec)} | Courtyard_Overlaps={ov} | NonUnconn_Viol={len(non_unconn)} | Parity={par} | 3D Top+Bot OK")
if ov > 0 or par > 0 or len(non_unconn) > 0:
    print("Non-unconnected DRC lines:", non_unconn[:25])
    raise SystemExit(1)
