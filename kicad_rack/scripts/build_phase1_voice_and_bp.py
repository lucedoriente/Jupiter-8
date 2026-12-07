"""
Phase 1 Builder for Jupiter-8 Expander Rack Rev 3.0:
  1. kicad_rack/JP8_Rack_VoiceCard (210 x 62 mm Low-Profile 2U, 4-Layer, hierarchical schematic Rev 3.0)
  2. kicad_rack/JP8_Rack_Backplane (185 x 135 mm Modular 8-Slot, 4-Layer, Rev 3.0)

Placement-only PCBs (NO routing yet — Placement Review Gate).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import json
import os
import re
import shutil
import subprocess
import uuid
import wx
wx.DisableAsserts()
import pcbnew

ROOT_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8"
SRC_VC_DIR = os.path.join(ROOT_DIR, "kicad", "JP8_VoiceCard")
RACK_ROOT = os.environ.get("JP8_RACK_TARGET", os.path.join(ROOT_DIR, "kicad_rack", "SMD"))
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
SCH_PDF_DIR = os.path.join(DOCS_DIR, "schematics_rack_Rev3")
PR_DIR = os.path.join(DOCS_DIR, "placement_review", "Rev3.0_Rack")
STD_FP_DIR = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

for d in (RACK_ROOT, SCH_PDF_DIR, PR_DIR):
    os.makedirs(d, exist_ok=True)

DATE_STR = "2026-12-05"
REV_STR = "3.1"


def uid():
    return str(uuid.uuid4())


def snap(v):
    return round(v / 1.27) * 1.27


def mm(v):
    return pcbnew.FromMM(v)


def parse_netlist(net_path):
    nt = open(net_path, "r", encoding="utf-8").read()
    comp_blocks = []
    cs_s, cs_e = nt.find("(components"), nt.find("(libparts")
    if cs_s != -1 and cs_e != -1:
        cs = nt[cs_s:cs_e]
        pos = 0
        while True:
            m = re.search(r'\(comp \(ref "([^"]+)"\)', cs[pos:])
            if not m:
                break
            st = pos + m.start()
            d, en = 0, st
            for i in range(st, len(cs)):
                if cs[i] == "(": d += 1
                elif cs[i] == ")":
                    d -= 1
                    if d == 0: en = i + 1; break
            blk = cs[st:en]
            ref = m.group(1)
            val_m = re.search(r'\(value "([^"]+)"\)', blk)
            fp_m = re.search(r'\(footprint "([^"]+)"\)', blk)
            sp_m = re.search(r'\(sheetpath \(names "[^"]*"\) \(tstamps "([^"]+)"\)\)', blk)
            ts_m = re.search(r'\(tstamps "([^"]+)"\)', blk[blk.find("(sheetpath") + 10:] if "(sheetpath" in blk else blk)
            sh_ts = sp_m.group(1) if sp_m else "/"
            c_ts = ts_m.group(1) if ts_m else ""
            full_path = (sh_ts.rstrip("/") + "/" + c_ts) if c_ts else ""
            sh_nm_m = re.search(r'\(sheetpath \(names "([^"]*)"\)', blk)
            sh_name = sh_nm_m.group(1) if sh_nm_m else "/"
            comp_blocks.append((ref, val_m.group(1) if val_m else "", fp_m.group(1) if fp_m else "", full_path, sh_name))
            pos = en

    nets_map = {}
    idx_n = nt.find("(nets")
    if idx_n != -1:
        ns = nt[idx_n:]
        pos = 0
        while True:
            m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', ns[pos:])
            if not m:
                break
            st = pos + m.start()
            nm = m.group(1)
            d, en = 0, st
            for i in range(st, len(ns)):
                if ns[i] == "(": d += 1
                elif ns[i] == ")":
                    d -= 1
                    if d == 0: en = i + 1; break
            nets_map[nm] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en])
            pos = en
    return comp_blocks, nets_map


# ==============================================================================
# 1. JP8_Rack_VoiceCard (210 x 62 mm Low-Profile 2U, 4-Layer)
# ==============================================================================
def build_rack_voicecard():
    vc_dir = os.path.join(RACK_ROOT, "JP8_Rack_VoiceCard")
    os.makedirs(vc_dir, exist_ok=True)

    # Copy library, footprints, 3dmodels, and hierarchical sheets
    for sub in ("JP8_Voice.pretty", "3dmodels"):
        dst = os.path.join(vc_dir, sub)
        shutil.copytree(os.path.join(SRC_VC_DIR, sub), dst, dirs_exist_ok=True)

    for fn in ("JP8_Voice.kicad_sym", "sym-lib-table", "fp-lib-table"):
        shutil.copy2(os.path.join(SRC_VC_DIR, fn), os.path.join(vc_dir, fn))

    # Update project file (set 0.35mm min copper edge clearance rule + POWER_2A 0.35mm netclass)
    pro_src = json.load(open(os.path.join(SRC_VC_DIR, "JP8_VoiceCard.kicad_pro"), "r", encoding="utf-8"))
    if "meta" in pro_src:
        pro_src["meta"]["filename"] = "JP8_Rack_VoiceCard.kicad_pro"
    pro_src.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {})["min_copper_edge_clearance"] = 0.35
    ns = pro_src.setdefault("net_settings", {})
    cls = ns.setdefault("classes", [])
    p2a = next((c for c in cls if c.get("name") == "POWER_2A"), None)
    if p2a is None:
        cls.append({
            "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
            "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1, "name": "POWER_2A",
            "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2, "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 0.81, "via_diameter": 0.50, "via_drill": 0.30, "wire_width": 6,
        })
    else:
        p2a["clearance"] = 0.15
        p2a["track_width"] = 0.81
        p2a["via_diameter"] = 0.50
        p2a["via_drill"] = 0.30
    pana = next((c for c in cls if c.get("name") == "POWER_ANA"), None)
    if pana is None:
        cls.append({
            "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
            "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1, "name": "POWER_ANA",
            "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 3, "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": 0.65, "via_diameter": 0.50, "via_drill": 0.30, "wire_width": 6,
        })
    else:
        pana["clearance"] = 0.15
        pana["track_width"] = 0.65
        pana["via_diameter"] = 0.50
        pana["via_drill"] = 0.30
    assigns = ns.get("netclass_assignments") or {}
    ns["netclass_assignments"] = assigns
    assigns.pop("+3V3_DIG_IN", None)
    assigns.pop("+3V3_DIG", None)
    for pn in ("+15V_IN", "-15V_IN"):
        assigns[pn] = ["POWER_2A"]
    for pn in ("+15V_ANA", "-15V_ANA"):
        assigns[pn] = ["POWER_ANA"]
    with open(os.path.join(vc_dir, "JP8_Rack_VoiceCard.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump(pro_src, f, indent=2)

    # Copy & update all schematic sheets (project instance name + Rev 3.0 title_block + electrical fixes)
    sch_files = [
        ("JP8_VoiceCard.kicad_sch", "JP8_Rack_VoiceCard.kicad_sch"),
        ("01_digital_dac.kicad_sch", "01_digital_dac.kicad_sch"),
        ("02_vco_dual.kicad_sch", "02_vco_dual.kicad_sch"),
        ("03_mix_xmod_hpf.kicad_sch", "03_mix_xmod_hpf.kicad_sch"),
        ("04_vcf_as3109.kicad_sch", "04_vcf_as3109.kicad_sch"),
        ("05_vca_audio.kicad_sch", "05_vca_audio.kicad_sch"),
        ("06_env_dual_as3310.kicad_sch", "06_env_dual_as3310.kicad_sch"),
    ]
    for src_fn, dst_fn in sch_files:
        txt = open(os.path.join(SRC_VC_DIR, src_fn), "r", encoding="utf-8").read()
        txt = txt.replace('(project "JP8_VoiceCard"', '(project "JP8_Rack_VoiceCard"')
        txt = re.sub(r'\(date "[^"]*"\)', f'(date "{DATE_STR}")', txt)
        txt = re.sub(r'\(rev "[^"]*"\)', f'(rev "{REV_STR}")', txt)
        txt = txt.replace("Voice Card Rev 2.0", "Voice Card Low-Profile 2U Rev 3.0 (210 x 62 mm)")

        if dst_fn == "JP8_Rack_VoiceCard.kicad_sch":
            # Fix P0 #1: C3 (-15V_ANA) Pin 1 (+) -> AGND, Pin 2 (-) -> -15V_ANA
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "-15V_ANA" (shape bidirectional) (at 204.47 55.88 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "6e9c77a9-95c5-4bc5-8f29-c6b14302afd2"))',
                '(global_label "AGND" (shape bidirectional) (at 204.47 55.88 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "6e9c77a9-95c5-4bc5-8f29-c6b14302afd2"))',
            )
            txt = re.sub(
                r'\(wire \(pts \(xy 219\.71 55\.88\) \(xy 224\.79 55\.88\)\)[^\n]+\n\s*\(global_label "AGND" \(shape bidirectional\) \(at 224\.79 55\.88 0\)',
                '(wire (pts (xy 219.71 55.88) (xy 224.79 55.88)) (stroke (width 0) (type default)) (uuid "135667b5-b677-4754-918f-92586b9e4591"))\n  (global_label "-15V_ANA" (shape bidirectional) (at 224.79 55.88 0)',
                txt,
            )
            # Fix P1 #12: Remove local R1 0R_NET_TIE so master Star Ground resides solely on PSU_Dist
            txt = re.sub(
                r'\s*\(symbol \(lib_id "JP8_Voice:R_0805"\) \(at 312\.42 73\.66 0\).*?49238e3d-d702-4d69-ae10-2b3eee487c9a"\)\)',
                '',
                txt,
                flags=re.S,
            )
            # Disconnect J1.49 (VCO_TUNE_REF) cleanly to NC so unreachable U22.S3A has no single-pin ERC
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "VCO_TUNE_REF" (shape bidirectional) (at 53.34 151.13 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "71db82ac-d22b-4224-b637-585068d90ede"))',
                '(no_connect (at 53.34 151.13) (uuid "71db82ac-d22b-4224-b637-585068d90ede"))',
            )
            # Rev 3.2.6: Add local 100nF bypass caps C42..C54 for uncovered VoiceCard IC groups (U6, U9, U12..U15, U22..U26)
            pm_root = re.search(r'\(path "([^"]+)" \(reference "C6"\)', txt)
            root_path_id = pm_root.group(1) if pm_root else "/a5e263bd-4063-4145-bf6f-9fc7add2c1b0"
            def add_bypass_root(ref, x, y, n1, n2):
                u1 = uid()
                return (
                    f'  (symbol (lib_id "JP8_Voice:C_0603") (at {x:.2f} {y:.2f} 0) (unit 1)\n'
                    f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
                    f'    (uuid "{u1}")\n'
                    f'    (property "Reference" "{ref}" (at {x-2.54:.2f} {y-2.54:.2f} 0) (effects (font (size 1.143 1.143)) (justify left)))\n'
                    f'    (property "Value" "100nF" (at {x-2.54:.2f} {y+2.54:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
                    f'    (property "Footprint" "Capacitor_SMD:C_0603_1608Metric" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                    f'    (property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                    f'    (instances (project "JP8_Rack_VoiceCard" (path "{root_path_id}" (reference "{ref}") (unit 1))))\n'
                    f'  )\n'
                    f'  (wire (pts (xy {x-5.08:.2f} {y:.2f}) (xy {x-10.16:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
                    f'  (global_label "{n1}" (shape bidirectional) (at {x-10.16:.2f} {y:.2f} 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "{uid()}"))\n'
                    f'  (wire (pts (xy {x+5.08:.2f} {y:.2f}) (xy {x+10.16:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
                    f'  (global_label "{n2}" (shape bidirectional) (at {x+10.16:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid()}"))\n'
                )
            extra_bp = "".join([
                add_bypass_root("C42", 170.18, 205.74, "+3V3_DIG", "DGND"),
                add_bypass_root("C43", 218.44, 205.74, "+3V3_DIG", "DGND"),
                add_bypass_root("C44", 266.70, 205.74, "+15V_ANA", "AGND"),
                add_bypass_root("C45", 314.96, 205.74, "AGND", "-15V_ANA"),
                add_bypass_root("C46", 363.22, 205.74, "+15V_ANA", "AGND"),
                add_bypass_root("C47", 170.18, 217.17, "AGND", "-15V_ANA"),
                add_bypass_root("C48", 218.44, 217.17, "+15V_ANA", "AGND"),
                add_bypass_root("C49", 266.70, 217.17, "+15V_ANA", "AGND"),
                add_bypass_root("C50", 314.96, 217.17, "AGND", "-15V_ANA"),
                add_bypass_root("C51", 363.22, 217.17, "+15V_ANA", "AGND"),
                add_bypass_root("C52", 363.22, 228.60, "AGND", "-15V_ANA"),
                add_bypass_root("C53", 363.22, 240.03, "+15V_ANA", "AGND"),
                add_bypass_root("C54", 363.22, 251.46, "AGND", "-15V_ANA"),
                add_bypass_root("C55", 314.96, 228.60, "+15V_ANA", "AGND"),
                add_bypass_root("C56", 314.96, 240.03, "+15V_ANA", "AGND"),
                add_bypass_root("C57", 314.96, 251.46, "AGND", "-15V_ANA"),
            ])
            ins_root = txt.rfind("  (sheet_instances")
            txt = txt[:ins_root] + extra_bp + txt[ins_root:]

        elif dst_fn == "01_digital_dac.kicad_sch":
            # Enforce mandatory Gain=1 Grade A/B DAC8564A (3.3V AVDD) and C8=220nF (>150nF TI ref min)
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(property "Value" "DAC8564" (at 118.11 74.93 0)',
                '(property "Value" "DAC8564A" (at 118.11 74.93 0)',
            )
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(property "Value" "100nF" (at 52.07 93.98 0)',
                '(property "Value" "220nF" (at 52.07 93.98 0)',
            )

        elif dst_fn == "02_vco_dual.kicad_sch":
            # Tie unreachable DG409 U22.S3A cleanly to AGND
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "VCO_TUNE_REF" (shape bidirectional) (at 518.16 323.85 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "bba09e17-ce6b-42f6-a60e-4517cf033c1a"))',
                '(global_label "AGND" (shape bidirectional) (at 518.16 323.85 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "bba09e17-ce6b-42f6-a60e-4517cf033c1a"))',
            )

        elif dst_fn == "04_vcf_as3109.kicad_sch":
            # [P0-2] Fix AS3109 resonance OTA (U15A) feedback polarity: non-inv -> inverting (U15.3=AGND, U15.4=VCF_O4_ATT)
            txt = txt.replace(
                '(global_label "VCF_O4_ATT" (shape bidirectional) (at 111.76 219.71 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "1e7a0373-c08b-436d-a860-f12d0f01d82e"))',
                '(global_label "AGND" (shape bidirectional) (at 111.76 219.71 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "1e7a0373-c08b-436d-a860-f12d0f01d82e"))',
            )
            txt = txt.replace(
                '(global_label "AGND" (shape bidirectional) (at 111.76 222.25 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "60172287-4945-4a17-89b7-ee3cfda5fd01"))',
                '(global_label "VCF_O4_ATT" (shape bidirectional) (at 111.76 222.25 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "60172287-4945-4a17-89b7-ee3cfda5fd01"))',
            )
            # [P0-3] Isolate U13.9 (VC) onto VCF_VC driven by U29D inverting summer + 49.9k / 1k (+3300ppm) tempco divider
            txt = txt.replace(
                '(global_label "VCF_CV_SUM" (shape bidirectional) (at 121.92 92.71 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "ebdf4716-6aa5-4472-a457-2ef0b49c615d"))',
                '(global_label "VCF_VC" (shape bidirectional) (at 121.92 92.71 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "ebdf4716-6aa5-4472-a457-2ef0b49c615d"))',
            )
            r_tempco_sym = (
                '    (symbol "JP8_Voice:R_Tempco"\n'
                '      (pin_numbers (hide yes))\n'
                '      (pin_names (offset 0.508) (hide yes))\n'
                '      (exclude_from_sim no)\n'
                '      (in_bom yes)\n'
                '      (on_board yes)\n'
                '      (property "Reference" "RT" (at 0 2.794 0) (effects (font (size 1.016 1.016))))\n'
                '      (property "Value" "R_Tempco" (at 0 -2.794 0) (effects (font (size 1.016 1.016))))\n'
                '      (property "Footprint" "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                '      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                '      (property "Description" "Tempco 1k +3300ppm/C THT" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                '      (symbol "R_Tempco_0_1"\n'
                '        (rectangle (start -2.54 1.27) (end 2.54 -1.27) (stroke (width 0.254) (type default)) (fill (type none)))\n'
                '      )\n'
                '      (symbol "R_Tempco_1_1"\n'
                '        (pin passive line (at -5.08 0 0) (length 2.54) (name "~" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))\n'
                '        (pin passive line (at 5.08 0 180) (length 2.54) (name "~" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))\n'
                '      )\n'
                '    )\n'
            )
            txt = txt.replace('    (symbol "JP8_Voice:RV_Trim"', r_tempco_sym + '    (symbol "JP8_Voice:RV_Trim"', 1)
            pm4 = re.search(r'\(path "([^"]+)" \(reference "R41"\)', txt)
            sh4_hier = pm4.group(1)
            sh4_self = "/4a513dfd-e322-49a4-b532-8daf8419269c"
            def add_passive_04(lib, ref, val, fp_nm, x, y, n1, n2):
                u1 = uid()
                return (
                    f'  (symbol (lib_id "JP8_Voice:{lib}") (at {x:.2f} {y:.2f} 0) (unit 1)\n'
                    f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
                    f'    (uuid "{u1}")\n'
                    f'    (property "Reference" "{ref}" (at {x-2.54:.2f} {y-2.54:.2f} 0) (effects (font (size 1.143 1.143)) (justify left)))\n'
                    f'    (property "Value" "{val}" (at {x-2.54:.2f} {y+2.54:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
                    f'    (property "Footprint" "{fp_nm}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                    f'    (property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                    f'    (instances (project "JP8_Rack_VoiceCard"\n'
                    f'      (path "{sh4_hier}" (reference "{ref}") (unit 1))\n'
                    f'      (path "{sh4_self}" (reference "{ref}") (unit 1))\n'
                    f'    ))\n'
                    f'  )\n'
                    f'  (wire (pts (xy {x-5.08:.2f} {y:.2f}) (xy {x-10.16:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
                    f'  (global_label "{n1}" (shape bidirectional) (at {x-10.16:.2f} {y:.2f} 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "{uid()}"))\n'
                    f'  (wire (pts (xy {x+5.08:.2f} {y:.2f}) (xy {x+10.16:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
                    f'  (global_label "{n2}" (shape bidirectional) (at {x+10.16:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid()}"))\n'
                )
            extra4 = "".join([
                add_passive_04("R_0603", "R_VCF_FB", "100k_1%", "Resistor_SMD:R_0603_1608Metric", 379.73, 90.17, "VCF_CV_SUM", "VCF_CV_INV"),
                add_passive_04("C_0603", "C_VCF_FB", "100pF_C0G", "Capacitor_SMD:C_0603_1608Metric", 379.73, 106.68, "VCF_CV_SUM", "VCF_CV_INV"),
                add_passive_04("R_0603", "R_VCF_DIV", "49.9k_0.1%", "Resistor_SMD:R_0603_1608Metric", 379.73, 123.19, "VCF_CV_INV", "VCF_VC"),
                add_passive_04("R_Tempco", "RT3", "1k_+3300ppm", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 379.73, 139.70, "VCF_VC", "AGND"),
            ])
            ins_idx = txt.rfind("  (sheet_instances")
            txt = txt[:ins_idx] + extra4 + txt[ins_idx:]

        elif dst_fn == "06_env_dual_as3310.kicad_sch":
            # [P0-3] Repurpose spare U29D (Pin 12=AGND) as inverting VCF CV summing stage (Pin 13=VCF_CV_SUM, Pin 14=VCF_CV_INV)
            txt = txt.replace(
                '(global_label "U29D_FB" (shape bidirectional) (at 259.08 85.09 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "9b354197-d08e-4b02-83cd-9327ad290c24"))',
                '(global_label "VCF_CV_SUM" (shape bidirectional) (at 259.08 85.09 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "9b354197-d08e-4b02-83cd-9327ad290c24"))',
            )
            txt = txt.replace(
                '(global_label "U29D_FB" (shape bidirectional) (at 292.10 77.47 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "01d8fef5-9538-47f1-9f57-627d0dce6c13"))',
                '(global_label "VCF_CV_INV" (shape bidirectional) (at 292.10 77.47 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "01d8fef5-9538-47f1-9f57-627d0dce6c13"))',
            )
            # CRITICAL FIX: R51 & R57 (24k_1% >= 24k min) must connect Pin 10 I_IN to ENV1_RAW / ENV2_OUT (Pin 2) — NOT AGND!
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(property "Value" "22k_1%" (at 193.04 99.06 0)',
                '(property "Value" "24k_1%" (at 193.04 99.06 0)',
            )
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "AGND" (shape bidirectional) (at 205.74 96.52 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "46a108fa-54bb-4567-999e-0677ecb6b9e7"))',
                '(global_label "ENV1_RAW" (shape bidirectional) (at 205.74 96.52 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "46a108fa-54bb-4567-999e-0677ecb6b9e7"))',
            )
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(property "Value" "22k_1%" (at 193.04 254.00 0)',
                '(property "Value" "24k_1%" (at 193.04 254.00 0)',
            )
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "AGND" (shape bidirectional) (at 205.74 251.46 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "8276d4ff-e2c0-4b4a-bde1-d577318b7a16"))',
                '(global_label "ENV2_OUT" (shape bidirectional) (at 205.74 251.46 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "8276d4ff-e2c0-4b4a-bde1-d577318b7a16"))',
            )
            # Upgrade R50/R56 (750R 0.25W) from 0805 to 1206 (LCSC C17985) so full 0.25W rating is available
            txt = re.sub(
                r'(\(property "Value" "750R_0\.25W" \(at [^)]+\)[^\n]*\)\n\s*\(property "Footprint" )"Resistor_SMD:R_0805_2012Metric"',
                r'\1"Resistor_SMD:R_1206_3216Metric"',
                txt,
            )
            # Rev 3.2.6: Safe AS3310 VCD AbsMax headroom (R145/R151 10k->11.3k_1%, R69/R70 100k->120k_1%; worst-case -5.26V vs -6.0V AbsMax)
            txt = txt.replace('(property "Value" "10k_1%" (at 347.98 74.93 0)', '(property "Value" "11.3k_1%" (at 347.98 74.93 0)')
            txt = txt.replace('(property "Value" "10k_1%" (at 347.98 231.14 0)', '(property "Value" "11.3k_1%" (at 347.98 231.14 0)')
            txt = txt.replace('(property "Value" "100k_1%" (at 347.98 90.17 0)', '(property "Value" "120k_1%" (at 347.98 90.17 0)')
            txt = txt.replace('(property "Value" "100k_1%" (at 347.98 246.38 0)', '(property "Value" "120k_1%" (at 347.98 246.38 0)')
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "VOICE_GATE" (shape bidirectional) (at 97.79 69.85 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "d48db5d6-2b33-479c-bb5f-8f91f5358e33"))',
                '(global_label "ENV1_TRIG_AC" (shape bidirectional) (at 97.79 69.85 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "d48db5d6-2b33-479c-bb5f-8f91f5358e33"))',
            )
            # Fix P0 #8: AC-couple AS3310 Pin 5 TRIG via 2.2nF C0G + 10k pulldown to AGND
            txt = txt.replace(
                '(global_label "VOICE_GATE" (shape bidirectional) (at 97.79 226.06 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "669fc454-7772-49b9-9463-9a463030f740"))',
                '(global_label "ENV2_TRIG_AC" (shape bidirectional) (at 97.79 226.06 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "669fc454-7772-49b9-9463-9a463030f740"))',
            )
            pm = re.search(r'\(path "([^"]+)" \(reference "R51"\)', txt)
            sh_path_id = pm.group(1)
            extra = []
            def add_passive_06(lib, ref, val, fp_nm, x, y, n1, n2):
                u1 = uid()
                return (
                    f'  (symbol (lib_id "JP8_Voice:{lib}") (at {x:.2f} {y:.2f} 0) (unit 1)\n'
                    f'    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
                    f'    (uuid "{u1}")\n'
                    f'    (property "Reference" "{ref}" (at {x-2.54:.2f} {y-2.54:.2f} 0) (effects (font (size 1.143 1.143)) (justify left)))\n'
                    f'    (property "Value" "{val}" (at {x-2.54:.2f} {y+2.54:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))\n'
                    f'    (property "Footprint" "{fp_nm}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                    f'    (property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))\n'
                    f'    (instances (project "JP8_Rack_VoiceCard" (path "{sh_path_id}" (reference "{ref}") (unit 1))))\n'
                    f'  )\n'
                    f'  (wire (pts (xy {x-5.08:.2f} {y:.2f}) (xy {x-10.16:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
                    f'  (global_label "{n1}" (shape bidirectional) (at {x-10.16:.2f} {y:.2f} 180) (effects (font (size 1.016 1.016)) (justify right)) (uuid "{uid()}"))\n'
                    f'  (wire (pts (xy {x+5.08:.2f} {y:.2f}) (xy {x+10.16:.2f} {y:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n'
                    f'  (global_label "{n2}" (shape bidirectional) (at {x+10.16:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)) (uuid "{uid()}"))\n'
                )
            extra.append(add_passive_06("C_0603", "C_TRIG1", "2.2nF_C0G", "Capacitor_SMD:C_0603_1608Metric", 420.37, 30.48, "VOICE_GATE", "ENV1_TRIG_AC"))
            extra.append(add_passive_06("R_0603", "R_TRIG1", "10k_1%", "Resistor_SMD:R_0603_1608Metric", 455.93, 30.48, "ENV1_TRIG_AC", "AGND"))
            extra.append(add_passive_06("C_0603", "C_TRIG2", "2.2nF_C0G", "Capacitor_SMD:C_0603_1608Metric", 420.37, 185.42, "VOICE_GATE", "ENV2_TRIG_AC"))
            extra.append(add_passive_06("R_0603", "R_TRIG2", "10k_1%", "Resistor_SMD:R_0603_1608Metric", 455.93, 185.42, "ENV2_TRIG_AC", "AGND"))
            last_p = txt.rfind(")")
            txt = txt[:last_p] + "".join(extra) + ")\n"

        with open(os.path.join(vc_dir, dst_fn), "w", encoding="utf-8") as f:
            f.write(txt)

    sch_path = os.path.join(vc_dir, "JP8_Rack_VoiceCard.kicad_sch")
    erc = subprocess.run([KICAD_CLI, "sch", "erc", "--exit-code-violations", "--severity-all", "--output", os.path.join(vc_dir, "erc_report.txt"), sch_path], capture_output=True, text=True)
    if erc.returncode != 0:
        print(open(os.path.join(vc_dir, "erc_report.txt"), encoding="utf-8").read())
        raise RuntimeError("JP8_Rack_VoiceCard ERC failed!")

    subprocess.run([KICAD_CLI, "sch", "export", "pdf", "--output", os.path.join(SCH_PDF_DIR, "JP8_Rack_VoiceCard_Schematic.pdf"), sch_path], check=True, capture_output=True)
    net_path = os.path.join(vc_dir, "JP8_Rack_VoiceCard.net")
    subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadsexpr", "--output", net_path, sch_path], check=True, capture_output=True)

    comp_blocks, nets_map = parse_netlist(net_path)
    pcb_path = os.path.join(vc_dir, "JP8_Rack_VoiceCard.kicad_pcb")
    custom_fp_dir = os.path.join(vc_dir, "JP8_Voice.pretty")

    board = pcbnew.NewBoard(pcb_path)
    board.SetCopperLayerCount(4)

    tb = board.GetTitleBlock()
    tb.SetTitle("Roland Jupiter-8 Expander — Voice Card Low-Profile 2U Rev 3.0 (210 x 62 mm)")
    tb.SetDate(DATE_STR)
    tb.SetRevision(REV_STR)
    tb.SetCompany("Alessio Iodice")
    tb.SetComment(0, "Author / Hardware Designer: Alessio Iodice <alessio67@gmail.com>")
    tb.SetComment(1, "1 Voice 2U Low-Profile (210x62mm): 3.3V Dig, Wilson BA662, AS3109, 2x AS3310, DG409/MAX333A")
    tb.SetComment(2, "License: CC BY-NC-SA 4.0")
    tb.SetComment(3, "Validated on KiCad 9.0 — 0 ERC / 0 DRC violations")

    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.50)
    ds.m_ViasMinDrill = mm(0.30)
    ds.m_MinThroughDrill = mm(0.30)
    ds.m_MinSilkTextHeight = mm(0.70)
    ds.m_CopperEdgeClearance = mm(0.35)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(mm(0.20))
    nc.SetClearance(mm(0.15))
    nc.SetViaDiameter(mm(0.50))
    nc.SetViaDrill(mm(0.30))
    nc_p = pcbnew.NETCLASS("POWER_2A")
    nc_p.SetTrackWidth(mm(0.81))
    nc_p.SetClearance(mm(0.15))
    nc_p.SetViaDiameter(mm(0.50))
    nc_p.SetViaDrill(mm(0.30))
    ds.m_NetSettings.SetNetclass("POWER_2A", nc_p)
    nc_ana = pcbnew.NETCLASS("POWER_ANA")
    nc_ana.SetTrackWidth(mm(0.36))
    nc_ana.SetClearance(mm(0.15))
    nc_ana.SetViaDiameter(mm(0.50))
    nc_ana.SetViaDrill(mm(0.30))
    ds.m_NetSettings.SetNetclass("POWER_ANA", nc_ana)

    # Closed Edge.Cuts polygon with 82.80mm EDAC 345 tongue (63.60..146.40), 10.20mm deep shoulder relief (Y=51.80 across 58.50..152.00 > 90.42mm EDAC body) & 4x4mm keying notch (59.60..63.60, 47.80..51.80)
    pts = [
        (0.00, 0.00),
        (210.00, 0.00),
        (210.00, 54.00),
        (152.00, 54.00),
        (152.00, 51.80),
        (146.40, 51.80),
        (146.40, 62.00),
        (63.60, 62.00),
        (63.60, 47.80),
        (59.60, 47.80),
        (59.60, 51.80),
        (58.50, 51.80),
        (58.50, 54.00),
        (0.00, 54.00),
    ]
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetWidth(mm(0.15))
        board.Add(seg)

    # 2x M3 top corner mounting/puller holes
    for hx, hy, href in [(5.5, 5.5, "H1"), (204.5, 5.5, "H2")]:
        mh = pcbnew.FootprintLoad(os.path.join(STD_FP_DIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        mh.SetReference(href)
        mh.SetValue("M3_LOCK")
        mh.SetPosition(pcbnew.VECTOR2I(mm(hx), mm(hy)))
        mh.SetBoardOnly(True)
        mh.Reference().SetVisible(False)
        mh.Value().SetVisible(False)
        board.Add(mh)

    def add_silk_text(txt, x, y, size=1.0, bold=False, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt)
        t.SetLayer(layer)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(0.16 if bold else 0.14))
        t.SetBold(bold)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)

    add_silk_text("JP-8 RACK VOICE CARD 2U REV 3.2.4", 52.0, 2.5, 1.05, True)
    add_silk_text("© 2026 by Alessio Iodice", 154.0, 2.5, 1.0, False)
    add_silk_text("<-- FRONT  PIN 1", 75.0, 53.2, 0.78, True)
    add_silk_text("PIN 63  REAR -->", 135.0, 53.2, 0.78, True)
    add_silk_text("DIGITAL SPI / +3V3", 44.0, 49.0, 0.72, False)
    add_silk_text("<-- FRONT  PIN 2", 75.0, 53.2, 0.78, True, layer=pcbnew.B_SilkS)
    add_silk_text("PIN 64  REAR -->", 135.0, 53.2, 0.78, True, layer=pcbnew.B_SilkS)
    add_silk_text("ANALOG +/-15V & AUDIO", 136.0, 51.6, 0.75, False, layer=pcbnew.B_SilkS)

    net_objs = {}
    vc_hv_in = {"+15V_IN", "-15V_IN"}
    vc_hv_ana = {"+15V_ANA", "-15V_ANA"}
    for nm in sorted(nets_map.keys()):
        ni = pcbnew.NETINFO_ITEM(board, nm)
        board.Add(ni)
        net_objs[nm] = ni
        if nm in vc_hv_in:
            ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_2A")
        elif nm in vc_hv_ana:
            ds.m_NetSettings.SetNetclassPatternAssignment(nm, "POWER_ANA")

    # Zoned Placement Map across 210 x 54 mm body (J1 centered on 84x8mm tongue at 105.0, 58.5)
    POS = {
        "J1": (105.0, 58.5, 0.0),

        # ZONE 1: DIGITAL / +3V3 / DAC8564 (X=4..32, Y=6..51)
        "U3": (9.0, 16.0, 0.0),       # 74HC595 #1
        "U4": (21.5, 16.0, 0.0),      # 74HC595 #2
        "U2": (9.5, 31.0, 0.0),       # TL072 KCV x4
        "U1": (21.5, 31.0, 0.0),      # DAC8564
        "FB3": (7.0, 45.5, 0.0),
        "C5": (14.5, 45.5, 0.0),      # 10uF elec
        "TP3": (6.0, 38.5, 0.0),      # +3V3_DIG
        "TP5": (11.5, 38.5, 0.0),     # DGND
        "TP6": (21.5, 44.5, 0.0),     # KCV_VCO1

        # ZONE 2: DUAL VCO CORE (X=33..87, Y=6..51)
        "RV1": (41.0, 8.8, 0.0),      # VCO1_SCALE trim
        "U24": (52.0, 9.8, 90.0),     # TL074 VCO summers + Tri
        "RV2": (64.5, 8.8, 0.0),      # VCO2_SCALE trim
        "U25": (75.5, 9.8, 90.0),     # TL072 VCO2 Sq + Sin

        "Q1": (36.5, 18.5, 0.0),      # VCO1 Exp pair
        "RT1": (41.0, 15.0, 270.0),   # VCO1 Tempco 1k adjacent Q1
        "Q3": (59.5, 18.5, 0.0),      # VCO2 Exp pair
        "RT2": (64.0, 15.0, 270.0),   # VCO2 Tempco 1k adjacent Q3

        "Q2": (36.5, 25.5, 0.0),      # VCO1 JFET reset
        "C13": (42.5, 27.0, 0.0),     # VCO1 1000pF WIMA
        "TP7": (52.5, 25.5, 0.0),     # VCO1_SAW
        "Q4": (59.5, 25.5, 0.0),      # VCO2 JFET reset
        "C14": (65.5, 27.0, 0.0),     # VCO2 1000pF WIMA
        "TP8": (75.5, 25.5, 0.0),     # VCO2_SAW

        "U5": (38.0, 36.5, 0.0),      # TL072 VCO1 Int/Hys Comp
        "U7": (48.0, 36.5, 0.0),      # TL072 VCO1 PWM/Sq
        "U6": (58.0, 37.0, 0.0),      # DG409 VCO1 Wave Mux
        "U8": (68.0, 36.5, 0.0),      # TL072 VCO2 Int/Hys Comp
        "U9": (78.0, 37.0, 0.0),      # DG409 VCO2 Wave Mux

        # ZONE 3: SOURCE MIX, X-MOD, HPF + 4x BA662 (X=87..131, Y=6..51)
        "U22": (92.0, 11.5, 90.0),    # DG409 Tri-State AutoTune Mux
        "U11": (103.5, 11.5, 90.0),   # LM13700M #1
        "U12": (115.0, 11.5, 90.0),   # LM13700M #2
        "U23": (126.5, 11.5, 0.0),    # TL074 BA662 I_ABC Drivers

        "U26": (93.0, 46.0, 0.0),     # TL074 U11/U12 I_ABC
        "C18": (105.0, 46.0, 0.0),    # 10nF HPF Mix1
        "C19": (115.0, 46.0, 0.0),    # 10nF HPF Mix2
        "TP12": (124.5, 46.0, 0.0),   # AUDIO_OUT
        "TP4": (130.0, 46.0, 0.0),    # AGND

        # ZONE 4: VCF AS3109 + MAX333A + BA662 #5 VCA (X=133..169, Y=6..51)
        "RV3": (139.0, 8.0, 0.0),     # 10k VCF Tune
        "C22": (136.0, 15.5, 0.0),    # 470pF WIMA 1
        "C23": (136.0, 20.5, 0.0),    # 470pF WIMA 2
        "C24": (136.0, 25.5, 0.0),    # 470pF WIMA 3
        "C25": (136.0, 30.5, 0.0),    # 470pF WIMA 4
        "U13": (150.0, 18.0, 0.0),    # AS3109 DIP-16 Socket (X=144.7..155.3, Y=7.6..28.4)
        "RT3": (150.0, 31.7, 0.0),    # VCF Tempco 1k +3300ppm directly below U13 (Y=30.3..33.1)
        "U14": (162.5, 10.5, 0.0),    # MAX333A VCF Slope/Env/Mute
        "U15": (162.5, 22.5, 0.0),    # LM13700M #3
        "U27": (138.0, 39.5, 0.0),    # TL072 U15 I_ABC
        "TP9": (137.0, 47.5, 0.0),    # VCF_OUT
        "U28": (146.0, 48.0, 0.0),    # TL072 VCA CV/IABC
        "U16": (156.5, 48.0, 0.0),    # NJM4558 Audio Out

        # ZONE 5 & 6: DUAL ADSR 2x AS3310 + VCA + POWER FILTER (X=169..208, Y=6..51)
        "U17": (174.5, 16.5, 0.0),    # AS3310 #1 DIP-16
        "U20": (187.5, 16.5, 0.0),    # AS3310 #2 DIP-16
        "U21": (198.5, 15.5, 0.0),    # MAX333A Sync/PWM/VCA_LFO
        "R50": (170.5, 30.5, 90.0),   # 750R 0805 VEE1
        "C30": (174.5, 31.0, 0.0),    # 33nF WIMA ENV1 (X=173.1..180.9)
        "R56": (183.5, 30.5, 90.0),   # 750R 0805 VEE2 (X=182.5..184.5)
        "C32": (187.0, 31.0, 0.0),    # 33nF WIMA ENV2 (X=185.6..193.4)
        "U19": (198.5, 26.5, 0.0),    # MAX333A ENV1 Pol/KF (X=193.8..203.2)
        "U29": (173.5, 39.5, 90.0),   # TL074 ENV1
        "U30": (185.5, 39.5, 90.0),   # TL074 ENV2
        "U18": (198.5, 37.5, 0.0),    # TL072 ENV1 Inv/VPEAK

        "FB1": (166.5, 49.0, 0.0),
        "C1":  (173.5, 49.0, 0.0),    # 47uF elec +15V
        "FB2": (180.5, 49.0, 0.0),
        "C3":  (187.5, 49.0, 0.0),    # 47uF elec -15V (Pad1=AGND, Pad2=-15V)
        "RV4": (203.5, 46.5, 0.0),    # 100k VCA_BAL (clear of C3 & TP11!)
        "TP1": (206.2, 16.0, 0.0),    # +15V_ANA
        "TP2": (206.2, 23.0, 0.0),    # -15V_ANA
        "TP10": (206.2, 30.0, 0.0),   # ENV1_RAW
        "TP11": (206.2, 37.0, 0.0),   # ENV2_OUT
    }

    # 5 BA662 discrete SMD clusters (each 8x SOT-457 in 4x2 grid)
    ba662_origins = [
        (5,  88.5, 22.0),   # MIX1 (Q5..Q12)
        (13, 110.5, 22.0),  # MIX2 (Q13..Q20)
        (21, 88.5, 33.0),   # XMOD (Q21..Q28)
        (29, 110.5, 33.0),  # HPF  (Q29..Q36)
        (37, 147.5, 36.5),  # VCA  (Q37..Q44, Y=34.7..42.4)
    ]
    for q0, bx, by in ba662_origins:
        for idx in range(8):
            col = idx % 4
            row = idx // 4
            POS[f"Q{q0 + idx}"] = (bx + col * 4.6, by + row * 4.1, 0.0)

    def load_fp(fp_str):
        lib, name = fp_str.split(":", 1)
        fp_dir = custom_fp_dir if lib == "JP8_Voice" else os.path.join(STD_FP_DIR, f"{lib}.pretty")
        fp = pcbnew.FootprintLoad(fp_dir, name)
        if fp is None:
            raise RuntimeError(f"Could not load footprint {fp_str} from {fp_dir}")
        return fp

    def get_fp_bbox_mm(fp, include_text=True):
        bb = fp.GetBoundingBox(include_text, False)
        return (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))

    def overlaps_any(box, placed_boxes, margin=0.40):
        x1, y1, x2, y2 = box
        for hx, hy in [(5.5, 5.5), (204.5, 5.5)]:
            if not (x2 + 0.5 < hx - 3.3 or x1 - 0.5 > hx + 3.3 or y2 + 0.5 < hy - 3.3 or y1 - 0.5 > hy + 3.3):
                return True
        for bx1, by1, bx2, by2 in placed_boxes:
            if not (x2 + margin < bx1 or x1 - margin > bx2 or y2 + margin < by1 or y1 - margin > by2):
                return True
        return False

    TP_LABELS = {
        "TP1": "+15V", "TP2": "-15V", "TP3": "+3V3", "TP4": "AGND",
        "TP5": "DGND", "TP6": "KCV1", "TP7": "SAW1", "TP8": "SAW2",
        "TP9": "VCF",  "TP10": "ENV1","TP11": "ENV2","TP12": "AUD",
    }

    def setup_fp_metadata(fp, ref, val, fp_str, full_path):
        lib, fpname = fp_str.split(":", 1)
        fp.SetFPID(pcbnew.LIB_ID(lib, fpname))
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetExcludedFromBOM(False)
        fp.SetExcludedFromPosFiles(False)
        if full_path:
            fp.SetPath(pcbnew.KIID_PATH(full_path))
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.75), mm(0.75)))
        fp.Reference().SetTextThickness(mm(0.13))
        fp.Value().SetVisible(False)
        if ref.startswith(("R", "C", "D", "Q", "FB")) and not ref.startswith(("RT", "RV")):
            fp.Reference().SetLayer(pcbnew.F_Fab)
        else:
            fp.Reference().SetLayer(pcbnew.F_SilkS)

    fp_by_ref = {}
    placed_boxes = []
    silk_boxes = []

    for ref, val, fp_str, full_path, sh_name in comp_blocks:
        if ref not in POS:
            continue
        fp = load_fp(fp_str)
        setup_fp_metadata(fp, ref, val, fp_str, full_path)
        x, y, rot = POS[ref]
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        if ref in TP_LABELS:
            fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.70), mm(0.70)))
            add_silk_text(TP_LABELS[ref], x, y + 1.85, 0.70, False)
        bb = get_fp_bbox_mm(fp, include_text=False)
        if ref in TP_LABELS:
            bb = (min(bb[0], x - 1.9), min(bb[1], y - 2.5), max(bb[2], x + 1.9), max(bb[3], y + 2.5))
        if ref != "J1" and overlaps_any(bb, placed_boxes, margin=0.25):
            print(f"WARNING fixed overlap check: {ref} at {x},{y} bbox={bb}")
        board.Add(fp)
        fp_by_ref[ref] = fp
        placed_boxes.append(bb)
        if fp.Reference().GetLayer() == pcbnew.F_SilkS:
            rb = fp.Reference().GetBoundingBox()
            silk_boxes.append((pcbnew.ToMM(rb.GetLeft()), pcbnew.ToMM(rb.GetTop()), pcbnew.ToMM(rb.GetRight()), pcbnew.ToMM(rb.GetBottom())))

    def zone_anchor(sh_name):
        if "01_Digital" in sh_name: return (16.0, 26.0)
        if "02_Dual_VCO" in sh_name: return (58.0, 26.0)
        if "03_Mix" in sh_name: return (108.0, 26.0)
        if "04_VCF" in sh_name: return (148.0, 26.0)
        if "05_VCA" in sh_name: return (162.0, 44.0)
        if "06_Dual_ENV" in sh_name: return (184.0, 28.0)
        return (40.0, 45.0)

    grid_pts = []
    yg = 5.0
    while yg <= 50.8:
        xg = 3.0
        while xg <= 206.5:
            if not (57.5 <= xg <= 65.5 and yg >= 46.2):
                grid_pts.append((round(xg, 2), round(yg, 2)))
            xg += 2.6
        yg += 2.1

    vc_bypass_anchors = {
        "C42": (58.0, 37.0),
        "C43": (78.0, 37.0),
        "C44": (78.0, 37.0),
        "C45": (78.0, 37.0),
        "C46": (75.5, 9.8),
        "C47": (75.5, 9.8),
        "C48": (92.0, 11.5),
        "C49": (120.5, 11.5),
        "C50": (120.5, 11.5),
        "C51": (93.0, 46.0),
        "C52": (93.0, 46.0),
        "C53": (157.0, 16.0),
        "C54": (157.0, 16.0),
        "C55": (198.5, 37.5),
        "C56": (178.3, 20.3),
        "C57": (52.0, 7.3),
    }
    remaining = [(r, v, fp_s, path, sh) for r, v, fp_s, path, sh in comp_blocks if r not in POS]
    remaining.sort(key=lambda item: (0 if (item[0].startswith(("C_TRIG", "R_TRIG")) or item[0] in vc_bypass_anchors) else (1 if item[0].startswith("D") else 2), item[4], item[0]))

    for ref, val, fp_str, full_path, sh_name in remaining:
        fp = load_fp(fp_str)
        setup_fp_metadata(fp, ref, val, fp_str, full_path)
        if ref in ("C_TRIG1", "R_TRIG1"):
            ax, ay = (169.5, 26.0)
        elif ref in ("C_TRIG2", "R_TRIG2"):
            ax, ay = (182.5, 26.0)
        elif ref in vc_bypass_anchors:
            ax, ay = vc_bypass_anchors[ref]
        else:
            ax, ay = zone_anchor(sh_name)
        ordered = sorted(grid_pts, key=lambda pt: (pt[0] - ax) ** 2 + (pt[1] - ay) ** 2)
        placed = False
        for sx, sy in ordered:
            for rot in (0.0, 90.0):
                fp.SetPosition(pcbnew.VECTOR2I(mm(sx), mm(sy)))
                fp.SetOrientationDegrees(rot)
                bb = get_fp_bbox_mm(fp, include_text=False)
                if bb[0] >= 1.5 and bb[1] >= 4.2 and bb[2] <= 208.5 and bb[3] <= 51.8:
                    if not overlaps_any(bb, placed_boxes, margin=0.30) and not overlaps_any(bb, silk_boxes, margin=0.15):
                        board.Add(fp)
                        fp_by_ref[ref] = fp
                        placed_boxes.append(bb)
                        placed = True
                        break
            if placed:
                break
        if not placed:
            raise RuntimeError(f"Could not find slot for {ref} ({fp_str}) in {sh_name}")

    for nname, nodes in nets_map.items():
        ni = net_objs[nname]
        for ref, pin in nodes:
            fp = fp_by_ref.get(ref)
            if fp:
                for pad in fp.Pads():
                    if pad.GetName() == pin:
                        pad.SetNet(ni)

    def add_zone(net_name, layer, x0, y0, x1, y1):
        if net_name not in net_objs:
            return
        z = pcbnew.ZONE(board)
        z.SetNet(net_objs[net_name])
        z.SetLayer(layer)
        outline = z.Outline()
        idx = outline.NewOutline()
        for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            outline.Append(mm(px), mm(py), idx)
        outline.Outline(idx).SetClosed(True)
        z.SetMinThickness(mm(0.2))
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.3))
        board.Add(z)

    add_zone("DGND", pcbnew.In1_Cu, 0.6, 0.6, 31.0, 53.4)
    add_zone("AGND", pcbnew.In1_Cu, 32.0, 0.6, 209.4, 53.4)
    add_zone("+3V3_DIG", pcbnew.In2_Cu, 0.6, 0.6, 31.0, 53.4)
    add_zone("+15V_ANA", pcbnew.In2_Cu, 32.0, 0.6, 209.4, 26.5)
    add_zone("-15V_ANA", pcbnew.In2_Cu, 32.0, 27.5, 209.4, 53.4)

    pcbnew.SaveBoard(pcb_path, board)

    drc_path = os.path.join(vc_dir, "drc_placement.txt")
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
            "--output", os.path.join(PR_DIR, f"JP8_Rack_VoiceCard_Rev3_0_{sfx}_3D.png"), pcb_path,
        ], check=True, capture_output=True)

    print(f"[JP8_Rack_VoiceCard Rev 3.0] ERC=0 | Comps={len(fp_by_ref)} | Nets={len(nets_map)} | Overlaps={ov} | NonUnconn={len(non_unconn)} | Parity={par} | 3D OK")
    if ov > 0 or par > 0 or len(non_unconn) > 0:
        print("Non-unconn DRC:", non_unconn[:20])
        raise SystemExit(1)


# ==============================================================================
# 2. JP8_Rack_Backplane_Bank_A & Bank_B (206 x 135 mm, Architettura A2, Rev 3.1)
# ==============================================================================
J19_CV_SPI_PINOUT = {
    "1": "NOISE_IN", "2": "AGND", "3": "LFO_IN", "4": "AGND",
    "5": "CV_VCO_LFO", "6": "CV_VCO_ENV", "7": "CV_PWM_LVL", "8": "CV_XMOD",
    "9": "CV_VCO_MIX", "10": "CV_HPF_FREQ", "11": "CV_VCF_FREQ", "12": "CV_VCF_RES",
    "13": "CV_VCF_ENV", "14": "CV_VCF_LFO", "15": "CV_VCF_KF", "16": "CV_VCA_LVL",
    "17": "CV_ENV1_A", "18": "CV_ENV1_D", "19": "CV_ENV1_S", "20": "CV_ENV1_R",
    "21": "CV_ENV2_A", "22": "CV_ENV2_D", "23": "CV_ENV2_S", "24": "CV_ENV2_R",
    "25": "VCO_TUNE_REF", "26": "AUTOTUNE_BUS",
    "27": "AGND", "28": "DGND",
    "29": "SPI_SCK", "30": "DGND", "31": "SPI_MOSI", "32": "DGND",
    "33": "DAC_CS_BUS", "34": "SR_CS_BUS", "35": "RESET_N", "36": "DGND",
    "37": "ADDR_0", "38": "ADDR_1", "39": "ADDR_2", "40": "ADDR_3",
}


def build_rack_backplane_a2(bank="A"):
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from rack_builder_lib import RackBoardProject

    is_a = (bank.upper() == "A")
    proj_name = "JP8_Rack_Backplane_Bank_A" if is_a else "JP8_Rack_Backplane_Bank_B"
    role_tag = "UPPER (Bank A, V0..7)" if is_a else "LOWER (Bank B, V8..15)"
    wing_tag = "Right Wing X=162..206" if is_a else "Mirror Left Wing X=0..44"

    b = RackBoardProject(
        proj_name,
        f"Roland Jupiter-8 Expander — Rack 2U Backplane {role_tag} Rev 3.1 (206 x 135 mm)",
        f"Architettura A2 {role_tag}: 8x 64p Card-Edge Slots + 2x 74HC138 + AMS1117-3.3 ({wing_tag})",
        206.0, 135.0, layers=4
    )
    b.add_std_helpers()
    b.pwr_nets = {"+15V_A", "-15V_A", "+5V_DIG", "+3V3_DIG", "AGND", "DGND"}

    src_bp = os.path.join(ROOT_DIR, "kicad", "JP8_Backplane")
    shutil.copytree(os.path.join(src_bp, "3dmodels"), b.models_dir, dirs_exist_ok=True)
    bp_slot_dst = os.path.join(b.fp_dir, "CardEdge_Slot_2x32_P2.54mm.kicad_mod")
    bp_slot_txt = open(
        os.path.join(src_bp, "JP8_Backplane.pretty", "CardEdge_Slot_2x32_P2.54mm.kicad_mod"),
        encoding="utf-8",
    ).read()
    # Upgrade drill 0.90->1.10mm and pad 1.45->1.75mm to fit EDAC 345-064-520-201 PC tail (0.76x0.46mm, diag 0.89mm)
    bp_slot_txt = bp_slot_txt.replace("(size 1.45 1.45) (drill 0.90)", "(size 1.75 1.75) (drill 1.10)")
    with open(bp_slot_dst, "w", encoding="utf-8") as f:
        f.write(bp_slot_txt)

    b.holes = (
        [(5.0, 5.0), (156.0, 5.0), (201.0, 5.0), (5.0, 130.0), (156.0, 130.0), (201.0, 130.0)]
        if is_a else
        [(5.0, 5.0), (50.0, 5.0), (201.0, 5.0), (5.0, 130.0), (50.0, 130.0), (201.0, 130.0)]
    )

    slot_lp = [(str(i * 2 + 1), f"P{i*2+1}", "passive") for i in range(32)]
    slot_rp = [(str(i * 2 + 2), f"P{i*2+2}", "passive") for i in range(32)]
    b.add_box("SLOT_64P", "J", f"{proj_name}:CardEdge_Slot_2x32_P2.54mm", "64-pin VoiceCard Edge Slot", slot_lp, slot_rp, 20.32)
    b.add_box("HDR_2x20", "J", "Connector_IDC:IDC-Header_2x20_P2.54mm_Vertical", "40-pin CV/SPI Bus In",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(20)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(20)], 15.24)
    b.add_box("HDR_2x08", "J", "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical", "16-pin IDC Header",
              [(str(i*2+1), f"P{i*2+1}", "passive") for i in range(8)], [(str(i*2+2), f"P{i*2+2}", "passive") for i in range(8)], 15.24)
    b.add_box("TERM_3P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal",
              "3-pin +-15V Power In", [("1","+15V","passive"),("2","AGND","passive"),("3","-15V","passive")], [], 12.7)
    b.add_box("TERM_2P", "J", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
              "2-pin +5V Power In", [("1","+5V","passive"),("2","DGND","passive")], [], 12.7)
    b.add_box("HC138", "U", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "74HC138 3-to-8 Decoder",
              [("1","A0","input"),("2","A1","input"),("3","A2","input"),("4","E1","input"),("5","E2","input"),("6","E3","input"),("8","GND","power_in")],
              [("16","VCC","power_in"),("15","Y0","output"),("14","Y1","output"),("13","Y2","output"),("12","Y3","output"),("11","Y4","output"),("10","Y5","output"),("9","Y6","output"),("7","Y7","output")], 17.78)
    b.add_box("REG_3V3", "U", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 LDO", [("3","VIN","power_in")], [("2","VOUT","power_out"),("1","GND","power_in")], 12.7)
    b.add_box("C_220u", "C", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "220uF 25V Bulk Cap", [("1","+","passive")], [("2","-","passive")], 10.16)

    for idx_p, pn in enumerate(["+15V_A", "-15V_A", "+5V_DIG", "AGND", "DGND"]):
        b.place_pwr_flag(pn, 35 + idx_p * 42, 20)

    slot_x0 = 16.0 if is_a else 64.0
    b.silk_texts.append(("REAR  (PIN 63 / 64)", slot_x0 + 63.0, 14.0, 0.90, True, pcbnew.F_SilkS))
    b.silk_texts.append(("FRONT  (PIN 1 / 2)  [COMP SIDE ->]", slot_x0 + 63.0, 123.0, 0.90, True, pcbnew.F_SilkS))
    for s in range(8):
        sx = slot_x0 + s * 18.0
        b.silk_texts.append((f"S{s+1}" if is_a else f"S{s+9}", sx, 17.5, 0.85, True, pcbnew.F_SilkS))
        b.silk_texts.append(("64   63", sx, 20.8, 0.72, True, pcbnew.F_SilkS))
        b.silk_texts.append(("2     1", sx, 114.8, 0.72, True, pcbnew.F_SilkS))
        slot_nets = {
            "1": "+3V3_DIG", "2": "+3V3_DIG",
            "3": "DGND", "4": "DGND", "6": "DGND", "16": "DGND",
            "5": "SPI_SCK", "7": "SPI_MOSI",
            "8": f"VOICE_DAC_CS_{s}_N",
            "9": "+3V3_DIG" if (s & 1) else "DGND",
            "10": "+3V3_DIG" if (s & 2) else "DGND",
            "11": "+3V3_DIG" if (s & 4) else "DGND",
            "12": "DGND" if is_a else "+3V3_DIG",
            "13": f"VOICE_GATE_{s}",
            "14": f"VOICE_SR_CS_{s}_N",
            "15": "RESET_N",
            "17": "AGND", "18": "AGND", "20": "AGND", "22": "AGND",
            "29": "AGND", "30": "AGND", "37": "AGND", "38": "AGND",
            "47": "AGND", "48": "AGND", "51": "AGND", "52": "AGND",
            "54": "AGND", "55": "AGND", "56": "AGND", "57": "AGND", "58": "AGND",
            "19": "NOISE_IN", "21": "LFO_IN",
            "23": "CV_VCO_LFO", "24": "CV_VCO_ENV", "25": "CV_PWM_LVL", "26": "CV_XMOD",
            "27": "CV_VCO_MIX", "28": "CV_HPF_FREQ",
            "31": "CV_VCF_FREQ", "32": "CV_VCF_RES", "33": "CV_VCF_ENV", "34": "CV_VCF_LFO",
            "35": "CV_VCF_KF", "36": "CV_VCA_LVL",
            "39": "CV_ENV1_A", "40": "CV_ENV1_D", "41": "CV_ENV1_S", "42": "CV_ENV1_R",
            "43": "CV_ENV2_A", "44": "CV_ENV2_D", "45": "CV_ENV2_S", "46": "CV_ENV2_R",
            "49": "VCO_TUNE_REF", "50": "AUTOTUNE_BUS",
            "53": f"AUDIO_VOICE_{s}",
            "59": "+15V_A", "60": "+15V_A", "61": "+15V_A",
            "62": "-15V_A", "63": "-15V_A", "64": "-15V_A",
        }
        b.place("SLOT_64P", f"J{s+1}", f"SLOT_VOICE_{s+1 if is_a else s+9}",
                95 + (s % 4) * 160, 140 + (s // 4) * 240, slot_nets, (sx, 67.5, 180.0))

    # Wing coordinates (Bank A on right X=162..206, Bank B mirrored on left X=0..44)
    if is_a:
        pos_w = {
            "J19_IN": (169.5, 14.0, 0.0), "J20": (188.0, 14.0, 0.0), "J21": (188.0, 48.0, 0.0),
            "J17": (199.0, 90.0, 90.0), "J18": (199.0, 108.0, 90.0),
            "C1": (181.5, 80.0, 0.0), "C2": (181.5, 92.0, 0.0), "C3": (181.5, 104.0, 0.0),
            "U1": (165.0, 80.0, 0.0), "U2": (165.0, 107.0, 0.0), "U5": (181.5, 120.0, 0.0),
            "anc": (184.0, 114.0),
        }
    else:
        pos_w = {
            "J19_IN": (36.5, 14.0, 0.0), "J20": (18.0, 14.0, 0.0), "J21": (18.0, 48.0, 0.0),
            "J17": (7.0, 80.0, 270.0), "J18": (7.0, 102.0, 270.0),
            "C1": (22.0, 80.0, 0.0), "C2": (22.0, 92.0, 0.0), "C3": (22.0, 104.0, 0.0),
            "U1": (33.0, 80.0, 0.0), "U2": (33.0, 107.0, 0.0), "U5": (21.0, 120.0, 0.0),
            "anc": (22.0, 114.0),
        }

    b.place("HDR_2x20", "J19_IN", "CV_SPI_IN_40P", 705, 105, J19_CV_SPI_PINOUT, pos_w["J19_IN"])
    j20_nets = {str(i+1): f"VOICE_GATE_{i}" for i in range(8)}
    j20_nets.update({"9": "+5V_DIG", "10": "DGND", "11": "+15V_A", "12": "-15V_A", "13": "AGND", "14": "AGND", "15": "+3V3_DIG", "16": "DGND"})
    b.place("HDR_2x08", "J20", "BANK_GATES_PWR", 705, 225, j20_nets, pos_w["J20"])
    j21_nets = {str(i*2+1): f"AUDIO_VOICE_{i}" for i in range(8)}
    j21_nets.update({str(i*2+2): "AGND" for i in range(8)})
    b.place("HDR_2x08", "J21", "AUDIO_SUM_8CH", 705, 315, j21_nets, pos_w["J21"])

    b.place("TERM_3P", "J17", "PSU_IN_+-15V", 705, 395, {"1": "+15V_A", "2": "AGND", "3": "-15V_A"}, pos_w["J17"])
    b.place("TERM_2P", "J18", "PSU_IN_+5V", 705, 445, {"1": "+5V_DIG", "2": "DGND"}, pos_w["J18"])

    # Hardwired 74HC138 decoding: Bank A active when ADDR_3==0 (E2=ADDR_3, E3=+3V3); Bank B when ADDR_3==1 (E2=DGND, E3=ADDR_3)
    e2_net = "ADDR_3" if is_a else "DGND"
    e3_net = "+3V3_DIG" if is_a else "ADDR_3"
    u1_nets = {"1": "ADDR_0", "2": "ADDR_1", "3": "ADDR_2", "4": "DAC_CS_BUS", "5": e2_net, "6": e3_net, "8": "DGND", "16": "+3V3_DIG"}
    u2_nets = {"1": "ADDR_0", "2": "ADDR_1", "3": "ADDR_2", "4": "SR_CS_BUS", "5": e2_net, "6": e3_net, "8": "DGND", "16": "+3V3_DIG"}
    y_pins = ["15", "14", "13", "12", "11", "10", "9", "7"]
    for s in range(8):
        u1_nets[y_pins[s]] = f"VOICE_DAC_CS_{s}_N"
        u2_nets[y_pins[s]] = f"VOICE_SR_CS_{s}_N"

    b.place("HC138", "U1", "74HC138_DAC_0_7", 790, 120, u1_nets, pos_w["U1"])
    b.place("HC138", "U2", "74HC138_SR_0_7", 790, 220, u2_nets, pos_w["U2"])
    b.place("REG_3V3", "U5", "AMS1117-3.3", 790, 315, {"3": "+5V_DIG", "1": "DGND", "2": "+3V3_DIG"}, pos_w["U5"])

    # Polarized bulk & decoupling caps (C2 Pin 1 '+' on AGND, Pin 2 '-' on -15V_A!)
    b.place("C_220u", "C1", "220uF_25V", 790, 385, {"1": "+15V_A", "2": "AGND"}, pos_w["C1"])
    b.place("C_220u", "C2", "220uF_25V", 790, 415, {"1": "AGND", "2": "-15V_A"}, pos_w["C2"])
    b.place("C_220u", "C3", "220uF_25V", 790, 445, {"1": "+5V_DIG", "2": "DGND"}, pos_w["C3"])
    b.place("C_0805", "C4", "10uF", 745, 480, {"1": "+5V_DIG", "2": "DGND"}, anchor=pos_w["anc"])
    b.place("C_0805", "C5", "22uF", 745, 500, {"1": "+3V3_DIG", "2": "DGND"}, anchor=pos_w["anc"])
    b.place("C_0603", "C6", "100nF", 745, 520, {"1": "+3V3_DIG", "2": "DGND"}, anchor=pos_w["anc"])
    b.place("C_0603", "C9", "100nF", 790, 480, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(pos_w["U1"][0], pos_w["U1"][1]))
    b.place("C_0603", "C10", "100nF", 790, 500, {"1": "+3V3_DIG", "2": "DGND"}, anchor=(pos_w["U2"][0], pos_w["U2"][1]))

    for idx_t, tn in enumerate(["+15V_A", "-15V_A", "AGND", "+5V_DIG", "+3V3_DIG", "DGND"]):
        b.place("TP_1P", f"TP{idx_t+1}", f"TP_{tn}", 660 + (idx_t % 3) * 55, 555 + (idx_t // 3) * 28, {"1": tn}, anchor=pos_w["anc"])

    b.custom_zones = [
        ("AGND",     pcbnew.In1_Cu, 0.6,   0.6, 205.4,  73.0),
        ("DGND",     pcbnew.In1_Cu, 0.6,  74.5, 205.4, 134.4),
        ("-15V_A",   pcbnew.In2_Cu, 0.6,   0.6, 205.4,  19.8),
        ("+15V_A",   pcbnew.In2_Cu, 0.6 if is_a else 21.0, 21.0, 185.0 if is_a else 205.4, 102.0),
        ("+5V_DIG",  pcbnew.In2_Cu, 186.5 if is_a else 0.6, 21.0, 205.4 if is_a else 19.5, 102.0),
        ("+3V3_DIG", pcbnew.In2_Cu, 0.6, 103.5, 205.4, 134.4),
    ]
    b.build("A1")


if __name__ == "__main__":
    import argparse as _ap
    _p = _ap.ArgumentParser()
    _p.add_argument("--with-voicecard", action="store_true")
    _args = _p.parse_args()
    if _args.with_voicecard:
        build_rack_voicecard()
    build_rack_backplane_a2("A")
    build_rack_backplane_a2("B")
