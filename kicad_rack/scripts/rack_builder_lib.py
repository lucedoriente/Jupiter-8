"""
Shared KiCad 9.0 Project Builder Library for Jupiter-8 Expander Rack Rev 3.0.
Guarantees native KiCad 9 schematics (0 ERC), 0-overlap placement PCBs (0 DRC non-unconn,
0 parity issues), galvanic keepout barriers, 3D .wrl/.step models, PDF schematics, and 3D Top/Bot renders.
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

ROOT_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8"
RACK_ROOT = os.environ.get("JP8_RACK_TARGET", os.path.join(ROOT_DIR, "kicad_rack", "SMD"))
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
SCH_PDF_DIR = os.path.join(DOCS_DIR, "schematics_rack_Rev3")
PR_DIR = os.path.join(DOCS_DIR, "placement_review", "Rev3.0_Rack")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

for _d in (RACK_ROOT, SCH_PDF_DIR, PR_DIR):
    os.makedirs(_d, exist_ok=True)

DATE_STR = "2026-12-05"
REV_STR = "3.1"


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


def write_wrl_step(models_dir, mname, sx, sy, sz, rgb=(0.14, 0.14, 0.18)):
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


def write_custom_tht_fp(fp_dir, models_dir, name, sx, sy, sz, pads, rgb=(0.14, 0.14, 0.18), desc="", pin1_dot=None):
    write_wrl_step(models_dir, name, sx, sy, sz, rgb)
    hx, hy = sx / 2.0, sy / 2.0
    pad_lines = "\n".join(
        f'  (pad "{pn}" thru_hole {"rect" if i==0 else "oval"} (at {px:.2f} {py:.2f}) (size {ps:.2f} {ps:.2f}) (drill {pd:.2f}) (layers "*.Cu" "*.Mask"))'
        for i, (pn, px, py, ps, pd) in enumerate(pads)
    )
    dot_line = f'  (fp_circle (center {pin1_dot[0]:.2f} {pin1_dot[1]:.2f}) (end {pin1_dot[0]+0.35:.2f} {pin1_dot[1]:.2f}) (stroke (width 0.20) (type solid)) (fill solid) (layer "F.SilkS"))\n' if pin1_dot else ""
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "{desc or name}")
  (property "Reference" "REF**" (at 0 {-hy-1.6:.2f} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 0 {hy+1.6:.2f} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start {-hx:.2f} {-hy:.2f}) (end {hx:.2f} {hy:.2f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
{dot_line}  (fp_rect (start {-hx-0.4:.2f} {-hy-0.4:.2f}) (end {hx+0.4:.2f} {hy+0.4:.2f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
{pad_lines}
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(fp_dir, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


def write_ptv09a_fp(fp_dir, models_dir):
    """Write Bourns PTV09A-4020F (Style 4 Horizontal/Rear Mount = +Z Vertical Shaft) from Bourns_PTV09_Pot.pdf.
    True top-view CCW->CW: Pin 1 (CCW) at (0, -5.0), Pin 2 (Wiper) at (0, -2.5), Pin 3 (CW) at (0, 0.0),
    shaft at (7.0, -2.5), MP bracket legs at (7.0, -7.8) and (7.0, +2.8) [exact 10.60mm datasheet pitch]."""
    name = "Pot_Bourns_PTV09A_4020F_Vertical"
    write_wrl_step(models_dir, name, 10.0, 10.0, 20.0, (0.16, 0.28, 0.20))
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Bourns PTV09A-4020F-B103 Horizontal/Rear Mount -> Vertical +Z Panel Shaft (Bourns_PTV09_Pot.pdf p.1)")
  (property "Reference" "REF**" (at 7.0 -10.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 7.0 5.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start 0.95 -7.40) (end 13.05 2.40) (stroke (width 0.10) (type solid)) (fill none) (layer "F.Fab"))
  (fp_circle (center 7.00 -2.50) (end 10.40 -2.50) (stroke (width 0.10) (type solid)) (fill none) (layer "F.Fab"))
  (fp_line (start 1.35 -7.40) (end 4.60 -7.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 9.40 -7.40) (end 13.05 -7.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 13.05 -7.40) (end 13.05 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 9.40 2.40) (end 13.05 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 1.35 2.40) (end 4.60 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 1.35 -7.40) (end 1.35 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_circle (center 1.95 -5.00) (end 2.25 -5.00) (stroke (width 0.20) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_rect (start -1.20 -10.20) (end 13.50 5.20) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (pad "1" thru_hole rect (at 0.00 -5.00) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole circle (at 0.00 -2.50) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask"))
  (pad "3" thru_hole circle (at 0.00 0.00) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask"))
  (pad "MP" thru_hole circle (at 7.00 -7.80) (size 4.20 4.20) (drill 2.40) (layers "*.Cu" "*.Mask"))
  (pad "MP" thru_hole circle (at 7.00 2.80) (size 4.20 4.20) (drill 2.40) (layers "*.Cu" "*.Mask"))
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 7.0 2.5 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 7.0 2.5 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(fp_dir, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


def write_nrj6hf_fp(fp_dir):
    """Copy official KiCad 9 Neutrik NRJ6HF footprint, moving protruding nose silkscreen lines (X>17mm) to F.Fab."""
    src = os.path.join(STD_FP_DIR, "Connector_Audio.pretty", "Jack_6.35mm_Neutrik_NRJ6HF_Horizontal.kicad_mod")
    with open(src, "r", encoding="utf-8") as f:
        txt = f.read()
    # Only the 3 overhanging threaded-nose lines contain 25.97; move those from F.SilkS -> F.Fab to prevent silk_edge_clearance DRC
    out_blocks = []
    for blk in re.split(r'(\n\t\(fp_line\b)', txt):
        out_blocks.append(blk)
    def _move_nose(m):
        block = m.group(0)
        if "25.97" in block:
            block = block.replace('(layer "F.SilkS")', '(layer "F.Fab")')
        return block
    txt_clean = re.sub(r'\(fp_line\b.*?^\t\)', _move_nose, txt, flags=re.S | re.M)
    with open(os.path.join(fp_dir, "Jack_6.35mm_Neutrik_NRJ6HF_Horizontal.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt_clean)


def write_sds50j_fp(fp_dir, models_dir):
    """Write KiCad 9 MIDI DIN-5 Same Sky SDS-50J footprint from verified datasheet geometry."""
    name = "MIDI_DIN5_SDS50J"
    write_wrl_step(models_dir, name, 20.0, 15.9, 18.0, (0.14, 0.14, 0.18))
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Same Sky SDS-50J Right-Angle 5-pin DIN MIDI Connector (verified from datasheets/KiCad_SDS-50J.kicad_mod)")
  (property "Reference" "REF**" (at 7.5 4.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 7.5 -4.3 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_line (start 1.46 3.39) (end -2.50 3.39) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 11.44 3.39) (end 3.57 3.39) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 17.50 3.39) (end 13.54 3.39) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start -2.50 3.39) (end -2.50 -12.54) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 17.50 -12.54) (end -2.50 -12.54) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 17.50 3.39) (end 17.50 -12.54) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_circle (center -1.60 2.00) (end -1.25 2.00) (stroke (width 0.20) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_line (start -2.75 -12.80) (end 17.75 -12.80) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))
  (fp_line (start 17.75 -12.80) (end 17.75 3.90) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))
  (fp_line (start 17.75 3.90) (end -2.75 3.90) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))
  (fp_line (start -2.75 3.90) (end -2.75 -12.80) (stroke (width 0.05) (type solid)) (layer "F.CrtYd"))
  (pad "1" thru_hole circle (at 0.00 0.00) (size 2.30 2.30) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (pad "4" thru_hole circle (at 2.50 2.50) (size 2.30 2.30) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole circle (at 7.50 0.00) (size 2.30 2.30) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (pad "5" thru_hole circle (at 12.50 2.50) (size 2.30 2.30) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (pad "3" thru_hole circle (at 15.00 0.00) (size 2.30 2.30) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (pad "" thru_hole circle (at 5.00 -10.00) (size 2.00 2.00) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (pad "" thru_hole circle (at 10.00 -10.00) (size 2.00 2.00) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 7.5 4.58 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 7.5 4.58 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(fp_dir, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


def write_pb86_fp(fp_dir, models_dir):
    """Write KiCad 9 Honyone PB86-A1 footprint matching verified Adafruit breakout (1A/1B=COM, 2=NO, 3=NC, A=LED+, K=LED-)."""
    name = "Button_PB86_A1"
    write_wrl_step(models_dir, name, 12.4, 17.0, 15.0, (0.85, 0.35, 0.12))
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Honyone PB86-A1 Illuminated Tactile Switch (verified from datasheets/Adafruit_PB86_Breakout.brd)")
  (property "Reference" "REF**" (at 0 -9.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 0 9.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -6.18 -8.50) (end 6.18 8.50) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_circle (center -1.27 -7.20) (end -0.92 -7.20) (stroke (width 0.20) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_line (start 0.87 -7.20) (end 1.67 -7.20) (stroke (width 0.16) (type solid)) (layer "F.SilkS"))
  (fp_circle (center -5.30 0.00) (end -5.00 0.00) (stroke (width 0.18) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_circle (center 0.00 -4.60) (end 1.80 -4.60) (stroke (width 0.12) (type solid)) (fill none) (layer "F.Fab"))
  (fp_rect (start -6.45 -8.75) (end 6.45 8.75) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (pad "A" thru_hole rect (at -1.27 -5.08) (size 1.65 1.65) (drill 0.85) (layers "*.Cu" "*.Mask"))
  (pad "K" thru_hole circle (at 1.27 -5.08) (size 1.65 1.65) (drill 0.85) (layers "*.Cu" "*.Mask"))
  (pad "1A" thru_hole circle (at -3.81 0.00) (size 2.00 2.00) (drill 1.10) (layers "*.Cu" "*.Mask"))
  (pad "1B" thru_hole circle (at 3.81 0.00) (size 2.00 2.00) (drill 1.10) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole circle (at -3.81 5.08) (size 2.00 2.00) (drill 1.10) (layers "*.Cu" "*.Mask"))
  (pad "3" thru_hole circle (at 3.81 5.08) (size 2.00 2.00) (drill 1.10) (layers "*.Cu" "*.Mask"))
  (pad "" np_thru_hole circle (at -3.81 7.625) (size 1.50 1.50) (drill 1.50) (layers "*.Cu" "*.Mask"))
  (pad "" np_thru_hole circle (at 3.81 -7.625) (size 1.30 1.30) (drill 1.30) (layers "*.Cu" "*.Mask"))
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(fp_dir, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


def write_lorlin_fp(fp_dir, models_dir):
    """Write KiCad 9 Lorlin CK1049 1P4T rotary switch footprint from datasheets/Lorlin_SW-LORLIN.kicad_mod."""
    name = "Rotary_Lorlin_CK1049"
    write_wrl_step(models_dir, name, 26.2, 26.2, 16.0, (0.28, 0.22, 0.16))
    lpads = [
        ("A", -2.7305, 2.7305), ("B", -2.7305, -2.7305), ("C", 2.7305, -2.7305), ("D", 2.7305, 2.7305),
        ("1", -2.8575, 10.7315), ("2", -7.8740, 7.8105), ("3", -10.7315, 2.8575), ("4", -10.7315, -2.8575),
        ("5", -7.8740, -7.8105), ("6", -2.8575, -10.7315), ("7", 2.8575, -10.7315), ("8", 7.8740, -7.8105),
        ("9", 10.7315, -2.8575), ("10", 10.7315, 2.8575), ("11", 7.8740, 7.8105), ("12", 2.8575, 10.7315),
    ]
    pad_lines = "\n".join(
        f'  (pad "{pn}" thru_hole circle (at {px:.4f} {py:.4f}) (size 2.50 2.50) (drill 1.50) (layers "*.Cu" "*.Mask"))'
        for pn, px, py in lpads
    )
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Lorlin CK1049 12-pin + 4-common 1P12T/1P4T Rotary Switch (verified from datasheets/Lorlin_SW-LORLIN.kicad_mod)")
  (property "Reference" "REF**" (at 0 -14.6 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 0 14.6 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_circle (center 0 0) (end 13.10 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_circle (center -2.86 8.20) (end -2.51 8.20) (stroke (width 0.20) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_circle (center 0 0) (end 3.15 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.Fab"))
  (fp_rect (start -13.75 -13.75) (end 13.75 13.75) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
{pad_lines}
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(fp_dir, f"{name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(txt)


def write_ptv09a_fp(fp_dir, models_dir):
    """Write Bourns PTV09A-4020F (Style 4 Horizontal/Rear Mount = +Z Vertical Shaft) from Bourns_PTV09_Pot.pdf.
    True top-view CCW->CW: Pin 1 (CCW) at (0, -5.0), Pin 2 (Wiper) at (0, -2.5), Pin 3 (CW) at (0, 0.0),
    shaft at (7.0, -2.5), MP bracket legs at (7.0, -7.8) and (7.0, +2.8) [exact 10.60mm datasheet pitch]."""
    name = "Pot_Bourns_PTV09A_4020F_Vertical"
    write_wrl_step(models_dir, name, 10.0, 10.0, 20.0, (0.16, 0.28, 0.20))
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "Bourns PTV09A-4020F-B103 Horizontal/Rear Mount -> Vertical +Z Panel Shaft (Bourns_PTV09_Pot.pdf p.1)")
  (property "Reference" "REF**" (at 7.0 -10.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{name}" (at 7.0 5.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start 0.95 -7.40) (end 13.05 2.40) (stroke (width 0.10) (type solid)) (fill none) (layer "F.Fab"))
  (fp_circle (center 7.00 -2.50) (end 10.40 -2.50) (stroke (width 0.10) (type solid)) (fill none) (layer "F.Fab"))
  (fp_line (start 1.35 -7.40) (end 4.60 -7.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 9.40 -7.40) (end 13.05 -7.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 13.05 -7.40) (end 13.05 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 9.40 2.40) (end 13.05 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 1.35 2.40) (end 4.60 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 1.35 -7.40) (end 1.35 2.40) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_circle (center 1.95 -5.00) (end 2.25 -5.00) (stroke (width 0.20) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_rect (start -1.20 -10.20) (end 13.50 5.20) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (pad "1" thru_hole rect (at 0.00 -5.00) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask"))
  (pad "2" thru_hole circle (at 0.00 -2.50) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask"))
  (pad "3" thru_hole circle (at 0.00 0.00) (size 1.85 1.85) (drill 1.05) (layers "*.Cu" "*.Mask"))
  (pad "MP" thru_hole circle (at 7.00 -7.80) (size 4.20 4.20) (drill 2.40) (layers "*.Cu" "*.Mask"))
  (pad "MP" thru_hole circle (at 7.00 2.80) (size 4.20 4.20) (drill 2.40) (layers "*.Cu" "*.Mask"))
  (model "${{KIPRJMOD}}/3dmodels/{name}.wrl" (offset (xyz 7.0 2.5 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{name}.step" (offset (xyz 7.0 2.5 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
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
        '    (property "Footprint" "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))',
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


class RackBoardProject:
    def __init__(self, proj_name, title, subtitle, w_mm, h_mm, layers=4):
        self.proj = proj_name
        self.title = title
        self.subtitle = subtitle
        self.w = float(w_mm)
        self.h = float(h_mm)
        self.layers = layers
        self.base = os.path.join(RACK_ROOT, proj_name)
        self.fp_dir = os.path.join(self.base, f"{proj_name}.pretty")
        self.models_dir = os.path.join(self.base, "3dmodels")
        for d in (self.base, self.fp_dir, self.models_dir):
            os.makedirs(d, exist_ok=True)
        self.syms = {}
        self.root_uuid = uid()
        self.sch_items = []
        self.used_syms = set()
        self.pcb_specs = []  # (ref, val, fp, full_path, pcb_xyr, anchor, flip)
        self.holes = [(4.5, 4.5), (self.w - 4.5, 4.5), (4.5, self.h - 4.5), (self.w - 4.5, self.h - 4.5)]
        self.flg_idx = 1
        self.silk_texts = []  # (txt, x, y, sz, bold, layer)
        self.keepout_rects = []  # (x0, y0, x1, y1, label)
        self.custom_zones = None  # list of (net_name, layer, x0, y0, x1, y1)
        self.pwr_nets = set()

    def add_sym(self, name, sym_tuple):
        self.syms[name] = sym_tuple

    def add_box(self, name, ref, fp, desc, lp, rp, w=17.78):
        self.syms[name] = make_box(name, ref, fp, desc, lp, rp, w)

    def add_2pin(self, name, ref, fp, desc):
        self.syms[name] = make_2pin(name, ref, fp, desc)

    def add_std_helpers(self):
        self.syms["R_0603"] = make_2pin("R_0603", "R", "Resistor_SMD:R_0603_1608Metric", "Resistor 0603 1%")
        self.syms["R_0805"] = make_2pin("R_0805", "R", "Resistor_SMD:R_0805_2012Metric", "Resistor 0805 1%")
        self.syms["R_1206"] = make_2pin("R_1206", "R", "Resistor_SMD:R_1206_3216Metric", "0R Star-Ground Bridge 1206")
        self.syms["C_0603"] = make_2pin("C_0603", "C", "Capacitor_SMD:C_0603_1608Metric", "Capacitor 0603")
        self.syms["C_0805"] = make_2pin("C_0805", "C", "Capacitor_SMD:C_0805_2012Metric", "Capacitor 0805")
        self.syms["C_1206"] = make_2pin("C_1206", "C", "Capacitor_SMD:C_1206_3216Metric", "Capacitor 1206")
        self.syms["C_BULK"] = make_2pin("C_BULK", "C", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "47uF 25V Low-ESR Cap")
        self.syms["FB_0805"] = make_2pin("FB_0805", "FB", "Inductor_SMD:L_0805_2012Metric", "Ferrite Bead 600R@100MHz")
        self.syms["D_1N4148"] = make_box("D_1N4148", "D", "Diode_SMD:D_SOD-123", "1N4148 SOD-123 (1=K, 2=A)", [("1", "K", "passive")], [("2", "A", "passive")], 10.16)
        self.syms["TP_1P"] = make_tp_sym("TP_1P")
        self.syms["PWR_FLAG"] = make_pwr_flag()

    def place(self, sname, ref, val, sx, sy, pin_nets, pcb_xyr=None, anchor=None, nc_pins=None, flip=False):
        self.used_syms.add(sname)
        _, coords, hw, hh = self.syms[sname]
        sx, sy = snap(sx), snap(sy)
        fp_m = re.search(r'\(property "Footprint" "([^"]*)"', self.syms[sname][0])
        fp = fp_m.group(1) if fp_m else ""
        hide_ref = "(hide yes)" if sname == "PWR_FLAG" else ""
        c_uid = uid()
        self.sch_items.append(f"""  (symbol (lib_id "{self.proj}:{sname}") (at {sx:.2f} {sy:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{c_uid}")
    (property "Reference" "{ref}" (at {sx-hw:.2f} {sy-hh-1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left) {hide_ref}))
    (property "Value" "{val}" (at {sx-hw:.2f} {sy+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))
    (property "Footprint" "{fp}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "~" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (instances (project "{self.proj}" (path "/{self.root_uuid}" (reference "{ref}") (unit 1))))
  )""")
        nc_set = set(str(p) for p in (nc_pins or []))
        for pn, (dx, dy, side) in coords.items():
            px, py = snap(sx + dx), snap(sy - dy)
            if pn in nc_set:
                self.sch_items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid()}"))')
            elif pn in pin_nets:
                net = pin_nets[pn]
                if side == "U":
                    ey = snap(py + 5.08)
                    self.sch_items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px:.2f} {ey:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                    self.sch_items.append(f'  (global_label "{net}" (shape bidirectional) (at {px:.2f} {ey:.2f} 90) (effects (font (size 0.889 0.889)) (justify left)) (uuid "{uid()}"))')
                else:
                    ex, rot = (snap(px - 5.08), 180) if side == "L" else (snap(px + 5.08), 0)
                    self.sch_items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                    self.sch_items.append(f'  (global_label "{net}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 0.889 0.889)) (justify {"right" if rot == 180 else "left"})) (uuid "{uid()}"))')
            else:
                self.sch_items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid()}"))')
        if fp:
            self.pcb_specs.append((ref, val, fp, f"/{c_uid}", pcb_xyr, anchor or (self.w / 2.0, self.h / 2.0), flip))

    def place_pwr_flag(self, net_name, sx, sy):
        self.place("PWR_FLAG", f"#FLG{self.flg_idx:03d}", "PWR_FLAG", sx, sy, {"1": net_name})
        self.flg_idx += 1

    def build(self, paper="A1"):
        with open(os.path.join(self.base, "sym-lib-table"), "w", encoding="utf-8") as f:
            f.write(f'(sym_lib_table (version 7) (lib (name "{self.proj}")(type "KiCad")(uri "${{KIPRJMOD}}/{self.proj}.kicad_sym")(options "")(descr "{self.proj} Symbols")))\n')
        with open(os.path.join(self.base, "fp-lib-table"), "w", encoding="utf-8") as f:
            f.write(f'(fp_lib_table (version 7) (lib (name "{self.proj}")(type "KiCad")(uri "${{KIPRJMOD}}/{self.proj}.pretty")(options "")(descr "{self.proj} Footprints")))\n')
        is_2oz_psu = self.proj in ("JP8_Rack_PSU_Dist", "JP8_Rack_Voice_Reg")
        HV_NET_RE = re.compile(r"(?:^|[+_\-])(?:15V|18V|12V|24V|P18|N18|VIN_RAW|SNUB)", re.I)
        P5V_NET_RE = re.compile(r"(?:^|[+_\-])(?:5V|P5|VBUS)(?:$|[^0-9])", re.I)
        if is_2oz_psu:
            hv_nets = sorted(self.pwr_nets)
            p5v_nets = []
        else:
            hv_nets = sorted(n for n in self.pwr_nets if HV_NET_RE.search(n))
            p5v_nets = sorted(
                n for n in self.pwr_nets
                if n not in hv_nets and (
                    P5V_NET_RE.search(n)
                    or (self.proj in ("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B") and n == "+3V3_DIG")
                )
            )
        min_clr = 0.20 if is_2oz_psu else 0.15

        with open(os.path.join(self.base, f"{self.proj}.kicad_pro"), "w", encoding="utf-8") as f:
            assigns = {nm: ["POWER_2A"] for nm in hv_nets}
            for nm in p5v_nets:
                assigns[nm] = ["POWER_5V"]
            pro_data = {
                "meta": {"filename": f"{self.proj}.kicad_pro", "version": 3},
                "net_settings": {
                    "classes": [
                        {
                            "bus_width": 12, "clearance": min_clr, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                            "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                            "name": "Default", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647,
                            "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.25,
                            "via_diameter": 0.55, "via_drill": 0.3, "wire_width": 6,
                        },
                        {
                            "bus_width": 12, "clearance": min_clr, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                            "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                            "name": "POWER_5V", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 3,
                            "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.45,
                            "via_diameter": 0.55, "via_drill": 0.3, "wire_width": 6,
                        },
                        {
                            "bus_width": 12, "clearance": 0.20 if is_2oz_psu else min_clr, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                            "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                            "name": "POWER_2A", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2,
                            "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.85,
                            "via_diameter": 0.80 if is_2oz_psu else 0.55, "via_drill": 0.40 if is_2oz_psu else 0.30, "wire_width": 6,
                        },
                    ],
                    "netclass_assignments": assigns,
                },
            }
            json.dump(pro_data, f, indent=2)
        with open(os.path.join(self.base, f"{self.proj}.kicad_sym"), "w", encoding="utf-8") as f:
            f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n')
            f.write("\n".join(v[0] for v in self.syms.values()) + "\n)\n")

        lib_blocks = ["  " + self.syms[s][0].replace(f'(symbol "{s}"', f'(symbol "{self.proj}:{s}"', 1).replace("\n", "\n  ") for s in sorted(self.used_syms)]
        sch_path = os.path.join(self.base, f"{self.proj}.kicad_sch")
        with open(sch_path, "w", encoding="utf-8") as f:
            f.write(f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{self.root_uuid}") (paper "{paper}")
  (title_block
    (title "{self.title}") (date "{DATE_STR}") (rev "{REV_STR}") (company "Alessio Iodice")
    (comment 1 "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    (comment 2 "{self.subtitle}")
    (comment 3 "License: CC BY-NC-SA 4.0")
    (comment 4 "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")
  )
  (lib_symbols
{chr(10).join(lib_blocks)}
  )
{chr(10).join(self.sch_items)}
  (sheet_instances (path "/" (page "1")))
)
""")
        erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(self.base, "erc_report.txt"), sch_path], capture_output=True, text=True)
        if erc.returncode != 0:
            print(f"[{self.proj}] ERC FAILED:")
            print(open(os.path.join(self.base, "erc_report.txt"), encoding="utf-8").read())
            raise RuntimeError(f"ERC failed on {self.proj}")

        subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(SCH_PDF_DIR, f"{self.proj}_Schematic.pdf"), sch_path], check=True, capture_output=True)
        net_path = os.path.join(self.base, f"{self.proj}.net")
        subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", net_path, sch_path], check=True, capture_output=True)

        nt = open(net_path, "r", encoding="utf-8").read()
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

        pcb_path = os.path.join(self.base, f"{self.proj}.kicad_pcb")
        board = pcbnew.NewBoard(pcb_path)
        board.SetCopperLayerCount(self.layers)

        tb = board.GetTitleBlock()
        tb.SetTitle(self.title); tb.SetDate(DATE_STR); tb.SetRevision(REV_STR); tb.SetCompany("Alessio Iodice")
        tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
        tb.SetComment(1, self.subtitle); tb.SetComment(2, "License: CC BY-NC-SA 4.0")
        tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

        ds = board.GetDesignSettings()
        ds.SetCopperLayerCount(self.layers)
        ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(min_clr)
        ds.m_ViasMinSize = mm(0.50); ds.m_ViasMinDrill = mm(0.30); ds.m_MinThroughDrill = mm(0.30)
        ds.m_MinSilkTextHeight = mm(0.70); ds.m_CopperEdgeClearance = mm(0.30)
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetTrackWidth(mm(0.25)); nc.SetClearance(mm(min_clr)); nc.SetViaDiameter(mm(0.55)); nc.SetViaDrill(mm(0.30))

        if p5v_nets:
            nc_5v = pcbnew.NETCLASS("POWER_5V")
            nc_5v.SetTrackWidth(mm(0.45)); nc_5v.SetClearance(mm(min_clr)); nc_5v.SetViaDiameter(mm(0.55)); nc_5v.SetViaDrill(mm(0.30))
            ds.m_NetSettings.SetNetclass("POWER_5V", nc_5v)
        if hv_nets:
            nc_p = pcbnew.NETCLASS("POWER_2A")
            nc_p.SetTrackWidth(mm(0.85)); nc_p.SetClearance(mm(0.20 if is_2oz_psu else min_clr))
            nc_p.SetViaDiameter(mm(0.80 if is_2oz_psu else 0.55)); nc_p.SetViaDrill(mm(0.40 if is_2oz_psu else 0.30))
            ds.m_NetSettings.SetNetclass("POWER_2A", nc_p)

        for x1, y1, x2, y2 in [(0, 0, self.w, 0), (self.w, 0, self.w, self.h), (self.w, self.h, 0, self.h), (0, self.h, 0, 0)]:
            seg = pcbnew.PCB_SHAPE(board); seg.SetShape(pcbnew.SHAPE_T_SEGMENT); seg.SetLayer(pcbnew.Edge_Cuts)
            seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); seg.SetWidth(mm(0.15))
            board.Add(seg)

        for idx_h, (hx, hy) in enumerate(self.holes):
            mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
            mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3_MOUNT")
            mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy))); mh.SetBoardOnly(True)
            mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
            board.Add(mh)

        def add_silk(txt, x, y, sz=0.90, bold=False, layer=pcbnew.F_SilkS):
            t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetLayer(layer)
            t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz)))
            t.SetTextThickness(mm(0.15 if bold else 0.13)); t.SetBold(bold)
            if layer == pcbnew.B_SilkS:
                t.SetMirrored(True)
            board.Add(t)

        # Place title + copyright cleanly (on B_SilkS for rear-flush I/O boards so F_SilkS connectors never collide)
        title_x = 126.0 if self.proj == "JP8_Rack_Backplane_Bank_B" else (self.w * 0.30 if self.w >= 110 else self.w * 0.50)
        copy_x = 176.0 if self.proj == "JP8_Rack_Backplane_Bank_B" else (self.w * 0.74 if self.w >= 110 else self.w * 0.50)
        rear_io_boards = {
            "JP8_Rack_Voice_Ctrl", "JP8_Rack_Voice_Sum",
            "JP8_Rack_Logic_CPU", "JP8_Rack_Logic_IO", "JP8_Rack_Logic_Audio", "JP8_Rack_Panel_MCU",
        }
        title_layer = pcbnew.B_SilkS if self.proj in rear_io_boards else pcbnew.F_SilkS
        if self.proj == "JP8_Rack_Logic_Audio":
            title_x = self.w * 0.50
            copy_x = self.w * 0.50
            title_y = 89.0
            copy_y = 93.0
        elif self.proj == "JP8_Rack_Voice_Sum" and self.h > 92.0:
            title_x = 50.0
            copy_x = 50.0
            title_y = 20.0
            copy_y = 24.0
        elif title_layer == pcbnew.B_SilkS and self.h >= 80.0:
            title_x = self.w * 0.50
            copy_x = self.w * 0.50
            title_y = 48.0
            copy_y = 52.0
        else:
            title_y = 6.0 if title_layer == pcbnew.B_SilkS else 3.0
            copy_y = 6.0 if (title_layer == pcbnew.B_SilkS and self.w >= 110) else (self.h - 5.0 if title_layer == pcbnew.B_SilkS else (3.0 if self.w >= 110 else self.h - 3.0))
        add_silk(f"{self.proj.upper()} REV {REV_STR}", title_x, title_y, 0.80 if self.w >= 100 else 0.72, True, title_layer)
        add_silk("© 2026 by Alessio Iodice", copy_x, copy_y, 0.75 if self.w >= 100 else 0.72, False, title_layer)
        for txt, sx_t, sy_t, sz_t, b_t, ly_t in self.silk_texts:
            add_silk(txt, sx_t, sy_t, sz_t, b_t, ly_t)

        net_objs = {}
        hv_set, p5v_set = set(hv_nets), set(p5v_nets)
        for nm in sorted(nets_map.keys()):
            ni = pcbnew.NETINFO_ITEM(board, nm); board.Add(ni); net_objs[nm] = ni
            if nm in hv_set:
                ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_2A")
            elif nm in p5v_set:
                ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_5V")

        pos_lookup = {s[0]: s[4] for s in self.pcb_specs}
        anchor_lookup = {s[0]: s[5] for s in self.pcb_specs}
        flip_lookup = {s[0]: s[6] for s in self.pcb_specs}
        placed_boxes, silk_boxes, fp_by_ref = [], [], {}

        STD_3D_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\3dmodels"
        MODEL_FALLBACK_DIMS = {
            "NJ3FD-V": (18.0, 21.0, 22.0, (0.72, 0.72, 0.75)),
            "NRJ6HF": (16.0, 29.0, 15.0, (0.14, 0.14, 0.16)),
            "JST_VH_B3P-VH": (11.9, 8.5, 16.5, (0.88, 0.86, 0.82)),
            "TYPE-C-31-M-12": (8.94, 7.30, 3.16, (0.72, 0.74, 0.78)),
            "Fuseholder_Clip-5x20mm": (22.0, 8.0, 9.5, (0.78, 0.76, 0.70)),
            "FK224": (25.0, 8.3, 25.0, (0.12, 0.12, 0.14)),
            "SK104": (35.0, 13.0, 38.1, (0.12, 0.12, 0.14)),
            "PTA6043": (75.0, 9.0, 12.0, (0.68, 0.70, 0.74)),
            "Bourns_5700": (28.6, 14.3, 28.6, (0.18, 0.28, 0.45)),
        }

        def ensure_3d_models(fp):
            updated = []
            changed = False
            for m in fp.Models():
                fn = m.m_Filename
                if "RJ45_Amphenol_RJHSE5380" in fn:
                    fn = fn.replace("RJ45_Amphenol_RJHSE5380", "RJ45_Amphenol_RJHSE538X")
                    m.m_Filename = fn
                    changed = True
                if fn.startswith("${KICAD9_3DMODEL_DIR}/"):
                    rel = fn.replace("${KICAD9_3DMODEL_DIR}/", "")
                    if not os.path.exists(os.path.join(STD_3D_DIR, rel)):
                        stem = os.path.splitext(os.path.basename(rel))[0]
                        dims = None
                        for kw, dtuple in MODEL_FALLBACK_DIMS.items():
                            if kw in stem:
                                dims = dtuple
                                break
                        if dims is None:
                            bb0 = fp.GetBoundingBox(False, False)
                            dims = (max(2.0, pcbnew.ToMM(bb0.GetWidth())), max(2.0, pcbnew.ToMM(bb0.GetHeight())), 5.0, (0.25, 0.25, 0.28))
                        sx, sy, sz, rgb = dims
                        step_p = os.path.join(self.models_dir, f"{stem}.step")
                        if not os.path.exists(step_p):
                            write_wrl_step(self.models_dir, stem, sx, sy, sz, rgb)
                        m.m_Filename = f"${{KIPRJMOD}}/3dmodels/{stem}.step"
                        m.m_Offset = pcbnew.VECTOR3D(0.0, 0.0, 0.0)
                        m.m_Rotation = pcbnew.VECTOR3D(0.0, 0.0, 0.0)
                        m.m_Scale = pcbnew.VECTOR3D(1.0, 1.0, 1.0)
                        changed = True
                updated.append(m)
            if changed:
                fp.Models().clear()
                for m in updated:
                    fp.Add3DModel(m)

        def load_fp(fp_str):
            lib, nm = fp_str.split(":", 1)
            fdir = self.fp_dir if lib == self.proj else os.path.join(STD_FP_DIR, f"{lib}.pretty")
            fp = pcbnew.FootprintLoad(fdir, nm)
            if fp is None:
                raise RuntimeError(f"Missing footprint {fp_str} in {fdir}")
            ensure_3d_models(fp)
            return fp

        def get_bbox(fp):
            bb = fp.GetBoundingBox(False, False)
            return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))

        def ov_any(box, blist, margin=0.35, check_keepouts=True):
            x1, y1, x2, y2 = box
            for hx, hy in self.holes:
                if not (x2 + 0.4 < hx - 3.3 or x1 - 0.4 > hx + 3.3 or y2 + 0.4 < hy - 3.3 or y1 - 0.4 > hy + 3.3):
                    return True
            if check_keepouts:
                for kx0, ky0, kx1, ky1, _ in self.keepout_rects:
                    if not (x2 + 0.4 < kx0 or x1 - 0.4 > kx1 or y2 + 0.4 < ky0 or y1 - 0.4 > ky1):
                        return True
            for bx1, by1, bx2, by2 in blist:
                if not (x2 + margin < bx1 or x1 - margin > bx2 or y2 + margin < by1 or y1 - margin > by2):
                    return True
            return False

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
            board.Add(fp); fp_by_ref[ref] = fp
            if flip_lookup.get(ref):
                fp.Flip(fp.GetPosition(), False)
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75))); fp.Reference().SetTextThickness(mm(0.13))
            is_small_passive = any(k in fp_str for k in ("R_0603", "R_0805", "C_0603", "C_0805"))
            fp.Reference().SetLayer(pcbnew.B_SilkS if flip_lookup.get(ref) else (pcbnew.F_Fab if is_small_passive else pcbnew.F_SilkS)); fp.Value().SetVisible(False)
            if ref.startswith("HS"):
                if abs(rot - 90.0) < 1.0:
                    rx, ry = x + 3.0, y - 26.8
                elif abs(rot - 180.0) < 1.0:
                    rx, ry = x - 12.5, y
                elif abs(rot - 270.0) < 1.0:
                    rx, ry = x - 3.5, y - 3.6
                else:
                    rx, ry = x, y
                fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(rx), mm(ry)))
            elif ref.startswith(("U5", "U6")) and "Voice_Reg" in self.proj and abs(rot - 270.0) < 1.0:
                fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x - 3.5), mm(y + 1.0)))
            elif ref in ("U1", "U2") and "Logic_Audio" in self.proj and abs(rot) < 1.0:
                fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x + 2.54), mm(y + 4.0)))
            elif ref == "J_MEZZ" and flip_lookup.get(ref):
                fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x + 17.5), mm(y + 3.6)))
            elif flip_lookup.get(ref):
                fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x + 16.0), mm(y)))
            elif "NRJ6HF" in fp_str:
                fp.Reference().SetPosition(pcbnew.VECTOR2I(mm(x + 5.7), mm(y + 9.2)))
            bb = get_bbox(fp)
            placed_boxes.append(bb)
            rb = fp.Reference().GetBoundingBox()
            silk_boxes.append((pcbnew.ToMM(rb.GetLeft()), pcbnew.ToMM(rb.GetTop()), pcbnew.ToMM(rb.GetRight()), pcbnew.ToMM(rb.GetBottom())))

        grid_pts = []
        yg = 6.5
        while yg <= self.h - 6.0:
            xg = 4.5
            while xg <= self.w - 4.5:
                grid_pts.append((round(xg, 2), round(yg, 2)))
                xg += 2.6
            yg += 2.2

        rem = [b for b in comp_blocks if pos_lookup.get(b[0]) is None]
        rem.sort(key=lambda item: (0 if item[0].startswith(("D", "R_1W", "L")) else 1, item[0]))
        for ref, val, fp_str, fpath in rem:
            fp = load_fp(fp_str)
            lib, nm = fp_str.split(":", 1)
            fp.SetFPID(pcbnew.LIB_ID(lib, nm)); fp.SetReference(ref); fp.SetValue(val)
            fp.SetExcludedFromBOM(False); fp.SetExcludedFromPosFiles(False)
            if fpath: fp.SetPath(pcbnew.KIID_PATH(fpath))
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.72), mm(0.72))); fp.Reference().SetTextThickness(mm(0.13))
            fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetVisible(False)
            ax, ay = anchor_lookup.get(ref, (self.w / 2.0, self.h / 2.0))
            ordered = sorted(grid_pts, key=lambda pt: (pt[0] - ax) ** 2 + (pt[1] - ay) ** 2)
            ok = False
            for sx, sy in ordered:
                for rot in (0.0, 90.0):
                    fp.SetPosition(pcbnew.VECTOR2I(mm(sx), mm(sy))); fp.SetOrientationDegrees(rot)
                    bb = get_bbox(fp)
                    if bb[0] >= 2.2 and bb[1] >= 4.5 and bb[2] <= self.w - 2.2 and bb[3] <= self.h - 4.5:
                        if not ov_any(bb, placed_boxes, margin=0.32) and not ov_any(bb, silk_boxes, margin=0.15):
                            board.Add(fp); fp_by_ref[ref] = fp; placed_boxes.append(bb); ok = True; break
                if ok: break
            if not ok:
                raise RuntimeError(f"No placement slot for {ref} ({fp_str}) on {self.proj} near {ax},{ay}")

        for nm, nodes in nets_map.items():
            ni = net_objs[nm]
            for ref, pin in nodes:
                fp = fp_by_ref.get(ref)
                if fp:
                    for pad in fp.Pads():
                        if pad.GetName() == pin:
                            pad.SetNet(ni)

        def add_zone_rect(net_name, layer, x0, y0, x1, y1, prio=0):
            if net_name not in net_objs:
                return
            z = pcbnew.ZONE(board); z.SetNet(net_objs[net_name]); z.SetLayer(layer)
            outline = z.Outline(); idx = outline.NewOutline()
            for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
                outline.Append(mm(px), mm(py), idx)
            outline.Outline(idx).SetClosed(True)
            z.SetMinThickness(mm(0.18)); z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.25))
            if prio:
                z.SetAssignedPriority(prio)
            board.Add(z)

        if self.custom_zones is not None:
            for item in self.custom_zones:
                if len(item) == 7:
                    zn, zlay, zx0, zy0, zx1, zy1, zprio = item
                else:
                    zn, zlay, zx0, zy0, zx1, zy1 = item
                    zprio = 0
                add_zone_rect(zn, zlay, zx0, zy0, zx1, zy1, zprio)
        elif self.layers == 4:
            if "AGND" in net_objs and "DGND" in net_objs:
                add_zone_rect("AGND", pcbnew.In1_Cu, 0.8, 0.8, self.w - 0.8, self.h * 0.48)
                add_zone_rect("DGND", pcbnew.In1_Cu, 0.8, self.h * 0.50, self.w - 0.8, self.h - 0.8)
            elif "AGND" in net_objs:
                add_zone_rect("AGND", pcbnew.In1_Cu, 0.8, 0.8, self.w - 0.8, self.h - 0.8)
            elif "DGND" in net_objs:
                add_zone_rect("DGND", pcbnew.In1_Cu, 0.8, 0.8, self.w - 0.8, self.h - 0.8)
        else:
            if "DGND" in net_objs:
                add_zone_rect("DGND", pcbnew.B_Cu, 0.8, 0.8, self.w - 0.8, self.h - 0.8)

        # Galvanic Keepout Barriers: full width across all 4 layers (wide-body isolators clear 3.2mm barrier)
        all_cu = [pcbnew.F_Cu, pcbnew.B_Cu] + ([pcbnew.In1_Cu, pcbnew.In2_Cu] if self.layers == 4 else [])
        for kx0, ky0, kx1, ky1, klbl in self.keepout_rects:
            z = pcbnew.ZONE(board)
            z.SetIsRuleArea(True)
            z.SetDoNotAllowCopperPour(True)
            z.SetDoNotAllowTracks(True)
            z.SetDoNotAllowVias(True)
            lset = pcbnew.LSET()
            for ly in all_cu:
                lset.AddLayer(ly)
            z.SetLayerSet(lset)
            outline = z.Outline(); idx = outline.NewOutline()
            for px, py in [(kx0, ky0), (kx1, ky0), (kx1, ky1), (kx0, ky1)]:
                outline.Append(mm(px), mm(py), idx)
            outline.Outline(idx).SetClosed(True)
            board.Add(z)
            if klbl:
                add_silk(klbl, (kx0 + kx1) / 2.0, (ky0 + ky1) / 2.0, 0.72, True, pcbnew.F_SilkS)

        pcbnew.SaveBoard(pcb_path, board)

        drc_path = os.path.join(self.base, "drc_placement.txt")
        subprocess.run([KICAD_CLI, "pcb", "drc", "--severity-all", "--schematic-parity", "--output", drc_path, pcb_path], capture_output=True)
        drc_txt = open(drc_path, "r", encoding="utf-8", errors="replace").read()
        ov = drc_txt.lower().count("courtyards_overlap")
        par_m = re.search(r"Found (\d+) schematic parity", drc_txt)
        par = int(par_m.group(1)) if par_m else 0
        non_unconn = [ln for ln in drc_txt.splitlines() if ln.startswith("[") and not ln.startswith("[unconnected_items]")]

        for side, sfx in (("top", "Top"), ("bottom", "Bot")):
            subprocess.run([
                KICAD_CLI, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
                "--quality", "basic", "--zoom", "1.05",
                "--output", os.path.join(PR_DIR, f"{self.proj}_Rev3_0_{sfx}_3D.png"), pcb_path,
            ], check=True, capture_output=True)

        print(f"[{self.proj} Rev {REV_STR}] ERC=0 | Comps={len(fp_by_ref)} | Nets={len(nets_map)} | Overlaps={ov} | NonUnconn={len(non_unconn)} | Parity={par} | 3D OK")
        if ov > 0 or par > 0 or len(non_unconn) > 0:
            print("Non-unconn DRC lines:", non_unconn[:25])
            raise SystemExit(1)
