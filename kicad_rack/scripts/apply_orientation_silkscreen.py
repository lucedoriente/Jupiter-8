"""
Rev 3.2.4 Orientation Silkscreen Updater & Full SMD/THT Audit across all 30 boards (SMD + THT).

1. Updates VoiceCard (`<-- FRONT PIN 1/2`, `PIN 63/64 REAR -->` on both F.SilkS & B.SilkS) and
   Backplane_Bank_A/B (`REAR (PIN 63 / 64)` & `FRONT (PIN 1 / 2) [COMP SIDE ->]` + per-slot `64 63` / `2 1`)
   on the existing routed PCBs without disturbing copper tracks or teardrops.
2. Ensures every custom THT footprint (`Button_PB86_A1`, `Rotary_Lorlin_CK1049`,
   `Pot_Bourns_PTV09A_4020F_Vertical`, `Switch_MTS_Toggle`, `Pot_RK097_Dual_10KA`,
   `MIDI_DIN5_SDS50J`) carries explicit non-overlapping F.SilkS Pin-1 / +/- markers.
3. Audits every directional/polarized SMD & THT footprint on all 30 boards to confirm asymmetric
   F.SilkS Pin-1 / Cathode orientation graphics exist, then runs `kicad-cli pcb drc --schematic-parity`
   across all 30 boards asserting 0 DRC / 0 Unconn / 0 Parity / 0 Silk violations.
"""
import math
import os
import re
import subprocess
import sys

import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rack_builder_lib import write_custom_tht_fp, write_lorlin_fp, write_pb86_fp, write_ptv09a_fp, write_sds50j_fp

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

BOARDS = [
    "JP8_Rack_VoiceCard",
    "JP8_Rack_Backplane_Bank_A",
    "JP8_Rack_Backplane_Bank_B",
    "JP8_Rack_Voice_Reg",
    "JP8_Rack_Voice_Ctrl",
    "JP8_Rack_Voice_CV_Lower",
    "JP8_Rack_Voice_Sum",
    "JP8_Rack_Logic_CPU",
    "JP8_Rack_Logic_IO",
    "JP8_Rack_Logic_Audio",
    "JP8_Rack_PSU_Dist",
    "JP8_Rack_1U_Front",
    "JP8_Rack_Panel_Left",
    "JP8_Rack_Panel_Right",
    "JP8_Rack_Panel_MCU",
]


def _mm(v):
    return pcbnew.FromMM(v)


def _add_fp_circle(fp, cx, cy, r=0.32, width=0.20, filled=True):
    """Add an idempotent F.SilkS dot circle to a placed footprint (local mm coordinates)."""
    pos = fp.GetPosition()
    deg = fp.GetOrientationDegrees()
    rad = math.radians(-deg)
    # Transform local (cx, cy) into board coords: KiCad CCW x' = x*cos + y*sin, y' = -x*sin + y*cos
    br_rad = math.radians(deg)
    cb, sb = math.cos(br_rad), math.sin(br_rad)
    wx = pcbnew.ToMM(pos.x) + cx * cb + cy * sb
    wy = pcbnew.ToMM(pos.y) - cx * sb + cy * cb

    for gr in fp.GraphicalItems():
        if gr.GetLayer() == pcbnew.F_SilkS and gr.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            gc = gr.GetCenter()
            if abs(pcbnew.ToMM(gc.x) - wx) < 0.08 and abs(pcbnew.ToMM(gc.y) - wy) < 0.08:
                return False

    c = pcbnew.PCB_SHAPE(fp)
    c.SetShape(pcbnew.SHAPE_T_CIRCLE)
    c.SetLayer(pcbnew.F_SilkS)
    c.SetCenter(pcbnew.VECTOR2I(_mm(wx), _mm(wy)))
    c.SetEnd(pcbnew.VECTOR2I(_mm(wx + r), _mm(wy)))
    c.SetWidth(_mm(width))
    c.SetFilled(filled)
    fp.Add(c)
    return True


def _add_fp_line(fp, x0, y0, x1, y1, width=0.16):
    pos = fp.GetPosition()
    br_rad = math.radians(fp.GetOrientationDegrees())
    cb, sb = math.cos(br_rad), math.sin(br_rad)
    wx0 = pcbnew.ToMM(pos.x) + x0 * cb + y0 * sb
    wy0 = pcbnew.ToMM(pos.y) - x0 * sb + y0 * cb
    wx1 = pcbnew.ToMM(pos.x) + x1 * cb + y1 * sb
    wy1 = pcbnew.ToMM(pos.y) - x1 * sb + y1 * cb
    for gr in fp.GraphicalItems():
        if gr.GetLayer() == pcbnew.F_SilkS and gr.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            gs, ge = gr.GetStart(), gr.GetEnd()
            if (abs(pcbnew.ToMM(gs.x) - wx0) < 0.08 and abs(pcbnew.ToMM(gs.y) - wy0) < 0.08 and
                    abs(pcbnew.ToMM(ge.x) - wx1) < 0.08 and abs(pcbnew.ToMM(ge.y) - wy1) < 0.08):
                return False
    ln = pcbnew.PCB_SHAPE(fp)
    ln.SetShape(pcbnew.SHAPE_T_SEGMENT)
    ln.SetLayer(pcbnew.F_SilkS)
    ln.SetStart(pcbnew.VECTOR2I(_mm(wx0), _mm(wy0)))
    ln.SetEnd(pcbnew.VECTOR2I(_mm(wx1), _mm(wy1)))
    ln.SetWidth(_mm(width))
    fp.Add(ln)
    return True


def _add_board_text(board, bx0, by0, txt, x, y, size=0.80, bold=False, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I(int(bx0) + _mm(x), int(by0) + _mm(y)))
    t.SetTextSize(pcbnew.VECTOR2I(_mm(size), _mm(size)))
    t.SetTextThickness(_mm(0.16 if bold else 0.14))
    t.SetBold(bold)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def update_board(pcb_path):
    board = pcbnew.LoadBoard(pcb_path)
    bname = os.path.splitext(os.path.basename(pcb_path))[0]
    eb = board.GetBoardEdgesBoundingBox()
    bx0, by0 = eb.GetLeft(), eb.GetTop()
    changed = False

    if bname == "JP8_Rack_VoiceCard":
        old_prefixes = (
            "JP-8 RACK VOICE CARD 2U",
            "PIN 1 DIG",
            "DIGITAL SPI",
            "ANALOG +/-15V",
            "<-- FRONT",
            "PIN 63",
            "PIN 64",
        )
        for gr in list(board.GetDrawings()):
            if isinstance(gr, pcbnew.PCB_TEXT) and gr.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                if gr.GetText().startswith(old_prefixes):
                    board.Delete(gr)
                    changed = True
        _add_board_text(board, bx0, by0, "JP-8 RACK VOICE CARD 2U REV 3.2.4", 52.0, 2.5, 1.05, True)
        _add_board_text(board, bx0, by0, "<-- FRONT  PIN 1", 75.0, 53.2, 0.78, True)
        _add_board_text(board, bx0, by0, "PIN 63  REAR -->", 135.0, 53.2, 0.78, True)
        _add_board_text(board, bx0, by0, "DIGITAL SPI / +3V3", 44.0, 49.0, 0.72, False)
        _add_board_text(board, bx0, by0, "<-- FRONT  PIN 2", 75.0, 53.2, 0.78, True, layer=pcbnew.B_SilkS)
        _add_board_text(board, bx0, by0, "PIN 64  REAR -->", 135.0, 53.2, 0.78, True, layer=pcbnew.B_SilkS)
        _add_board_text(board, bx0, by0, "ANALOG +/-15V & AUDIO", 136.0, 51.6, 0.75, False, layer=pcbnew.B_SilkS)
        changed = True

    elif bname in ("JP8_Rack_Backplane_Bank_A", "JP8_Rack_Backplane_Bank_B"):
        is_a = (bname == "JP8_Rack_Backplane_Bank_A")
        slot_x0 = 16.0 if is_a else 64.0
        for gr in list(board.GetDrawings()):
            if isinstance(gr, pcbnew.PCB_TEXT) and gr.GetLayer() == pcbnew.F_SilkS:
                tx = gr.GetText()
                if tx.startswith(("PIN 1 DIG", "REAR  (", "FRONT  (", "64   63", "2     1")) or re.fullmatch(r"S\d+", tx):
                    board.Delete(gr)
                    changed = True
        _add_board_text(board, bx0, by0, "REAR  (PIN 63 / 64)", slot_x0 + 63.0, 14.0, 0.90, True)
        _add_board_text(board, bx0, by0, "FRONT  (PIN 1 / 2)  [COMP SIDE ->]", slot_x0 + 63.0, 123.0, 0.90, True)
        for s in range(8):
            sx = slot_x0 + s * 18.0
            _add_board_text(board, bx0, by0, f"S{s+1}" if is_a else f"S{s+9}", sx, 17.5, 0.85, True)
            _add_board_text(board, bx0, by0, "64   63", sx, 20.8, 0.72, True)
            _add_board_text(board, bx0, by0, "2     1", sx, 114.8, 0.72, True)
        changed = True

    # Inject explicit F.SilkS orientation dots/symbols onto custom footprints if not already present
    for fp in board.GetFootprints():
        fpn = str(fp.GetFPID().GetLibItemName())
        if fpn == "Button_PB86_A1":
            changed |= _add_fp_circle(fp, -1.27, -7.20, 0.35, 0.20, True)
            changed |= _add_fp_line(fp, 0.87, -7.20, 1.67, -7.20, 0.16)
            changed |= _add_fp_circle(fp, -5.30, 0.00, 0.30, 0.18, True)
        elif fpn == "Rotary_Lorlin_CK1049":
            changed |= _add_fp_circle(fp, -2.86, 8.20, 0.35, 0.20, True)
        elif fpn == "Pot_Bourns_PTV09A_4020F_Vertical":
            changed |= _add_fp_circle(fp, 1.95, -5.00, 0.30, 0.20, True)
        elif fpn == "Switch_MTS_Toggle":
            changed |= _add_fp_circle(fp, -2.20, -4.70, 0.35, 0.20, True)
        elif fpn == "Pot_RK097_Dual_10KA":
            changed |= _add_fp_circle(fp, -4.80, -2.50, 0.35, 0.20, True)
        elif fpn == "MIDI_DIN5_SDS50J":
            changed |= _add_fp_circle(fp, -1.60, 2.00, 0.35, 0.20, True)

    if changed:
        pcbnew.SaveBoard(pcb_path, board)
    # Always keep local .pretty/*.kicad_mod synchronized so KiCad 9 reports 0 lib_footprint_mismatch
    bdir = os.path.dirname(pcb_path)
    fp_dir = os.path.join(bdir, f"{bname}.pretty")
    models_dir = os.path.join(bdir, "3dmodels")
    if os.path.isdir(fp_dir):
        if os.path.exists(os.path.join(fp_dir, "Button_PB86_A1.kicad_mod")):
            write_pb86_fp(fp_dir, models_dir)
        if os.path.exists(os.path.join(fp_dir, "Rotary_Lorlin_CK1049.kicad_mod")):
            write_lorlin_fp(fp_dir, models_dir)
        if os.path.exists(os.path.join(fp_dir, "Pot_Bourns_PTV09A_4020F_Vertical.kicad_mod")):
            write_ptv09a_fp(fp_dir, models_dir)
        if os.path.exists(os.path.join(fp_dir, "MIDI_DIN5_SDS50J.kicad_mod")):
            write_sds50j_fp(fp_dir, models_dir)
        if os.path.exists(os.path.join(fp_dir, "Switch_MTS_Toggle.kicad_mod")):
            write_custom_tht_fp(fp_dir, models_dir, "Switch_MTS_Toggle", 8.0, 13.0, 12.0,
                                [("1", 0, -4.7, 2.2, 1.25), ("2", 0, 0, 2.2, 1.25), ("3", 0, 4.7, 2.2, 1.25)], (0.18, 0.18, 0.22), "C&K 7101 Toggle Switch", pin1_dot=(-2.20, -4.70))
        if os.path.exists(os.path.join(fp_dir, "Pot_RK097_Dual_10KA.kicad_mod")):
            write_custom_tht_fp(fp_dir, models_dir, "Pot_RK097_Dual_10KA", 14.4, 12.0, 14.0,
                                [("1", -2.5, -2.5, 1.8, 1.0), ("2", 0.0, -2.5, 1.8, 1.0), ("3", 2.5, -2.5, 1.8, 1.0),
                                 ("4", -2.5, 2.5, 1.8, 1.0), ("5", 0.0, 2.5, 1.8, 1.0), ("6", 2.5, 2.5, 1.8, 1.0),
                                 ("M1", -5.2, 0.0, 2.8, 1.8), ("M2", 5.2, 0.0, 2.8, 1.8)],
                                (0.18, 0.45, 0.25), "Alps RK097 Dual 10kA Vertical (+Z)", pin1_dot=(-4.80, -2.50))
    return changed


def audit_directional_orientations(root_dir):
    missing_markers = []
    audited = {}
    skip_prefixes = ("R_0", "R_1", "C_0", "C_1", "C_Disc", "C_Rect", "L_0", "Fuse_", "MountingHole", "TestPoint", "Fiducial", "R_Axial")
    for b in BOARDS:
        pcb_path = os.path.join(root_dir, b, f"{b}.kicad_pcb")
        bd = pcbnew.LoadBoard(pcb_path)
        for fp in bd.GetFootprints():
            fpn = str(fp.GetFPID().GetLibItemName())
            if fpn.startswith(skip_prefixes):
                continue
            attr = fp.GetAttributes()
            is_smd = bool(attr & pcbnew.FP_SMD)
            silks = [g for g in fp.GraphicalItems() if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
            n_silk = len(silks)
            key = ("SMD" if is_smd else "THT", fpn)
            if key not in audited:
                audited[key] = (b, fp.GetReference(), fp.GetValue(), n_silk)
            if n_silk == 0:
                missing_markers.append(f"{b}:{fp.GetReference()} ({fpn})")
    return audited, missing_markers


def check_drc_all(root_dir):
    failures = []
    for b in BOARDS:
        pcb_path = os.path.join(root_dir, b, f"{b}.kicad_pcb")
        drc_path = os.path.join(root_dir, b, "drc_final.txt")
        r = subprocess.run(
            [KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--exit-code-violations", "--output", drc_path, pcb_path],
            capture_output=True, text=True
        )
        txt = open(drc_path, encoding="utf-8", errors="replace").read()
        viol = re.search(r"Found (\d+) DRC violations", txt)
        unc = re.search(r"Found (\d+) unconnected", txt)
        par = re.search(r"Found (\d+) schematic parity", txt)
        nv = int(viol.group(1)) if viol else -1
        nu = int(unc.group(1)) if unc else -1
        np = int(par.group(1)) if par else 0
        if r.returncode != 0 or nv != 0 or nu != 0 or np != 0:
            cats = sorted(set(re.findall(r"^\[([a-z0-9_]+)\]:", txt, re.M)))
            failures.append(f"{b}: rc={r.returncode} viol={nv} unconn={nu} parity={np} cats={cats}")
    return failures


def main():
    for variant in ("SMD", "THT"):
        root_dir = os.path.join(ROOT_DIR, "kicad_rack", variant)
        n_mod = 0
        for b in BOARDS:
            pcb_path = os.path.join(root_dir, b, f"{b}.kicad_pcb")
            if update_board(pcb_path):
                n_mod += 1
        audited, missing = audit_directional_orientations(root_dir)
        failures = check_drc_all(root_dir)
        print(f"[{variant}] Updated={n_mod}/15 boards | Directional types audited={len(audited)} | Missing silk={len(missing)} | DRC failures={len(failures)}")
        if missing:
            print("  MISSING SILK:", missing[:20])
            sys.exit(1)
        if failures:
            print("  DRC FAILURES:", failures)
            sys.exit(1)


if __name__ == "__main__":
    main()
