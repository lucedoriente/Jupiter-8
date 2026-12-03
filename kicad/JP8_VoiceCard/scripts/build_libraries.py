"""
Build KiCad 9.0 project libraries, footprints, and 3D models (.wrl + .step)
for the Roland Jupiter-8 Expander Voice Card (85 x 135 mm, 4-layer).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import os
import json

BASE_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad\JP8_VoiceCard"
FP_DIR = os.path.join(BASE_DIR, "JP8_Voice.pretty")
MODELS_DIR = os.path.join(BASE_DIR, "3dmodels")
os.makedirs(FP_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)


# ------------------------------------------------------------------------------
# 1. 3D MODEL GENERATORS (VRML .wrl + Valid ISO-10303-21 .step box)
# ------------------------------------------------------------------------------
def write_wrl_box(path, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, rgb=(0.15, 0.15, 0.17)):
    """Write a clean VRML 2.0 3D model (KiCad units: 1 unit = 2.54 mm = 0.1 inch)."""
    k = 1.0 / 2.54
    wrl = f"""#VRML V2.0 utf8
Transform {{
  translation {cx*k:.4f} {cy*k:.4f} {(cz + sz/2.0)*k:.4f}
  children [
    Shape {{
      appearance Appearance {{
        material Material {{
          diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f}
          specularColor 0.25 0.25 0.25
          shininess 0.35
        }}
      }}
      geometry Box {{
        size {sx*k:.4f} {sy*k:.4f} {sz*k:.4f}
      }}
    }}
  ]
}}
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(wrl)


def write_step_box(path, sx, sy, sz, name="PART"):
    """Write a valid minimal ISO-10303-21 AP214 STEP solid block (mm)."""
    hx, hy = sx / 2.0, sy / 2.0
    step = f"""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('KiCad 9 3D Model - {name}'),'2;1');
FILE_NAME('{os.path.basename(path)}','2026-12-02T19:45:00',('Alessio Iodice'),('Alessio Iodice'),'Python STEP Gen','KiCad 9.0','');
FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
#1=APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#2);
#2=APPLICATION_CONTEXT('core data for automotive mechanical design processes');
#3=PRODUCT_CONTEXT('',#2,'mechanical');
#4=PRODUCT('{name}','{name}','',(#3));
#5=PRODUCT_DEFINITION_FORMATION('','',#4);
#6=PRODUCT_DEFINITION('design','',#5,#7);
#7=PRODUCT_DEFINITION_CONTEXT('part definition',#2,'design');
#8=PRODUCT_DEFINITION_SHAPE('','',#6);
#9=ADVANCED_BREP_SHAPE_REPRESENTATION('{name}',(#10),#11);
#10=MANIFOLD_SOLID_BREP('{name}',#20);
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
#30=ADVANCED_FACE('',(),#40,.F.);
#31=ADVANCED_FACE('',(),#41,.T.);
#32=ADVANCED_FACE('',(),#42,.F.);
#33=ADVANCED_FACE('',(),#43,.T.);
#34=ADVANCED_FACE('',(),#44,.F.);
#35=ADVANCED_FACE('',(),#45,.T.);
#40=PLANE('',#50);
#41=PLANE('',#51);
#42=PLANE('',#52);
#43=PLANE('',#53);
#44=PLANE('',#54);
#45=PLANE('',#55);
#50=AXIS2_PLACEMENT_3D('',#21,#60,#61);
#51=AXIS2_PLACEMENT_3D('',#25,#60,#61);
#52=AXIS2_PLACEMENT_3D('',#21,#62,#61);
#53=AXIS2_PLACEMENT_3D('',#24,#62,#61);
#54=AXIS2_PLACEMENT_3D('',#21,#61,#60);
#55=AXIS2_PLACEMENT_3D('',#22,#61,#60);
#60=DIRECTION('',(0.0,0.0,1.0));
#61=DIRECTION('',(1.0,0.0,0.0));
#62=DIRECTION('',(0.0,1.0,0.0));
ENDSEC;
END-ISO-10303-21;
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(step)


models_spec = [
    ("AS3109_DIP16", 9.6, 20.3, 6.5, (0.14, 0.14, 0.16)),
    ("AS3310_DIP16", 9.6, 20.3, 6.5, (0.14, 0.16, 0.18)),
    ("DAC8564_TSSOP16", 4.4, 5.0, 1.1, (0.16, 0.16, 0.18)),
    ("SOT457_DualTr", 1.6, 2.9, 1.0, (0.12, 0.12, 0.14)),
    ("Conn_2x32_Header", 5.2, 81.3, 8.5, (0.12, 0.12, 0.12)),
]

for mname, sx, sy, sz, col in models_spec:
    write_wrl_box(os.path.join(MODELS_DIR, f"{mname}.wrl"), sx, sy, sz, rgb=col)
    write_step_box(os.path.join(MODELS_DIR, f"{mname}.step"), sx, sy, sz, name=mname)


# ------------------------------------------------------------------------------
# 2. CUSTOM FOOTPRINTS (.kicad_mod, native KiCad 9 format)
# ------------------------------------------------------------------------------
def write_dip16_socket_fp(fp_name, model_base, desc):
    pads = []
    # Pin 1..8 left column (x=0, y=0..17.78), Pin 9..16 right column (x=7.62, y=17.78..0)
    # Centered around (0,0): x in {-3.81, +3.81}, y in {-8.89..+8.89}
    for i in range(8):
        y = -8.89 + i * 2.54
        shape = "rect" if i == 0 else "oval"
        pads.append(f'  (pad "{i+1}" thru_hole {shape} (at -3.81 {y:.2f}) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask"))')
    for i in range(8):
        y = 8.89 - i * 2.54
        pads.append(f'  (pad "{i+9}" thru_hole oval (at 3.81 {y:.2f}) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask"))')

    content = f"""(footprint "{fp_name}"
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "{desc}")
  (property "Reference" "REF**" (at 0 -11.6 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "{fp_name}" (at 0 11.6 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -4.9 -10.3) (end 4.9 10.3) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_arc (start -1.0 -10.3) (mid 0 -9.3) (end 1.0 -10.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_rect (start -5.3 -10.7) (end 5.3 10.7) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_rect (start -4.6 -10.1) (end 4.6 10.1) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
{chr(10).join(pads)}
  (model "${{KIPRJMOD}}/3dmodels/{model_base}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/{model_base}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(FP_DIR, f"{fp_name}.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(content)


write_dip16_socket_fp("DIP-16_Socket_AS3109", "AS3109_DIP16", "DIP-16 Socket for Alfa Rpar AS3109 Quad OTA VCF")
write_dip16_socket_fp("DIP-16_Socket_AS3310", "AS3310_DIP16", "DIP-16 Socket for Alfa Rpar AS3310 VC-ADSR")


def write_tssop16_fp():
    pads = []
    # Pitch 0.65mm, 8 pins per side, x = +/-2.9mm, y = -2.275..+2.275
    for i in range(8):
        y = -2.275 + i * 0.65
        pads.append(f'  (pad "{i+1}" smd roundrect (at -2.90 {y:.3f}) (size 1.45 0.40) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))')
    for i in range(8):
        y = 2.275 - i * 0.65
        pads.append(f'  (pad "{i+9}" smd roundrect (at 2.90 {y:.3f}) (size 1.45 0.40) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))')

    content = f"""(footprint "TSSOP-16_DAC8564"
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "TSSOP-16 4.4x5.0mm P0.65mm for TI DAC8564")
  (property "Reference" "REF**" (at 0 -3.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "DAC8564" (at 0 3.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr smd)
  (fp_rect (start -2.0 -2.6) (end 2.0 2.6) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_circle (center -3.4 -2.9) (end -3.2 -2.9) (stroke (width 0.15) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_rect (start -3.9 -2.9) (end 3.9 2.9) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_rect (start -2.2 -2.5) (end 2.2 2.5) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
{chr(10).join(pads)}
  (model "${{KIPRJMOD}}/3dmodels/DAC8564_TSSOP16.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/DAC8564_TSSOP16.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(FP_DIR, "TSSOP-16_DAC8564.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(content)


write_tssop16_fp()


def write_sot457_fp():
    # SOT-457 / TSOP6 (BCM847DS / BCM857DS): pitch 0.95mm, x = +/-1.30mm, y = -0.95, 0, +0.95
    pads = [
        '  (pad "1" smd roundrect (at -1.30 -0.95) (size 1.00 0.55) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))',
        '  (pad "2" smd roundrect (at -1.30  0.00) (size 1.00 0.55) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))',
        '  (pad "3" smd roundrect (at -1.30  0.95) (size 1.00 0.55) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))',
        '  (pad "4" smd roundrect (at  1.30  0.95) (size 1.00 0.55) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))',
        '  (pad "5" smd roundrect (at  1.30  0.00) (size 1.00 0.55) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))',
        '  (pad "6" smd roundrect (at  1.30 -0.95) (size 1.00 0.55) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))',
    ]
    content = f"""(footprint "SOT-457_BCM847DS"
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "SOT-457 / TSOP6 P0.95mm for Nexperia BCM847DS / BCM857DS matched transistor pair")
  (property "Reference" "REF**" (at 0 -2.4 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (property "Value" "BCM847DS" (at 0 2.4 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
  (attr smd)
  (fp_rect (start -0.65 -1.55) (end 0.65 1.55) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_circle (center -1.85 -1.45) (end -1.70 -1.45) (stroke (width 0.15) (type solid)) (fill solid) (layer "F.SilkS"))
  (fp_rect (start -2.05 -1.75) (end 2.05 1.75) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_rect (start -0.80 -1.45) (end 0.80 1.45) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
{chr(10).join(pads)}
  (model "${{KIPRJMOD}}/3dmodels/SOT457_DualTr.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/SOT457_DualTr.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(FP_DIR, "SOT-457_BCM847DS.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(content)


write_sot457_fp()


def write_cardedge_2x32_fp():
    # 64-pin (2x32) Card-Edge Gold Fingers P2.54mm (32 Top F.Cu + 32 Bottom B.Cu, NO paste, NO Edge.Cuts)
    pads = []
    for i in range(32):
        x = -39.37 + i * 2.54
        p_top = i * 2 + 1
        p_bot = i * 2 + 2
        pads.append(f'  (pad "{p_top}" smd rect (at {x:.2f} 0.00) (size 1.80 6.00) (layers "F.Cu" "F.Mask"))')
        pads.append(f'  (pad "{p_bot}" smd rect (at {x:.2f} 0.00) (size 1.80 6.00) (layers "B.Cu" "B.Mask"))')

    content = f"""(footprint "CardEdge_2x32_P2.54mm"
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "64-pin (2x32) Card-Edge Gold Fingers P2.54mm (32 Top + 32 Bottom) for JP-8 Voice Card")
  (property "Reference" "REF**" (at 0 -4.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "CardEdge_2x32" (at 0 4.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr smd)
  (fp_rect (start -41.0 -3.3) (end 41.0 3.3) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_rect (start -41.0 -3.3) (end 41.0 3.3) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd"))
  (fp_line (start -40.8 -3.4) (end 40.8 -3.4) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
{chr(10).join(pads)}
)
"""
    with open(os.path.join(FP_DIR, "CardEdge_2x32_P2.54mm.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(content)


write_cardedge_2x32_fp()


def write_conn_2x32_fp():
    # 2x32 vertical pin header, pitch 2.54mm, centered around (0,0) along Y axis (length 81.28mm)
    pads = []
    for row in range(32):
        y = -39.37 + row * 2.54
        p_a = row * 2 + 1
        p_b = row * 2 + 2
        shape_a = "rect" if p_a == 1 else "oval"
        pads.append(f'  (pad "{p_a}" thru_hole {shape_a} (at -1.27 {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
        pads.append(f'  (pad "{p_b}" thru_hole oval (at 1.27 {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')

    content = f"""(footprint "PinHeader_2x32_P2.54mm_Vertical_Keyed"
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "2x32 64-pin Backplane Connector P2.54mm Vertical for JP-8 Voice Card")
  (property "Reference" "REF**" (at 0 -42.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "Conn_02x32" (at 0 42.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr through_hole)
  (fp_rect (start -2.65 -40.75) (end 2.65 40.75) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start -3.05 -41.15) (end 3.05 41.15) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_rect (start -2.54 -40.64) (end 2.54 40.64) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
{chr(10).join(pads)}
  (model "${{KIPRJMOD}}/3dmodels/Conn_2x32_Header.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
  (model "${{KIPRJMOD}}/3dmodels/Conn_2x32_Header.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))
)
"""
    with open(os.path.join(FP_DIR, "PinHeader_2x32_P2.54mm_Vertical_Keyed.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(content)


def write_cardedge_2x32_fp():
    # 64-pin (2x32) Card-Edge Gold Fingers P2.54mm (32 Top F.Cu + 32 Bottom B.Cu, NO paste, NO Edge.Cuts)
    pads = []
    for i in range(32):
        x = -39.37 + i * 2.54
        p_top = i * 2 + 1
        p_bot = i * 2 + 2
        pads.append(f'  (pad "{p_top}" smd rect (at {x:.2f} 0.00) (size 1.80 6.00) (layers "F.Cu" "F.Mask"))')
        pads.append(f'  (pad "{p_bot}" smd rect (at {x:.2f} 0.00) (size 1.80 6.00) (layers "B.Cu" "B.Mask"))')

    content = f"""(footprint "CardEdge_2x32_P2.54mm"
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "64-pin (2x32) Card-Edge Gold Fingers P2.54mm (32 Top + 32 Bottom) for JP-8 Voice Card")
  (property "Reference" "REF**" (at 0 -4.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (property "Value" "CardEdge_2x32" (at 0 4.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (attr smd)
  (fp_rect (start -41.0 -3.3) (end 41.0 3.3) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
  (fp_rect (start -41.0 -3.3) (end 41.0 3.3) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd"))
  (fp_line (start -40.8 -3.4) (end 40.8 -3.4) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
{chr(10).join(pads)}
)
"""
    with open(os.path.join(FP_DIR, "CardEdge_2x32_P2.54mm.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(content)


write_conn_2x32_fp()
write_cardedge_2x32_fp()


# ------------------------------------------------------------------------------
# 3. CUSTOM SYMBOL LIBRARY (JP8_Voice.kicad_sym, native KiCad 9)
# ------------------------------------------------------------------------------
def make_ic_symbol(name, ref, fp, desc, left_pins, right_pins, box_w=17.78):
    n_rows = max(len(left_pins), len(right_pins))
    half_h = ((n_rows - 1) * 2.54) / 2.0 + 2.54
    half_w = box_w / 2.0
    pin_len = 2.54

    lines = [
        f'  (symbol "{name}"',
        '    (pin_names (offset 1.016))',
        '    (exclude_from_sim no)',
        '    (in_bom yes)',
        '    (on_board yes)',
        f'    (property "Reference" "{ref}" (at {-half_w:.2f} {half_h+1.524:.3f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
        f'    (property "Value" "{name}" (at {-half_w:.2f} {-half_h-1.524:.3f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
        f'    (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        f'    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        f'    (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        f'    (symbol "{name}_0_1"',
        f'      (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
        '    )',
        f'    (symbol "{name}_1_1"',
    ]

    for idx, (pnum, pname, ptype) in enumerate(left_pins):
        y = half_h - 2.54 - idx * 2.54
        lines.append(
            f'      (pin {ptype} line (at {-half_w - pin_len:.2f} {y:.2f} 0) (length {pin_len:.2f}) '
            f'(name "{pname}" (effects (font (size 1.27 1.27)))) (number "{pnum}" (effects (font (size 1.27 1.27)))))'
        )
    for idx, (pnum, pname, ptype) in enumerate(right_pins):
        y = half_h - 2.54 - idx * 2.54
        lines.append(
            f'      (pin {ptype} line (at {half_w + pin_len:.2f} {y:.2f} 180) (length {pin_len:.2f}) '
            f'(name "{pname}" (effects (font (size 1.27 1.27)))) (number "{pnum}" (effects (font (size 1.27 1.27)))))'
        )

    lines.append('    )')
    lines.append('  )')
    return "\n".join(lines)


sym_as3109 = make_ic_symbol(
    "AS3109", "U", "JP8_Voice:DIP-16_Socket_AS3109",
    "Alfa Rpar AS3109 Quad OTA VCF (IR3109 replacement)",
    left_pins=[
        ("2", "IN1", "input"), ("3", "C1", "passive"),
        ("5", "IN2", "input"), ("6", "C2", "passive"),
        ("10", "IN3", "input"), ("11", "C3", "passive"),
        ("13", "IN4", "input"), ("14", "C4", "passive"),
        ("9", "VC", "input"),
    ],
    right_pins=[
        ("16", "VCC", "power_in"),
        ("4", "OUT1", "output"),
        ("7", "OUT2", "output"),
        ("12", "OUT3", "output"),
        ("15", "OUT4", "output"),
        ("1", "GND", "power_in"),
        ("8", "VEE", "power_in"),
    ],
    box_w=20.32,
)

sym_as3310 = make_ic_symbol(
    "AS3310", "U", "JP8_Voice:DIP-16_Socket_AS3310",
    "Alfa Rpar AS3310 VC-ADSR Envelope Generator (CEM3310 replacement)",
    left_pins=[
        ("4", "GATE", "input"),
        ("5", "TRIG", "input"),
        ("13", "VC_A", "input"),
        ("14", "VC_D", "input"),
        ("9", "VC_S", "input"),
        ("15", "VC_R", "input"),
        ("1", "CAP", "passive"),
        ("10", "I_IN", "passive"),
    ],
    right_pins=[
        ("11", "VCC", "power_in"),
        ("2", "ENV_OUT", "output"),
        ("3", "V_PEAK", "input"),
        ("16", "ATK_OUT", "output"),
        ("8", "CCOMP", "passive"),
        ("12", "NC", "no_connect"),
        ("7", "GND", "power_in"),
        ("6", "VEE_R", "power_in"),
    ],
    box_w=20.32,
)

sym_dac8564 = make_ic_symbol(
    "DAC8564", "U", "JP8_Voice:TSSOP-16_DAC8564",
    "TI DAC8564 Quad 16-bit SPI DAC with 2.5V Internal Ref",
    left_pins=[
        ("9", "SYNC_N", "input"),
        ("10", "SCLK", "input"),
        ("11", "DIN", "input"),
        ("15", "ENABLE", "input"),
        ("16", "LDAC_N", "input"),
        ("13", "A0", "input"),
        ("14", "A1", "input"),
        ("12", "IOVDD", "power_in"),
    ],
    right_pins=[
        ("4", "AVDD", "power_in"),
        ("3", "VREF_OUT", "bidirectional"),
        ("1", "VOUTA", "output"),
        ("2", "VOUTB", "output"),
        ("7", "VOUTC", "output"),
        ("8", "VOUTD", "output"),
        ("5", "VREFL", "power_in"),
        ("6", "GND", "power_in"),
    ],
    box_w=22.86,
)

sym_bcm847 = make_ic_symbol(
    "BCM847DS", "Q", "JP8_Voice:SOT-457_BCM847DS",
    "Nexperia BCM847DS Matched Dual NPN Transistor Pair (SOT-457)",
    left_pins=[("2", "B1", "input"), ("6", "C1", "passive"), ("1", "E1", "passive")],
    right_pins=[("5", "B2", "input"), ("3", "C2", "passive"), ("4", "E2", "passive")],
    box_w=12.70,
)

sym_bcm857 = make_ic_symbol(
    "BCM857DS", "Q", "JP8_Voice:SOT-457_BCM847DS",
    "Nexperia BCM857DS Matched Dual PNP Transistor Pair (SOT-457)",
    left_pins=[("2", "B1", "input"), ("6", "C1", "passive"), ("1", "E1", "passive")],
    right_pins=[("5", "B2", "input"), ("3", "C2", "passive"), ("4", "E2", "passive")],
    box_w=12.70,
)

# 2x32 Backplane Connector symbol
conn_left = [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(32)]
conn_right = [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(32)]
sym_conn64 = make_ic_symbol(
    "Conn_02x32_Backplane", "J", "JP8_Voice:PinHeader_2x32_P2.54mm_Vertical_Keyed",
    "64-pin Backplane Connector for JP-8 Voice Card",
    left_pins=conn_left,
    right_pins=conn_right,
    box_w=17.78,
)

lib_content = f"""(kicad_symbol_lib
  (version 20241209)
  (generator "kicad_symbol_editor")
  (generator_version "9.0")
{sym_as3109}
{sym_as3310}
{sym_dac8564}
{sym_bcm847}
{sym_bcm857}
{sym_conn64}
)
"""

with open(os.path.join(BASE_DIR, "JP8_Voice.kicad_sym"), "w", encoding="utf-8") as f:
    f.write(lib_content)


# ------------------------------------------------------------------------------
# 4. sym-lib-table, fp-lib-table, and JP8_VoiceCard.kicad_pro
# ------------------------------------------------------------------------------
sym_table = """(sym_lib_table
  (version 7)
  (lib (name "JP8_Voice")(type "KiCad")(uri "${KIPRJMOD}/JP8_Voice.kicad_sym")(options "")(descr "Custom symbols for Jupiter-8 Expander Voice Card"))
)
"""
with open(os.path.join(BASE_DIR, "sym-lib-table"), "w", encoding="utf-8") as f:
    f.write(sym_table)

fp_table = """(fp_lib_table
  (version 7)
  (lib (name "JP8_Voice")(type "KiCad")(uri "${KIPRJMOD}/JP8_Voice.pretty")(options "")(descr "Custom footprints for Jupiter-8 Expander Voice Card"))
)
"""
with open(os.path.join(BASE_DIR, "fp-lib-table"), "w", encoding="utf-8") as f:
    f.write(fp_table)

kicad_pro = {
    "meta": {"filename": "JP8_VoiceCard.kicad_pro", "version": 3},
    "board": {
        "design_settings": {
            "rules": {
                "min_clearance": 0.15,
                "min_track_width": 0.15,
                "min_via_diameter": 0.5,
                "min_via_drill": 0.3,
            }
        }
    },
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
}
with open(os.path.join(BASE_DIR, "JP8_VoiceCard.kicad_pro"), "w", encoding="utf-8") as f:
    json.dump(kicad_pro, f, indent=2)

print("SUCCESS: Built JP8_Voice.kicad_sym, JP8_Voice.pretty/, 3dmodels (.wrl + .step), lib tables & .kicad_pro!")
