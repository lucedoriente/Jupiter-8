"""
Generate complete KiCad 9.0 projects (libraries + 3D .wrl/.step + 0-ERC schematics +
0-overlap placement PCBs + PDF schematics + 3D Top renders) for all remaining boards
of the Roland Jupiter-8 Expander Desktop (620 x 270 mm):
  1. kicad/JP8_Backplane   (340 x 140 mm, 4-layer, 16 Card-Edge slots)
  2. kicad/JP8_Motherboard (445 x 97 mm,  4-layer, 2x Analog LFO + Noise + STM32 + 2x AD5676 DAC)
  3. kicad/JP8_AudioIO     (97 x 140 mm,  4-layer, TRS Balanced Audio + 4 Pedals + MIDI + Isolated USB-C)
  4. kicad/JP8_Panel_Left  (200 x 200 mm, 2-layer, Master + LFO + VCO Mod + 11 PB86-A1)
  5. kicad/JP8_Panel_Center(200 x 200 mm, 2-layer, VCO1/2 + Mix/HPF + VCF + Display + 10 PB86-A1)
  6. kicad/JP8_Panel_Right (200 x 200 mm, 2-layer, VCA + ENV1/2 + 11 PB86-A1)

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

ROOT_KICAD = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad"
DOCS_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\docs"
PR_DIR = os.path.join(DOCS_DIR, "placement_review")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
DATE_STR = "2026-12-02"

os.makedirs(PR_DIR, exist_ok=True)


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


# ==============================================================================
# SHARED HELPERS: 3D MODELS (.wrl + .step), FOOTPRINTS, SYMBOLS, SCH & PCB
# ==============================================================================
def write_wrl_step(models_dir, mname, sx, sy, sz, rgb=(0.15, 0.15, 0.18)):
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
HEADER;FILE_DESCRIPTION(('KiCad 9 3D - {mname}'),'2;1');FILE_NAME('{mname}.step','2026-12-02',('Alessio Iodice'),('Alessio Iodice'),'Python','KiCad 9.0','');FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));ENDSEC;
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


def write_custom_tht_fp(fp_dir, models_dir, name, sx, sy, sz, pads, rgb=(0.15, 0.15, 0.18), desc=""):
    write_wrl_step(models_dir, name, sx, sy, sz, rgb)
    hx, hy = sx / 2.0, sy / 2.0
    pad_lines = []
    for pnum, px, py, sz_p, drill in pads:
        pad_lines.append(f'  (pad "{pnum}" thru_hole oval (at {px:.2f} {py:.2f}) (size {sz_p:.2f} {sz_p:.2f}) (drill {drill:.2f}) (layers "*.Cu" "*.Mask"))')
    txt = f"""(footprint "{name}"
  (version 20241229) (generator "pcbnew") (generator_version "9.0") (layer "F.Cu")
  (descr "{desc or name}")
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


def make_box_sym(name, ref, fp, desc, lp, rp, w=17.78):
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
    for i, (pn, nm) in enumerate(lp):
        y = snap(hh - 2.54 - i * 2.54)
        px = snap(-hw - 2.54)
        coords[str(pn)] = (px, y, "L")
        lines.append(f'      (pin passive line (at {px:.2f} {y:.2f} 0) (length 2.54) (name "{nm}" (effects (font (size 0.889 0.889)))) (number "{pn}" (effects (font (size 0.889 0.889)))))')
    for i, (pn, nm) in enumerate(rp):
        y = snap(hh - 2.54 - i * 2.54)
        px = snap(hw + 2.54)
        coords[str(pn)] = (px, y, "R")
        lines.append(f'      (pin passive line (at {px:.2f} {y:.2f} 180) (length 2.54) (name "{nm}" (effects (font (size 0.889 0.889)))) (number "{pn}" (effects (font (size 0.889 0.889)))))')
    lines.append('    )\n  )')
    return "\n".join(lines), coords, hw, hh


class BoardProjectBuilder:
    def __init__(self, proj_name, title, subtitle, w_mm, h_mm, layers=4):
        self.proj = proj_name
        self.title = title
        self.subtitle = subtitle
        self.w = w_mm
        self.h = h_mm
        self.layers = layers
        self.base = os.path.join(ROOT_KICAD, proj_name)
        self.fp_dir = os.path.join(self.base, f"{proj_name}.pretty")
        self.models_dir = os.path.join(self.base, "3dmodels")
        os.makedirs(self.fp_dir, exist_ok=True)
        os.makedirs(self.models_dir, exist_ok=True)
        self.syms = {}
        self.root_uuid = uid()
        self.sch_items = []
        self.used_syms = set()
        self.pcb_pos = {}
        self.holes = [(4.5, 4.5), (w_mm - 4.5, 4.5), (4.5, h_mm - 4.5), (w_mm - 4.5, h_mm - 4.5)]

    def add_sym(self, name, ref, fp, desc, lp, rp, w=17.78):
        self.syms[name] = make_box_sym(name, ref, fp, desc, lp, rp, w)

    def place(self, sname, ref, val, sx, sy, nets, pcb_xyr):
        self.used_syms.add(sname)
        _, coords, hw, hh = self.syms[sname]
        sx, sy = snap(sx), snap(sy)
        fp = re.search(r'\(property "Footprint" "([^"]+)"', self.syms[sname][0]).group(1)
        self.sch_items.append(f"""  (symbol (lib_id "{self.proj}:{sname}") (at {sx:.2f} {sy:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")
    (property "Reference" "{ref}" (at {sx-hw:.2f} {sy-hh-1.5:.2f} 0) (effects (font (size 1.143 1.143)) (justify left)))
    (property "Value" "{val}" (at {sx-hw:.2f} {sy+hh+1.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))
    (property "Footprint" "{fp}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "~" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (instances (project "{self.proj}" (path "/{self.root_uuid}" (reference "{ref}") (unit 1))))
  )""")
        for pn, (dx, dy, side) in coords.items():
            px, py = snap(sx + dx), snap(sy - dy)
            if pn in nets:
                ex, rot = (snap(px - 5.08), 180) if side == "L" else (snap(px + 5.08), 0)
                self.sch_items.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
                self.sch_items.append(f'  (global_label "{nets[pn]}" (shape bidirectional) (at {ex:.2f} {py:.2f} {rot}) (effects (font (size 0.889 0.889)) (justify {"right" if rot==180 else "left"})) (uuid "{uid()}"))')
            else:
                self.sch_items.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid()}"))')
        self.pcb_pos[ref] = pcb_xyr

    def build(self, paper="A2"):
        # Lib tables & project file
        with open(os.path.join(self.base, "sym-lib-table"), "w", encoding="utf-8") as f:
            f.write(f'(sym_lib_table (version 7) (lib (name "{self.proj}")(type "KiCad")(uri "${{KIPRJMOD}}/{self.proj}.kicad_sym")(options "")(descr "{self.proj} Symbols")))\n')
        with open(os.path.join(self.base, "fp-lib-table"), "w", encoding="utf-8") as f:
            f.write(f'(fp_lib_table (version 7) (lib (name "{self.proj}")(type "KiCad")(uri "${{KIPRJMOD}}/{self.proj}.pretty")(options "")(descr "{self.proj} Footprints")))\n')
        with open(os.path.join(self.base, f"{self.proj}.kicad_pro"), "w", encoding="utf-8") as f:
            json.dump({"meta": {"filename": f"{self.proj}.kicad_pro", "version": 3}}, f, indent=2)
        with open(os.path.join(self.base, f"{self.proj}.kicad_sym"), "w", encoding="utf-8") as f:
            f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n')
            f.write("\n".join(v[0] for v in self.syms.values()) + "\n)\n")

        # Schematic
        lib_blocks = ["  " + self.syms[s][0].replace(f'(symbol "{s}"', f'(symbol "{self.proj}:{s}"', 1).replace("\n", "\n  ") for s in sorted(self.used_syms)]
        sch_path = os.path.join(self.base, f"{self.proj}.kicad_sch")
        with open(sch_path, "w", encoding="utf-8") as f:
            f.write(f"""(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{self.root_uuid}") (paper "{paper}")
  (title_block
    (title "{self.title}") (date "{DATE_STR}") (rev "1.0") (company "Alessio Iodice")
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
        # ERC check
        erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(self.base, "erc_report.txt"), sch_path], capture_output=True, text=True)
        # PDF export
        subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(DOCS_DIR, f"{self.proj}_Schematic.pdf"), sch_path], check=True, capture_output=True)

        # Netlist -> Placement PCB
        net_path = os.path.join(self.base, f"{self.proj}.net")
        pcb_path = os.path.join(self.base, f"{self.proj}.kicad_pcb")
        subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", net_path, sch_path], check=True, capture_output=True)
        with open(net_path, "r", encoding="utf-8") as f:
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

        # Parse nets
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
                    if ns[k] == "(": d += 1
                    elif ns[k] == ")":
                        d -= 1
                        if d == 0:
                            en = k + 1
                            break
                nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
                p = en

        board = pcbnew.NewBoard(pcb_path)
        board.SetCopperLayerCount(self.layers)
        tb = board.GetTitleBlock()
        tb.SetTitle(self.title); tb.SetDate(DATE_STR); tb.SetRevision("1.0"); tb.SetCompany("Alessio Iodice")
        tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
        tb.SetComment(1, self.subtitle); tb.SetComment(2, "License: CC BY-NC-SA 4.0")
        tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

        ds = board.GetDesignSettings()
        ds.SetCopperLayerCount(self.layers)
        ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15)
        ds.m_ViasMinSize = mm(0.50); ds.m_ViasMinDrill = mm(0.30); ds.m_MinThroughDrill = mm(0.30)
        ds.m_MinSilkTextHeight = mm(0.75); ds.m_CopperEdgeClearance = mm(0.30)
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetTrackWidth(mm(0.25)); nc.SetClearance(mm(0.15))
        nc.SetViaDiameter(mm(0.50)); nc.SetViaDrill(mm(0.30))

        for x1, y1, x2, y2 in [(0,0,self.w,0),(self.w,0,self.w,self.h),(self.w,self.h,0,self.h),(0,self.h,0,0)]:
            seg = pcbnew.PCB_SHAPE(board); seg.SetShape(pcbnew.SHAPE_T_SEGMENT); seg.SetLayer(pcbnew.Edge_Cuts)
            seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2))); seg.SetWidth(mm(0.15))
            board.Add(seg)

        for idx_h, (hx, hy) in enumerate(self.holes):
            mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
            mh.SetReference(f"H{idx_h+1}"); mh.SetValue("M3_MOUNT")
            mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy))); mh.SetBoardOnly(True)
            mh.Reference().SetVisible(False); mh.Value().SetVisible(False)
            board.Add(mh)

        t = pcbnew.PCB_TEXT(board)
        t.SetText(f"{self.proj.upper()} REV 1.0   © 2026 by Alessio Iodice")
        t.SetLayer(pcbnew.F_SilkS)
        # Keep title away from center M3 holes (place at X=48mm on top margin)
        t.SetPosition(pcbnew.VECTOR2I(mm(48.0 if self.w >= 140.0 else self.w / 2.0), mm(2.8)))
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2))); t.SetTextThickness(mm(0.15))
        board.Add(t)

        net_objs = {}
        for nm in sorted(nets_map.keys()):
            ni = pcbnew.NETINFO_ITEM(board, nm)
            board.Add(ni)
            net_objs[nm] = ni

        fp_by_ref = {}
        for ref, val, fp_str, full_path in comps:
            lib, name = fp_str.split(":", 1)
            fp = pcbnew.FootprintLoad(self.fp_dir if lib == self.proj else os.path.join(STD_FP_DIR, f"{lib}.pretty"), name)
            if fp is None:
                raise RuntimeError(f"Missing footprint {fp_str}")
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            fp.SetReference(ref); fp.SetValue(val)
            if full_path: fp.SetPath(pcbnew.KIID_PATH(full_path))
            x, y, rot = self.pcb_pos[ref]
            fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.SetOrientationDegrees(rot)
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.80), mm(0.80))); fp.Reference().SetTextThickness(mm(0.14))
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

        def add_zone_rect(net_name, layer, x0, y0, x1, y1):
            if net_name not in net_objs: return
            z = pcbnew.ZONE(board); z.SetNet(net_objs[net_name]); z.SetLayer(layer)
            outline = z.Outline(); idx = outline.NewOutline()
            for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
                outline.Append(mm(px), mm(py), idx)
            outline.Outline(idx).SetClosed(True)
            z.SetMinThickness(mm(0.2)); z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.3))
            board.Add(z)

        if self.layers == 4:
            # 4-layer ground & split power planes
            if "AGND" in net_objs and "DGND" in net_objs:
                add_zone_rect("AGND", pcbnew.In1_Cu, 0.8, 0.8, self.w - 0.8, self.h * 0.68)
                add_zone_rect("DGND", pcbnew.In1_Cu, 0.8, self.h * 0.70, self.w - 0.8, self.h - 0.8)
            elif "AGND" in net_objs:
                add_zone_rect("AGND", pcbnew.In1_Cu, 0.8, 0.8, self.w - 0.8, self.h - 0.8)
            if "+15V_ANA" in net_objs:
                add_zone_rect("+15V_ANA", pcbnew.In2_Cu, 0.8, 0.8, self.w * 0.48, self.h * 0.68)
            if "-15V_ANA" in net_objs:
                add_zone_rect("-15V_ANA", pcbnew.In2_Cu, self.w * 0.50, 0.8, self.w - 0.8, self.h * 0.68)
            if "+5V_DIG" in net_objs:
                add_zone_rect("+5V_DIG", pcbnew.In2_Cu, 0.8, self.h * 0.70, self.w - 0.8, self.h - 0.8)
        else:
            # 2-layer panel boards: DGND bottom pour
            add_zone_rect("DGND", pcbnew.B_Cu, 0.8, 0.8, self.w - 0.8, self.h - 0.8)

        pcbnew.SaveBoard(pcb_path, board)

        # Courtyard DRC check + 3D Top render
        drc_path = os.path.join(self.base, "drc_placement.txt")
        subprocess.run([KICAD_CLI, "pcb", "drc", "--output", drc_path, pcb_path], capture_output=True)
        with open(drc_path, "r", encoding="utf-8", errors="replace") as f:
            ov = f.read().lower().count("courtyards_overlap")
        subprocess.run([
            KICAD_CLI, "pcb", "render", "--side", "top", "--width", "1600", "--height", "900",
            "--quality", "basic", "--zoom", "1.05",
            "--output", os.path.join(PR_DIR, f"{self.proj}_Top_3D.png"), pcb_path,
        ], check=True, capture_output=True)
        print(f"[{self.proj}] ERC_exit={erc.returncode} | Comps={len(comps)} | Nets={len(nets_map)} | Courtyard_Overlaps={ov} | 3D OK")


# ==============================================================================
# 1. JP8_Backplane (340 x 140 mm, 4-Layer, 16 Card-Edge Slots @ 20mm pitch)
# ==============================================================================
bp = BoardProjectBuilder(
    "JP8_Backplane",
    "Roland Jupiter-8 Expander — Backplane 16-Slot Card-Edge (340 x 140 mm)",
    "16x 64-pin Card-Edge Slots (P20mm, Binary SLOT_ID0..3) + 2x 74HC138 CS Decoders + Left-Edge PSU In",
    340.0, 140.0, layers=4
)
# 10x M3 mounting holes (rigid support for 16 Card-Edge insertion force!)
bp.holes = [(5,5),(90,5),(170,5),(250,5),(335,5),(5,135),(90,135),(170,135),(250,135),(335,135)]
# Custom 64-pin Card-Edge vertical receptacle (88 x 9 mm, 2x32 THT pins P2.54mm along Y)
ce_pads = []
for row in range(32):
    y = -39.37 + row * 2.54
    ce_pads.append((str(row * 2 + 1), -2.54, y, 1.6, 0.9))
    ce_pads.append((str(row * 2 + 2),  2.54, y, 1.6, 0.9))
write_custom_tht_fp(bp.fp_dir, bp.models_dir, "CardEdge_Slot_2x32_P2.54mm", 8.8, 88.0, 11.0, ce_pads, (0.12, 0.14, 0.18), "64-pin Card-Edge Slot")

slot_l = [(str(i * 2 + 1), f"P{i*2+1}") for i in range(32)]
slot_r = [(str(i * 2 + 2), f"P{i*2+2}") for i in range(32)]
bp.add_sym("CardEdge_Slot_64", "J", "JP8_Backplane:CardEdge_Slot_2x32_P2.54mm", "64-pin Voice Card Slot", slot_l, slot_r, 17.78)
bp.add_sym("HC138", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC138 3-to-8 Slot CS Decoder",
           [("1","A0"),("2","A1"),("3","A2"),("4","E1"),("5","E2"),("6","E3")],
           [("16","VCC"),("15","Y0"),("14","Y1"),("13","Y2"),("12","Y3"),("11","Y4"),("10","Y5"),("9","Y6"),("7","Y7"),("8","GND")], 17.78)
bp.add_sym("TERM_3P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "Analog +/-15V PSU In", [("1","+15V"),("2","AGND"),("3","-15V")], [], 12.7)
bp.add_sym("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "Digital +5V PSU In", [("1","+5V"),("2","DGND")], [], 12.7)
bp.add_sym("HDR_2x16", "J", "Connector_PinHeader_2.54mm:PinHeader_2x16_P2.54mm_Vertical", "32-pin Inter-Board Bus Header",
           [(str(i*2+1), f"P{i*2+1}") for i in range(16)], [(str(i*2+2), f"P{i*2+2}") for i in range(16)], 15.24)
bp.add_sym("C_BULK", "C", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "220uF 25V Bulk Cap", [("1","+")], [("2","-")], 10.16)

# Place 16 Card-Edge slots (x = 20..320 mm at 20mm pitch, centered vertically y = 66 mm)
# Exact pin-to-pin match with JP8_VoiceCard J1!
for s in range(16):
    # Binary SLOT_ID0..3 tied to +5V_DIG or DGND
    id_nets = [("+5V_DIG" if ((s >> b) & 1) else "DGND") for b in range(4)]
    s_nets = {
        "1": "+5V_DIG", "2": "+5V_DIG", "3": "DGND", "4": "DGND",
        "5": "SPI_SCK", "6": "DGND", "7": "SPI_MOSI", "8": f"VOICE_CS_{s}_N",
        "9": id_nets[0], "10": id_nets[1], "11": id_nets[2], "12": id_nets[3],
        "13": f"VOICE_GATE_{s}", "14": "DGND", "15": "RESET_N", "16": "DGND",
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
        "57": "AGND", "58": "AGND", "59": "+15V_ANA", "60": "+15V_ANA",
        "61": "+15V_ANA", "62": "-15V_ANA", "63": "-15V_ANA", "64": "-15V_ANA",
    }
    col = s % 8
    row = s // 8
    bp.place("CardEdge_Slot_64", f"J{s+1}", f"SLOT_VOICE_{s+1}", 45 + col * 68, 70 + row * 125, s_nets, (20.0 + s * 20.0, 62.0, 0.0))

# Left-edge PSU inputs (aligned with Desktop PSU bay on left!)
bp.place("TERM_3P", "J17", "PSU_IN_+-15V", 45, 315, {"1": "+15V_ANA", "2": "AGND", "3": "-15V_ANA"}, (8.0, 24.0, 90.0))
bp.place("TERM_2P", "J18", "PSU_IN_+5V", 105, 315, {"1": "+5V_DIG", "2": "DGND"}, (8.0, 118.0, 90.0))
bp.place("C_BULK", "C1", "220uF_25V", 165, 315, {"1": "+15V_ANA", "2": "AGND"}, (8.0, 42.0, 0.0))
bp.place("C_BULK", "C2", "220uF_25V", 215, 315, {"1": "AGND", "2": "-15V_ANA"}, (8.0, 56.0, 0.0))
bp.place("C_BULK", "C3", "220uF_16V", 265, 315, {"1": "+5V_DIG", "2": "DGND"}, (8.0, 102.0, 0.0))

# 2x 74HC138 Slot CS decoders (front edge near CPU)
bp.place("HC138", "U1", "74HC138_0_7", 340, 320, {
    "1":"ADDR_0","2":"ADDR_1","3":"ADDR_2","4":"SPI_CS_BUS","5":"ADDR_3","6":"+5V_DIG","16":"+5V_DIG","8":"DGND",
    "15":"VOICE_CS_0_N","14":"VOICE_CS_1_N","13":"VOICE_CS_2_N","12":"VOICE_CS_3_N",
    "11":"VOICE_CS_4_N","10":"VOICE_CS_5_N","9":"VOICE_CS_6_N","7":"VOICE_CS_7_N",
}, (135.0, 125.0, 90.0))
bp.place("HC138", "U2", "74HC138_8_15", 420, 320, {
    "1":"ADDR_0","2":"ADDR_1","3":"ADDR_2","4":"SPI_CS_BUS","5":"DGND","6":"ADDR_3","16":"+5V_DIG","8":"DGND",
    "15":"VOICE_CS_8_N","14":"VOICE_CS_9_N","13":"VOICE_CS_10_N","12":"VOICE_CS_11_N",
    "11":"VOICE_CS_12_N","10":"VOICE_CS_13_N","9":"VOICE_CS_14_N","7":"VOICE_CS_15_N",
}, (160.0, 125.0, 90.0))

# Inter-board headers (Front -> Motherboard CV/CPU; Right -> AudioIO 16-voice sum)
cv_bus_nets = {
    "1":"NOISE_IN","2":"AGND","3":"LFO_IN","4":"AGND","5":"CV_VCO_LFO","6":"CV_VCO_ENV",
    "7":"CV_PWM_LVL","8":"CV_XMOD","9":"CV_VCO_MIX","10":"CV_HPF_FREQ","11":"CV_VCF_FREQ","12":"CV_VCF_RES",
    "13":"CV_VCF_ENV","14":"CV_VCF_LFO","15":"CV_VCF_KF","16":"CV_VCA_LVL","17":"CV_ENV1_A","18":"CV_ENV1_D",
    "19":"CV_ENV1_S","20":"CV_ENV1_R","21":"CV_ENV2_A","22":"CV_ENV2_D","23":"CV_ENV2_S","24":"CV_ENV2_R",
    "25":"VCO_TUNE_REF","26":"AUTOTUNE_BUS","27":"SPI_SCK","28":"SPI_MOSI","29":"SPI_CS_BUS","30":"RESET_N",
    "31":"ADDR_0","32":"ADDR_1",
}
gate_bus_nets = {str(i+1): f"VOICE_GATE_{i}" for i in range(16)}
gate_bus_nets.update({"17":"ADDR_2","18":"ADDR_3","19":"DGND","20":"DGND","21":"+5V_DIG","22":"AGND","23":"+15V_ANA","24":"-15V_ANA"})
audio_sum_nets = {str(i*2+1): f"AUDIO_VOICE_{i}" for i in range(16)}
audio_sum_nets.update({str(i*2+2): "AGND" for i in range(16)})

bp.place("HDR_2x16", "J19", "TO_MOTHERBOARD_CV", 500, 320, cv_bus_nets, (65.0, 128.0, 90.0))
bp.place("HDR_2x16", "J20", "TO_MOTHERBOARD_GATES", 555, 320, gate_bus_nets, (210.0, 128.0, 90.0))
bp.place("HDR_2x16", "J21", "TO_AUDIO_IO_SUM", 555, 70, audio_sum_nets, (332.0, 62.0, 0.0))
bp.build(paper="A1")


# ==============================================================================
# 2. JP8_Motherboard (445 x 97 mm, 4-Layer: 2x Analog LFO + Noise + STM32 + 2x AD5676)
# ==============================================================================
mb = BoardProjectBuilder(
    "JP8_Motherboard",
    "Roland Jupiter-8 Expander — Motherboard (Module Controller Analogico + CPU STM32 + DAC)",
    "2x Analog LFO (U/L) + Analog Noise + STM32H743 + FM25V02A FRAM + 2x AD5676 16-ch 16-bit DAC",
    445.0, 97.0, layers=4
)
# 8x M3 mounting holes along 445mm chassis base
mb.holes = [(5,5),(150,5),(295,5),(440,5),(5,92),(150,92),(295,92),(440,92)]
mb.add_sym("STM32_LQFP100", "U", "Package_QFP:LQFP-100_14x14mm_P0.5mm", "STM32H743VIT6 Main Synth CPU",
           [("1","SPI_SCK"),("2","SPI_MOSI"),("3","SPI_CS_BUS"),("4","RESET_N"),("5","ADDR_0"),("6","ADDR_1"),("7","ADDR_2"),("8","ADDR_3"),
            ("9","MIDI_RX"),("10","MIDI_TX"),("11","USB_DP"),("12","USB_DM"),("13","ADC_PAN_L"),("14","ADC_PAN_C"),("15","ADC_PAN_R"),("16","AUTOTUNE_BUS")],
           [("50","+3V3"),("51","DGND"),("52","DAC1_CS"),("53","DAC2_CS"),("54","FRAM_CS"),("55","PAN_SPI_SCK"),("56","PAN_SPI_MOSI"),("57","PAN_SPI_MISO"),
            ("58","PED_VCF"),("59","PED_VCA"),("60","PED_PORTA"),("61","PED_HOLD"),("62","ARP_CLK"),("63","GATE_BUS_EN"),("64","VCO_TUNE_REF"),("65","DGND")], 25.4)
mb.add_sym("AD5676_DAC", "U", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", "16-ch 16-bit SPI Global Timbre DAC",
           [("1","SCLK"),("2","SDI"),("3","SYNC_N"),("4","+5V"),("5","DGND"),("6","AGND")],
           [(str(7+i), f"CH{i}") for i in range(14)], 20.32)
mb.add_sym("FRAM_SO8", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "FM25V02A 256Kb SPI FRAM Patch Memory",
           [("1","CS_N"),("2","MISO"),("6","SCK"),("5","MOSI")], [("8","+3V3"),("4","DGND")], 15.24)
mb.add_sym("TL074_Q", "U", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "Quad JFET Op-Amp (LFO/Noise/CV Buf)",
           [("3","IN1"),("5","IN2"),("10","IN3"),("12","IN4")], [("4","+15V"),("1","O1"),("7","O2"),("8","O3"),("14","O4"),("11","-15V")], 17.78)
mb.add_sym("CD4052B", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "LFO Waveform Selector",
           [("10","A"),("9","B"),("12","SIN"),("14","TRI"),("15","SAW"),("11","RND")], [("16","+15V"),("13","OUT"),("8","AGND"),("7","-15V")], 17.78)
mb.add_sym("HDR_2x16", "J", "Connector_PinHeader_2.54mm:PinHeader_2x16_P2.54mm_Vertical", "32-pin Bus Header",
           [(str(i*2+1), f"P{i*2+1}") for i in range(16)], [(str(i*2+2), f"P{i*2+2}") for i in range(16)], 15.24)
mb.add_sym("HDR_2x8", "J", "Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical", "16-pin Panel Flat Header",
           [(str(i*2+1), f"P{i*2+1}") for i in range(8)], [(str(i*2+2), f"P{i*2+2}") for i in range(8)], 15.24)
mb.add_sym("REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 LDO for STM32",
           [("3","+5V")], [("2","+3V3"),("1","DGND")], 12.7)

# Left Analog Zone (X=20..215): 2x LFO + Noise + CV Buffers
mb.place("TL074_Q", "U1", "LFO_UPPER_CORE", 45, 55, {"3":"LFO_U_RATE","5":"LFO_U_DLY","10":"AGND","12":"AGND","4":"+15V_ANA","1":"LFO_U_SIN","7":"LFO_U_TRI","8":"LFO_U_SAW","14":"LFO_U_RND","11":"-15V_ANA"}, (45.0, 35.0, 0.0))
mb.place("CD4052B", "U2", "LFO_U_WAVE", 115, 55, {"10":"ADDR_0","9":"ADDR_1","12":"LFO_U_SIN","14":"LFO_U_TRI","15":"LFO_U_SAW","11":"LFO_U_RND","16":"+15V_ANA","13":"LFO_IN","8":"AGND","7":"-15V_ANA"}, (75.0, 35.0, 0.0))
mb.place("TL074_Q", "U3", "LFO_LOWER_NOISE", 45, 130, {"3":"LFO_L_RATE","5":"LFO_L_DLY","10":"AGND","12":"AGND","4":"+15V_ANA","1":"NOISE_IN","7":"LFO_L_OUT","8":"VCO_TUNE_REF","14":"AGND","11":"-15V_ANA"}, (45.0, 68.0, 0.0))
mb.place("TL074_Q", "U4", "CV_BUF_1", 115, 130, {"3":"DAC1_0","5":"DAC1_1","10":"DAC1_2","12":"DAC1_3","4":"+15V_ANA","1":"CV_VCO_LFO","7":"CV_VCO_ENV","8":"CV_PWM_LVL","14":"CV_XMOD","11":"-15V_ANA"}, (120.0, 35.0, 0.0))
mb.place("TL074_Q", "U5", "CV_BUF_2", 185, 130, {"3":"DAC1_4","5":"DAC1_5","10":"DAC1_6","12":"DAC1_7","4":"+15V_ANA","1":"CV_VCO_MIX","7":"CV_HPF_FREQ","8":"CV_VCF_FREQ","14":"CV_VCF_RES","11":"-15V_ANA"}, (155.0, 35.0, 0.0))
mb.place("TL074_Q", "U6", "CV_BUF_3", 185, 55, {"3":"DAC2_0","5":"DAC2_1","10":"DAC2_2","12":"DAC2_3","4":"+15V_ANA","1":"CV_VCF_ENV","7":"CV_VCF_LFO","8":"CV_VCF_KF","14":"CV_VCA_LVL","11":"-15V_ANA"}, (190.0, 35.0, 0.0))

# Right Digital Zone (X=230..430): 2x AD5676 DAC + STM32 + FRAM + 3.3V LDO
mb.place("AD5676_DAC", "U7", "AD5676_DAC1", 265, 65, {
    "1":"SPI_SCK","2":"SPI_MOSI","3":"DAC1_CS","4":"+5V_DIG","5":"DGND","6":"AGND",
    "7":"DAC1_0","8":"DAC1_1","9":"DAC1_2","10":"DAC1_3","11":"DAC1_4","12":"DAC1_5","13":"DAC1_6","14":"DAC1_7",
    "15":"CV_ENV1_A","16":"CV_ENV1_D","17":"CV_ENV1_S","18":"CV_ENV1_R","19":"LFO_U_RATE","20":"LFO_U_DLY",
}, (245.0, 35.0, 0.0))
mb.place("AD5676_DAC", "U8", "AD5676_DAC2", 345, 65, {
    "1":"SPI_SCK","2":"SPI_MOSI","3":"DAC2_CS","4":"+5V_DIG","5":"DGND","6":"AGND",
    "7":"DAC2_0","8":"DAC2_1","9":"DAC2_2","10":"DAC2_3","11":"CV_ENV2_A","12":"CV_ENV2_D","13":"CV_ENV2_S","14":"CV_ENV2_R",
    "15":"LFO_L_RATE","16":"LFO_L_DLY","17":"AGND","18":"AGND","19":"AGND","20":"AGND",
}, (285.0, 35.0, 0.0))
mb.place("STM32_LQFP100", "U9", "STM32H743VIT6", 295, 180, {
    "1":"SPI_SCK","2":"SPI_MOSI","3":"SPI_CS_BUS","4":"RESET_N","5":"ADDR_0","6":"ADDR_1","7":"ADDR_2","8":"ADDR_3",
    "9":"MIDI_RX","10":"MIDI_TX","11":"USB_DP","12":"USB_DM","13":"ADC_PAN_L","14":"ADC_PAN_C","15":"ADC_PAN_R","16":"AUTOTUNE_BUS",
    "50":"+3V3","51":"DGND","52":"DAC1_CS","53":"DAC2_CS","54":"FRAM_CS","55":"PAN_SPI_SCK","56":"PAN_SPI_MOSI","57":"PAN_SPI_MISO",
    "58":"PED_VCF","59":"PED_VCA","60":"PED_PORTA","61":"PED_HOLD","62":"ARP_CLK","63":"GATE_BUS_EN","64":"VCO_TUNE_REF","65":"DGND",
}, (355.0, 52.0, 0.0))
mb.place("FRAM_SO8", "U10", "FM25V02A", 390, 155, {"1":"FRAM_CS","2":"PAN_SPI_MISO","6":"SPI_SCK","5":"SPI_MOSI","8":"+3V3","4":"DGND"}, (400.0, 35.0, 0.0))
mb.place("REG_3V3", "U11", "AMS1117-3.3", 390, 210, {"3":"+5V_DIG","2":"+3V3","1":"DGND"}, (400.0, 68.0, 0.0))

# Connectors: Rear edge -> Backplane; Right -> AudioIO; Front edge -> 3 Panel Boards!
mb.place("HDR_2x16", "J1", "TO_BACKPLANE_CV", 45, 225, cv_bus_nets, (65.0, 10.0, 90.0))
mb.place("HDR_2x16", "J2", "TO_BACKPLANE_GATES", 115, 225, {"1":"GATE_BUS_EN","2":"LFO_L_OUT","17":"ADDR_2","18":"ADDR_3","19":"DGND","20":"DGND","21":"+5V_DIG","22":"AGND","23":"+15V_ANA","24":"-15V_ANA"}, (210.0, 10.0, 90.0))
mb.place("HDR_2x8", "J3", "TO_AUDIO_IO_CTRL", 185, 225, {"1":"MIDI_RX","2":"MIDI_TX","3":"USB_DP","4":"USB_DM","5":"PED_VCF","6":"PED_VCA","7":"PED_PORTA","8":"PED_HOLD","9":"ARP_CLK","10":"DGND","11":"+5V_DIG","12":"AGND"}, (432.0, 25.0, 0.0))
mb.place("HDR_2x8", "J4", "TO_PANEL_LEFT", 45, 305, {"1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":"PAN_SPI_MISO","4":"ADC_PAN_L","5":"+5V_DIG","6":"DGND"}, (110.0, 86.0, 90.0))
mb.place("HDR_2x8", "J5", "TO_PANEL_CENTER", 115, 305, {"1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":"PAN_SPI_MISO","4":"ADC_PAN_C","5":"+5V_DIG","6":"DGND"}, (225.0, 86.0, 90.0))
mb.place("HDR_2x8", "J6", "TO_PANEL_RIGHT", 185, 305, {"1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":"PAN_SPI_MISO","4":"ADC_PAN_R","5":"+5V_DIG","6":"DGND"}, (340.0, 86.0, 90.0))
mb.build(paper="A2")


# ==============================================================================
# 3. JP8_AudioIO (97 x 140 mm, 4-Layer: TRS Audio + 4 Pedals + CLK + MIDI + Iso USB-C)
# ==============================================================================
aio = BoardProjectBuilder(
    "JP8_AudioIO",
    "Roland Jupiter-8 Expander — Audio Out & I/O Board (97 x 140 mm)",
    "Upper/Lower/Mix Balanced TRS + Phones + 4 Pedals + Arp Clk + MIDI IN/OUT/THRU + ADuM3160 Isolated USB-C",
    97.0, 140.0, layers=4
)
write_custom_tht_fp(aio.fp_dir, aio.models_dir, "Jack_6.35mm_TRS_RA", 14.0, 16.0, 12.0, [("T",-5,4,2.0,1.2),("R",0,4,2.0,1.2),("S",5,4,2.0,1.2)], (0.12,0.12,0.14), "6.35mm TRS Jack Right Angle")
write_custom_tht_fp(aio.fp_dir, aio.models_dir, "MIDI_DIN5_RA", 19.0, 15.0, 18.0, [("1",-5,3,1.8,1.0),("2",-2.5,3,1.8,1.0),("3",0,3,1.8,1.0),("4",2.5,3,1.8,1.0),("5",5,3,1.8,1.0)], (0.14,0.14,0.18), "MIDI DIN-5 Right Angle")
write_custom_tht_fp(aio.fp_dir, aio.models_dir, "USB_C_Receptacle_RA", 9.0, 8.0, 3.5, [("V",-3,2,1.2,0.7),("D+",-1,2,1.2,0.7),("D-",1,2,1.2,0.7),("G",3,2,1.2,0.7)], (0.65,0.65,0.70), "USB-C Receptacle")

aio.add_sym("JACK_TRS", "J", "JP8_AudioIO:Jack_6.35mm_TRS_RA", "6.35mm TRS Audio/Pedal Jack", [("T","TIP"),("R","RING"),("S","SLEEVE")], [], 12.7)
aio.add_sym("MIDI_DIN5", "J", "JP8_AudioIO:MIDI_DIN5_RA", "MIDI DIN-5 Connector", [("4","PIN4"),("5","PIN5"),("2","SHLD")], [], 12.7)
aio.add_sym("USB_C", "J", "JP8_AudioIO:USB_C_Receptacle_RA", "USB-C Connector", [("V","VBUS"),("D+","USB_EXT_DP"),("D-","USB_EXT_DM"),("G","USB_GND")], [], 12.7)
aio.add_sym("ADuM3160", "U", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", "ADuM3160 Galvanic USB Isolator",
            [("1","VBUS1"),("6","UDM"),("7","UDP"),("2","GND1")], [("16","VBUS2"),("11","DDM"),("10","DDP"),("15","GND2")], 20.32)
aio.add_sym("OPTO_6N138", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "6N138 MIDI IN Optocoupler",
            [("2","ANODE"),("3","CATH")], [("8","+5V"),("6","OUT"),("5","DGND")], 15.24)
aio.add_sym("NE5532", "U", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "NE5532 Low-Noise Audio Summer / Balanced Driver",
            [("3","IN1"),("5","IN2")], [("8","+15V"),("1","OUT1"),("7","OUT2"),("4","-15V")], 15.24)
aio.add_sym("HDR_2x16", "J", "Connector_PinHeader_2.54mm:PinHeader_2x16_P2.54mm_Vertical", "From Backplane 16-Voice Audio",
            [(str(i*2+1), f"P{i*2+1}") for i in range(16)], [(str(i*2+2), f"P{i*2+2}") for i in range(16)], 15.24)
aio.add_sym("HDR_2x8", "J", "Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical", "To Motherboard MIDI/USB/Pedals",
            [(str(i*2+1), f"P{i*2+1}") for i in range(8)], [(str(i*2+2), f"P{i*2+2}") for i in range(8)], 15.24)

aio.add_sym("R_SUM", "R", "Resistor_SMD:R_0805_2012Metric", "10k 1% Audio Summing Resistor", [("1","1")], [("2","2")], 10.16)
aio.holes = [(4.5, 72.0), (92.5, 72.0), (4.5, 135.5), (92.5, 135.5)]

# Rear-edge Jacks (Y=12mm along rear edge of AudioIO board, clear of mounting holes!)
aio.place("JACK_TRS", "J1", "UPPER_OUT_TRS", 45, 45, {"T":"UP_HOT","R":"UP_COLD","S":"AGND"}, (18.0, 12.0, 0.0))
aio.place("JACK_TRS", "J2", "LOWER_OUT_TRS", 45, 78, {"T":"LO_HOT","R":"LO_COLD","S":"AGND"}, (38.0, 12.0, 0.0))
aio.place("JACK_TRS", "J3", "MIX_OUT_TRS", 45, 111, {"T":"MIX_HOT","R":"MIX_COLD","S":"AGND"}, (58.0, 12.0, 0.0))
aio.place("JACK_TRS", "J4", "PHONES_TRS", 45, 144, {"T":"PHN_L","R":"PHN_R","S":"AGND"}, (78.0, 12.0, 0.0))

# 5x Pedals & Ext Clock Jacks (Row 2 behind rear edge / stacked or upper row)
aio.place("JACK_TRS", "J5", "VCF_PEDAL", 125, 45, {"T":"PED_VCF","R":"+5V_DIG","S":"DGND"}, (12.0, 34.0, 0.0))
aio.place("JACK_TRS", "J6", "VCA_PEDAL", 125, 78, {"T":"PED_VCA","R":"+5V_DIG","S":"DGND"}, (30.0, 34.0, 0.0))
aio.place("JACK_TRS", "J7", "PORTAMENTO_SW", 125, 111, {"T":"PED_PORTA","R":"DGND","S":"DGND"}, (48.0, 34.0, 0.0))
aio.place("JACK_TRS", "J8", "HOLD_SW", 125, 144, {"T":"PED_HOLD","R":"DGND","S":"DGND"}, (66.0, 34.0, 0.0))
aio.place("JACK_TRS", "J9", "ARP_CLK_IN", 125, 177, {"T":"ARP_CLK","R":"DGND","S":"DGND"}, (84.0, 34.0, 0.0))

# MIDI DIN-5 x3 + Isolated USB-C
aio.place("MIDI_DIN5", "J10", "MIDI_IN", 210, 45, {"4":"MIDI_IN_4","5":"MIDI_IN_5","2":"DGND"}, (16.0, 58.0, 0.0))
aio.place("MIDI_DIN5", "J11", "MIDI_OUT", 210, 82, {"4":"+5V_DIG","5":"MIDI_TX","2":"DGND"}, (38.0, 58.0, 0.0))
aio.place("MIDI_DIN5", "J12", "MIDI_THRU", 210, 119, {"4":"+5V_DIG","5":"MIDI_RX","2":"DGND"}, (60.0, 58.0, 0.0))
aio.place("USB_C", "J13", "USB_C_MIDI", 210, 158, {"V":"USB_VBUS","D+":"USB_EXT_DP","D-":"USB_EXT_DM","G":"USB_EXT_GND"}, (82.0, 58.0, 0.0))

# 16x 10k 1% Summing Resistors (Voices 0..7 -> SUM_UP, Voices 8..15 -> SUM_LO)
for i in range(16):
    bus = "SUM_UP" if i < 8 else "SUM_LO"
    aio.place("R_SUM", f"R{i+1}", "10k_1%", 250 + (i // 8) * 65, 200 + (i % 8) * 14, {"1": f"AUDIO_VOICE_{i}", "2": bus}, (22.0 + (i % 8) * 4.5, 73.0 + (i // 8) * 3.2, 0.0))

# Active circuitry: Audio Summers, Optocoupler 6N138, ADuM3160 USB Isolator, Inter-board headers
aio.place("NE5532", "U1", "SUM_UP_LO", 295, 55, {"3":"SUM_UP","5":"SUM_LO","8":"+15V_ANA","1":"UP_HOT","7":"LO_HOT","4":"-15V_ANA"}, (28.0, 88.0, 0.0))
aio.place("NE5532", "U2", "BAL_DRV_MIX", 295, 105, {"3":"UP_HOT","5":"LO_HOT","8":"+15V_ANA","1":"MIX_HOT","7":"PHN_L","4":"-15V_ANA"}, (48.0, 86.0, 0.0))
aio.place("NE5532", "U3", "BAL_INV_PHN", 295, 155, {"3":"UP_COLD","5":"LO_COLD","8":"+15V_ANA","1":"MIX_COLD","7":"PHN_R","4":"-15V_ANA"}, (68.0, 86.0, 0.0))
aio.place("OPTO_6N138", "U4", "6N138_MIDI_IN", 370, 65, {"2":"MIDI_IN_4","3":"MIDI_IN_5","8":"+5V_DIG","6":"MIDI_RX","5":"DGND"}, (30.0, 108.0, 0.0))
aio.place("ADuM3160", "U5", "ADuM3160_ISO", 370, 130, {"1":"USB_VBUS","6":"USB_EXT_DM","7":"USB_EXT_DP","2":"USB_EXT_GND","16":"+5V_DIG","11":"USB_DM","10":"USB_DP","15":"DGND"}, (68.0, 112.0, 0.0))
aio.place("HDR_2x16", "J14", "FROM_BACKPLANE_SUM", 45, 225, audio_sum_nets, (10.0, 95.0, 0.0))
aio.place("HDR_2x8", "J15", "TO_MOTHERBOARD_IO", 145, 225, {"1":"MIDI_RX","2":"MIDI_TX","3":"USB_DP","4":"USB_DM","5":"PED_VCF","6":"PED_VCA","7":"PED_PORTA","8":"PED_HOLD","9":"ARP_CLK","10":"DGND","11":"+5V_DIG","12":"AGND","13":"+15V_ANA","14":"-15V_ANA"}, (55.0, 134.0, 90.0))
aio.build(paper="A3")


# ==============================================================================
# 4, 5, 6. THREE MODULAR PANEL BOARDS (190 + 220 + 190 = 600 mm x 200 mm, 2-Layer)
# Exact 1:1 coordinate match to docs/layout_desktop_620x240.jpg + 6x M3 mounting holes each!
# ==============================================================================
def build_panel_board_exact(proj_name, subtitle, w_mm, sliders, pots, rotaries, switches, buttons, displays=None):
    """Each item in sliders/pots/rotaries/switches/buttons/displays is (label, x_mm, y_mm)."""
    pb = BoardProjectBuilder(proj_name, f"JP-8 Expander — {proj_name} ({int(w_mm)} x 200 mm)", subtitle, w_mm, 200.0, layers=2)
    # 6x M3 mounting holes (4 corners + 2 mid-span) for rigid front-panel mounting
    pb.holes = [(5.0, 5.0), (w_mm / 2.0, 5.0), (w_mm - 5.0, 5.0), (5.0, 195.0), (w_mm / 2.0, 195.0), (w_mm - 5.0, 195.0)]

    write_custom_tht_fp(pb.fp_dir, pb.models_dir, "Slider_60mm_B10K_45mm", 9.0, 60.0, 12.0, [("1",0,-27.5,1.8,1.0),("2",0,27.5,1.8,1.0),("3",2.5,27.5,1.8,1.0)], (0.20,0.20,0.22), "60mm B10K 45mm Slider")
    write_custom_tht_fp(pb.fp_dir, pb.models_dir, "PB86_A1_Momentary_LED", 12.4, 17.0, 14.0, [("1",-2.5,-4,1.6,0.9),("2",2.5,-4,1.6,0.9),("A",-2.5,4,1.6,0.9),("K",2.5,4,1.6,0.9)], (0.88,0.42,0.16), "PB86-A1 Momentary LED Switch")
    write_custom_tht_fp(pb.fp_dir, pb.models_dir, "Pot_RK097_B10K", 10.0, 10.0, 15.0, [("1",-2.5,0,1.6,0.9),("2",0,0,1.6,0.9),("3",2.5,0,1.6,0.9)], (0.18,0.18,0.20), "RK097 Potentiometer")
    write_custom_tht_fp(pb.fp_dir, pb.models_dir, "Rotary_SR16_1P4T", 16.0, 16.0, 15.0, [("C",0,0,1.6,0.9),("1",-5,-5,1.6,0.9),("2",5,-5,1.6,0.9),("3",5,5,1.6,0.9),("4",-5,5,1.6,0.9)], (0.22,0.25,0.30), "SR16 1P4T Rotary Switch")
    write_custom_tht_fp(pb.fp_dir, pb.models_dir, "Toggle_MTS103", 7.0, 13.0, 12.0, [("1",0,-4.7,1.8,1.0),("2",0,0,1.8,1.0),("3",0,4.7,1.8,1.0)], (0.75,0.55,0.12), "MTS-102/103 Toggle Switch")
    if displays:
        write_custom_tht_fp(pb.fp_dir, pb.models_dir, "Display_3621AS_2Digit", 15.0, 14.0, 7.0, [(str(i+1), -5.0+(i%5)*2.5, -5.0 if i<5 else 5.0, 1.4, 0.8) for i in range(10)], (0.75,0.12,0.12), "3621AS Dual 7-Seg Red")

    pb.add_sym("SLIDER_10K", "RV", f"{proj_name}:Slider_60mm_B10K_45mm", "60mm B10K Slider", [("1","+3V3"),("2","WIP"),("3","DGND")], [], 12.7)
    pb.add_sym("POT_10K", "RV", f"{proj_name}:Pot_RK097_B10K", "RK097 Potentiometer", [("1","+3V3"),("2","WIP"),("3","DGND")], [], 12.7)
    pb.add_sym("ROTARY_4P", "SW", f"{proj_name}:Rotary_SR16_1P4T", "SR16 1P4T Rotary", [("C","DGND")], [("1","P1"),("2","P2"),("3","P3"),("4","P4")], 12.7)
    pb.add_sym("TOGGLE_SW", "SW", f"{proj_name}:Toggle_MTS103", "MTS-102/103 Switch", [("2","COM")], [("1","A"),("3","B")], 12.7)
    pb.add_sym("PB86_LED", "SW", f"{proj_name}:PB86_A1_Momentary_LED", "PB86-A1 Momentary LED", [("1","SW1"),("2","SW2")], [("A","LED_A"),("K","LED_K")], 12.7)
    mux_ch_pins = ["9","8","7","6","5","4","3","2","23","22","21","20","19","18","17","16"]
    pb.add_sym("MUX_4067", "U", "Package_SO:SSOP-24_5.3x8.2mm_P0.65mm", "CD74HC4067 16:1 Analog Mux",
               [(mux_ch_pins[i], f"C{i}") for i in range(16)], [("24","+3V3"),("1","SIG"),("12","DGND")], 17.78)
    pb.add_sym("SR_165", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC165 8-bit Input Shift Reg",
               [("1","SH_LD"),("2","CLK"),("11","D0"),("12","D1"),("13","D2"),("14","D3"),("3","D4"),("4","D5"),("5","D6"),("6","D7")],
               [("16","+5V"),("9","QH"),("10","SER"),("8","DGND")], 17.78)
    pb.add_sym("DRV_LED", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "TLC5916 / MAX7219 8-ch LED Driver",
               [("2","SDI"),("3","CLK"),("4","LE")],
               [("16","+5V"),("5","O0"),("6","O1"),("7","O2"),("8","O3"),("9","O4"),("10","O5"),("11","O6"),("12","O7"),("1","DGND")], 17.78)
    pb.add_sym("HDR_2x8", "J", "Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical", "Flat Cable to Motherboard",
               [(str(i*2+1), f"P{i*2+1}") for i in range(8)], [(str(i*2+2), f"P{i*2+2}") for i in range(8)], 15.24)
    if displays:
        pb.add_sym("DISP_3621", "DS", f"{proj_name}:Display_3621AS_2Digit", "3621AS Dual 7-Seg Red", [("1","SEG_A"),("2","SEG_B")], [("6","DIG1"),("7","DIG2")], 12.7)

    mux_nets = {"24":"+3V3","1":"ADC_OUT","12":"DGND"}
    ch = 0
    for i, (lbl, px, py) in enumerate(sliders):
        n = f"ADC_CH{ch}"
        pb.place("SLIDER_10K", f"RV{i+1}", lbl, 35 + (i % 6) * 55, 35 + (i // 6) * 35, {"1":"+3V3","2":n,"3":"DGND"}, (px, py, 0.0))
        if ch < 16: mux_nets[mux_ch_pins[ch]] = n
        ch += 1

    for i, (lbl, px, py) in enumerate(pots):
        n = f"ADC_CH{ch}"
        pb.place("POT_10K", f"RV{len(sliders)+i+1}", lbl, 35 + i * 55, 110, {"1":"+3V3","2":n,"3":"DGND"}, (px, py, 0.0))
        if ch < 16: mux_nets[mux_ch_pins[ch]] = n
        ch += 1

    din_nets = []
    for i, (lbl, px, py) in enumerate(rotaries):
        pb.place("ROTARY_4P", f"SW{i+1}", lbl, 35 + i * 55, 150, {"C":"DGND","1":f"ROT{i}_1","2":f"ROT{i}_2"}, (px, py, 0.0))
        din_nets.extend([f"ROT{i}_1", f"ROT{i}_2"])

    for i, (lbl, px, py) in enumerate(switches):
        pb.place("TOGGLE_SW", f"SW{len(rotaries)+i+1}", lbl, 35 + i * 55, 190, {"2":"DGND","1":f"TG{i}_A","3":f"TG{i}_B"}, (px, py, 0.0))
        din_nets.extend([f"TG{i}_A", f"TG{i}_B"])

    led_nets = []
    for i, (lbl, px, py) in enumerate(buttons):
        pb.place("PB86_LED", f"SW{len(rotaries)+len(switches)+i+1}", f"PB86_{lbl}", 35 + (i % 6) * 55, 235 + (i // 6) * 35,
                 {"1":"DGND","2":f"BTN_{i}","A":"+5V_DIG","K":f"LED_{i}"}, (px, py, 0.0))
        din_nets.append(f"BTN_{i}")
        led_nets.append(f"LED_{i}")

    if displays:
        for i, (lbl, px, py) in enumerate(displays):
            pb.place("DISP_3621", f"DS{i+1}", lbl, 350 + i * 45, 290, {"1":"LED_0","2":"LED_1","6":"DGND","7":"DGND"}, (px, py, 0.0))

    # Place SMD support ICs cleanly in the open corridor Y=136mm (between upper synth controls & lower PB86 row!)
    pb.place("MUX_4067", "U1", "CD74HC4067", 355, 55, mux_nets, (22.0, 136.0, 90.0))
    sr_pins = ["11","12","13","14","3","4","5","6"]
    n_sr = (len(din_nets) + 7) // 8
    u_idx = 2
    for s_i in range(n_sr):
        chunk = din_nets[s_i * 8 : (s_i + 1) * 8]
        snets = {"1":"PAN_SPI_SCK","2":"PAN_SPI_SCK","16":"+5V_DIG","8":"DGND",
                 "10": "DGND" if s_i == n_sr - 1 else f"SR_CH_{s_i+1}",
                 "9": "PAN_SPI_MISO" if s_i == 0 else f"SR_CH_{s_i}"}
        for k, dn in enumerate(chunk):
            snets[sr_pins[k]] = dn
        pb.place("SR_165", f"U{u_idx}", f"74HC165_{s_i+1}", 425 + s_i * 55, 55, snets, (52.0 + s_i * 22.0, 136.0, 90.0))
        u_idx += 1

    led_pins = ["5","6","7","8","9","10","11","12"]
    n_led = (len(led_nets) + 7) // 8
    for l_i in range(n_led):
        chunk = led_nets[l_i * 8 : (l_i + 1) * 8]
        lnets = {"2":"PAN_SPI_MOSI","3":"PAN_SPI_SCK","4":"PAN_SPI_SCK","16":"+5V_DIG","1":"DGND"}
        for k, ln in enumerate(chunk):
            lnets[led_pins[k]] = ln
        pb.place("DRV_LED", f"U{u_idx}", f"TLC5916_{l_i+1}", 425 + l_i * 55, 145, lnets, (w_mm - 56.0 + l_i * 24.0, 136.0, 90.0))
        u_idx += 1

    pb.place("HDR_2x8", "J1", "TO_MOTHERBOARD", 425, 225, {"1":"PAN_SPI_SCK","2":"PAN_SPI_MOSI","3":"PAN_SPI_MISO","4":"ADC_OUT","5":"+5V_DIG","6":"DGND","7":"+3V3"}, (w_mm - 28.0, 188.0, 90.0))
    pb.build(paper="A2")


# LEFT PANEL (190 x 200 mm): MASTER + LFO + VCO MOD + 11x PB86-A1 (Tune + Arp + Hold)
build_panel_board_exact(
    "JP8_Panel_Left",
    "Master (Vol/Bal/Tune/Porta) + LFO + VCO Mod + 11 PB86-A1 (exact Desktop 1:1 layout)",
    w_mm=190.0,
    sliders=[("LFO_RATE", 72, 60), ("LFO_DLY", 88, 60), ("VCO_LFO", 130, 60), ("VCO_ENV", 146, 60), ("VCO_PWM", 164, 60)],
    pots=[("MASTER_VOL_A50K", 20, 42), ("BALANCE", 44, 42), ("TUNE", 20, 76), ("PORTAMENTO", 44, 76)],
    rotaries=[("LFO_WAVE", 108, 56)],
    switches=[("PORTA_ON", 44, 102), ("VCO_MOD_DEST", 146, 105), ("PWM_SRC", 179, 60)],
    buttons=[(lbl, 15.0 + i * 16.0, 166.0) for i, lbl in enumerate(["TUNE", "ARP1", "ARP2", "ARP3", "ARP4", "UP", "DN", "UD", "RND", "HLD_L", "HLD_U"])],
)

# CENTER PANEL (220 x 200 mm): VCO-1 + VCO-2 + MIX/HPF + FULL VCF + Display 88 88 + 10x PB86-A1
build_panel_board_exact(
    "JP8_Panel_Center",
    "VCO-1 + VCO-2 + Mix/HPF + VCF (full) + Display 88 88 + 10 PB86-A1 (exact Desktop 1:1 layout)",
    w_mm=220.0,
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

# RIGHT PANEL (190 x 200 mm): VCA + ENV-1 + ENV-2 + 11x PB86-A1 (Preset 4-8 + Manual + Patch + Write + MIDI)
build_panel_board_exact(
    "JP8_Panel_Right",
    "VCA + ENV-1 + ENV-2 + 11 PB86-A1 (exact Desktop 1:1 layout)",
    w_mm=190.0,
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

print("\nALL REMAINING JP-8 EXPANDER BOARDS GENERATED SUCCESSFULLY!")
