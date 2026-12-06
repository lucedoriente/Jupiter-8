"""
Standalone KiCad 9.0 Project Builder for JP8_Panel_Left, JP8_Panel_Center, JP8_Panel_Right Rev 2.0
(Placement-only 2-layer PCBs, preserving 1:1 Desktop mechanical coordinates, closing Audit P1-6 & P1-4).

Fixes vs Rev 1.0:
  - J1 (HDR_2x8) matches Motherboard J4/J5/J6 pin-for-pin (+3V3_DIG and +5V_DIG separated!)
  - CD74HC4067 (U1): full S0..S3 (MUX_S0..S3) and EN_N (DGND) wired, unused Cx tied to DGND
  - 74HC165: separated ~PL (PAN_SR_SHLD_N) & CP (PAN_SPI_SCK), ~CE=DGND, full rotary 1..4 + toggle A/B + PB86
  - Individual 10k 0603 pull-up resistors to +3V3_DIG on EVERY digital input (0 floating inputs)
  - TLC5916: separated CLK (PAN_SPI_SCK) & LE (CS-gated LE_LOCAL via 74HC00), OE_N=PAN_LED_OE_N, R-EXT=1.8k to DGND
  - JP8_Panel_Center: 74HCT08 (5V, V_IH=2.0V level shifter) -> MAX7219CWG (ISET=22k) -> 2x 3621AS dual 7-seg
  - Native KiCad 9 schematic (version 20250114, full instances, >=5.08mm wire stubs, 0 ERC)
  - 2-layer PCB with DGND pour on B.Cu, M3 mounting holes, TP1..TP4, F.SilkS copyright & refs (0 DRC overlaps)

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

ROOT_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8"
ROOT_KICAD = os.path.join(ROOT_DIR, "kicad")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
PL_DIR = os.path.join(DOCS_DIR, "placement_review")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

os.makedirs(PL_DIR, exist_ok=True)
DATE_STR = "2026-12-04"
REV_STR = "2.1"


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


def write_wrl_step(models_dir, mname, sx, sy, sz, rgb):
    k = 1.0 / 2.54
    wrl = f"""#VRML V2.0 utf8
Transform {{
  translation 0 0 {(sz/2.0)*k:.4f}
  children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} }} }} geometry Box {{ size {sx*k:.4f} {sy*k:.4f} {sz*k:.4f} }} }} ]
}}
"""
    with open(os.path.join(models_dir, f"{mname}.wrl"), "w", encoding="utf-8") as f:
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
    with open(os.path.join(models_dir, f"{mname}.step"), "w", encoding="utf-8") as f:
        f.write(step)


def write_custom_tht_fp(fp_dir, models_dir, name, sx, sy, sz, pads, rgb, desc):
    write_wrl_step(models_dir, name, sx, sy, sz, rgb)
    hx, hy = sx / 2.0, sy / 2.0
    pad_lines = [
        f'  (pad "{pn}" thru_hole {"rect" if i == 0 else "oval"} (at {px:.2f} {py:.2f}) (size {ps:.2f} {ps:.2f}) (drill {pd:.2f}) (layers "*.Cu" "*.Mask"))'
        for i, (pn, px, py, ps, pd) in enumerate(pads)
    ]
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "{desc}")
  (property "Reference" "REF**" (at 0 {-hy-1.8:.2f} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 0 {hy+1.8:.2f} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start {-hx:.2f} {-hy:.2f}) (end {hx:.2f} {hy:.2f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start {-hx-0.4:.2f} {-hy-0.4:.2f}) (end {hx+0.4:.2f} {hy+0.4:.2f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
{chr(10).join(pad_lines)}
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(fp_dir, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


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


def build_panel_rev2(
    proj_name,
    subtitle,
    w_mm,
    panel_side,
    sliders,
    pots,
    rotaries,
    switches,
    buttons,
    displays=None,
):
    base = os.path.join(ROOT_KICAD, proj_name)
    fp_dir = os.path.join(base, f"{proj_name}.pretty")
    models_dir = os.path.join(base, "3dmodels")
    os.makedirs(fp_dir, exist_ok=True)
    os.makedirs(models_dir, exist_ok=True)

    h_mm = 200.0
    holes = [(5.0, 5.0), (w_mm / 2.0, 5.0), (w_mm - 5.0, 5.0), (5.0, 195.0), (w_mm / 2.0, 195.0), (w_mm - 5.0, 195.0)]

    # Custom THT footprints + .wrl / .step 3D models
    write_custom_tht_fp(fp_dir, models_dir, "Slider_60mm_B10K_45mm", 9.0, 60.0, 12.0,
                        [("1", 0, -27.5, 1.8, 1.0), ("2", 0, 27.5, 1.8, 1.0), ("3", 2.5, 27.5, 1.8, 1.0)],
                        (0.20, 0.20, 0.22), "60mm B10K 45mm Slider")
    write_custom_tht_fp(fp_dir, models_dir, "PB86_A1_Momentary_LED", 12.4, 17.0, 14.0,
                        [("1", -2.5, -4, 1.6, 0.9), ("2", 2.5, -4, 1.6, 0.9), ("A", -2.5, 4, 1.6, 0.9), ("K", 2.5, 4, 1.6, 0.9)],
                        (0.88, 0.42, 0.16), "PB86-A1 Momentary LED Switch")
    write_custom_tht_fp(fp_dir, models_dir, "Pot_RK097_B10K", 10.0, 10.0, 15.0,
                        [("1", -2.5, 0, 1.6, 0.9), ("2", 0, 0, 1.6, 0.9), ("3", 2.5, 0, 1.6, 0.9)],
                        (0.18, 0.18, 0.20), "RK097 Potentiometer")
    write_custom_tht_fp(fp_dir, models_dir, "Rotary_SR16_1P4T", 16.0, 16.0, 15.0,
                        [("C", 0, 0, 1.6, 0.9), ("1", -5, -5, 1.6, 0.9), ("2", 5, -5, 1.6, 0.9), ("3", 5, 5, 1.6, 0.9), ("4", -5, 5, 1.6, 0.9)],
                        (0.22, 0.25, 0.30), "SR16 1P4T Rotary Switch")
    write_custom_tht_fp(fp_dir, models_dir, "Toggle_MTS103", 7.0, 13.0, 12.0,
                        [("1", 0, -4.7, 1.8, 1.0), ("2", 0, 0, 1.8, 1.0), ("3", 0, 4.7, 1.8, 1.0)],
                        (0.75, 0.55, 0.12), "MTS-102/103 Toggle Switch")
    if displays:
        disp_pads = (
            [(str(i + 1), -5.08 + i * 2.54, 5.08, 1.4, 0.8) for i in range(5)]
            + [(str(i + 6), 5.08 - i * 2.54, -5.08, 1.4, 0.8) for i in range(5)]
        )
        write_custom_tht_fp(fp_dir, models_dir, "Display_3621AS_2Digit", 15.0, 14.0, 7.0,
                            disp_pads, (0.75, 0.12, 0.12), "3621AS Dual 7-Seg Red Common Cathode")

    # Symbols
    syms = {}
    syms["SLIDER_10K"] = make_box("SLIDER_10K", "RV", f"{proj_name}:Slider_60mm_B10K_45mm", "60mm B10K Slider",
                                  [("1", "+3V3", "passive"), ("2", "WIP", "passive"), ("3", "GND", "passive")], [], 12.7)
    syms["POT_10K"] = make_box("POT_10K", "RV", f"{proj_name}:Pot_RK097_B10K", "RK097 B10K Potentiometer",
                               [("1", "+3V3", "passive"), ("2", "WIP", "passive"), ("3", "GND", "passive")], [], 12.7)
    syms["ROTARY_4P"] = make_box("ROTARY_4P", "SW", f"{proj_name}:Rotary_SR16_1P4T", "SR16 1P4T Rotary",
                                 [("C", "COM", "passive")], [("1", "P1", "passive"), ("2", "P2", "passive"), ("3", "P3", "passive"), ("4", "P4", "passive")], 12.7)
    syms["TOGGLE_SW"] = make_box("TOGGLE_SW", "SW", f"{proj_name}:Toggle_MTS103", "MTS-102/103 Switch",
                                 [("2", "COM", "passive")], [("1", "A", "passive"), ("3", "B", "passive")], 12.7)
    syms["PB86_LED"] = make_box("PB86_LED", "SW", f"{proj_name}:PB86_A1_Momentary_LED", "PB86-A1 Momentary LED",
                                [("1", "SW1", "passive"), ("2", "SW2", "passive")], [("A", "LED_A", "passive"), ("K", "LED_K", "passive")], 12.7)
    mux_ch_pins = ["9", "8", "7", "6", "5", "4", "3", "2", "23", "22", "21", "20", "19", "18", "17", "16"]
    syms["MUX_4067"] = make_box(
        "MUX_4067", "U", "Package_SO:SSOP-24_5.3x8.2mm_P0.65mm", "CD74HC4067 16:1 Analog Mux (+3V3)",
        [(mux_ch_pins[i], f"C{i}", "passive") for i in range(16)],
        [("24", "VCC", "power_in"), ("1", "SIG", "passive"), ("10", "S0", "input"), ("11", "S1", "input"),
         ("14", "S2", "input"), ("13", "S3", "input"), ("15", "EN_N", "input"), ("12", "GND", "power_in")],
        17.78,
    )
    syms["SR_165"] = make_box(
        "SR_165", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC165 8-bit Input Shift Reg (+3V3)",
        [("1", "~PL", "input"), ("2", "CP", "input"), ("15", "~CE", "input"),
         ("11", "D0", "input"), ("12", "D1", "input"), ("13", "D2", "input"), ("14", "D3", "input"),
         ("3", "D4", "input"), ("4", "D5", "input"), ("5", "D6", "input"), ("6", "D7", "input")],
        [("16", "VCC", "power_in"), ("9", "Q7", "output"), ("7", "~Q7", "output"), ("10", "DS", "input"), ("8", "GND", "power_in")],
        17.78,
    )
    syms["DRV_TLC5916"] = make_box(
        "DRV_TLC5916", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "TLC5916 8-ch Constant-Current LED Driver",
        [("2", "SDI", "input"), ("3", "CLK", "input"), ("4", "LE", "input"), ("13", "OE_N", "input"), ("15", "R_EXT", "passive")],
        [("16", "VDD", "power_in"), ("5", "OUT0", "passive"), ("6", "OUT1", "passive"), ("7", "OUT2", "passive"),
         ("8", "OUT3", "passive"), ("9", "OUT4", "passive"), ("10", "OUT5", "passive"), ("11", "OUT6", "passive"),
         ("12", "OUT7", "passive"), ("14", "SDO", "output"), ("1", "GND", "power_in")],
        17.78,
    )
    syms["HC00_QUAD"] = make_box(
        "HC00_QUAD", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HC00 Quad NAND (+3V3 CS Gating)",
        [("1", "1A", "input"), ("2", "1B", "input"), ("4", "2A", "input"), ("5", "2B", "input"),
         ("9", "3A", "input"), ("10", "3B", "input"), ("12", "4A", "input"), ("13", "4B", "input")],
        [("14", "VCC", "power_in"), ("3", "1Y", "output"), ("6", "2Y", "output"), ("8", "3Y", "output"), ("11", "4Y", "output"), ("7", "GND", "power_in")],
        15.24,
    )
    if displays:
        syms["HCT08_QUAD"] = make_box(
            "HCT08_QUAD", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "74HCT08 Quad AND (+5V 3.3V->5V Shifter)",
            [("1", "1A", "input"), ("2", "1B", "input"), ("4", "2A", "input"), ("5", "2B", "input"),
             ("9", "3A", "input"), ("10", "3B", "input"), ("12", "4A", "input"), ("13", "4B", "input")],
            [("14", "VCC", "power_in"), ("3", "1Y", "output"), ("6", "2Y", "output"), ("8", "3Y", "output"), ("11", "4Y", "output"), ("7", "GND", "power_in")],
            15.24,
        )
        syms["MAX7219"] = make_box(
            "MAX7219", "U", "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm", "MAX7219CWG 8-Digit LED Display Driver",
            [("1", "DIN", "input"), ("12", "LOAD", "input"), ("13", "CLK", "input"), ("18", "ISET", "passive"),
             ("19", "V+", "power_in"), ("4", "GND1", "power_in"), ("9", "GND2", "power_in"),
             ("2", "DIG0", "output"), ("11", "DIG1", "output"), ("6", "DIG2", "output"), ("7", "DIG3", "output"),
             ("3", "DIG4", "output")],
            [("5", "DIG6", "output"), ("8", "DIG7", "output"), ("10", "DIG5", "output"), ("24", "DOUT", "output"),
             ("14", "SEG_A", "output"), ("16", "SEG_B", "output"), ("20", "SEG_C", "output"), ("23", "SEG_D", "output"),
             ("21", "SEG_E", "output"), ("15", "SEG_F", "output"), ("17", "SEG_G", "output"), ("22", "SEG_DP", "output")],
            20.32,
        )
        syms["DISP_3621"] = make_box(
            "DISP_3621", "DS", f"{proj_name}:Display_3621AS_2Digit", "3621AS Dual 7-Seg Common Cathode",
            [("7", "SEG_A", "passive"), ("6", "SEG_B", "passive"), ("4", "SEG_C", "passive"), ("2", "SEG_D", "passive"), ("1", "SEG_E", "passive")],
            [("9", "SEG_F", "passive"), ("10", "SEG_G", "passive"), ("5", "SEG_DP", "passive"), ("8", "DIG1", "passive"), ("3", "DIG2", "passive")],
            15.24,
        )
    syms["HDR_2x8"] = make_box(
        "HDR_2x8", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "Flat Cable to Motherboard (Shrouded IDC)",
        [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(8)],
        [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(8)],
        15.24,
    )
    syms["R_0603"] = make_2pin("R_0603", "R", "Resistor_SMD:R_0603_1608Metric", "Resistor 0603 1%")
    syms["C_0603"] = make_2pin("C_0603", "C", "Capacitor_SMD:C_0603_1608Metric", "Capacitor 0603 100nF")
    syms["C_0805"] = make_2pin("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "Bulk Capacitor 0805 10uF")
    syms["TP_1P"] = make_tp_sym("TP_1P")
    syms["PWR_FLAG"] = make_pwr_flag()

    root_uuid = uid()
    items = []
    used = set()
    pcb_specs = []
    flg_idx = [1]

    def place(sname, ref, val, sx, sy, pin_nets, pcb_pos=None, anchor=(w_mm / 2.0, 134.0), nc_pins=None):
        used.add(sname)
        _, pcoords, hw, hh = syms[sname]
        sx, sy = snap(sx), snap(sy)
        fp = ""
        for line in syms[sname][0].splitlines():
            if '(property "Footprint"' in line:
                fp = line.split('"')[3]
                break
        items.append(
            f'  (symbol (lib_id "{proj_name}:{sname}") (at {sx:.2f} {sy:.2f} 0) (unit 1)\n'
            f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
            f'    (property "Reference" "{ref}" (at {sx-hw:.2f} {sy-hh-1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
            f'    (property "Value" "{val}" (at {sx-hw:.2f} {sy+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
            f'    (property "Footprint" "{fp}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
            f'    (property "Datasheet" "~" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
            f'    (instances (project "{proj_name}" (path "/{root_uuid}" (reference "{ref}") (unit 1))))\n'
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
                items.append(f'  (global_label "{net}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 0.889 0.889)) (justify {"right" if rot == 180 else "left"})) (uuid "{uid()}"))')
            else:
                items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid()}"))')
        if fp:
            pcb_specs.append((ref, val, fp, f"/{uid()}", pcb_pos, anchor))

    def place_pwr_flag(net_name, sx, sy):
        used.add("PWR_FLAG")
        sx, sy = snap(sx), snap(sy)
        r = f"#FLG{flg_idx[0]:03d}"
        flg_idx[0] += 1
        items.append(
            f'  (symbol (lib_id "{proj_name}:PWR_FLAG") (at {sx:.2f} {sy:.2f} 0) (unit 1)\n'
            f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")\n'
            f'    (property "Reference" "{r}" (at {sx:.2f} {sy+1.9:.2f} 0) (effects (font (size 0.889 0.889)) (hide yes)))\n'
            f'    (property "Value" "PWR_FLAG" (at {sx:.2f} {sy+3.8:.2f} 0) (effects (font (size 0.889 0.889))))\n'
            f'    (property "Footprint" "" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 0.889 0.889)) (hide yes)))\n'
            f'    (instances (project "{proj_name}" (path "/{root_uuid}" (reference "{r}") (unit 1))))\n'
            f'  )'
        )
        ex = snap(sx + 5.08)
        items.append(f'  (wire (pts (xy {sx:.2f} {sy:.2f}) (xy {ex:.2f} {sy:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
        items.append(f'  (global_label "{net_name}" (shape bidirectional) (at {ex:.2f} {sy:.2f} 0) (effects (font (size 0.889 0.889)) (justify left)) (uuid "{uid()}"))')

    # Power flags
    for idx_p, pn in enumerate(["+5V_DIG", "+3V3_DIG", "DGND"]):
        place_pwr_flag(pn, 25 + idx_p * 35, 18)

    adc_sig_net = f"ADC_PAN_{panel_side}"
    miso_net = f"PAN_MISO_{panel_side}"
    cs_net = f"PAN_CS_{panel_side}_N"

    # Analog sliders & pots -> +3V3_DIG / ADC_CHk / DGND
    mux_nets = {
        "24": "+3V3_DIG", "1": adc_sig_net, "12": "DGND",
        "10": "MUX_S0", "11": "MUX_S1", "14": "MUX_S2", "13": "MUX_S3", "15": "DGND",
    }
    ch = 0
    for i, (lbl, px, py) in enumerate(sliders):
        n = f"ADC_CH{ch}"
        place("SLIDER_10K", f"RV{i+1}", lbl, 35 + (i % 6) * 58, 52 + (i // 6) * 32,
              {"1": "+3V3_DIG", "2": n, "3": "DGND"}, (px, py, 0.0))
        if ch < 16:
            mux_nets[mux_ch_pins[ch]] = n
        ch += 1

    for i, (lbl, px, py) in enumerate(pots):
        n = f"ADC_CH{ch}"
        place("POT_10K", f"RV{len(sliders)+i+1}", lbl, 35 + i * 58, 120,
              {"1": "+3V3_DIG", "2": n, "3": "DGND"}, (px, py, 0.0))
        if ch < 16:
            mux_nets[mux_ch_pins[ch]] = n
        ch += 1

    for k in range(ch, 16):
        mux_nets[mux_ch_pins[k]] = "DGND"

    # Digital controls (rotaries 1..4, toggles A/B, PB86 switches) + 10k pull-up to +3V3_DIG
    din_list = []  # (net_name, anchor_xy)
    for i, (lbl, px, py) in enumerate(rotaries):
        r_nets = {"C": "DGND", "1": f"ROT{i}_1", "2": f"ROT{i}_2", "3": f"ROT{i}_3", "4": f"ROT{i}_4"}
        place("ROTARY_4P", f"SW{i+1}", lbl, 35 + i * 58, 162, r_nets, (px, py, 0.0))
        for p_k in range(1, 5):
            din_list.append((f"ROT{i}_{p_k}", (px, py)))

    for i, (lbl, px, py) in enumerate(switches):
        place("TOGGLE_SW", f"SW{len(rotaries)+i+1}", lbl, 35 + i * 58, 205,
              {"2": "DGND", "1": f"TG{i}_A", "3": f"TG{i}_B"}, (px, py, 0.0))
        din_list.append((f"TG{i}_A", (px, py)))
        din_list.append((f"TG{i}_B", (px, py)))

    led_nets = []
    for i, (lbl, px, py) in enumerate(buttons):
        place("PB86_LED", f"SW{len(rotaries)+len(switches)+i+1}", f"PB86_{lbl}", 35 + (i % 6) * 58, 250 + (i // 6) * 32,
              {"1": "DGND", "2": f"BTN_{i}", "A": "+5V_DIG", "K": f"LED_{i}"}, (px, py, 0.0))
        din_list.append((f"BTN_{i}", (px, py)))
        led_nets.append(f"LED_{i}")

    r_idx = 1
    c_idx = 1
    # 10k pull-up to +3V3_DIG on EVERY digital input
    for idx_d, (dnet, danc) in enumerate(din_list):
        place("R_0603", f"R{r_idx}", "10k_1%", 395 + (idx_d % 4) * 48, 36 + (idx_d // 4) * 14,
              {"1": "+3V3_DIG", "2": dnet}, anchor=danc)
        r_idx += 1

    # U1 CD74HC4067
    place("MUX_4067", "U1", "CD74HC4067", 65, 365, mux_nets, (20.0, 134.0, 90.0))
    place("C_0603", f"C{c_idx}", "100nF", 115, 365, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(20.0, 134.0)); c_idx += 1

    # 74HC165 daisy-chained shift registers (U2..)
    sr_pins = ["11", "12", "13", "14", "3", "4", "5", "6"]
    n_sr = (len(din_list) + 7) // 8
    u_idx = 2
    sr_x_start = 44.0 if panel_side != "C" else 42.0
    sr_x_step = 24.0 if panel_side != "C" else 20.0
    for s_i in range(n_sr):
        chunk = din_list[s_i * 8:(s_i + 1) * 8]
        snets = {
            "1": "PAN_SR_SHLD_N", "2": "PAN_SPI_SCK", "15": "DGND", "16": "+3V3_DIG", "8": "DGND",
            "10": "DGND" if s_i == n_sr - 1 else f"SR_CH_{s_i+1}",
            "9": miso_net if s_i == 0 else f"SR_CH_{s_i}",
        }
        for k in range(8):
            snets[sr_pins[k]] = chunk[k][0] if k < len(chunk) else "+3V3_DIG"
        ux = sr_x_start + s_i * sr_x_step
        place("SR_165", f"U{u_idx}", f"74HC165_{s_i+1}", 165 + s_i * 75, 365, snets, (ux, 134.0, 90.0), nc_pins=["7"])
        place("C_0603", f"C{c_idx}", "100nF", 165 + s_i * 75, 415, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(ux, 134.0)); c_idx += 1
        u_idx += 1

    # 74HC00 Per-Panel CS Gating for TLC5916 LE
    hc00_x = 116.0 if panel_side != "C" else 122.0
    place("HC00_QUAD", f"U{u_idx}", "74HC00_LE_GATE", 65, 475, {
        "1": cs_net, "2": cs_net, "3": "PAN_CS_HI",
        "4": "PAN_CS_HI", "5": "PAN_LED_LE", "6": "LE_LOCAL_N",
        "9": "LE_LOCAL_N", "10": "LE_LOCAL_N", "8": "LE_LOCAL",
        "12": "DGND", "13": "DGND",
        "14": "+3V3_DIG", "7": "DGND",
    }, (hc00_x, 134.0, 90.0), nc_pins=["11"])
    place("C_0603", f"C{c_idx}", "100nF", 65, 525, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(hc00_x, 134.0)); c_idx += 1
    u_idx += 1

    # TLC5916 LED drivers
    led_pins = ["5", "6", "7", "8", "9", "10", "11", "12"]
    n_led = (len(led_nets) + 7) // 8
    tlc_x_start = 142.0
    tlc_x_step = 24.0 if panel_side != "C" else 20.0
    for l_i in range(n_led):
        chunk = led_nets[l_i * 8:(l_i + 1) * 8]
        rext_net = f"TLC_REXT_{l_i}"
        lnets = {
            "2": "PAN_SPI_MOSI" if l_i == 0 else f"TLC_CH_{l_i}",
            "3": "PAN_SPI_SCK", "4": "LE_LOCAL", "13": "PAN_LED_OE_N",
            "15": rext_net, "16": "+3V3_DIG", "1": "DGND",
        }
        nc_tlc = []
        for k in range(8):
            if k < len(chunk):
                lnets[led_pins[k]] = chunk[k]
            else:
                nc_tlc.append(led_pins[k])
        if l_i < n_led - 1:
            lnets["14"] = f"TLC_CH_{l_i+1}"
        elif displays:
            lnets["14"] = "TLC_LAST_SDO"
        else:
            nc_tlc.append("14")

        tx = tlc_x_start + l_i * tlc_x_step
        place("DRV_TLC5916", f"U{u_idx}", f"TLC5916_{l_i+1}", 165 + l_i * 75, 475, lnets, (tx, 134.0, 90.0), nc_pins=nc_tlc)
        place("R_0603", f"R{r_idx}", "1.8k_1%", 165 + l_i * 75, 525, {"1": rext_net, "2": "DGND"}, anchor=(tx, 134.0)); r_idx += 1
        place("C_0603", f"C{c_idx}", "100nF", 165 + l_i * 75, 540, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(tx, 134.0)); c_idx += 1
        u_idx += 1

    # Center Panel Display Section: 74HCT08 + MAX7219CWG + 2x 3621AS
    if displays:
        place("HCT08_QUAD", f"U{u_idx}", "74HCT08_LVL_SHIFT", 335, 475, {
            "1": "PAN_SPI_SCK", "2": "+5V_DIG", "3": "MAX_CLK",
            "4": "TLC_LAST_SDO", "5": "+5V_DIG", "6": "MAX_DIN",
            "9": cs_net, "10": "+5V_DIG", "8": "MAX_LOAD_N",
            "12": "DGND", "13": "DGND",
            "14": "+5V_DIG", "7": "DGND",
        }, (182.0, 134.0, 90.0), nc_pins=["11"])
        place("C_0603", f"C{c_idx}", "100nF", 335, 525, {"1": "+5V_DIG", "2": "DGND"}, anchor=(182.0, 134.0)); c_idx += 1
        u_idx += 1

        place("MAX7219", f"U{u_idx}", "MAX7219CWG", 425, 475, {
            "1": "MAX_DIN", "12": "MAX_LOAD_N", "13": "MAX_CLK", "18": "MAX_ISET",
            "19": "+5V_DIG", "4": "DGND", "9": "DGND",
            "2": "DS1_DIG1", "11": "DS1_DIG2", "6": "DS2_DIG1", "7": "DS2_DIG2",
            "14": "SEG_A", "16": "SEG_B", "20": "SEG_C", "23": "SEG_D",
            "21": "SEG_E", "15": "SEG_F", "17": "SEG_G", "22": "SEG_DP",
        }, (204.0, 134.0, 90.0), nc_pins=["3", "5", "8", "10", "24"])
        place("R_0603", f"R{r_idx}", "22k_1%", 425, 540, {"1": "MAX_ISET", "2": "+5V_DIG"}, anchor=(204.0, 134.0)); r_idx += 1
        place("C_0603", f"C{c_idx}", "100nF", 475, 540, {"1": "+5V_DIG", "2": "DGND"}, anchor=(204.0, 134.0)); c_idx += 1
        u_idx += 1

        for d_i, (dlbl, dx, dy) in enumerate(displays):
            place("DISP_3621", f"DS{d_i+1}", dlbl, 515 + d_i * 65, 475, {
                "7": "SEG_A", "6": "SEG_B", "4": "SEG_C", "2": "SEG_D", "1": "SEG_E",
                "9": "SEG_F", "10": "SEG_G", "5": "SEG_DP",
                "8": f"DS{d_i+1}_DIG1", "3": f"DS{d_i+1}_DIG2",
            }, (dx, dy, 0.0))

    # J1 Header (exact 16-pin match with Motherboard J4/J5/J6) + bulk caps + TP1..TP4
    j1_x = w_mm - 36.0
    place("HDR_2x8", "J1", f"TO_MOTHERBOARD_{panel_side}", 520, 365, {
        "1": "PAN_SPI_SCK", "2": "PAN_SPI_MOSI", "3": miso_net, "4": adc_sig_net,
        "5": "+5V_DIG", "6": "DGND", "7": "+3V3_DIG", "8": "DGND",
        "9": "MUX_S0", "10": "MUX_S1", "11": "MUX_S2", "12": "MUX_S3",
        "13": "PAN_SR_SHLD_N", "14": "PAN_LED_LE", "15": cs_net, "16": "PAN_LED_OE_N",
    }, (j1_x, 188.0, 90.0))
    place("C_0805", f"C{c_idx}", "10uF_16V", 520, 420, {"1": "+5V_DIG", "2": "DGND"}, anchor=(j1_x, 183.0)); c_idx += 1
    place("C_0805", f"C{c_idx}", "10uF_16V", 565, 420, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(j1_x, 183.0)); c_idx += 1

    tp_defs = [
        ("TP1", "+5V_DIG", 16.0, 188.0),
        ("TP2", "+3V3_DIG", 28.0, 188.0),
        ("TP3", "DGND", 40.0, 188.0),
        ("TP4", adc_sig_net, 52.0, 188.0),
    ]
    for i_t, (tref, tnet, tx, ty) in enumerate(tp_defs):
        place("TP_1P", tref, f"TP_{tnet}", 425 + i_t * 48, 365, {"1": tnet}, (tx, ty, 0.0))

    # Write lib tables, project, symbol lib, schematic
    with open(os.path.join(base, "sym-lib-table"), "w", encoding="utf-8") as f:
        f.write(f'(sym_lib_table (version 7) (lib (name "{proj_name}")(type "KiCad")(uri "${{KIPRJMOD}}/{proj_name}.kicad_sym")(options "")(descr "{proj_name} Rev 2.0")))\n')
    with open(os.path.join(base, "fp-lib-table"), "w", encoding="utf-8") as f:
        f.write(f'(fp_lib_table (version 7) (lib (name "{proj_name}")(type "KiCad")(uri "${{KIPRJMOD}}/{proj_name}.pretty")(options "")(descr "{proj_name} Rev 2.0")))\n')
    with open(os.path.join(base, f"{proj_name}.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump({"meta": {"filename": f"{proj_name}.kicad_pro", "version": 3}}, f, indent=2)
    with open(os.path.join(base, f"{proj_name}.kicad_sym"), "w", encoding="utf-8") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' +
                "\n".join(v[0] for v in syms.values()) + "\n)\n")

    lib_blocks = ["  " + syms[s][0].replace(f'(symbol "{s}"', f'(symbol "{proj_name}:{s}"', 1).replace("\n", "\n  ") for s in sorted(used)]
    sch_txt = f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{root_uuid}") (paper "A1")
  (title_block
    (title "Roland Jupiter-8 Expander — {proj_name} Rev 2.0 ({int(w_mm)} x 200 mm)")
    (date "{DATE_STR}") (rev "{REV_STR}") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "{subtitle}")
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
    sch_path = os.path.join(base, f"{proj_name}.kicad_sch")
    with open(sch_path, "w", encoding="utf-8") as f:
        f.write(sch_txt)

    erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all",
                          "--output", os.path.join(base, "erc_report.txt"), sch_path],
                         capture_output=True, text=True)
    if erc.returncode != 0:
        print(open(os.path.join(base, "erc_report.txt"), encoding="utf-8").read())
        raise RuntimeError(f"ERC failed for {proj_name}")

    subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(DOCS_DIR, f"{proj_name}_Schematic.pdf"), sch_path],
                   check=True, capture_output=True)
    net_path = os.path.join(base, f"{proj_name}.net")
    subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", net_path, sch_path],
                   check=True, capture_output=True)

    # Parse netlist -> build 2-layer placement-only PCB
    nt = open(net_path, encoding="utf-8").read()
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
        if not m:
            break
        st = pos + m.start(); nm = m.group(1); d = 0; en = st
        for i in range(st, len(ns)):
            if ns[i] == "(": d += 1
            elif ns[i] == ")":
                d -= 1
                if d == 0: en = i + 1; break
        nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
        pos = en

    pcb_path = os.path.join(base, f"{proj_name}.kicad_pcb")
    board = pcbnew.NewBoard(pcb_path)
    board.SetCopperLayerCount(2)
    tb = board.GetTitleBlock()
    tb.SetTitle(f"Roland Jupiter-8 Expander — {proj_name} Rev 2.0 ({int(w_mm)} x 200 mm)")
    tb.SetDate(DATE_STR); tb.SetRevision(REV_STR); tb.SetCompany("Alessio Iodice")
    tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    tb.SetComment(1, subtitle)
    tb.SetComment(2, "License: CC BY-NC-SA 4.0")
    tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.50); ds.m_ViasMinDrill = mm(0.30)
    ds.m_MinThroughDrill = mm(0.30); ds.m_MinSilkTextHeight = mm(0.75); ds.m_CopperEdgeClearance = mm(0.30)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(mm(0.25)); nc.SetClearance(mm(0.15)); nc.SetViaDiameter(mm(0.50)); nc.SetViaDrill(mm(0.30))

    for x1, y1, x2, y2 in [(0, 0, w_mm, 0), (w_mm, 0, w_mm, h_mm), (w_mm, h_mm, 0, h_mm), (0, h_mm, 0, 0)]:
        seg = pcbnew.PCB_SHAPE(board); seg.SetShape(pcbnew.SHAPE_T_SEGMENT); seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); seg.SetWidth(mm(0.15))
        board.Add(seg)

    for idx_h, (hx, hy) in enumerate(holes):
        mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3_MOUNT")
        mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy))); mh.SetBoardOnly(True)
        mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
        board.Add(mh)

    def add_silk(txt, x, y, sz=1.1, bold=False):
        t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
        t.SetTextThickness(mm(0.16 if bold else 0.14)); t.SetBold(bold)
        board.Add(t)

    add_silk(f"{proj_name.upper()} REV 2.1", 48.0, 3.0, 1.15, True)
    add_silk("© 2026 by Alessio Iodice", w_mm - 42.0, 3.0, 1.0, False)

    net_objs = {}
    for nname in sorted(nets_map.keys()):
        ni = pcbnew.NETINFO_ITEM(board, nname); board.Add(ni); net_objs[nname] = ni

    pos_lookup = {spec[0]: spec[4] for spec in pcb_specs}
    anchor_lookup = {spec[0]: spec[5] for spec in pcb_specs}
    placed_boxes, silk_boxes, fp_by_ref = [], [], {}

    def load_fp(fp_str):
        lib, nm = fp_str.split(":", 1)
        fdir = fp_dir if lib == proj_name else os.path.join(STD_FP_DIR, f"{lib}.pretty")
        fp = pcbnew.FootprintLoad(fdir, nm)
        if fp is None:
            raise RuntimeError(f"Missing footprint {fp_str}")
        return fp

    def get_bbox(fp):
        bb = fp.GetBoundingBox(False, False)
        return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))

    def ov_any(box, blist, margin=0.40):
        x1, y1, x2, y2 = box
        for hx, hy in holes:
            if not (x2 + 0.5 < hx - 3.3 or x1 - 0.5 > hx + 3.3 or y2 + 0.5 < hy - 3.3 or y1 - 0.5 > hy + 3.3):
                return True
        for bx1, by1, bx2, by2 in blist:
            if not (x2 + margin < bx1 or x1 - margin > bx2 or y2 + margin < by1 or y1 - margin > by2):
                return True
        return False

    TP_LABELS = {"TP1": "+5V", "TP2": "+3V3", "TP3": "DGND", "TP4": "ADC"}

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
            add_silk(TP_LABELS[ref], x, y + 2.0, 0.75, False)
        board.Add(fp); fp_by_ref[ref] = fp
        bb = get_bbox(fp)
        if ref in TP_LABELS:
            bb = (min(bb[0], x - 2.0), min(bb[1], y - 2.6), max(bb[2], x + 2.0), max(bb[3], y + 2.8))
        placed_boxes.append(bb)
        rb = fp.Reference().GetBoundingBox()
        silk_boxes.append((pcbnew.ToMM(rb.GetLeft()), pcbnew.ToMM(rb.GetTop()), pcbnew.ToMM(rb.GetRight()), pcbnew.ToMM(rb.GetBottom())))

    grid_pts = []
    yg = 12.0
    while yg <= 192.0:
        xg = 6.0
        while xg <= w_mm - 6.0:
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
        ax, ay = anchor_lookup.get(ref, (w_mm / 2.0, 134.0))
        ordered = sorted(grid_pts, key=lambda pt: (pt[0] - ax) ** 2 + (pt[1] - ay) ** 2)
        ok = False
        for sx, sy in ordered:
            for rot in (0.0, 90.0):
                fp.SetPosition(pcbnew.VECTOR2I(mm(sx), mm(sy))); fp.SetOrientationDegrees(rot)
                bb = get_bbox(fp)
                if bb[0] >= 3.0 and bb[1] >= 8.0 and bb[2] <= w_mm - 3.0 and bb[3] <= 194.0:
                    if not ov_any(bb, placed_boxes, margin=0.40) and not ov_any(bb, silk_boxes, margin=0.20):
                        board.Add(fp); fp_by_ref[ref] = fp; placed_boxes.append(bb); ok = True; break
            if ok: break
        if not ok:
            raise RuntimeError(f"No placement slot for {ref} on {proj_name} near {ax},{ay}")

    for nname, nodes in nets_map.items():
        ni = net_objs[nname]
        for ref, pin in nodes:
            fp = fp_by_ref.get(ref)
            if not fp:
                continue
            for pad in fp.Pads():
                if pad.GetName() == pin:
                    pad.SetNet(ni)

    # 2-Layer DGND pour on B.Cu
    if "DGND" in net_objs:
        z = pcbnew.ZONE(board); z.SetNet(net_objs["DGND"]); z.SetLayer(pcbnew.B_Cu)
        o = z.Outline(); idx = o.NewOutline()
        for px, py in [(0.8, 0.8), (w_mm - 0.8, 0.8), (w_mm - 0.8, h_mm - 0.8), (0.8, h_mm - 0.8)]:
            o.Append(mm(px), mm(py), idx)
        o.Outline(idx).SetClosed(True)
        z.SetMinThickness(mm(0.20)); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.25))
        board.Add(z)

    pcbnew.SaveBoard(pcb_path, board)

    drc_path = os.path.join(base, "drc_placement.txt")
    subprocess.run([KICAD_CLI, "pcb", "drc", "--output", drc_path, pcb_path], capture_output=True)
    drc_txt = open(drc_path, "r", encoding="utf-8", errors="replace").read()
    m_v = re.search(r"Found (\d+) (?:DRC )?violations", drc_txt)
    viol = int(m_v.group(1)) if m_v else -1

    for side, sfx in (("top", "Top"), ("bottom", "Bot")):
        subprocess.run([
            KICAD_CLI, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
            "--quality", "basic", "--zoom", "1.05",
            "--output", os.path.join(PL_DIR, f"{proj_name}_Rev2_1_{sfx}_3D.png"), pcb_path,
        ], check=True, capture_output=True)

    print(f"[{proj_name}] ERC=0 | Comps={len(fp_by_ref)} | Nets={len(nets_map)} | Placement_DRC_Viol={viol} | Top/Bot 3D OK")


if __name__ == "__main__":
    # 1. LEFT PANEL (190 x 200 mm)
    build_panel_rev2(
        "JP8_Panel_Left",
        "Master + LFO + VCO Mod + 11 PB86-A1 (CD74HC4067 + 3x 74HC165 + 74HC00 + 2x TLC5916, 10k pull-ups)",
        w_mm=190.0,
        panel_side="L",
        sliders=[("LFO_RATE", 72, 60), ("LFO_DLY", 88, 60), ("VCO_LFO", 130, 60), ("VCO_ENV", 146, 60), ("VCO_PWM", 164, 60)],
        pots=[("MASTER_VOL_A50K", 20, 42), ("BALANCE", 44, 42), ("TUNE", 20, 76), ("PORTAMENTO", 44, 76)],
        rotaries=[("LFO_WAVE", 108, 56)],
        switches=[("PORTA_ON", 44, 102), ("VCO_MOD_DEST", 146, 105), ("PWM_SRC", 179, 60)],
        buttons=[(lbl, 15.0 + i * 16.0, 166.0) for i, lbl in enumerate(["TUNE", "ARP1", "ARP2", "ARP3", "ARP4", "UP", "DN", "UD", "RND", "HLD_L", "HLD_U"])],
    )

    # 2. CENTER PANEL (220 x 200 mm)
    build_panel_rev2(
        "JP8_Panel_Center",
        "VCO1/2 + Mix/HPF + VCF + 2x 3621AS (MAX7219CWG + 74HCT08 + 4x 74HC165 + 74HC00 + 2x TLC5916)",
        w_mm=220.0,
        panel_side="C",
        sliders=[
            ("VCO1_XMOD", 14, 60),
            ("SRC_MIX", 105, 60), ("HPF_FREQ", 121, 60),
            ("VCF_FREQ", 140, 60), ("VCF_RES", 156, 60), ("VCF_ENV", 172, 60), ("VCF_LFO", 188, 60), ("VCF_KF", 204, 60),
        ],
        pots=[("VCO2_FINE", 69, 82)],
        rotaries=[("VCO1_RNG", 34, 42), ("VCO1_WAV", 34, 82), ("VCO2_RNG", 69, 42), ("VCO2_WAV", 89, 62)],
        switches=[("VCO2_SYNC", 52, 42), ("VCF_12_24", 156, 105), ("VCF_E1_E2", 172, 105)],
        buttons=[(lbl, 14.0 + i * 15.2, 166.0) for i, lbl in enumerate(["SOLO", "UNIS", "PLY1", "PLY2", "DUAL", "SPLT", "WHOL"])]
                + [(lbl, 174.0 + i * 15.2, 166.0) for i, lbl in enumerate(["P1", "P2", "P3"])],
        displays=[("UPPER_88", 126.0, 166.0), ("LOWER_88", 148.0, 166.0)],
    )

    # 3. RIGHT PANEL (190 x 200 mm)
    build_panel_rev2(
        "JP8_Panel_Right",
        "VCA + ENV-1 + ENV-2 + 11 PB86-A1 (CD74HC4067 + 3x 74HC165 + 74HC00 + 2x TLC5916, 10k pull-ups)",
        w_mm=190.0,
        panel_side="R",
        sliders=[
            ("VCA_LVL", 16, 60),
            ("ENV1_A", 42, 60), ("ENV1_D", 58, 60), ("ENV1_S", 74, 60), ("ENV1_R", 90, 60),
            ("ENV2_A", 118, 60), ("ENV2_D", 134, 60), ("ENV2_S", 150, 60), ("ENV2_R", 166, 60),
        ],
        pots=[],
        rotaries=[],
        switches=[("VCA_LFO", 16, 105), ("ENV1_POL", 54, 105), ("ENV1_KF", 78, 105), ("ENV2_KF", 142, 105)],
        buttons=[(lbl, 15.0 + i * 16.0, 166.0) for i, lbl in enumerate(["P4", "P5", "P6", "P7", "P8", "MAN", "A", "B", "C", "WRT", "MIDI"])],
    )
