"""
Automated Headless Routing + Post-Import Cleanup + Zone Fill + DRC/Parity Gate
for all 8 KiCad 9.0 boards of the Roland Jupiter-8 Expander.

Runs each pcbnew phase in a clean subprocess so KiCad 9 SWIG/wxWidgets state never
corrupts across boards or LoadBoard reloads.

Follows Rule 2.H:
  - Forces gui.enabled=false in %LOCALAPPDATA%\Temp\freerouting\freerouting.json
  - Creates a temporary zoneless copy via balanced-paren s-expr filter before
    ExportSpecctraDSN so Freerouting routes 100% of all nets (including AGND/DGND/power)
  - Marks dedicated inner reference/power layers (plane_layers) as (type power)
    in the exported DSN so Freerouting preserves solid unbroken copper planes
  - Runs Freerouting 2.5.0 headless (--gui.enabled=false)
  - Imports SES onto the intact PCB (with zones preserved), clamps track widths,
    fills copper zones with ISLAND_REMOVAL_MODE_ALWAYS + 0.20/0.22 mm thermal relief,
    iteratively removes any DRC-reported dangling vias, checks Edge.Cuts containment,
    and runs kicad-cli pcb drc --schematic-parity --severity-all.

Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import json
import os
import re
import subprocess
import sys

ROOT_KICAD = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
JAVA_EXE = r"C:\Program Files\Eclipse Adoptium\jdk-25.0.3.9-hotspot\bin\java.exe"
FR_JAR = r"C:\Users\aless\OneDrive\Documenti\KiCad\9.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-2.5.0.jar"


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
    """Remove top-level (zone ...) blocks from a .kicad_pcb file cleanly."""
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


def lock_dsn_plane_layers(dsn_path, plane_layers):
    """Harden default DSN width/clearance and restrict routing layers via (use_layer ...)."""
    with open(dsn_path, "r", encoding="utf-8") as f:
        txt = f.read()
    txt = re.sub(r"\(width\s+200\)", "(width 160)", txt)
    txt = re.sub(r"\(clearance\s+150\)", "(clearance 165)", txt)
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
    with open(dsn_path, "w", encoding="utf-8") as f:
        f.write(txt)


def in_board_outline(proj, x_mm, y_mm, w_mm, h_mm, tol=0.15):
    if proj == "JP8_VoiceCard":
        in_main = (-tol <= x_mm <= 135.0 + tol) and (-tol <= y_mm <= 77.0 + tol)
        in_tongue = (25.5 - tol <= x_mm <= 109.5 + tol) and (77.0 - tol <= y_mm <= 85.0 + tol)
        return in_main or in_tongue
    return (-tol <= x_mm <= w_mm + tol) and (-tol <= y_mm <= h_mm + tol)


def parse_drc_summary(drc_path):
    with open(drc_path, "r", encoding="utf-8", errors="replace") as f:
        txt = f.read()
    from collections import Counter
    cats = Counter(re.findall(r"^\[([a-z0-9_]+)\]:", txt, re.M))
    unconn = re.search(r"Found (\d+) unconnected", txt)
    parity = re.search(r"Found (\d+) schematic parity", txt)
    viol = re.search(r"Found (\d+) (?:DRC )?violations", txt)
    return {
        "violations": int(viol.group(1)) if viol else 0,
        "unconnected": int(unconn.group(1)) if unconn else 0,
        "parity": int(parity.group(1)) if parity else 0,
        "cats": dict(cats),
        "txt": txt,
    }


def apply_zone_settings_and_fill(board):
    import pcbnew
    zones = board.Zones()
    if len(zones) == 0:
        return
    for z in zones:
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetThermalReliefGap(pcbnew.FromMM(0.20))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.22))
        z.SetMinThickness(pcbnew.FromMM(0.15))
        layers = set(z.GetLayerSet().Seq())
        if layers.issubset({pcbnew.In1_Cu, pcbnew.In2_Cu}):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    pcbnew.ZONE_FILLER(board).Fill(zones)


def worker_export_dsn(proj, plane_layers):
    import wx
    wx.DisableAsserts()
    import pcbnew

    bdir = os.path.join(ROOT_KICAD, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    pro_path = os.path.join(bdir, f"{proj}.kicad_pro")
    tmp_nozone = os.path.join(bdir, f"_tmp_nozone_{proj}.kicad_pcb")
    tmp_pro = os.path.join(bdir, f"_tmp_nozone_{proj}.kicad_pro")
    dsn_path = os.path.join(bdir, f"{proj}.dsn")

    board = pcbnew.LoadBoard(pcb_path)
    if len(board.GetTracks()) > 0:
        for tr in list(board.GetTracks()):
            board.Delete(tr)
        pcbnew.SaveBoard(pcb_path, board)

    with open(pcb_path, "r", encoding="utf-8") as f:
        pcb_txt = f.read()
    with open(tmp_nozone, "w", encoding="utf-8") as f:
        f.write(strip_top_level_zones(pcb_txt))
    if os.path.exists(pro_path):
        import shutil
        shutil.copy2(pro_path, tmp_pro)

    try:
        zboard = pcbnew.LoadBoard(tmp_nozone)
        if not pcbnew.ExportSpecctraDSN(zboard, dsn_path):
            raise RuntimeError(f"ExportSpecctraDSN failed for {proj}")
    finally:
        if os.path.exists(tmp_nozone):
            os.remove(tmp_nozone)
        if os.path.exists(tmp_pro):
            os.remove(tmp_pro)

    lock_dsn_plane_layers(dsn_path, plane_layers)


def worker_import_ses(proj, w_mm, h_mm, min_track_mm):
    import wx
    wx.DisableAsserts()
    import pcbnew

    bdir = os.path.join(ROOT_KICAD, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    ses_path = os.path.join(bdir, f"{proj}.ses")

    board = pcbnew.LoadBoard(pcb_path)
    if not pcbnew.ImportSpecctraSES(board, ses_path):
        raise RuntimeError(f"ImportSpecctraSES failed for {proj}")

    clamped = 0
    outside = 0
    for tr in board.GetTracks():
        if not isinstance(tr, pcbnew.PCB_VIA):
            if pcbnew.ToMM(tr.GetWidth()) < min_track_mm - 1e-4:
                tr.SetWidth(pcbnew.FromMM(min_track_mm))
                clamped += 1
        p1, p2 = tr.GetStart(), tr.GetEnd()
        if not (
            in_board_outline(proj, pcbnew.ToMM(p1.x), pcbnew.ToMM(p1.y), w_mm, h_mm)
            and in_board_outline(proj, pcbnew.ToMM(p2.x), pcbnew.ToMM(p2.y), w_mm, h_mm)
        ):
            outside += 1

    apply_zone_settings_and_fill(board)
    pcbnew.SaveBoard(pcb_path, board)
    print(f"IMPORT_STATS {len(board.GetTracks())} {clamped} {outside}")


def worker_refill_zones(proj):
    import wx
    wx.DisableAsserts()
    import pcbnew

    pcb_path = os.path.join(ROOT_KICAD, proj, f"{proj}.kicad_pcb")
    board = pcbnew.LoadBoard(pcb_path)
    apply_zone_settings_and_fill(board)
    pcbnew.SaveBoard(pcb_path, board)


def worker_remove_dangling(proj):
    import wx
    wx.DisableAsserts()
    import pcbnew

    bdir = os.path.join(ROOT_KICAD, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    drc_path = os.path.join(bdir, "drc_final.txt")

    with open(drc_path, "r", encoding="utf-8", errors="replace") as f:
        drc_txt = f.read()
    coords = []
    for m in re.finditer(r"\[via_dangling\]:.*?\n.*?\n\s+@\(([0-9.\-]+)\s*mm,\s*([0-9.\-]+)\s*mm\):\s*Via", drc_txt, re.S):
        coords.append((float(m.group(1)), float(m.group(2))))
    if not coords:
        print("REMOVED 0")
        return

    board = pcbnew.LoadBoard(pcb_path)
    removed = 0
    for tr in list(board.GetTracks()):
        if isinstance(tr, pcbnew.PCB_VIA):
            vx, vy = pcbnew.ToMM(tr.GetPosition().x), pcbnew.ToMM(tr.GetPosition().y)
            if any(abs(vx - cx) < 0.02 and abs(vy - cy) < 0.02 for cx, cy in coords):
                board.Delete(tr)
                removed += 1
    if removed:
        apply_zone_settings_and_fill(board)
        pcbnew.SaveBoard(pcb_path, board)
    print(f"REMOVED {removed}")


def worker_count_tracks(proj):
    import wx
    wx.DisableAsserts()
    import pcbnew
    pcb_path = os.path.join(ROOT_KICAD, proj, f"{proj}.kicad_pcb")
    board = pcbnew.LoadBoard(pcb_path)
    print(f"TRACKS {len(board.GetTracks())}")


def route_board(proj, w_mm, h_mm, max_passes=15, min_track_mm=0.15, plane_layers=()):
    bdir = os.path.join(ROOT_KICAD, proj)
    pcb_path = os.path.join(bdir, f"{proj}.kicad_pcb")
    dsn_path = os.path.join(bdir, f"{proj}.dsn")
    ses_path = os.path.join(bdir, f"{proj}.ses")
    drc_path = os.path.join(bdir, "drc_final.txt")

    print(f"\n=== [{proj}] Exporting DSN & Routing (max_passes={max_passes}, planes={list(plane_layers)}) ===", flush=True)
    planes_arg = ",".join(plane_layers) if plane_layers else "NONE"
    r1 = subprocess.run([sys.executable, __file__, "--worker-export", proj, planes_arg], capture_output=True, text=True)
    if r1.returncode != 0:
        print(r1.stdout)
        print(r1.stderr)
        raise RuntimeError(f"worker-export failed for {proj}")

    if os.path.exists(ses_path):
        os.remove(ses_path)

    cmd = [
        JAVA_EXE, "-jar", FR_JAR,
        "-de", dsn_path, "-do", ses_path,
        "--router.autorouter.max_passes", str(max_passes),
        "--gui.enabled=false",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if res.returncode != 0 or not os.path.exists(ses_path):
        print(res.stdout[-1200:])
        print(res.stderr[-1200:])
        raise RuntimeError(f"Freerouting failed for {proj} (rc={res.returncode})")

    r2 = subprocess.run(
        [sys.executable, __file__, "--worker-import", proj, str(w_mm), str(h_mm), str(min_track_mm)],
        capture_output=True, text=True,
    )
    if r2.returncode != 0:
        print(r2.stdout)
        print(r2.stderr)
        raise RuntimeError(f"worker-import failed for {proj}")

    m = re.search(r"IMPORT_STATS\s+(\d+)\s+(\d+)\s+(\d+)", r2.stdout)
    track_count = int(m.group(1)) if m else -1
    clamped = int(m.group(2)) if m else -1
    outside = int(m.group(3)) if m else -1

    for _pass in range(4):
        subprocess.run(
            [KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--output", drc_path, pcb_path],
            capture_output=True,
        )
        rep = parse_drc_summary(drc_path)
        if rep["cats"].get("via_dangling", 0) == 0:
            break
        r3 = subprocess.run([sys.executable, __file__, "--worker-dangling", proj], capture_output=True, text=True)
        rm = re.search(r"REMOVED\s+(\d+)", r3.stdout)
        if not rm or int(rm.group(1)) == 0:
            break

    subprocess.run(
        [KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--output", drc_path, pcb_path],
        capture_output=True,
    )
    rep = parse_drc_summary(drc_path)
    r4 = subprocess.run([sys.executable, __file__, "--worker-count", proj], capture_output=True, text=True)
    tm = re.search(r"TRACKS\s+(\d+)", r4.stdout)
    if tm:
        track_count = int(tm.group(1))
    print(
        f"[{proj}] Tracks={track_count} (clamped={clamped}) | OutsideEdge={outside} | "
        f"DRC_viol={rep['violations']} | Unconn={rep['unconnected']} | Parity={rep['parity']} | Cats={rep['cats']}",
        flush=True,
    )
    return rep


BOARDS = [
    ("JP8_PSU", 170.0, 112.0, 15, 0.25, ()),
    ("JP8_AudioIO", 97.0, 140.0, 25, 0.15, ("In1.Cu", "In2.Cu")),
    ("JP8_Panel_Left", 190.0, 200.0, 15, 0.15, ()),
    ("JP8_Panel_Center", 220.0, 200.0, 15, 0.15, ()),
    ("JP8_Panel_Right", 190.0, 200.0, 15, 0.15, ()),
    ("JP8_Motherboard", 200.0, 97.0, 15, 0.15, ("In1.Cu", "In2.Cu")),
    ("JP8_Backplane", 185.0, 135.0, 25, 0.15, ("In1.Cu", "In2.Cu")),
    ("JP8_VoiceCard", 135.0, 85.0, 20, 0.15, ("In1.Cu",)),
]

if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--worker-export":
        pl = () if sys.argv[3] == "NONE" else tuple(sys.argv[3].split(","))
        worker_export_dsn(sys.argv[2], pl)
    elif len(sys.argv) >= 6 and sys.argv[1] == "--worker-import":
        worker_import_ses(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--worker-dangling":
        worker_remove_dangling(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "--worker-refill":
        worker_refill_zones(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "--worker-count":
        worker_count_tracks(sys.argv[2])
    else:
        force_headless_freerouting()
        only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
        for proj, w, h, mp, mtw, pl in BOARDS:
            if only and proj not in only:
                continue
            route_board(proj, w, h, mp, mtw, pl)
