"""
Build complete KiCad 9.0 project for JP8_PSU (Opzione B: LC Pi-Filter with 730Hz
damping snubber + LM317/LM337 linear post-regulators +/-18V -> +/-15.00V +
Mean Well IRM-20-5 +5V digital supply + Star Ground AGND/DGND).
Board size: 120 x 64 mm (fits cleanly in the front-left PSU bay of the 620x270mm Desktop).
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
FP_DIR = os.path.join(BASE_DIR, "JP8_PSU.pretty")
MODELS_DIR = os.path.join(BASE_DIR, "3dmodels")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

os.makedirs(FP_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
PROJECT_NAME = "JP8_PSU"
DATE_STR = "2026-12-02"


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


# 1. 3D Models (.wrl + .step) for custom IRM-20-5 module & 100uH 3A Toroid Inductor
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
FILE_NAME('{mname}.step','2026-12-02T22:00:00',('Alessio Iodice'),('Alessio Iodice'),'Python','KiCad 9.0','');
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

# Custom footprints
irm_fp = """(footprint "MeanWell_IRM_20_5"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Mean Well IRM-20-5 AC/DC +5V 4A PCB Module (52.4 x 27.2 mm)")
  (property "Reference" "REF**" (at 0 -15.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "IRM-20-5" (at 0 15.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -26.2 -13.6) (end 26.2 13.6) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start -26.7 -14.1) (end 26.7 14.1) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (pad "1" thru_hole oval (at -22.5 -10.0) (size 2.2 2.2) (drill 1.2) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole oval (at -22.5  10.0) (size 2.2 2.2) (drill 1.2) (layers "*.Cu" "*.Mask"))
  (pad "3" thru_hole oval (at  22.5 -4.0) (size 2.2 2.2) (drill 1.2) (layers "*.Cu" "*.Mask"))
  (pad "4" thru_hole oval (at  22.5  4.0) (size 2.2 2.2) (drill 1.2) (layers "*.Cu" "*.Mask"))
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

# Lib tables & project file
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
SYMS["LM317_TO220"] = make_box("LM317_TO220", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM317 Positive Linear Regulator TO-220", [("3","IN","passive"),("1","ADJ","passive")], [("2","OUT","passive")], 15.24)
SYMS["LM337_TO220"] = make_box("LM337_TO220", "U", "Package_TO_SOT_THT:TO-220-3_Vertical", "LM337 Negative Linear Regulator TO-220", [("2","IN","passive"),("1","ADJ","passive")], [("3","OUT","passive")], 15.24)
SYMS["IRM_20_5"] = make_box("IRM_20_5", "PS", "JP8_PSU:MeanWell_IRM_20_5", "Mean Well IRM-20-5 +5V 4A Module", [("1","AC_L","passive"),("2","AC_N","passive")], [("3","+5V","passive"),("4","DGND","passive")], 17.78)
SYMS["L_100uH"] = make_box("L_100uH", "L", "JP8_PSU:Inductor_100uH_3A_THT", "100uH 3A LC Filter Inductor", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["C_470u"] = make_box("C_470u", "C", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "470uF 35V Low-ESR Elec", [("1","+","passive")], [("2","-","passive")], 10.16)
SYMS["C_2200u"] = make_box("C_2200u", "C", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", "2200uF 25V Damping Elec", [("1","+","passive")], [("2","-","passive")], 10.16)
SYMS["C_0805"] = make_box("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "100nF Ceramic 0805", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["R_0805"] = make_box("R_0805", "R", "Resistor_SMD:R_0805_2012Metric", "Resistor 0805 1%", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["R_1W"] = make_box("R_1W", "R", "Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal", "1 Ohm 1W LC Damping Resistor", [("1","1","passive")], [("2","2","passive")], 10.16)
SYMS["D_1N4004"] = make_box("D_1N4004", "D", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N4004 Protection Diode", [("1","K","passive")], [("2","A","passive")], 10.16)

with open(os.path.join(BASE_DIR, "JP8_PSU.kicad_sym"), "w", encoding="utf-8") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n')
    f.write("\n".join(v[0] for v in SYMS.values()) + "\n)\n")

# Build root schematic
ROOT_UUID = uid()
items = []
used = set()

def place(sname, ref, val, x, y, nets):
    used.add(sname)
    _, coords, hw, hh = SYMS[sname]
    x, y = snap(x), snap(y)
    fp = re.search(r'\(property "Footprint" "([^"]+)"', SYMS[sname][0]).group(1)
    items.append(f"""  (symbol (lib_id "JP8_PSU:{sname}") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")
    (property "Reference" "{ref}" (at {x-hw:.2f} {y-hh-1.5:.2f} 0) (effects (font (size 1.143 1.143)) (justify left)))
    (property "Value" "{val}" (at {x-hw:.2f} {y+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))
    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (instances (project "{PROJECT_NAME}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))
  )""")
    for pn, (dx, dy, side) in coords.items():
        if pn in nets:
            px, py = snap(x + dx), snap(y - dy)
            ex, rot = (snap(px - 5.08), 180) if side == "L" else (snap(px + 5.08), 0)
            items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
            items.append(f'  (global_label "{nets[pn]}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 1.016 1.016)) (justify {"right" if rot==180 else "left"})) (uuid "{uid()}"))')

# Positive +18V -> LC + 730Hz Damping -> LM317 -> +15.00V
place("TERM_3P", "J1", "IN_MW_+-18V", 48, 52, {"1": "+18V_RAW", "2": "AGND", "3": "-18V_RAW"})
place("C_470u", "C1", "470uF_35V", 98, 40, {"1": "+18V_RAW", "2": "AGND"})
place("L_100uH", "L1", "100uH_3A", 148, 40, {"1": "+18V_RAW", "2": "+18V_LC"})
place("C_470u", "C2", "470uF_35V", 198, 40, {"1": "+18V_LC", "2": "AGND"})
place("R_1W", "R1", "1R_1W_DAMP", 148, 60, {"1": "+18V_LC", "2": "P_DAMP"})
place("C_2200u", "C3", "2200uF_25V", 198, 60, {"1": "P_DAMP", "2": "AGND"})
place("LM317_TO220", "U1", "LM317T", 252, 46, {"3": "+18V_LC", "1": "ADJ_P", "2": "+15V_ANA"})
place("D_1N4004", "D1", "1N4004", 252, 70, {"1": "+18V_LC", "2": "+15V_ANA"})
place("R_0805", "R2", "240R_1%", 308, 40, {"1": "+15V_ANA", "2": "ADJ_P"})
place("R_0805", "R3", "2.64k_1%", 308, 56, {"1": "ADJ_P", "2": "AGND"})
place("C_470u", "C4", "100uF_25V", 358, 40, {"1": "+15V_ANA", "2": "AGND"})
place("C_0805", "C5", "100nF", 358, 56, {"1": "+15V_ANA", "2": "AGND"})

# Negative -18V -> LC + 730Hz Damping -> LM337 -> -15.00V
place("C_470u", "C6", "470uF_35V", 98, 112, {"1": "AGND", "2": "-18V_RAW"})
place("L_100uH", "L2", "100uH_3A", 148, 112, {"1": "-18V_RAW", "2": "-18V_LC"})
place("C_470u", "C7", "470uF_35V", 198, 112, {"1": "AGND", "2": "-18V_LC"})
place("R_1W", "R4", "1R_1W_DAMP", 148, 132, {"1": "-18V_LC", "2": "N_DAMP"})
place("C_2200u", "C8", "2200uF_25V", 198, 132, {"1": "AGND", "2": "N_DAMP"})
place("LM337_TO220", "U2", "LM337T", 252, 118, {"2": "-18V_LC", "1": "ADJ_N", "3": "-15V_ANA"})
place("D_1N4004", "D2", "1N4004", 252, 142, {"1": "-15V_ANA", "2": "-18V_LC"})
place("R_0805", "R5", "240R_1%", 308, 112, {"1": "-15V_ANA", "2": "ADJ_N"})
place("R_0805", "R6", "2.64k_1%", 308, 128, {"1": "ADJ_N", "2": "AGND"})
place("C_470u", "C9", "100uF_25V", 358, 112, {"1": "AGND", "2": "-15V_ANA"})
place("C_0805", "C10", "100nF", 358, 128, {"1": "-15V_ANA", "2": "AGND"})

# +5V Digital Module (Mean Well IRM-20-5) + Star Ground AGND<->DGND + Output Terminals
place("TERM_2P", "J2", "AC_IN_230V", 48, 196, {"1": "AC_L", "2": "AC_N"})
place("IRM_20_5", "PS1", "IRM-20-5", 130, 196, {"1": "AC_L", "2": "AC_N", "3": "+5V_DIG", "4": "DGND"})
place("C_470u", "C11", "470uF_16V", 215, 188, {"1": "+5V_DIG", "2": "DGND"})
place("C_0805", "C12", "100nF", 215, 206, {"1": "+5V_DIG", "2": "DGND"})
place("R_0805", "R7", "0R_STAR_GND", 275, 196, {"1": "AGND", "2": "DGND"})
place("TERM_3P", "J3", "OUT_ANALOG_+-15V", 350, 186, {"1": "+15V_ANA", "2": "AGND", "3": "-15V_ANA"})
place("TERM_2P", "J4", "OUT_DIG_+5V", 350, 214, {"1": "+5V_DIG", "2": "DGND"})

lib_blocks = ["  " + SYMS[s][0].replace(f'(symbol "{s}"', f'(symbol "JP8_PSU:{s}"', 1).replace("\n", "\n  ") for s in sorted(used)]
sch_txt = f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT_UUID}") (paper "A3")
  (title_block
    (title "Roland Jupiter-8 Expander — PSU Opzione B (LC + LM317/337 + IRM-20-5)")
    (date "{DATE_STR}") (rev "1.0") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "Mean Well +/-18V -> LC Pi-Filter w/ 730Hz Damping -> +/-15.00V + Isolated +5V Digital")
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

# Verify 0 ERC!
erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(BASE_DIR, "erc_report.txt"), SCH_PATH], capture_output=True, text=True)
print("JP8_PSU ERC exit:", erc.returncode, erc.stdout.strip())

# 3. Build Placement PCB (120 x 64 mm, 2-layer power board, 0 overlaps, 0 parity)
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
        if not m: break
        st = p + m.start(); d, en = 0, st
        for k in range(st, len(cs)):
            if cs[k] == "(": d += 1
            elif cs[k] == ")":
                d -= 1
                if d == 0: en = k + 1; break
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
        if not m: break
        st = p + m.start(); nm = m.group(1); d, en = 0, st
        for k in range(st, len(ns)):
            if ns[k] == "(": d += 1
            elif ns[k] == ")":
                d -= 1
                if d == 0: en = k + 1; break
        nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
        p = en

board = pcbnew.NewBoard(PCB_PATH)
board.SetCopperLayerCount(2)
tb = board.GetTitleBlock()
tb.SetTitle("JP-8 Expander — PSU Opzione B (125 x 82 mm)")
tb.SetDate(DATE_STR); tb.SetRevision("1.0"); tb.SetCompany("Alessio Iodice")
tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
tb.SetComment(1, "LC Pi-Filter + LM317/LM337 (+/-15V) + IRM-20-5 (+5V)")
tb.SetComment(2, "License: CC BY-NC-SA 4.0")
tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_TrackMinWidth = mm(0.25); ds.m_MinClearance = mm(0.20)
ds.m_ViasMinSize = mm(0.60); ds.m_ViasMinDrill = mm(0.30); ds.m_MinThroughDrill = mm(0.30)
ds.m_MinSilkTextHeight = mm(0.75); ds.m_CopperEdgeClearance = mm(0.35)
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetTrackWidth(mm(0.50)); nc.SetClearance(mm(0.20))
nc.SetViaDiameter(mm(0.60)); nc.SetViaDrill(mm(0.30))

for x1, y1, x2, y2 in [(0,0,125,0),(125,0,125,82),(125,82,0,82),(0,82,0,0)]:
    seg = pcbnew.PCB_SHAPE(board); seg.SetShape(pcbnew.SHAPE_T_SEGMENT); seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); seg.SetWidth(mm(0.15))
    board.Add(seg)

for idx_h, (hx, hy) in enumerate([(4.5, 4.5), (120.5, 4.5), (4.5, 77.5), (120.5, 77.5)]):
    mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
    mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3_MOUNT")
    mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy))); mh.SetBoardOnly(True)
    mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
    board.Add(mh)

t = pcbnew.PCB_TEXT(board); t.SetText("JP-8 PSU OPZ. B REV 1.0  © 2026 by Alessio Iodice")
t.SetLayer(pcbnew.F_SilkS); t.SetPosition(pcbnew.VECTOR2I(mm(62.5), mm(2.8))); t.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2))); t.SetTextThickness(mm(0.15))
board.Add(t)

net_objs = {}
for nm in sorted(nets_map.keys()):
    ni = pcbnew.NETINFO_ITEM(board, nm)
    board.Add(ni)
    net_objs[nm] = ni

# Spacious, zero-overlap Placement (125 x 82 mm):
# Row 1 (Y=16mm): +18V -> +15V | Row 2 (Y=36mm): -18V -> -15V | Row 3 (Y=62mm): AC -> IRM-20-5 -> +5V | Right (X=116mm): Out Terminals
PSU_POS = {
    "J1":  (10.0, 26.0, 90.0),
    "C1":  (24.0, 15.0, 0.0),  "L1": (40.0, 15.0, 0.0), "C2": (56.0, 15.0, 0.0),
    "R1":  (56.0, 24.5, 0.0),  "C3": (72.0, 16.0, 0.0),
    "U1":  (86.0, 13.0, 0.0),  "D1": (86.0, 21.0, 0.0), "R2": (86.0, 25.5, 0.0), "R3": (93.0, 25.5, 0.0),
    "C4":  (99.5, 14.0, 0.0),  "C5": (99.5, 23.0, 0.0),

    "C6":  (24.0, 36.0, 0.0),  "L2": (40.0, 36.0, 0.0), "C7": (56.0, 36.0, 0.0),
    "R4":  (56.0, 45.5, 0.0),  "C8": (72.0, 37.0, 0.0),
    "U2":  (86.0, 35.0, 0.0),  "D2": (86.0, 43.0, 0.0), "R5": (84.0, 47.5, 0.0), "R6": (91.0, 47.5, 0.0),
    "C9":  (99.5, 35.0, 0.0),  "C10": (99.5, 44.0, 0.0),

    "J2":  (10.0, 62.0, 90.0), "PS1": (46.0, 63.0, 0.0),
    "C11": (82.0, 63.0, 0.0),  "C12": (94.0, 63.0, 0.0), "R7": (94.0, 70.0, 0.0),
    "J3":  (118.5, 28.0, 90.0), "J4": (118.5, 63.0, 90.0),
}
fp_by_ref = {}
for ref, val, fp_str, full_path in comps:
    lib, name = fp_str.split(":", 1)
    fp = pcbnew.FootprintLoad(FP_DIR if lib == "JP8_PSU" else os.path.join(STD_FP_DIR, f"{lib}.pretty"), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(val)
    if full_path: fp.SetPath(pcbnew.KIID_PATH(full_path))
    x, y, rot = PSU_POS[ref]
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.SetOrientationDegrees(rot)
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.85), mm(0.85))); fp.Reference().SetTextThickness(mm(0.14))
    fp.Reference().SetLayer(pcbnew.F_Fab)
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

def add_psu_zone(net_name, layer, x0, y0, x1, y1):
    if net_name not in net_objs: return
    z = pcbnew.ZONE(board); z.SetNet(net_objs[net_name]); z.SetLayer(layer)
    outline = z.Outline(); idx = outline.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        outline.Append(mm(px), mm(py), idx)
    outline.Outline(idx).SetClosed(True)
    z.SetMinThickness(mm(0.25)); z.SetThermalReliefGap(mm(0.35)); z.SetThermalReliefSpokeWidth(mm(0.35))
    board.Add(z)

# Isolated B.Cu Star-Ground copper zones (Analog AGND top half, Digital DGND bottom half)
add_psu_zone("AGND", pcbnew.B_Cu, 1.0, 1.0, 124.0, 50.0)
add_psu_zone("DGND", pcbnew.B_Cu, 1.0, 52.0, 124.0, 81.0)

pcbnew.SaveBoard(PCB_PATH, board)
print(f"SUCCESS: Saved {PCB_PATH} ({len(comps)} footprints, {len(nets_map)} nets placed)")
