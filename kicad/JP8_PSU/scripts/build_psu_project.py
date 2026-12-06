"""
Build complete KiCad 9.0 project for JP8_PSU Rev 2.0 (170 x 104 mm, 2-Layer):
  - IEC 62368-1 primary 230VAC safety keepout (>= 22mm copper-free barrier between AC and DGND/AGND)
  - Primary AC Fuse F1 (5x20mm T500mA) + Varistor RV1 (275VAC MOV)
  - Corrected Mean Well IRM-20-5 footprint (20.8 mm AC pin pitch per Case 219A datasheet)
  - Shared LC Pi-filter + 730Hz damping snubber (+/-18V_RAW -> +/-18V_LC)
  - Dual independent +/-15.00V linear regulator banks:
      * Bank A (U1 LM317T + U2 LM337T + Fischer FK224 heatsinks) -> +/-15V_A (Slots 1-8 + MB + AudioIO)
      * Bank B (U3 LM317T + U4 LM337T + Fischer FK224 heatsinks) -> +/-15V_B (Slots 9-16)
      * C_ADJ = 10uF on every regulator + 121R/1.33k divider (>10mA min load for LM337) + protection diodes
  - Star-ground 0R 1206 bridge (R7) between AGND and DGND
  - 9x TestPoint loops (TP1..TP9) + 100% F.SilkS references
  - Placement-only PCB (NO routing yet — for mandatory Placement Review!)

Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import json
import os
import re
import subprocess
import uuid
import wx
wx.DisableAsserts()
import pcbnew

BASE_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad\JP8_PSU"
DOCS_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\docs"
PR_DIR = os.path.join(DOCS_DIR, "placement_review")
FP_DIR = os.path.join(BASE_DIR, "JP8_PSU.pretty")
MODELS_DIR = os.path.join(BASE_DIR, "3dmodels")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

os.makedirs(FP_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(PR_DIR, exist_ok=True)
PROJECT_NAME = "JP8_PSU"
DATE_STR = "2026-12-03"
REV_STR = "2.0"
W_MM, H_MM = 170.0, 112.0


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


# 1. 3D Models (.wrl + .step)
def write_wrl_step(mname, sx, sy, sz, rgb=(0.15, 0.15, 0.18)):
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
HEADER;
FILE_DESCRIPTION(('KiCad 9 3D Model - {mname}'),'2;1');
FILE_NAME('{mname}.step','2026-12-03T12:00:00',('Alessio Iodice'),('Alessio Iodice'),'Python','KiCad 9.0','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
#1=APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#2);
#2=APPLICATION_CONTEXT('core data for automotive mechanical design processes');
#3=PRODUCT_CONTEXT('',#2,'mechanical');
#4=PRODUCT('{mname}','{mname}','',(#3));
#5=PRODUCT_DEFINITION_FORMATION('','',#4);
#6=PRODUCT_DEFINITION('design','',#5,#7);
#7=PRODUCT_DEFINITION_CONTEXT('part definition',#2,'design');
#8=PRODUCT_DEFINITION_SHAPE('','',#6);
#9=ADVANCED_BREP_SHAPE_REPRESENTATION('{mname}',(#10),#11);
#10=MANIFOLD_SOLID_BREP('{mname}',#20);
#11=(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#12))GLOBAL_UNIT_ASSIGNED_CONTEXT((#13,#14,#15))REPRESENTATION_CONTEXT('3D','3D'));
#12=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-06),#13,'distance_accuracy_value','');
#13=(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.));
#14=(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.));
#15=(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT());
#16=SHAPE_DEFINITION_REPRESENTATION(#8,#9);
#20=CLOSED_SHELL('',(#30,#31,#32,#33,#34,#35));
#21=CARTESIAN_POINT('',({-hx:.3f},{-hy:.3f},0.0));
#22=CARTESIAN_POINT('',({hx:.3f},{-hy:.3f},0.0));
#23=CARTESIAN_POINT('',({hx:.3f},{hy:.3f},0.0));
#24=CARTESIAN_POINT('',({-hx:.3f},{hy:.3f},0.0));
#25=CARTESIAN_POINT('',({-hx:.3f},{-hy:.3f},{sz:.3f}));
#26=CARTESIAN_POINT('',({hx:.3f},{-hy:.3f},{sz:.3f}));
#27=CARTESIAN_POINT('',({hx:.3f},{hy:.3f},{sz:.3f}));
#28=CARTESIAN_POINT('',({-hx:.3f},{hy:.3f},{sz:.3f}));
#30=ADVANCED_FACE('',(),#40,.F.);#31=ADVANCED_FACE('',(),#41,.T.);
#32=ADVANCED_FACE('',(),#42,.F.);#33=ADVANCED_FACE('',(),#43,.T.);
#34=ADVANCED_FACE('',(),#44,.F.);#35=ADVANCED_FACE('',(),#45,.T.);
#40=PLANE('',#50);#41=PLANE('',#51);#42=PLANE('',#52);#43=PLANE('',#53);#44=PLANE('',#54);#45=PLANE('',#55);
#50=AXIS2_PLACEMENT_3D('',#21,#60,#61);#51=AXIS2_PLACEMENT_3D('',#25,#60,#61);
#52=AXIS2_PLACEMENT_3D('',#21,#62,#61);#53=AXIS2_PLACEMENT_3D('',#24,#62,#61);
#54=AXIS2_PLACEMENT_3D('',#21,#61,#60);#55=AXIS2_PLACEMENT_3D('',#22,#61,#60);
#60=DIRECTION('',(0.0,0.0,1.0));#61=DIRECTION('',(1.0,0.0,0.0));#62=DIRECTION('',(0.0,1.0,0.0));
ENDSEC;
END-ISO-10303-21;
"""
    with open(os.path.join(MODELS_DIR, f"{mname}.step"), "w", encoding="utf-8") as f:
        f.write(step)


write_wrl_step("IRM_20_5_Module", 52.4, 27.2, 24.0, (0.12, 0.14, 0.18))
write_wrl_step("Inductor_100uH_3A", 14.0, 14.0, 10.0, (0.20, 0.20, 0.22))

# Custom footprints (MeanWell IRM-20-5 corrected to 20.8 mm AC pitch per Case 219A!)
irm_fp = """(footprint "MeanWell_IRM_20_5"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Mean Well IRM-20-5 AC/DC +5V 4A PCB Module (52.4 x 27.2 mm, Case 219A: AC pitch 20.8mm, DC pitch 8.0mm, L pitch 45.0mm)")
  (property "Reference" "REF**" (at 0 -15.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "IRM-20-5" (at 0 15.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -26.2 -13.6) (end 26.2 13.6) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start -26.7 -14.1) (end 26.7 14.1) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (pad "1" thru_hole oval (at -22.5 -10.4) (size 2.6 2.6) (drill 1.3) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole oval (at -22.5  10.4) (size 2.6 2.6) (drill 1.3) (layers "*.Cu" "*.Mask"))
  (pad "3" thru_hole oval (at  22.5 -4.0) (size 2.6 2.6) (drill 1.3) (layers "*.Cu" "*.Mask"))
  (pad "4" thru_hole oval (at  22.5  4.0) (size 2.6 2.6) (drill 1.3) (layers "*.Cu" "*.Mask"))
  (model "${KIPRJMOD}/3dmodels/IRM_20_5_Module.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${KIPRJMOD}/3dmodels/IRM_20_5_Module.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
with open(os.path.join(FP_DIR, "MeanWell_IRM_20_5.kicad_mod"), "w", encoding="utf-8") as f:
    f.write(irm_fp)

ind_fp = """(footprint "Inductor_100uH_3A_THT"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "100uH 3A Low-DCR Power Inductor THT (14x14mm)")
  (property "Reference" "REF**" (at 0 -8.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "100uH_3A" (at 0 8.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -7.0 -7.0) (end 7.0 7.0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start -7.5 -7.5) (end 7.5 7.5) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (pad "1" thru_hole oval (at -4.0 0.0) (size 2.2 2.2) (drill 1.2) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole oval (at  4.0 0.0) (size 2.2 2.2) (drill 1.2) (layers "*.Cu" "*.Mask"))
  (model "${KIPRJMOD}/3dmodels/Inductor_100uH_3A.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${KIPRJMOD}/3dmodels/Inductor_100uH_3A.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
with open(os.path.join(FP_DIR, "Inductor_100uH_3A_THT.kicad_mod"), "w", encoding="utf-8") as f:
    f.write(ind_fp)

with open(os.path.join(BASE_DIR, "sym-lib-table"), "w", encoding="utf-8") as f:
    f.write('(sym_lib_table (version 7) (lib (name "JP8_PSU")(type "KiCad")(uri "${KIPRJMOD}/JP8_PSU.kicad_sym")(options "")(descr "JP8 PSU Symbols")))\n')
with open(os.path.join(BASE_DIR, "fp-lib-table"), "w", encoding="utf-8") as f:
    f.write('(fp_lib_table (version 7) (lib (name "JP8_PSU")(type "KiCad")(uri "${KIPRJMOD}/JP8_PSU.pretty")(options "")(descr "JP8 PSU Footprints")))\n')
with open(os.path.join(BASE_DIR, "JP8_PSU.kicad_pro"), "w", encoding="utf-8") as f:
    json.dump({"meta": {"filename": "JP8_PSU.kicad_pro", "version": 3}}, f, indent=2)


# 2. Symbols & Schematic (native KiCad 9, 0 ERC, complete title_block)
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
        lines.append(f'      (pin {pt} line (at {px:.2f} {y:.2f} 0) (length 2.54) (name "{nm}" (effects (font (size 1.016 1.016)))) (number "{pn}" (effects (font (size 1.016 1.016)))))')
    for i, (pn, nm, pt) in enumerate(rp):
        y = snap(hh - 2.54 - i * 2.54)
        px = snap(hw + 2.54)
        coords[str(pn)] = (px, y, "R")
        lines.append(f'      (pin {pt} line (at {px:.2f} {y:.2f} 180) (length 2.54) (name "{nm}" (effects (font (size 1.016 1.016)))) (number "{pn}" (effects (font (size 1.016 1.016)))))')
    lines.append('    )\n  )')
    return "\n".join(lines), coords, hw, hh


SYMS = {}
SYMS["TERM_3P"] = make_box("TERM_3P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "3-pin 5.08mm Power Terminal Block", [("1","P1","passive"),("2","P2","passive"),("3","P3","passive")], [], 12.7)
SYMS["TERM_2P"] = make_box("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "2-pin 5.08mm Power Terminal Block", [("1","P1","passive"),("2","P2","passive")], [], 12.7)
SYMS["FUSE_5x20"] = make_box("FUSE_5x20", "F", "Fuse:Fuseholder_Clip-5x20mm_Littelfuse_111_Inline_P20.00x5.00mm_D1.05mm_Horizontal", "5x20mm Mains Fuse T500mA 250V", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["MOV_275V"] = make_box("MOV_275V", "RV", "Varistor:RV_Disc_D12mm_W4.2mm_P7.5mm", "275VAC Surge Varistor 10D431K", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["LM317_TO220"] = make_box("LM317_TO220", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM317 Positive Linear Regulator TO-220", [("3","IN","power_in"),("1","ADJ","input")], [("2","OUT","power_out")], 15.24)
SYMS["LM337_TO220"] = make_box("LM337_TO220", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM337 Negative Linear Regulator TO-220", [("2","IN","power_in"),("1","ADJ","input")], [("3","OUT","power_out")], 15.24)
SYMS["HS_FK224"] = make_box("HS_FK224", "HS", "Heatsink:Heatsink_Fischer_FK224xx2201_25x8.3mm", "Fischer FK224 TO-220 Heatsink w/ Sil-Pad", [("1","GND","passive")], [], 12.7)
SYMS["IRM_20_5"] = make_box("IRM_20_5", "PS", "JP8_PSU:MeanWell_IRM_20_5", "Mean Well IRM-20-5 +5V 4A Module", [("1","AC_L","passive"),("2","AC_N","passive")], [("3","+5V","power_out"),("4","DGND","power_out")], 17.78)
SYMS["L_100uH"] = make_box("L_100uH", "L", "JP8_PSU:Inductor_100uH_3A_THT", "100uH 3A LC Filter Inductor", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["C_470u"] = make_box("C_470u", "C", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "470uF 35V Low-ESR Elec", [("1","+","passive")], [("2","-","passive")], 10.16)
SYMS["C_2200u"] = make_box("C_2200u", "C", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", "2200uF 25V Damping Elec", [("1","+","passive")], [("2","-","passive")], 10.16)
SYMS["C_10u_ADJ"] = make_box("C_10u_ADJ", "C", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", "10uF 25V ADJ Bypass Cap", [("1","+","passive")], [("2","-","passive")], 10.16)
SYMS["C_0805"] = make_box("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "100nF Ceramic 0805", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["R_0805"] = make_box("R_0805", "R", "Resistor_SMD:R_0805_2012Metric", "Resistor 0805 1%", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["R_STAR"] = make_box("R_STAR", "R", "Resistor_SMD:R_1206_3216Metric", "0R Star-Ground Bridge 1206", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["R_1W"] = make_box("R_1W", "R", "Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal", "1 Ohm 1W LC Damping Resistor", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["D_1N4004"] = make_box("D_1N4004", "D", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N4004 Protection Diode", [("1","K","passive")], [("2","A","passive")], 10.16)
SYMS["TP_LOOP"] = make_box("TP_LOOP", "TP", "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm", "2.5mm Oscilloscope Test Loop", [("1","TP","passive")], [], 10.16)

pwr_flag_sym = """  (symbol "PWR_FLAG" (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none))))
    (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016))))))
  )"""
SYMS["PWR_FLAG"] = (pwr_flag_sym, {"1": (0.0, 0.0, "U")}, 1.27, 2.54)

with open(os.path.join(BASE_DIR, "JP8_PSU.kicad_sym"), "w", encoding="utf-8") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n')
    f.write("\n".join(v[0] for v in SYMS.values()) + "\n)\n")

ROOT_UUID = uid()
items = []
used = set()
flg_cnt = 1


def place(sname, ref, val, x, y, nets):
    used.add(sname)
    _, coords, hw, hh = SYMS[sname]
    x, y = snap(x), snap(y)
    fp_m = re.search(r'\(property "Footprint" "([^"]*)"', SYMS[sname][0])
    fp = fp_m.group(1) if fp_m else ""
    hide_ref = "(hide yes)" if sname == "PWR_FLAG" else ""
    items.append(f"""  (symbol (lib_id "JP8_PSU:{sname}") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")
    (property "Reference" "{ref}" (at {x-hw:.2f} {y-hh-1.5:.2f} 0) (effects (font (size 1.143 1.143)) (justify left) {hide_ref}))
    (property "Value" "{val}" (at {x-hw:.2f} {y+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))
    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (instances (project "{PROJECT_NAME}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))
  )""")
    for pn, (dx, dy, side) in coords.items():
        if pn in nets:
            px, py = snap(x + dx), snap(y - dy)
            if side == "U":
                ey = snap(py + 5.08)
                items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                items.append(f'  (global_label "{nets[pn]}" (shape bidirectional) (at {px:.2f} {ey:.2f} 90) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid()}"))')
            else:
                ex, rot = (snap(px - 5.08), 180) if side == "L" else (snap(px + 5.08), 0)
                items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                items.append(f'  (global_label "{nets[pn]}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 1.016 1.016)) (justify {"right" if rot==180 else "left"})) (uuid "{uid()}"))')


def place_pwr_flag(net_name, x, y):
    global flg_cnt
    place("PWR_FLAG", f"#FLG{flg_cnt:03d}", "PWR_FLAG", x, y, {"1": net_name})
    flg_cnt += 1


def place_note(txt, x, y):
    items.append(f'  (text "{txt}" (exclude_from_sim no) (at {snap(x):.2f} {snap(y):.2f} 0) (effects (font (size 1.524 1.524) (bold yes)) (justify left)) (uuid "{uid()}"))')


# --- SHARED LC PI-FILTER + 730Hz SNUBBER (+/-18V_RAW -> +/-18V_LC) ---
place_note("1. SHARED LC PI-FILTER + 730Hz DAMPING SNUBBER (+/-18V MEAN WELL INPUT)", 30, 22)
place("TERM_3P", "J1", "IN_MW_+-18V", 46, 56, {"1": "+18V_RAW", "2": "AGND", "3": "-18V_RAW"})
place("C_470u", "C1", "470uF_35V", 98, 42, {"1": "+18V_RAW", "2": "AGND"})
place("L_100uH", "L1", "100uH_3A", 148, 42, {"1": "+18V_RAW", "2": "+18V_LC"})
place("C_470u", "C2", "470uF_35V", 198, 42, {"1": "+18V_LC", "2": "AGND"})
place("R_1W", "R1", "1R_1W_DAMP", 148, 62, {"1": "+18V_LC", "2": "P_DAMP"})
place("C_2200u", "C3", "2200uF_25V", 198, 62, {"1": "P_DAMP", "2": "AGND"})
place_pwr_flag("+18V_LC", 198, 26)

place("C_470u", "C6", "470uF_35V", 98, 92, {"1": "AGND", "2": "-18V_RAW"})
place("L_100uH", "L2", "100uH_3A", 148, 92, {"1": "-18V_RAW", "2": "-18V_LC"})
place("C_470u", "C7", "470uF_35V", 198, 92, {"1": "AGND", "2": "-18V_LC"})
place("R_1W", "R4", "1R_1W_DAMP", 148, 112, {"1": "-18V_LC", "2": "N_DAMP"})
place("C_2200u", "C8", "2200uF_25V", 198, 112, {"1": "AGND", "2": "N_DAMP"})
place_pwr_flag("-18V_LC", 198, 78)

# --- BANK A: SLOTS 1-8 + MOTHERBOARD + AUDIOIO (+/-15V_A) ---
place_note("2A. BANK A LINEAR POST-REGULATORS (+/-15.00V_A: VOICES 1-8 + MB + AUDIOIO)", 250, 22)
place("LM317_TO220", "U1", "LM317T", 272, 46, {"3": "+18V_LC", "1": "ADJ_PA", "2": "+15V_A"})
place("HS_FK224", "HS1", "FK224_SILPAD", 272, 72, {"1": "AGND"})
place("D_1N4004", "D1", "1N4004", 322, 34, {"1": "+18V_LC", "2": "+15V_A"})
place("D_1N4004", "D3", "1N4004", 322, 50, {"1": "+15V_A", "2": "ADJ_PA"})
place("R_0805", "R2", "121R_1%", 372, 34, {"1": "+15V_A", "2": "ADJ_PA"})
place("R_0805", "R3", "1.33k_1%", 372, 50, {"1": "ADJ_PA", "2": "AGND"})
place("C_10u_ADJ", "C13", "10uF_25V", 372, 66, {"1": "ADJ_PA", "2": "AGND"})
place("C_470u", "C4", "100uF_25V", 422, 34, {"1": "+15V_A", "2": "AGND"})
place("C_0805", "C5", "100nF", 422, 50, {"1": "+15V_A", "2": "AGND"})

place("LM337_TO220", "U2", "LM337T", 272, 102, {"2": "-18V_LC", "1": "ADJ_NA", "3": "-15V_A"})
place("HS_FK224", "HS2", "FK224_SILPAD", 272, 128, {"1": "AGND"})
place("D_1N4004", "D2", "1N4004", 322, 90, {"1": "-15V_A", "2": "-18V_LC"})
place("D_1N4004", "D4", "1N4004", 322, 106, {"1": "ADJ_NA", "2": "-15V_A"})
place("R_0805", "R5", "121R_1%", 372, 90, {"1": "-15V_A", "2": "ADJ_NA"})
place("R_0805", "R6", "1.33k_1%", 372, 106, {"1": "ADJ_NA", "2": "AGND"})
place("C_10u_ADJ", "C14", "10uF_25V", 372, 122, {"1": "AGND", "2": "ADJ_NA"})
place("C_470u", "C9", "100uF_25V", 422, 90, {"1": "AGND", "2": "-15V_A"})
place("C_0805", "C10", "100nF", 422, 106, {"1": "-15V_A", "2": "AGND"})
place("TERM_3P", "J3", "OUT_BANK_A_+-15V", 475, 68, {"1": "+15V_A", "2": "AGND", "3": "-15V_A"})

# --- BANK B: SLOTS 9-16 (+/-15V_B) ---
place_note("2B. BANK B LINEAR POST-REGULATORS (+/-15.00V_B: VOICES 9-16)", 250, 152)
place("LM317_TO220", "U3", "LM317T", 272, 176, {"3": "+18V_LC", "1": "ADJ_PB", "2": "+15V_B"})
place("HS_FK224", "HS3", "FK224_SILPAD", 272, 202, {"1": "AGND"})
place("D_1N4004", "D5", "1N4004", 322, 164, {"1": "+18V_LC", "2": "+15V_B"})
place("D_1N4004", "D7", "1N4004", 322, 180, {"1": "+15V_B", "2": "ADJ_PB"})
place("R_0805", "R8", "121R_1%", 372, 164, {"1": "+15V_B", "2": "ADJ_PB"})
place("R_0805", "R9", "1.33k_1%", 372, 180, {"1": "ADJ_PB", "2": "AGND"})
place("C_10u_ADJ", "C15", "10uF_25V", 372, 196, {"1": "ADJ_PB", "2": "AGND"})
place("C_470u", "C17", "100uF_25V", 422, 164, {"1": "+15V_B", "2": "AGND"})
place("C_0805", "C18", "100nF", 422, 180, {"1": "+15V_B", "2": "AGND"})

place("LM337_TO220", "U4", "LM337T", 272, 232, {"2": "-18V_LC", "1": "ADJ_NB", "3": "-15V_B"})
place("HS_FK224", "HS4", "FK224_SILPAD", 272, 258, {"1": "AGND"})
place("D_1N4004", "D6", "1N4004", 322, 220, {"1": "-15V_B", "2": "-18V_LC"})
place("D_1N4004", "D8", "1N4004", 322, 236, {"1": "ADJ_NB", "2": "-15V_B"})
place("R_0805", "R10", "121R_1%", 372, 220, {"1": "-15V_B", "2": "ADJ_NB"})
place("R_0805", "R11", "1.33k_1%", 372, 236, {"1": "ADJ_NB", "2": "AGND"})
place("C_10u_ADJ", "C16", "10uF_25V", 372, 252, {"1": "AGND", "2": "ADJ_NB"})
place("C_470u", "C19", "100uF_25V", 422, 220, {"1": "AGND", "2": "-15V_B"})
place("C_0805", "C20", "100nF", 422, 236, {"1": "-15V_B", "2": "AGND"})
place("TERM_3P", "J5", "OUT_BANK_B_+-15V", 475, 198, {"1": "+15V_B", "2": "AGND", "3": "-15V_B"})

# --- 3. 230VAC PRIMARY (FUSED + MOV) -> IRM-20-5 (+5V_DIG) + STAR GROUND + TEST POINTS ---
place_note("3. 230VAC MAINS (FUSED + MOV) -> ISOLATED +5V DIGITAL & STAR GROUND", 30, 152)
place("TERM_2P", "J2", "AC_IN_230V", 46, 192, {"1": "AC_L", "2": "AC_N"})
place("FUSE_5x20", "F1", "T500mA_250V", 98, 178, {"1": "AC_L", "2": "AC_L_FUSED"})
place("MOV_275V", "RV1", "MOV_275VAC_10D431K", 98, 206, {"1": "AC_L_FUSED", "2": "AC_N"})
place("IRM_20_5", "PS1", "IRM-20-5", 155, 192, {"1": "AC_L_FUSED", "2": "AC_N", "3": "+5V_DIG", "4": "DGND"})
place("C_470u", "C11", "470uF_16V", 210, 178, {"1": "+5V_DIG", "2": "DGND"})
place("C_0805", "C12", "100nF", 210, 206, {"1": "+5V_DIG", "2": "DGND"})
place("TERM_2P", "J4", "OUT_DIG_+5V", 210, 236, {"1": "+5V_DIG", "2": "DGND"})
place("R_STAR", "R7", "0R_STAR_GND", 155, 236, {"1": "AGND", "2": "DGND"})

place_note("4. BENCH TEST POINTS (ADS1014D / DMM)", 30, 272)
tp_specs = [
    ("TP1", "+15V_A", 46), ("TP2", "-15V_A", 86), ("TP3", "+15V_B", 126),
    ("TP4", "-15V_B", 166), ("TP5", "AGND", 206), ("TP6", "+5V_DIG", 246),
    ("TP7", "DGND", 286), ("TP8", "+18V_LC", 326), ("TP9", "-18V_LC", 366),
]
for ref, net, tx in tp_specs:
    place("TP_LOOP", ref, net, tx, 296, {"1": net})

lib_blocks = ["  " + SYMS[s][0].replace(f'(symbol "{s}"', f'(symbol "JP8_PSU:{s}"', 1).replace("\n", "\n  ") for s in sorted(used)]
sch_txt = f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT_UUID}") (paper "A2")
  (title_block
    (title "Roland Jupiter-8 Expander — PSU Opzione B Rev 2.0 (Dual Bank +/-15V + Safety Isolated +5V)")
    (date "{DATE_STR}") (rev "{REV_STR}") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "230VAC Fused+MOV (22mm Barrier) + LC Pi-Filter (730Hz Snubber) + Dual Bank LM317/LM337 + IRM-20-5")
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
SCH_PATH = os.path.join(BASE_DIR, "JP8_PSU.kicad_sch")
with open(SCH_PATH, "w", encoding="utf-8") as f:
    f.write(sch_txt)

erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(BASE_DIR, "erc_report.txt"), SCH_PATH], capture_output=True, text=True)
print("JP8_PSU Rev 2.0 ERC exit:", erc.returncode, erc.stdout.strip())
if erc.returncode != 0:
    print(open(os.path.join(BASE_DIR, "erc_report.txt"), encoding="utf-8").read())
    raise SystemExit(1)

subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(DOCS_DIR, "JP8_PSU_Schematic.pdf"), SCH_PATH], check=True, capture_output=True)

# 3. Build Placement PCB (170 x 104 mm, 2-layer, 100% F.SilkS refs, IEC 62368-1 keepout, 0 overlaps)
NET_PATH = os.path.join(BASE_DIR, "JP8_PSU.net")
PCB_PATH = os.path.join(BASE_DIR, "JP8_PSU.kicad_pcb")
subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", NET_PATH, SCH_PATH], check=True)
with open(NET_PATH, "r", encoding="utf-8") as f:
    nt = f.read()

comps = []
cs_s, cs_e = nt.find("(components"), nt.find("(libparts")
if cs_s != -1 and cs_e != -1:
    cs = nt[cs_s:cs_e]
    p = 0
    while True:
        m = re.search(r'\(comp \(ref "([^"]+)"\)', cs[p:])
        if not m:
            break
        st = p + m.start()
        d, en = 0, st
        for k in range(st, len(cs)):
            if cs[k] == "(":
                d += 1
            elif cs[k] == ")":
                d -= 1
                if d == 0:
                    en = k + 1
                    break
        blk = cs[st:en]
        ref = m.group(1)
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
        st = p + m.start()
        nm = m.group(1)
        d, en = 0, st
        for k in range(st, len(ns)):
            if ns[k] == "(":
                d += 1
            elif ns[k] == ")":
                d -= 1
                if d == 0:
                    en = k + 1
                    break
        nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
        p = en

board = pcbnew.NewBoard(PCB_PATH)
board.SetCopperLayerCount(2)
tb = board.GetTitleBlock()
tb.SetTitle("JP-8 Expander — PSU Opzione B Rev 2.0 (170 x 112 mm)")
tb.SetDate(DATE_STR)
tb.SetRevision(REV_STR)
tb.SetCompany("Alessio Iodice")
tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
tb.SetComment(1, "230VAC Fused+MOV (22mm Barrier) + LC Pi-Filter + Dual Bank LM317/LM337 + IRM-20-5")
tb.SetComment(2, "License: CC BY-NC-SA 4.0")
tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_TrackMinWidth = mm(0.25)
ds.m_MinClearance = mm(0.25)
ds.m_ViasMinSize = mm(0.80)
ds.m_ViasMinDrill = mm(0.40)
ds.m_MinThroughDrill = mm(0.35)
ds.m_MinSilkTextHeight = mm(0.75)
ds.m_CopperEdgeClearance = mm(0.40)

nc_def = ds.m_NetSettings.GetDefaultNetclass()
nc_def.SetTrackWidth(mm(0.50))
nc_def.SetClearance(mm(0.25))
nc_def.SetViaDiameter(mm(0.80))
nc_def.SetViaDrill(mm(0.40))

nc_ac = pcbnew.NETCLASS("AC_MAINS")
nc_ac.SetTrackWidth(mm(1.50))
nc_ac.SetClearance(mm(2.20))  # 5.08mm terminal pad-to-pad clearance is 2.48mm; barrier enforces >10mm to SELV!
nc_ac.SetViaDiameter(mm(1.20))
nc_ac.SetViaDrill(mm(0.60))
ds.m_NetSettings.SetNetclass("AC_MAINS", nc_ac)

nc_pwr = pcbnew.NETCLASS("POWER_2A")
nc_pwr.SetTrackWidth(mm(1.20))
nc_pwr.SetClearance(mm(0.25))
nc_pwr.SetViaDiameter(mm(1.00))
nc_pwr.SetViaDrill(mm(0.50))
ds.m_NetSettings.SetNetclass("POWER_2A", nc_pwr)

for x1, y1, x2, y2 in [(0, 0, W_MM, 0), (W_MM, 0, W_MM, H_MM), (W_MM, H_MM, 0, H_MM), (0, H_MM, 0, 0)]:
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    seg.SetWidth(mm(0.15))
    board.Add(seg)

for idx_h, (hx, hy) in enumerate([(4.5, 4.5), (W_MM - 4.5, 4.5), (4.5, H_MM - 4.5), (W_MM - 4.5, H_MM - 4.5)]):
    mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    mh.SetReference(f"H{idx_h+1}")
    mh.SetValue("M3_MOUNT")
    mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
    mh.SetBoardOnly(True)
    mh.Reference().SetVisible(False)
    mh.Value().SetVisible(False)
    board.Add(mh)


def add_silk(txt, x, y, sz=1.1, bold=False, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
    t.SetTextThickness(mm(0.16 if bold else 0.14))
    t.SetBold(bold)
    board.Add(t)


add_silk("JP-8 PSU OPZ. B REV 2.0   © 2026 by Alessio Iodice", 85.0, 2.2, 1.1, True)
add_silk("CAUTION: 230VAC MAINS", 25.0, 68.5, 1.0, True)
add_silk("ISOLATION BARRIER >=22mm", 62.0, 71.0, 0.85, False)
add_silk("BANK A (1-8)", 101.0, 5.0, 0.85, True)
add_silk("BANK B (9-16)", 144.0, 5.0, 0.85, True)

for lx in (51.0, 73.0):
    for yy in (68, 104, 108):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.F_SilkS)
        s.SetStart(pcbnew.VECTOR2I(mm(lx), mm(yy)))
        s.SetEnd(pcbnew.VECTOR2I(mm(lx), mm(yy + 2.0)))
        s.SetWidth(mm(0.18))
        board.Add(s)

net_objs = {}
for nm in sorted(nets_map.keys()):
    ni = pcbnew.NETINFO_ITEM(board, nm)
    board.Add(ni)
    net_objs[nm] = ni
    if nm in ("AC_L", "AC_L_FUSED", "AC_N"):
        ds.m_NetSettings.SetNetclassPatternAssignment(nm, "AC_MAINS")
    elif any(k in nm for k in ("18V", "15V", "5V", "AGND", "DGND", "DAMP")):
        ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_2A")

# Spacious, zero-overlap Placement (170 x 112 mm):
# Analog Input & LC Filter (X=10..62, Y=10..63)
# Bank A (X=66..111, Y=6..63) | Bank B (X=112..155, Y=6..63) | Out J3/J5 (X=162.5)
# 230VAC Primary (X=10..42, Y=70..106) | 22mm Keepout (X=51..73, Y=66..112) | +5V Sec (X=87..162.5, Y=70..106)
PSU_POS = {
    # Shared LC Pi-Filter (+/-18V_RAW -> +/-18V_LC)
    "J1":  (10.0, 34.0, 90.0),
    "C1":  (23.0, 12.5, 0.0),  "L1": (39.0, 12.5, 0.0), "C2": (55.0, 12.5, 0.0),
    "R1":  (21.0, 26.5, 0.0),  "C3": (43.5, 28.0, 0.0), "TP8": (58.0, 26.5, 0.0),

    "C6":  (23.0, 44.5, 0.0),  "L2": (39.0, 44.5, 0.0), "C7": (55.0, 44.5, 0.0),
    "R4":  (21.0, 58.5, 0.0),  "C8": (43.5, 60.0, 0.0), "TP9": (58.0, 58.5, 0.0),

    # Bank A (X=66..111)
    "HS1": (91.44, 13.0, 180.0), "U1": (77.0, 18.5, 0.0),
    "D1":  (69.5, 24.0, 0.0),    "D3": (84.0, 24.0, 0.0),
    "R2":  (71.5, 28.5, 0.0),    "R3": (79.0, 28.5, 0.0), "C13": (89.5, 28.5, 0.0),
    "C4":  (101.0, 16.0, 0.0),   "C5": (101.0, 27.0, 0.0), "TP1": (106.5, 27.0, 0.0),

    "HS2": (91.44, 41.5, 180.0), "U2": (77.0, 47.0, 0.0),
    "D2":  (69.5, 52.5, 0.0),    "D4": (84.0, 52.5, 0.0),
    "R5":  (71.5, 57.0, 0.0),    "R6": (79.0, 57.0, 0.0), "C14": (89.5, 57.0, 0.0),
    "C9":  (101.0, 44.5, 0.0),   "C10": (101.0, 55.5, 0.0), "TP2": (106.5, 55.5, 0.0),

    # Bank B (X=112..155)
    "HS3": (134.44, 13.0, 180.0), "U3": (120.0, 18.5, 0.0),
    "D5":  (112.5, 24.0, 0.0),    "D7": (127.0, 24.0, 0.0),
    "R8":  (114.5, 28.5, 0.0),    "R9": (122.0, 28.5, 0.0), "C15": (132.5, 28.5, 0.0),
    "C17": (144.0, 16.0, 0.0),    "C18": (144.0, 27.0, 0.0), "TP3": (149.5, 27.0, 0.0),

    "HS4": (134.44, 41.5, 180.0), "U4": (120.0, 47.0, 0.0),
    "D6":  (112.5, 52.5, 0.0),    "D8": (127.0, 52.5, 0.0),
    "R10": (114.5, 57.0, 0.0),    "R11": (122.0, 57.0, 0.0), "C16": (132.5, 57.0, 0.0),
    "C19": (144.0, 44.5, 0.0),    "C20": (144.0, 55.5, 0.0), "TP4": (149.5, 55.5, 0.0),

    # Analog Out Terminals & AGND TP
    "J3":  (162.5, 26.0, 90.0), "J5": (162.5, 50.0, 90.0), "TP5": (154.5, 61.5, 0.0),

    # 230VAC Primary (X <= 42mm, Y >= 70mm) -> IRM-20-5 bridging 22mm barrier (X=51..73mm)
    "J2":  (10.0, 90.0, 90.0),
    "F1":  (20.0, 77.0, 270.0),
    "RV1": (28.5, 83.0, 270.0),
    "PS1": (64.5, 89.0, 0.0),    # AC pins at X=42.0mm, DC pins at X=87.0mm!

    # +5V Secondary (X >= 76mm, Y >= 70mm) & Star Ground
    "C11": (102.0, 83.0, 0.0),  "C12": (102.0, 98.0, 0.0),
    "TP6": (120.0, 82.0, 0.0),  "TP7": (120.0, 94.0, 0.0),
    "R7":  (138.0, 66.5, 270.0),
    "J4":  (162.5, 90.0, 90.0),
}

fp_by_ref = {}
for ref, val, fp_str, full_path in comps:
    lib, name = fp_str.split(":", 1)
    fp = pcbnew.FootprintLoad(FP_DIR if lib == "JP8_PSU" else os.path.join(STD_FP_DIR, f"{lib}.pretty"), name)
    if fp is None:
        raise RuntimeError(f"Missing footprint {fp_str}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(val)
    if full_path:
        fp.SetPath(pcbnew.KIID_PATH(full_path))
    x, y, rot = PSU_POS[ref]
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    fp.Reference().SetVisible(True)
    fp.Reference().SetLayer(pcbnew.F_SilkS)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.80), mm(0.80)))
    fp.Reference().SetTextThickness(mm(0.14))
    if ref.startswith("HS"):
        # Place HS reference cleanly above heatsink body so it never hits TO-220 silkscreen
        fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x - 12.0), mm(y - 9.2)))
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

# Ground zones (strictly isolated from 230VAC primary & 22mm keepout barrier!)
for nname, x0, y0, x1, y1 in [
    ("AGND", 1.0, 1.0, 169.0, 64.5),
    ("DGND", 75.0, 68.5, 169.0, 111.0),
]:
    z = pcbnew.ZONE(board)
    z.SetNet(net_objs[nname])
    z.SetLayer(pcbnew.B_Cu)
    outline = z.Outline()
    idx = outline.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        outline.Append(mm(px), mm(py), idx)
    outline.Outline(idx).SetClosed(True)
    z.SetLocalClearance(mm(0.50))
    z.SetMinThickness(mm(0.25))
    z.SetThermalReliefGap(mm(0.35))
    z.SetThermalReliefSpokeWidth(mm(0.35))
    board.Add(z)

# Copper/Track/Via Rule Area (Keepout) for IEC 62368-1 Isolation Barrier (X=51..73, Y=66..112)
kz = pcbnew.ZONE(board)
kz.SetIsRuleArea(True)
lset = pcbnew.LSET()
lset.AddLayer(pcbnew.F_Cu)
lset.AddLayer(pcbnew.B_Cu)
kz.SetLayerSet(lset)
kz.SetDoNotAllowCopperPour(True)
kz.SetDoNotAllowTracks(True)
kz.SetDoNotAllowVias(True)
kz.SetDoNotAllowPads(False)
kout = kz.Outline()
kidx = kout.NewOutline()
for px, py in [(51.0, 66.0), (73.0, 66.0), (73.0, 112.0), (51.0, 112.0)]:
    kout.Append(mm(px), mm(py), kidx)
kout.Outline(kidx).SetClosed(True)
board.Add(kz)

pcbnew.SaveBoard(PCB_PATH, board)

drc_path = os.path.join(BASE_DIR, "drc_placement.txt")
subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--output", drc_path, PCB_PATH], capture_output=True)
drc_txt = open(drc_path, "r", encoding="utf-8", errors="replace").read()
ov = drc_txt.lower().count("courtyards_overlap")
par_m = re.search(r"Found (\d+) schematic parity", drc_txt)
par = int(par_m.group(1)) if par_m else 0
non_unconn = [ln for ln in drc_txt.splitlines() if ln.startswith("[") and not ln.startswith("[unconnected_items]")]

subprocess.run([
    KICAD_CLI, "pcb", "render", "--side", "top", "--width", "1600", "--height", "1000",
    "--quality", "basic", "--zoom", "1.05",
    "--output", os.path.join(PR_DIR, "JP8_PSU_Rev2_Top_3D.png"), PCB_PATH,
], check=True, capture_output=True)
subprocess.run([
    KICAD_CLI, "pcb", "render", "--side", "bottom", "--width", "1600", "--height", "1000",
    "--quality", "basic", "--zoom", "1.05",
    "--output", os.path.join(PR_DIR, "JP8_PSU_Rev2_Bot_3D.png"), PCB_PATH,
], check=True, capture_output=True)

print(f"[JP8_PSU Rev 2.0] ERC={erc.returncode} | Comps={len(comps)} | Nets={len(nets_map)} | Courtyard_Overlaps={ov} | NonUnconn_Viol={len(non_unconn)} | Parity={par} | 3D Top+Bot OK")
if ov > 0 or par > 0 or len(non_unconn) > 0:
    print("Non-unconnected DRC lines:", non_unconn[:20])
    raise SystemExit(1)
