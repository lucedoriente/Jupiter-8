"""
Automated Headless Routing + Post-Import Cleanup + Zone Fill + DRC/Parity + 3D Render
for all 13 KiCad 9.0 boards of the Roland Jupiter-8 Expander 19" Rack Rev 3.0
(supports both kicad_rack/SMD and kicad_rack/THT).

Run with: C:\Program Files\KiCad\9.0\bin\python.exe kicad_rack\scripts\route_rack_boards.py --root kicad_rack\SMD [board ...]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
JAVA_EXE = r"C:\Program Files\Eclipse Adoptium\jdk-25.0.3.9-hotspot\bin\java.exe"
FR_JAR = r"C:\Users\aless\OneDrive\Documenti\KiCad\9.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-2.5.0.jar"

# (board_name, max_passes, min_track_mm, pwr_track_mm, pwr_clr_mm, primary_planes, fallback_planes)
BOARDS = [
    ("JP8_Rack_1U_Front",    12, 0.30, 0.60, 0.20, (),                      None),
    ("JP8_Rack_Panel_MCU",   32, 0.15, 0.45, 0.15, (),                      ()),
    ("JP8_Rack_PSU_Dist",    18, 0.35, 2.00, 0.25, (),                      ()),
    ("JP8_Rack_Voice_Reg",   22, 0.30, 1.85, 0.20, (),                      ()),
    ("JP8_Rack_Logic_Audio", 20, 0.15, 0.85, 0.15, ("In1.Cu", "In2.Cu"),    ("In1.Cu",)),
    ("JP8_Rack_Logic_CPU",   25, 0.15, 0.45, 0.15, ("In1.Cu", "In2.Cu"),    ("In1.Cu",)),
    ("JP8_Rack_Logic_IO",    25, 0.15, 0.45, 0.15, ("In1.Cu", "In2.Cu"),    ("In1.Cu",)),
    ("JP8_Rack_Voice_Sum",       22, 0.15, 0.85, 0.15, ("In1.Cu", "In2.Cu"),    ("In1.Cu",)),
    ("JP8_Rack_Backplane_Bank_A",35, 0.15, 0.81, 0.15, ("In1.Cu",),              ("In1.Cu",)),
    ("JP8_Rack_Backplane_Bank_B",35, 0.15, 0.81, 0.15, ("In1.Cu",),              ("In1.Cu",)),
    ("JP8_Rack_Voice_Ctrl",      35, 0.15, 0.81, 0.15, ("In1.Cu",),              ("In1.Cu",)),
    ("JP8_Rack_Voice_CV_Lower",  35, 0.15, 0.81, 0.15, ("In1.Cu",),              ("In1.Cu",)),
    ("JP8_Rack_VoiceCard",   18, 0.15, 0.81, 0.15, ("In1.Cu",),              ("In1.Cu",)),
    ("JP8_Rack_Panel_Left",  28, 0.15, 0.45, 0.15, (),                      ()),
    ("JP8_Rack_Panel_Right", 20, 0.15, 0.45, 0.15, (),                      ()),
]


def force_headless_freerouting():
    fr_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp", "freerouting")
    os.makedirs(fr_dir, exist_ok=True)
    fr_cfg = os.path.join(fr_dir, "freerouting.json")
    cfg = {}
    if os.path.exists(fr_cfg):
        try:
            with open(fr_cfg, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            cfg = {}
    cfg.setdefault("gui", {})["enabled"] = False
    with open(fr_cfg, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def strip_top_level_zones(pcb_text):
    """Remove non-keepout top-level (zone ...) blocks prior to ExportSpecctraDSN."""
    out = []
    i = 0
    n = len(pcb_text)
    depth = 0
    in_str = False
    esc = False
    while i < n:
        ch = pcb_text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "(":
            if depth == 1 and pcb_text.startswith("(zone", i) and (i + 5 < n and pcb_text[i + 5] in " \t\r\n"):
                z_depth = 1
                j = i + 1
                z_str = False
                z_esc = False
                while j < n and z_depth > 0:
                    zc = pcb_text[j]
                    if z_str:
                        if z_esc:
                            z_esc = False
                        elif zc == "\\":
                            z_esc = True
                        elif zc == '"':
                            z_str = False
                    else:
                        if zc == '"':
                            z_str = True
                        elif zc == "(":
                            z_depth += 1
                        elif zc == ")":
                            z_depth -= 1
                    j += 1
                zone_blk = pcb_text[i:j]
                if "(keepout" in zone_blk:
                    out.append(zone_blk)
                i = j
                continue
            depth += 1
            out.append(ch)
            i += 1
            continue
        if ch == ")":
            depth -= 1
        out.append(ch)
        i += 1
    return "".join(out)


def lock_dsn_plane_layers(dsn_path, plane_layers, min_track_mm, pwr_track_mm, pwr_clr_mm, compact=False):
    """Add guardband above DRC clearance (avoid snapping errors) and lock solid plane layers."""
    with open(dsn_path, "r", encoding="utf-8") as f:
        txt = f.read()

    clr_guard = "182" if compact else "172"
    w_guard = "168" if compact else "200"
    # Replace tiny default smd_smd clearance (37.5 um) with DRC-safe guardband
    txt = re.sub(r"\(clearance\s+37\.5\s+\(type\s+smd_smd\)\)", f"(clearance {clr_guard} (type smd_smd))", txt)
    txt = re.sub(r"\(clearance\s+150\)", f"(clearance {clr_guard})", txt)
    txt = re.sub(r"\(clearance\s+165\)", f"(clearance {clr_guard})", txt)
    if pwr_clr_mm >= 0.19:
        txt = re.sub(r"\(clearance\s+200\)", "(clearance 215)", txt)
    else:
        txt = re.sub(r"\(clearance\s+200\)", f"(clearance {clr_guard})", txt)
    # Use 200 um (or 165 um compact) nominal width on 0.15mm boards so 0.75x neckdown stays >= 150 um
    if min_track_mm <= 0.16:
        txt = re.sub(r"\(width\s+150\)", f"(width {w_guard})", txt)
        txt = re.sub(r"\(width\s+160\)", f"(width {w_guard})", txt)
    else:
        txt = re.sub(r"\(width\s+180\)", "(width 250)", txt)

    if plane_layers:
        all_layers = re.findall(r"\(layer\s+([^\s\)]+)", txt)
        allowed = [l for l in all_layers if l not in set(plane_layers)]
        for lname in plane_layers:
            txt = re.sub(
                rf"(\(layer\s+{re.escape(lname)}\s*\r?\n\s*)\(type\s+signal\)",
                r"\1(type power)",
                txt,
            )
        if allowed:
            use_layers_str = " ".join(allowed)
            txt = re.sub(
                r"(\(circuit\s*\r?\n\s*)(\(use_via)",
                rf"\1(use_layer {use_layers_str})\n        \2",
                txt,
            )
    if "JP8_Rack_VoiceCard" in os.path.basename(dsn_path):
        # 0.45mm perimeter & keying-notch edge keepouts on signal layers so 0.35mm edge clearance passes cleanly
        edge_rects = [
            (0, -500, 210000, 0),
            (0, -54000, 500, 0),
            (209500, -54000, 210000, 0),
            (0, -54000, 58500, -53500),
            (58000, -54000, 60100, -51250),
            (59150, -54000, 64150, -47250),
            (63050, -62000, 64150, -47250),
            (145850, -62000, 146950, -51250),
            (145850, -54000, 152550, -51250),
            (152000, -54000, 210000, -53500),
        ]
        ko_lines = []
        for x0, y0, x1, y1 in edge_rects:
            for lyr in ("F.Cu", "In2.Cu", "B.Cu"):
                ko_lines.append(f'    (keepout "" (polygon {lyr} 0  {x0} {y0}  {x1} {y0}  {x1} {y1}  {x0} {y1}  {x0} {y0}))')
        ko_block = "\n".join(ko_lines) + "\n    "
        txt = re.sub(r"(\(via\s+\")", lambda _m, _kb=ko_block: _kb + _m.group(1), txt, count=1)

    if pwr_clr_mm < 0.19 and pwr_track_mm >= 0.79:
        txt = re.sub(
            r"(\(class\s+POWER_2A\b.*?\(clearance\s+)\d+(\))",
            r"\g<1>185\g<2>",
            txt,
            flags=re.S,
        )

    with open(dsn_path, "w", encoding="utf-8") as f:
        f.write(txt)


def in_board_outline(proj, x_mm, y_mm, w_mm, h_mm, tol=0.15):
    if proj == "JP8_Rack_VoiceCard":
        in_main = (-tol <= x_mm <= 210.0 + tol) and (-tol <= y_mm <= 54.0 + tol)
        in_relief_l = (58.50 - tol <= x_mm <= 59.60 + tol) and (51.80 + tol <= y_mm <= 54.0 + tol)
        in_relief_r = (146.40 - tol <= x_mm <= 152.00 + tol) and (51.80 + tol <= y_mm <= 54.0 + tol)
        in_notch = (59.60 + tol <= x_mm <= 63.60 - tol) and (47.80 + tol <= y_mm <= 54.0 + tol)
        in_tongue = (63.60 - tol <= x_mm <= 146.40 + tol) and (51.80 - tol <= y_mm <= 62.0 + tol)
        return (in_main and not in_relief_l and not in_relief_r and not in_notch) or in_tongue
    return (-tol <= x_mm <= w_mm + tol) and (-tol <= y_mm <= h_mm + tol)


def parse_drc_summary(drc_path):
    with open(drc_path, "r", encoding="utf-8", errors="replace") as f:
        txt = f.read()
    cats = Counter(re.findall(r"^\[([a-z0-9_]+)\]:", txt, re.M))
    unconn = re.search(r"Found (\d+) unconnected", txt)
    parity = re.search(r"Found (\d+) schematic parity", txt)
    viol = re.search(r"Found (\d+) (?:DRC )?violations", txt)
    return {
        "violations": int(viol.group(1)) if viol else 0,
        "unconnected": int(unconn.group(1)) if unconn else 0,
        "parity": int(parity.group(1)) if parity else 0,
        "cats": dict(cats),
    }


def apply_zone_settings_and_fill(board, plane_layers=(), full_bcu=False):
    import pcbnew
    zones = list(board.Zones())
    if not zones:
        return
    if board.GetCopperLayerCount() >= 4:
        pl_set = set(plane_layers)
        for z in list(board.Zones()):
            if z.GetIsRuleArea():
                continue
            lnames = {board.GetLayerName(l) for l in z.GetLayerSet().Seq()}
            if ("In2.Cu" in lnames and "In2.Cu" not in pl_set) or ("In1.Cu" in lnames and "In1.Cu" not in pl_set):
                board.Delete(z)

    zones = board.Zones()
    for z in zones:
        if z.GetIsRuleArea():
            continue
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetMinIslandArea(0)
        z.SetThermalReliefGap(pcbnew.FromMM(0.18))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.20))
        z.SetMinThickness(pcbnew.FromMM(0.15))
        layers = set(z.GetLayerSet().Seq())
        if layers.issubset({pcbnew.In1_Cu, pcbnew.In2_Cu}):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        elif full_bcu and pcbnew.B_Cu in layers:
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    pcbnew.ZONE_FILLER(board).Fill(zones)


def update_project_netclasses(pro_path, min_track_mm, pwr_track_mm, pwr_clr_mm, min_clr_mm=0.15):
    if not os.path.exists(pro_path):
        return
    with open(pro_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    ns = data.setdefault("net_settings", {})
    classes = ns.setdefault("classes", [])
    via_1oz = 0.50 if pwr_clr_mm < 0.19 else 0.55
    for cl in classes:
        if cl.get("name") == "Default":
            cl["track_width"] = float(min_track_mm)
            cl["clearance"] = float(min_clr_mm)
            cl["via_diameter"] = via_1oz
            cl["via_drill"] = 0.3
        elif cl.get("name") == "POWER_5V":
            cl["track_width"] = float(max(0.45, min_track_mm))
            cl["clearance"] = float(min_clr_mm)
            cl["via_diameter"] = via_1oz
            cl["via_drill"] = 0.3
        elif cl.get("name") == "POWER_ANA":
            cl["track_width"] = 0.42
            cl["clearance"] = float(min_clr_mm)
            cl["via_diameter"] = via_1oz
            cl["via_drill"] = 0.3
        elif cl.get("name") == "POWER_2A":
            cl["track_width"] = float(pwr_track_mm)
            cl["clearance"] = float(pwr_clr_mm)
            cl["via_diameter"] = 0.50 if pwr_clr_mm < 0.19 else 0.8
            cl["via_drill"] = 0.3 if pwr_clr_mm < 0.19 else 0.4
    if os.path.basename(pro_path).startswith(("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B")):
        if not any(c.get("name") == "POWER_5V" for c in classes):
            classes.append({
                "bus_width": 12, "clearance": float(min_clr_mm), "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "name": "POWER_5V", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 3,
                "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.45,
                "via_diameter": via_1oz, "via_drill": 0.3, "wire_width": 6,
            })
        assigns = ns.setdefault("netclass_assignments", {})
        assigns["+3V3_DIG"] = ["POWER_5V"]
        pats = ns.setdefault("netclass_patterns", [])
        pats = [it for it in pats if it.get("pattern") != "+3V3_DIG"]
        pats.append({"netclass": "POWER_5V", "pattern": "+3V3_DIG"})
        ns["netclass_patterns"] = pats
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def add_hv_smd_fanout_vias(board):
    """Pre-place short 0.30 mm inward fanout stubs + 0.50/0.30 mm vias on SOIC ±15V pins."""
    import pcbnew
    hv_nets = {"+15V_A", "-15V_A", "+15V_ANA", "-15V_ANA", "+15V_IN", "-15V_IN"}
    for fp in board.GetFootprints():
        if "SOIC-" not in fp.GetFPIDAsString():
            continue
        pads = list(fp.Pads())
        if not pads:
            continue
        cx = sum(pcbnew.ToMM(pd.GetPosition().x) for pd in pads) / len(pads)
        cy = sum(pcbnew.ToMM(pd.GetPosition().y) for pd in pads) / len(pads)
        rot = round(fp.GetOrientationDegrees()) % 180
        cu_layer = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
        for pd in pads:
            if pd.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or pd.GetNetname() not in hv_nets:
                continue
            px = pcbnew.ToMM(pd.GetPosition().x)
            py = pcbnew.ToMM(pd.GetPosition().y)
            dx, dy = cx - px, cy - py
            if rot in (0, 180):
                vx = px + (1.55 if dx > 0 else -1.55)
                vy = py
            else:
                vx = px
                vy = py + (1.55 if dy > 0 else -1.55)
            tr = pcbnew.PCB_TRACK(board)
            tr.SetLayer(cu_layer)
            tr.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
            tr.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(vx), pcbnew.FromMM(vy)))
            tr.SetWidth(pcbnew.FromMM(0.30))
            tr.SetNet(pd.GetNet())
            tr.SetLocked(True)
            board.Add(tr)

            via = pcbnew.PCB_VIA(board)
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(vx), pcbnew.FromMM(vy)))
            via.SetWidth(pcbnew.FromMM(0.50))
            via.SetDrill(pcbnew.FromMM(0.30))
            via.SetNet(pd.GetNet())
            via.SetLocked(True)
            board.Add(via)


def worker_export_dsn(root_dir, proj, plane_layers, min_track_mm, pwr_track_mm, pwr_clr_mm, compact=False):
    import wx
    wx.DisableAsserts()
    import pcbnew

    bdir = os.path.join(root_dir, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    pro_path = os.path.join(bdir, f"{proj}.kicad_pro")
    bak_path = os.path.join(bdir, f"_pre_route_{proj}.kicad_pcb")
    tmp_nozone = os.path.join(bdir, f"_tmp_nozone_{proj}.kicad_pcb")
    tmp_pro = os.path.join(bdir, f"_tmp_nozone_{proj}.kicad_pro")
    dsn_path = os.path.join(bdir, f"{proj}.dsn")

    if not os.path.exists(bak_path):
        shutil.copy2(pcb_path, bak_path)
    else:
        shutil.copy2(bak_path, pcb_path)

    min_clr_mm = 0.20 if proj in ("JP8_Rack_PSU_Dist", "JP8_Rack_Voice_Reg") else 0.15
    update_project_netclasses(pro_path, min_track_mm, pwr_track_mm, pwr_clr_mm, min_clr_mm)

    via_1oz = 0.50 if pwr_clr_mm < 0.19 else 0.55
    board = pcbnew.LoadBoard(pcb_path)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = pcbnew.FromMM(min_clr_mm)
    ds.m_ViasMinSize = pcbnew.FromMM(0.50)
    ds.m_ViasMinDrill = pcbnew.FromMM(0.30)
    ds.m_ViasMinAnnularWidth = pcbnew.FromMM(0.10)
    try:
        nc_def = ds.m_NetSettings.GetDefaultNetclass()
        if nc_def:
            nc_def.SetTrackWidth(pcbnew.FromMM(min_track_mm))
            nc_def.SetClearance(pcbnew.FromMM(min_clr_mm))
            nc_def.SetViaDiameter(pcbnew.FromMM(via_1oz))
            nc_def.SetViaDrill(pcbnew.FromMM(0.30))
    except Exception:
        pass
    try:
        nc_5v = ds.m_NetSettings.GetNetclass("POWER_5V")
        if not nc_5v and proj in ("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B"):
            nc_5v = pcbnew.NETCLASS("POWER_5V")
        if nc_5v:
            nc_5v.SetTrackWidth(pcbnew.FromMM(max(0.45, min_track_mm)))
            nc_5v.SetClearance(pcbnew.FromMM(min_clr_mm))
            nc_5v.SetViaDiameter(pcbnew.FromMM(via_1oz))
            nc_5v.SetViaDrill(pcbnew.FromMM(0.30))
            ds.m_NetSettings.SetNetclass("POWER_5V", nc_5v)
        if proj in ("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B"):
            ds.m_NetSettings.SetNetclassPatternAssignment("+3V3_DIG", "POWER_5V")
    except Exception:
        pass
    try:
        nc_pwr = ds.m_NetSettings.GetNetclass("POWER_2A")
        if nc_pwr:
            nc_pwr.SetTrackWidth(pcbnew.FromMM(pwr_track_mm))
            nc_pwr.SetClearance(pcbnew.FromMM(pwr_clr_mm))
            nc_pwr.SetViaDiameter(pcbnew.FromMM(0.50 if pwr_clr_mm < 0.19 else 0.80))
            nc_pwr.SetViaDrill(pcbnew.FromMM(0.30 if pwr_clr_mm < 0.19 else 0.40))
    except Exception:
        pass
    try:
        nc_ana = ds.m_NetSettings.GetNetclass("POWER_ANA")
        if not nc_ana and proj == "JP8_Rack_VoiceCard":
            nc_ana = pcbnew.NETCLASS("POWER_ANA")
        if nc_ana:
            nc_ana.SetTrackWidth(pcbnew.FromMM(0.42))
            nc_ana.SetClearance(pcbnew.FromMM(min_clr_mm))
            nc_ana.SetViaDiameter(pcbnew.FromMM(via_1oz))
            nc_ana.SetViaDrill(pcbnew.FromMM(0.30))
            ds.m_NetSettings.SetNetclass("POWER_ANA", nc_ana)
        if proj == "JP8_Rack_VoiceCard":
            for an in ("+15V_ANA", "-15V_ANA"):
                ds.m_NetSettings.SetNetclassPatternAssignment(an, "POWER_ANA")
            for hn in ("+15V_IN", "-15V_IN"):
                ds.m_NetSettings.SetNetclassPatternAssignment(hn, "POWER_2A")
    except Exception:
        pass
    if proj != "JP8_Rack_VoiceCard" and board.GetCopperLayerCount() >= 4 and pwr_clr_mm < 0.19 and pwr_track_mm >= 0.79:
        add_hv_smd_fanout_vias(board)
    pcbnew.SaveBoard(pcb_path, board)

    with open(pcb_path, "r", encoding="utf-8") as f:
        pcb_txt = f.read()
    with open(tmp_nozone, "w", encoding="utf-8") as f:
        f.write(strip_top_level_zones(pcb_txt))
    if os.path.exists(pro_path):
        shutil.copy2(pro_path, tmp_pro)

    try:
        zboard = pcbnew.LoadBoard(tmp_nozone)
        if not pcbnew.ExportSpecctraDSN(zboard, dsn_path):
            raise RuntimeError(f"ExportSpecctraDSN failed for {proj}")
    finally:
        for p in (tmp_nozone, tmp_pro):
            if os.path.exists(p):
                os.remove(p)

    lock_dsn_plane_layers(dsn_path, plane_layers, min_track_mm, pwr_track_mm, pwr_clr_mm, compact=compact)


def worker_import_ses(root_dir, proj, min_track_mm, plane_layers, full_bcu=False):
    import wx
    wx.DisableAsserts()
    import pcbnew

    bdir = os.path.join(root_dir, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    ses_path = os.path.join(bdir, f"{proj}.ses")

    board = pcbnew.LoadBoard(pcb_path)
    if not pcbnew.ImportSpecctraSES(board, ses_path):
        raise RuntimeError(f"ImportSpecctraSES failed for {proj}")

    seen_tracks = set()
    seen_vias = set()
    for tr in list(board.GetTracks()):
        if isinstance(tr, pcbnew.PCB_VIA):
            key = (tr.GetNetname(), round(pcbnew.ToMM(tr.GetPosition().x), 3), round(pcbnew.ToMM(tr.GetPosition().y), 3))
            if key in seen_vias:
                board.Delete(tr)
            else:
                seen_vias.add(key)
        else:
            s, e = tr.GetStart(), tr.GetEnd()
            p1 = (round(pcbnew.ToMM(s.x), 3), round(pcbnew.ToMM(s.y), 3))
            p2 = (round(pcbnew.ToMM(e.x), 3), round(pcbnew.ToMM(e.y), 3))
            if p2 < p1:
                p1, p2 = p2, p1
            key = (tr.GetLayer(), tr.GetNetname(), p1, p2)
            if key in seen_tracks:
                board.Delete(tr)
            else:
                seen_tracks.add(key)

    eb = board.GetBoardEdgesBoundingBox()
    w_mm = pcbnew.ToMM(eb.GetWidth())
    h_mm = pcbnew.ToMM(eb.GetHeight())
    ox = pcbnew.ToMM(eb.GetX())
    oy = pcbnew.ToMM(eb.GetY())

    clamped = 0
    outside = 0
    for tr in board.GetTracks():
        if not isinstance(tr, pcbnew.PCB_VIA):
            if pcbnew.ToMM(tr.GetWidth()) < min_track_mm - 1e-4:
                tr.SetWidth(pcbnew.FromMM(min_track_mm))
                clamped += 1
        p1, p2 = tr.GetStart(), tr.GetEnd()
        x1, y1 = pcbnew.ToMM(p1.x) - ox, pcbnew.ToMM(p1.y) - oy
        x2, y2 = pcbnew.ToMM(p2.x) - ox, pcbnew.ToMM(p2.y) - oy
        if not (in_board_outline(proj, x1, y1, w_mm, h_mm) and in_board_outline(proj, x2, y2, w_mm, h_mm)):
            outside += 1

    apply_zone_settings_and_fill(board, plane_layers=plane_layers, full_bcu=full_bcu)
    pcbnew.SaveBoard(pcb_path, board)
    print(f"IMPORT_STATS {len(board.GetTracks())} {clamped} {outside}")


def worker_fix_bcu_full(root_dir, proj, plane_layers):
    import wx
    wx.DisableAsserts()
    import pcbnew
    pcb_path = os.path.join(root_dir, proj, f"{proj}.kicad_pcb")
    board = pcbnew.LoadBoard(pcb_path)
    apply_zone_settings_and_fill(board, plane_layers=plane_layers, full_bcu=True)
    pcbnew.SaveBoard(pcb_path, board)


def worker_remove_dangling(root_dir, proj, plane_layers):
    import wx
    wx.DisableAsserts()
    import pcbnew

    bdir = os.path.join(root_dir, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    drc_path = os.path.join(bdir, "drc_final.txt")

    with open(drc_path, "r", encoding="utf-8", errors="replace") as f:
        drc_txt = f.read()
    via_coords = [
        (float(m.group(1)), float(m.group(2)))
        for m in re.finditer(r"\[via_dangling\]:.*?\n.*?\n\s+@\(([0-9.\-]+)\s*mm,\s*([0-9.\-]+)\s*mm\):\s*Via", drc_txt, re.S)
    ]
    trk_coords = [
        (float(m.group(1)), float(m.group(2)))
        for m in re.finditer(r"\[track_dangling\]:.*?\n.*?\n\s+@\(([0-9.\-]+)\s*mm,\s*([0-9.\-]+)\s*mm\):\s*Track", drc_txt, re.S)
    ]
    if not via_coords and not trk_coords:
        print("REMOVED 0")
        return

    board = pcbnew.LoadBoard(pcb_path)
    removed = 0
    for tr in list(board.GetTracks()):
        if isinstance(tr, pcbnew.PCB_VIA) and via_coords:
            vx, vy = pcbnew.ToMM(tr.GetPosition().x), pcbnew.ToMM(tr.GetPosition().y)
            if any(abs(vx - cx) < 0.03 and abs(vy - cy) < 0.03 for cx, cy in via_coords):
                board.Delete(tr)
                removed += 1
        elif not isinstance(tr, pcbnew.PCB_VIA) and trk_coords:
            s, e = tr.GetStart(), tr.GetEnd()
            sx, sy = pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)
            ex, ey = pcbnew.ToMM(e.x), pcbnew.ToMM(e.y)
            if any((abs(sx - cx) < 0.03 and abs(sy - cy) < 0.03) or (abs(ex - cx) < 0.03 and abs(ey - cy) < 0.03) for cx, cy in trk_coords):
                board.Delete(tr)
                removed += 1
    if removed:
        apply_zone_settings_and_fill(board, plane_layers=plane_layers)
        pcbnew.SaveBoard(pcb_path, board)
    print(f"REMOVED {removed}")


def worker_count_tracks(root_dir, proj):
    import wx
    wx.DisableAsserts()
    import pcbnew
    pcb_path = os.path.join(root_dir, proj, f"{proj}.kicad_pcb")
    board = pcbnew.LoadBoard(pcb_path)
    print(f"TRACKS {len(board.GetTracks())}")


def _attempt_route(root_dir, proj, max_passes, min_track_mm, pwr_track_mm, pwr_clr_mm, plane_layers, compact=False):
    bdir = os.path.join(root_dir, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    dsn_path = os.path.join(bdir, f"{proj}.dsn")
    ses_path = os.path.join(bdir, f"{proj}.ses")
    drc_path = os.path.join(bdir, "drc_final.txt")
    planes_arg = ",".join(plane_layers) if plane_layers else "NONE"

    print(f"\n=== [{proj}] Exporting DSN & Routing (passes={max_passes}, minW={min_track_mm}, pwrW={pwr_track_mm}, planes={list(plane_layers)}, compact={compact}) ===", flush=True)
    r1 = subprocess.run([sys.executable, __file__, "--worker-export", root_dir, proj, planes_arg, str(min_track_mm), str(pwr_track_mm), str(pwr_clr_mm), "1" if compact else "0"], capture_output=True, text=True)
    if r1.returncode != 0:
        print(r1.stdout); print(r1.stderr)
        raise RuntimeError(f"worker-export failed for {proj}")

    if os.path.exists(ses_path):
        os.remove(ses_path)

    cmd = [
        JAVA_EXE, "-jar", FR_JAR,
        "-de", dsn_path, "-do", ses_path,
        "--router.autorouter.max_passes", str(max_passes),
        "--gui.enabled=false",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if res.returncode != 0 or not os.path.exists(ses_path):
        print(res.stdout[-1200:]); print(res.stderr[-1200:])
        raise RuntimeError(f"Freerouting failed for {proj} (rc={res.returncode})")

    r2 = subprocess.run([sys.executable, __file__, "--worker-import", root_dir, proj, str(min_track_mm), planes_arg], capture_output=True, text=True)
    if r2.returncode != 0:
        print(r2.stdout); print(r2.stderr)
        raise RuntimeError(f"worker-import failed for {proj}")

    m = re.search(r"IMPORT_STATS\s+(\d+)\s+(\d+)\s+(\d+)", r2.stdout)
    track_count = int(m.group(1)) if m else -1
    outside = int(m.group(3)) if m else -1

    for _ in range(4):
        subprocess.run([KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--output", drc_path, pcb_path], capture_output=True)
        rep = parse_drc_summary(drc_path)
        if rep["cats"].get("starved_thermal", 0) > 0:
            subprocess.run([sys.executable, __file__, "--worker-full-bcu", root_dir, proj, planes_arg], capture_output=True, text=True)
            subprocess.run([KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--output", drc_path, pcb_path], capture_output=True)
            rep = parse_drc_summary(drc_path)
        if rep["cats"].get("via_dangling", 0) == 0 and rep["cats"].get("track_dangling", 0) == 0:
            break
        r3 = subprocess.run([sys.executable, __file__, "--worker-dangling", root_dir, proj, planes_arg], capture_output=True, text=True)
        rm = re.search(r"REMOVED\s+(\d+)", r3.stdout)
        if not rm or int(rm.group(1)) == 0:
            break

    subprocess.run([KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--output", drc_path, pcb_path], capture_output=True)
    rep = parse_drc_summary(drc_path)
    r4 = subprocess.run([sys.executable, __file__, "--worker-count", root_dir, proj], capture_output=True, text=True)
    tm = re.search(r"TRACKS\s+(\d+)", r4.stdout)
    if tm:
        track_count = int(tm.group(1))
    print(
        f"[{proj}] Tracks={track_count} | OutsideEdge={outside} | "
        f"DRC_viol={rep['violations']} | Unconn={rep['unconnected']} | Parity={rep['parity']} | Cats={rep['cats']}",
        flush=True,
    )
    return rep, outside


def route_board(root_dir, render_dir, proj, max_passes, min_track_mm, pwr_track_mm, pwr_clr_mm, primary_planes, fallback_planes):
    start_compact = proj in ("JP8_Rack_Backplane_Bank_B", "JP8_Rack_VoiceCard")
    rep, outside = _attempt_route(root_dir, proj, max_passes, min_track_mm, pwr_track_mm, pwr_clr_mm, primary_planes, compact=start_compact)
    if (rep["violations"] > 0 or rep["unconnected"] > 0 or rep["parity"] > 0 or outside > 0) and fallback_planes is not None:
        print(f"  -> Retrying {proj} with plane_layers={list(fallback_planes)} & passes={max_passes + 10}, compact=True...", flush=True)
        rep, outside = _attempt_route(root_dir, proj, max_passes + 10, min_track_mm, pwr_track_mm, pwr_clr_mm, fallback_planes, compact=True)

    bdir = os.path.join(root_dir, proj)
    bak_path = os.path.join(bdir, f"_pre_route_{proj}.kicad_pcb")
    if rep["violations"] == 0 and rep["unconnected"] == 0 and rep["parity"] == 0 and outside == 0 and os.path.exists(bak_path):
        os.remove(bak_path)

    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    os.makedirs(render_dir, exist_ok=True)
    for side, sfx in (("top", "Top"), ("bottom", "Bot")):
        subprocess.run([
            KICAD_CLI, "pcb", "render", "--side", side, "--width", "1600", "--height", "900",
            "--quality", "basic", "--zoom", "1.05",
            "--output", os.path.join(render_dir, f"{proj}_Routed_{sfx}_3D.png"), pcb_path,
        ], check=True, capture_output=True)
    return rep, outside


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1].startswith("--worker-"):
        cmd = sys.argv[1]
        if cmd == "--worker-export":
            pl = () if sys.argv[4] == "NONE" else tuple(sys.argv[4].split(","))
            compact = len(sys.argv) > 8 and sys.argv[8] == "1"
            worker_export_dsn(sys.argv[2], sys.argv[3], pl, float(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]), compact=compact)
        elif cmd == "--worker-import":
            pl = () if sys.argv[5] == "NONE" else tuple(sys.argv[5].split(","))
            worker_import_ses(sys.argv[2], sys.argv[3], float(sys.argv[4]), pl)
        elif cmd == "--worker-full-bcu":
            pl = () if sys.argv[4] == "NONE" else tuple(sys.argv[4].split(","))
            worker_fix_bcu_full(sys.argv[2], sys.argv[3], pl)
        elif cmd == "--worker-dangling":
            pl = () if sys.argv[4] == "NONE" else tuple(sys.argv[4].split(","))
            worker_remove_dangling(sys.argv[2], sys.argv[3], pl)
        elif cmd == "--worker-count":
            worker_count_tracks(sys.argv[2], sys.argv[3])
        sys.exit(0)

    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.join(REPO_ROOT, "kicad_rack", "SMD"))
    ap.add_argument("boards", nargs="*")
    args = ap.parse_args()

    root_dir = os.path.abspath(args.root)
    variant = os.path.basename(root_dir.rstrip("\\/"))
    render_dir = os.path.join(REPO_ROOT, "docs", "routing_review", f"Rev3.0_Rack_{variant}")
    force_headless_freerouting()

    only = set(args.boards) if args.boards else None
    failures = []
    for proj, mp, mtw, ptw, pcl, ppl, fpl in BOARDS:
        if only and proj not in only:
            continue
        rep, outside = route_board(root_dir, render_dir, proj, mp, mtw, ptw, pcl, ppl, fpl)
        if rep["violations"] > 0 or rep["unconnected"] > 0 or rep["parity"] > 0 or outside > 0:
            failures.append((proj, rep, outside))

    if failures:
        print("\nFAILED BOARDS:")
        for p, r, o in failures:
            print(f"  - {p}: Outside={o} DRC={r}")
        sys.exit(1)
    print(f"\nALL SELECTED BOARDS ROUTED CLEANLY IN {variant}!")
