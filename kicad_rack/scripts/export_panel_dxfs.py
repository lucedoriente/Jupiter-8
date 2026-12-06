#!/usr/bin/env python3
"""
Generate 5 production 1:1 mm DXF R12 mechanical panel drawings in docs/mechanical_dxf/
by reading actual routed .kicad_pcb footprint coordinates via KiCad 9 pcbnew:
  1. Panel_7U_Front_Left_Right.dxf  (482.6 x 310.0 mm)
  2. Rack_1U_Front.dxf              (482.6 x  44.0 mm)
  3. Rack_1U_Rear.dxf               (482.6 x  44.0 mm)
  4. Rack_2U_Voice_Rear.dxf         (482.6 x  88.0 mm)
  5. Rack_2U_PSU_Rear.dxf           (482.6 x  88.0 mm)

All cutouts are verified programmatically (within panel outline, zero overlaps).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe kicad_rack/scripts/export_panel_dxfs.py
"""
import argparse
import os
import sys
import math
import wx
wx.DisableAsserts()
import pcbnew

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))


class DxfWriter:
    """Minimal pure-Python 1:1 mm AutoCAD R12 DXF generator with geometric bbox verification."""

    def __init__(self, width_mm, height_mm):
        self.w = float(width_mm)
        self.h = float(height_mm)
        self.entities = []
        self.cutout_boxes = []  # (label, x0, y0, x1, y1) inside panel coords (0,0 = bottom-left)
        self.add_rect(0.0, 0.0, self.w, self.h, layer="OUTLINE", record=False)

    def _to_dxf_y(self, pcb_y_from_top, board_h=None):
        """Convert PCB top-down Y relative to panel bottom-left (panel centered vertically)."""
        if board_h is None:
            return self.h - pcb_y_from_top
        y_off = (self.h - board_h) / 2.0
        return self.h - (y_off + pcb_y_from_top)

    def add_line(self, x1, y1, x2, y2, layer="CUTOUT"):
        self.entities.append(
            f"0\nLINE\n8\n{layer}\n"
            f"10\n{x1:.3f}\n20\n{y1:.3f}\n30\n0.000\n"
            f"11\n{x2:.3f}\n21\n{y2:.3f}\n31\n0.000\n"
        )

    def add_circle(self, cx, cy, dia, layer="CUTOUT", label="", record=True):
        r = dia / 2.0
        self.entities.append(
            f"0\nCIRCLE\n8\n{layer}\n"
            f"10\n{cx:.3f}\n20\n{cy:.3f}\n30\n0.000\n"
            f"40\n{r:.3f}\n"
        )
        if record:
            self.cutout_boxes.append(("circle", label or f"C@{cx:.1f},{cy:.1f}", cx, cy, r))

    def add_rect(self, x0, y0, w, h, layer="CUTOUT", label="", record=True):
        """Add axis-aligned rectangle with bottom-left (x0, y0), width w, height h."""
        pts = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
        for i in range(4):
            p1, p2 = pts[i], pts[(i + 1) % 4]
            self.add_line(p1[0], p1[1], p2[0], p2[1], layer=layer)
        if record:
            self.cutout_boxes.append(("rect", label or f"R@{x0:.1f},{y0:.1f}", x0, y0, x0 + w, y0 + h))

    def add_centered_rect(self, cx, cy, w, h, layer="CUTOUT", label="", record=True):
        self.add_rect(cx - w / 2.0, cy - h / 2.0, w, h, layer=layer, label=label, record=record)

    def add_slot_v(self, cx, cy, w, length, layer="CUTOUT", label=""):
        """Vertical slot (rounded rectangle approximated with straight sides + semicircle ends)."""
        r = w / 2.0
        half_len = length / 2.0 - r
        self.add_line(cx - r, cy - half_len, cx - r, cy + half_len, layer=layer)
        self.add_line(cx + r, cy - half_len, cx + r, cy + half_len, layer=layer)
        self.entities.append(f"0\nARC\n8\n{layer}\n10\n{cx:.3f}\n20\n{cy + half_len:.3f}\n30\n0.000\n40\n{r:.3f}\n50\n0.0\n51\n180.0\n")
        self.entities.append(f"0\nARC\n8\n{layer}\n10\n{cx:.3f}\n20\n{cy - half_len:.3f}\n30\n0.000\n40\n{r:.3f}\n50\n180.0\n51\n360.0\n")
        self.cutout_boxes.append(("rect", label or f"SV@{cx:.1f},{cy:.1f}", cx - r, cy - length / 2.0, cx + r, cy + length / 2.0))

    def add_slot_h(self, cx, cy, length, h, layer="CUTOUT", label=""):
        """Horizontal slot (e.g., 19-inch rack mount ears)."""
        r = h / 2.0
        half_len = length / 2.0 - r
        self.add_line(cx - half_len, cy - r, cx + half_len, cy - r, layer=layer)
        self.add_line(cx - half_len, cy + r, cx + half_len, cy + r, layer=layer)
        self.entities.append(f"0\nARC\n8\n{layer}\n10\n{cx + half_len:.3f}\n20\n{cy:.3f}\n30\n0.000\n40\n{r:.3f}\n50\n270.0\n51\n90.0\n")
        self.entities.append(f"0\nARC\n8\n{layer}\n10\n{cx - half_len:.3f}\n20\n{cy:.3f}\n30\n0.000\n40\n{r:.3f}\n50\n90.0\n51\n270.0\n")
        self.cutout_boxes.append(("rect", label or f"SH@{cx:.1f},{cy:.1f}", cx - length / 2.0, cy - r, cx + length / 2.0, cy + r))

    def add_eia_rack_ears(self, u_height):
        """Standard 19-inch EIA-310 rack mount ear slots at X=8.75 / 473.85 (465.1mm hole pitch)."""
        x_ears = (8.75, self.w - 8.75)
        if u_height == 1:
            ys = (12.0, self.h - 12.0)
        elif u_height == 2:
            ys = (12.0, self.h - 12.0)
        else:
            ys = (15.0, self.h / 2.0, self.h - 15.0)
        for ex in x_ears:
            for ey in ys:
                self.add_slot_h(ex, ey, 10.5, 6.5, layer="MOUNT_EIA", label=f"EIA@{ex:.1f},{ey:.1f}")

    def verify(self, fname):
        errs = []
        if not self.entities:
            errs.append(f"[{fname}] Empty DXF")
        bboxes = []
        for shp in self.cutout_boxes:
            if shp[0] == "circle":
                _, lbl, cx, cy, r = shp
                x0, y0, x1, y1 = cx - r, cy - r, cx + r, cy + r
            else:
                _, lbl, x0, y0, x1, y1 = shp
            if x0 < 0.0 or y0 < 0.0 or x1 > self.w or y1 > self.h:
                errs.append(f"[{fname}] Cutout {lbl} [{x0:.2f},{y0:.2f}..{x1:.2f},{y1:.2f}] outside {self.w}x{self.h}")
            bboxes.append((shp, x0, y0, x1, y1))
        for i in range(len(bboxes)):
            s1, ax0, ay0, ax1, ay1 = bboxes[i]
            for j in range(i + 1, len(bboxes)):
                s2, bx0, by0, bx1, by1 = bboxes[j]
                if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                    if s1[0] == "circle" and s2[0] == "circle":
                        dx, dy = s1[2] - s2[2], s1[3] - s2[3]
                        if (dx * dx + dy * dy) >= (s1[4] + s2[4]) ** 2:
                            continue
                    errs.append(f"[{fname}] Overlapping cutouts {s1[1]} and {s2[1]}")
        if errs:
            raise RuntimeError("\n".join(errs))

    def write(self, path):
        self.verify(os.path.basename(path))
        dxf = (
            "0\nSECTION\n2\nHEADER\n"
            "9\n$ACADVER\n1\nAC1009\n"
            "9\n$INSUNITS\n70\n4\n"
            "0\nENDSEC\n"
            "0\nSECTION\n2\nTABLES\n0\nENDSEC\n"
            "0\nSECTION\n2\nBLOCKS\n0\nENDSEC\n"
            "0\nSECTION\n2\nENTITIES\n"
            + "".join(self.entities) +
            "0\nENDSEC\n0\nEOF\n"
        )
        with open(path, "w", encoding="ascii") as f:
            f.write(dxf)
        return len(self.entities), len(self.cutout_boxes)


def _board_dims(board):
    eb = board.GetBoardEdgesBoundingBox()
    return pcbnew.ToMM(eb.GetLeft()), pcbnew.ToMM(eb.GetTop()), pcbnew.ToMM(eb.GetWidth()), pcbnew.ToMM(eb.GetHeight())


def _rot_pt(dx, dy, deg):
    """Rotate local (dx, dy) around origin using KiCad CCW orientation (deg)."""
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    # KiCad Y-down CCW: x' = x*cos + y*sin, y' = -x*sin + y*cos
    return dx * c + dy * s, -dx * s + dy * c


def export_all(smd_root, tht_root, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    summary = []
    # Standard rear PCB mounting top surface height = 11.0 mm (9.4mm M3 standoff + 1.6mm FR4 PCB thickness)
    PCB_TOP_Y = 11.0

    # 1. Panel_7U_Front_Left_Right.dxf (482.6 x 310.0 mm)
    dxf_7u = DxfWriter(482.6, 310.0)
    dxf_7u.add_eia_rack_ears(7)
    # Usable 19" rail width = 445mm -> centered at X=18.8..463.8; Left=18.8..233.8, Right=248.8..463.8 (15mm center stile)
    for bname, x_off in [("JP8_Rack_Panel_Left", 18.8), ("JP8_Rack_Panel_Right", 248.8)]:
        bd = pcbnew.LoadBoard(os.path.join(smd_root, bname, f"{bname}.kicad_pcb"))
        bx0, by0, bw, bh = _board_dims(bd)
        y_off = (310.0 - bh) / 2.0
        for fp in bd.GetFootprints():
            ref = fp.GetReference()
            fpn = str(fp.GetFPID().GetLibItemName())
            px = pcbnew.ToMM(fp.GetPosition().x) - bx0
            py = pcbnew.ToMM(fp.GetPosition().y) - by0
            deg = fp.GetOrientationDegrees()
            if "PTA6043" in fpn:
                odx, ody = _rot_pt(36.75, 1.75, deg)
                cx, cy = x_off + px + odx, 310.0 - (y_off + py + ody)
                dxf_7u.add_slot_v(cx, cy, 2.5, 64.0, label=f"{bname}:{ref}_SLOT")
            elif "PTV09A" in fpn:
                odx, ody = _rot_pt(7.0, -2.5, deg)
                cx, cy = x_off + px + odx, 310.0 - (y_off + py + ody)
                dxf_7u.add_circle(cx, cy, 7.2, label=f"{bname}:{ref}_POT")
            elif "Lorlin" in fpn:
                cx, cy = x_off + px, 310.0 - (y_off + py)
                dxf_7u.add_circle(cx, cy, 10.2, label=f"{bname}:{ref}_ROT")
            elif "Switch_MTS_Toggle" in fpn:
                cx, cy = x_off + px, 310.0 - (y_off + py)
                dxf_7u.add_circle(cx, cy, 6.6, label=f"{bname}:{ref}_TOG")
            elif "PB86" in fpn:
                cx, cy = x_off + px, 310.0 - (y_off + py)
                dxf_7u.add_centered_rect(cx, cy, 13.0, 17.6, label=f"{bname}:{ref}_CAP")
            elif "DA04-11" in fpn:
                odx, ody = _rot_pt(6.35, 8.89, deg)
                cx, cy = x_off + px + odx, 310.0 - (y_off + py + ody)
                dxf_7u.add_centered_rect(cx, cy, 20.8, 16.6, label=f"{bname}:{ref}_DISP")
            elif fpn.startswith("MountingHole") or ref.startswith("H"):
                cx, cy = x_off + px, 310.0 - (y_off + py)
                dxf_7u.add_circle(cx, cy, 3.4, layer="MOUNT_PCB", label=f"{bname}:{ref}_M3")
    p1 = os.path.join(out_dir, "Panel_7U_Front_Left_Right.dxf")
    summary.append(("Panel_7U_Front_Left_Right.dxf", *dxf_7u.write(p1)))

    # 2. Rack_1U_Front.dxf (482.6 x 44.0 mm) — NJ3FD-V true bore dy=+5.72mm, Dia=12.0mm, panel thickness 1.2-1.5mm max!
    dxf_1f = DxfWriter(482.6, 44.0)
    dxf_1f.add_eia_rack_ears(1)
    bd_1f = pcbnew.LoadBoard(os.path.join(smd_root, "JP8_Rack_1U_Front", "JP8_Rack_1U_Front.kicad_pcb"))
    bx0, by0, bw, bh = _board_dims(bd_1f)
    x_off_1f = (482.6 - bw) / 2.0
    y_off_1f = (44.0 - bh) / 2.0
    for fp in bd_1f.GetFootprints():
        ref = fp.GetReference()
        fpn = str(fp.GetFPID().GetLibItemName())
        px = pcbnew.ToMM(fp.GetPosition().x) - bx0
        py = pcbnew.ToMM(fp.GetPosition().y) - by0
        deg = fp.GetOrientationDegrees()
        if "NJ3FD" in fpn:
            odx, ody = _rot_pt(0.0, 5.72, deg)
            cx, cy = x_off_1f + px + odx, 44.0 - (y_off_1f + py + ody)
            dxf_1f.add_circle(cx, cy, 12.0, label=f"1U_Front:{ref}_NJ3FD")
        elif "PTV09A" in fpn or "Pot" in fpn:
            cx, cy = x_off_1f + px, 44.0 - (y_off_1f + py)
            dxf_1f.add_circle(cx, cy, 7.2, label=f"1U_Front:{ref}_POT")
        elif fpn.startswith("LED_"):
            cx, cy = x_off_1f + px, 44.0 - (y_off_1f + py)
            dxf_1f.add_circle(cx, cy, 3.2, label=f"1U_Front:{ref}_LED")
        elif fpn.startswith("MountingHole") or ref.startswith("H"):
            cx, cy = x_off_1f + px, 44.0 - (y_off_1f + py)
            dxf_1f.add_circle(cx, cy, 3.4, layer="MOUNT_PCB", label=f"1U_Front:{ref}_M3")
    p2 = os.path.join(out_dir, "Rack_1U_Front.dxf")
    summary.append(("Rack_1U_Front.dxf", *dxf_1f.write(p2)))

    def build_1u_rear_dxf(root_dir, x_offsets, fname):
        """1U Rear DXF using exact PCB_TOP_Y=11.0mm + datasheet jack/RJ45/DIN5/USB-C centerline heights + Weipu SP2112/P5."""
        dxf_1r = DxfWriter(482.6, 44.0)
        dxf_1r.add_eia_rack_ears(1)
        for bname, x_off in x_offsets:
            bd = pcbnew.LoadBoard(os.path.join(root_dir, bname, f"{bname}.kicad_pcb"))
            bx0, _, _, _ = _board_dims(bd)
            for fp in bd.GetFootprints():
                ref = fp.GetReference()
                fpn = str(fp.GetFPID().GetLibItemName())
                px = pcbnew.ToMM(fp.GetPosition().x) - bx0
                deg = fp.GetOrientationDegrees()
                if "NRJ6HF" in fpn:
                    odx, _ = _rot_pt(20.0, 7.230, deg)
                    dxf_1r.add_circle(x_off + px + odx, PCB_TOP_Y + 6.30, 12.0, label=f"{bname}:{ref}_NRJ6HF")
                elif "SDS50J" in fpn:
                    odx, _ = _rot_pt(7.5, 0.0, deg)
                    dxf_1r.add_circle(x_off + px + odx, PCB_TOP_Y + 10.00, 15.5, label=f"{bname}:{ref}_MIDI")
                elif "RJ45" in fpn:
                    odx, _ = _rot_pt(3.560, 0.0, deg)
                    dxf_1r.add_centered_rect(x_off + px + odx, PCB_TOP_Y + 6.70, 16.5, 13.8, label=f"{bname}:{ref}_RJ45")
                elif "USB_C" in fpn:
                    dxf_1r.add_slot_h(x_off + px, PCB_TOP_Y + 1.60, 9.8, 3.8, label=f"{bname}:{ref}_USBC")
        # Weipu SP2112/P5 sits at X=35.0, Y=25.5 (M21 nut bottom Y=12.0 > PCB_TOP_Y=11.0; top Y=39.0 < 44.0) with Logic_Audio C9 moved cleanly to ~X=38..42, Y=48..52
        dxf_1r.add_circle(35.0, 25.5, 21.0, label="Weipu_SP2112_P5_DC_IN")
        p_out = os.path.join(out_dir, fname)
        summary.append((fname, *dxf_1r.write(p_out)))

    def build_2u_voice_rear_dxf(root_dir, x_offsets, fname):
        """2U Voice Rear DXF using exact PCB_TOP_Y=11.0mm + Weipu SP2112/P5 at (48.5, 64.0) + 2x 60x60x15mm slim fans at (115, 195, Y=57)."""
        dxf_2v = DxfWriter(482.6, 88.0)
        dxf_2v.add_eia_rack_ears(2)
        for bname, x_off in x_offsets:
            bd = pcbnew.LoadBoard(os.path.join(root_dir, bname, f"{bname}.kicad_pcb"))
            bx0, _, _, _ = _board_dims(bd)
            for fp in bd.GetFootprints():
                ref = fp.GetReference()
                fpn = str(fp.GetFPID().GetLibItemName())
                px = pcbnew.ToMM(fp.GetPosition().x) - bx0
                deg = fp.GetOrientationDegrees()
                if "NRJ6HF" in fpn:
                    odx, _ = _rot_pt(20.0, 7.230, deg)
                    dxf_2v.add_circle(x_off + px + odx, PCB_TOP_Y + 6.30, 12.0, label=f"{bname}:{ref}_NRJ6HF")
                elif "RJ45" in fpn:
                    odx, _ = _rot_pt(3.560, 0.0, deg)
                    dxf_2v.add_centered_rect(x_off + px + odx, PCB_TOP_Y + 6.70, 16.5, 13.8, label=f"{bname}:{ref}_RJ45")
        # Upper half: Weipu SP2112/P5 above Voice_Reg J1 (X=48.5, Y=64.0) + 2x 60x60x15mm slim fans at X=115.0 & X=195.0, Y=57.0 (Voice_Reg recessed +10mm on chassis standoffs for >=7mm rear fan clearance)
        dxf_2v.add_circle(48.5, 64.0, 21.0, label="Weipu_SP2112_P5_DC_IN")
        for fn_i, fx in enumerate((115.0, 195.0), 1):
            dxf_2v.add_circle(fx, 57.0, 56.0, label=f"Slim6015_60mm_Fan{fn_i}")
            for sx in (-25.0, 25.0):
                for sy in (-25.0, 25.0):
                    dxf_2v.add_circle(fx + sx, 57.0 + sy, 4.5, layer="MOUNT_FAN", label=f"Fan{fn_i}_M4_{sx}_{sy}")
        p_out = os.path.join(out_dir, fname)
        summary.append((fname, *dxf_2v.write(p_out)))

    # 3 & 4. SMD Rear DXFs
    build_1u_rear_dxf(smd_root, [("JP8_Rack_Logic_Audio", 19.0), ("JP8_Rack_Logic_CPU", 152.0), ("JP8_Rack_Logic_IO", 277.0)], "Rack_1U_Rear.dxf")
    build_2u_voice_rear_dxf(smd_root, [("JP8_Rack_Voice_Reg", 20.0), ("JP8_Rack_Voice_Ctrl", 172.0), ("JP8_Rack_Voice_Sum", 332.0)], "Rack_2U_Voice_Rear.dxf")

    # 5 & 6. THT Rear DXFs (134/148/125mm wider THT boards)
    if os.path.isdir(tht_root):
        build_1u_rear_dxf(tht_root, [("JP8_Rack_Logic_Audio", 19.0), ("JP8_Rack_Logic_CPU", 156.0), ("JP8_Rack_Logic_IO", 278.0)], "Rack_1U_Rear_THT.dxf")
        build_2u_voice_rear_dxf(tht_root, [("JP8_Rack_Voice_Reg", 19.0), ("JP8_Rack_Voice_Ctrl", 170.0), ("JP8_Rack_Voice_Sum", 323.0)], "Rack_2U_Voice_Rear_THT.dxf")

    # 7. Rack_2U_PSU_Rear.dxf (482.6 x 88.0 mm): IEC C14 + Mains Switch + 5x Weipu SP2112/S5 DC Outputs
    dxf_2p = DxfWriter(482.6, 88.0)
    dxf_2p.add_eia_rack_ears(2)
    dxf_2p.add_centered_rect(55.0, 44.0, 27.5, 20.0, label="IEC_C14_Mains_Inlet")
    dxf_2p.add_circle(35.0, 44.0, 3.2, layer="MOUNT_AC", label="IEC_M3_L")
    dxf_2p.add_circle(75.0, 44.0, 3.2, layer="MOUNT_AC", label="IEC_M3_R")
    dxf_2p.add_centered_rect(112.0, 44.0, 19.2, 13.0, label="Mains_Rocker_SW")
    for idx_w, wlbl in enumerate(["LOGIC_1U", "VOICE_1", "VOICE_2", "VOICE_3", "VOICE_4"]):
        wx_p = 185.0 + idx_w * 52.0
        dxf_2p.add_circle(wx_p, 44.0, 21.0, label=f"Weipu_SP2112_S5_{wlbl}")
    p5 = os.path.join(out_dir, "Rack_2U_PSU_Rear.dxf")
    summary.append(("Rack_2U_PSU_Rear.dxf", *dxf_2p.write(p5)))

    for fn, n_ent, n_cut in summary:
        print(f"[DXF] {fn}: {n_ent} entities, {n_cut} cutouts verified inside panel outline with 0 overlaps")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smd-root", default=os.path.join(ROOT_DIR, "kicad_rack", "SMD"))
    ap.add_argument("--tht-root", default=os.path.join(ROOT_DIR, "kicad_rack", "THT"))
    ap.add_argument("--out-dir", default=os.path.join(ROOT_DIR, "docs", "mechanical_dxf"))
    args = ap.parse_args()
    export_all(os.path.abspath(args.smd_root), os.path.abspath(args.tht_root), os.path.abspath(args.out_dir))
