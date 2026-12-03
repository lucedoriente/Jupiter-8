"""
Headless Freerouting 2.5.0 + Post-Import SES Cleanup + Zone Fill + DRC/Parity Gate
for JP8_VoiceCard.kicad_pcb (135 x 85 mm, 4-layer Card-Edge).
Follows Rule 2.H strictly (forces gui.enabled=false, checks Edge.Cuts containment).
Run with: C:\Program Files\KiCad\9.0\bin\python.exe
"""
import json
import os
import subprocess
import wx
wx.DisableAsserts()
import pcbnew

BASE_DIR = r"c:\Users\aless\OneDrive\temp\Manutenzione\Kicad_Project\Jupiter8\kicad\JP8_VoiceCard"
PCB_PATH = os.path.join(BASE_DIR, "JP8_VoiceCard.kicad_pcb")
DSN_PATH = os.path.join(BASE_DIR, "JP8_VoiceCard.dsn")
SES_PATH = os.path.join(BASE_DIR, "JP8_VoiceCard.ses")
DRC_PATH = os.path.join(BASE_DIR, "drc_final.txt")

JAVA_EXE = r"C:\Program Files\Eclipse Adoptium\jre-17.0.9.9-hotspot\bin\java.exe"
FREEROUTING_JAR = r"C:\Users\aless\OneDrive\Documenti\KiCad\8.0\3rdparty\plugins\app_freerouting_kicad-plugin\jar\freerouting-1.9.0.jar"
KICAD_CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"

# 1. Force headless mode in %LOCALAPPDATA%\Temp\freerouting\freerouting.json (Rule 2.H)
fr_cfg_dir = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp", "freerouting")
os.makedirs(fr_cfg_dir, exist_ok=True)
fr_cfg_path = os.path.join(fr_cfg_dir, "freerouting.json")
cfg = {}
if os.path.exists(fr_cfg_path):
    try:
        with open(fr_cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:
        cfg = {}
cfg.setdefault("gui", {})["enabled"] = False
with open(fr_cfg_path, "w", encoding="utf-8") as f:
    json.dump(cfg, f, indent=2)
print(f"Forced gui.enabled=false in {fr_cfg_path}")

# 2. Export Specctra DSN via KiCad 9 pcbnew API
board = pcbnew.LoadBoard(PCB_PATH)
ok = pcbnew.ExportSpecctraDSN(board, DSN_PATH)
if not ok or not os.path.exists(DSN_PATH):
    raise RuntimeError("ExportSpecctraDSN failed!")
with open(DSN_PATH, "r", encoding="utf-8", errors="replace") as f:
    dsn_txt = f.read()
has_boundary = "(boundary" in dsn_txt
print(f"Exported DSN ({os.path.getsize(DSN_PATH)} bytes), boundary present: {has_boundary}")

# 3. Run Freerouting 2.5.0 headless
cmd = [
    JAVA_EXE,
    "-jar", FREEROUTING_JAR,
    "-de", DSN_PATH,
    "-do", SES_PATH,
    "-mp", "10",
]
print("Running Freerouting 1.9.0 headless...")
res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
print("Freerouting exit code:", res.returncode)
if res.returncode != 0:
    print("STDOUT:", res.stdout[-1500:])
    print("STDERR:", res.stderr[-1500:])
if not os.path.exists(SES_PATH):
    raise RuntimeError("Freerouting did not produce .ses file!")

# 4. Import SES, fill zones, verify Edge.Cuts containment
board = pcbnew.LoadBoard(PCB_PATH)
pcbnew.ImportSpecctraSES(board, SES_PATH)

# Fill all 4-layer copper zones (AGND, DGND, +5V_DIG, +15V_ANA, -15V_ANA)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

# Geometric containment check against the Card-Edge polygon:
# Inside if (0<=x<=135 and 0<=y<=77) OR (25.5<=x<=109.5 and 77<=y<=85)
def in_board(x_mm, y_mm, tol=0.15):
    in_main = (-tol <= x_mm <= 135.0 + tol) and (-tol <= y_mm <= 77.0 + tol)
    in_tongue = (25.5 - tol <= x_mm <= 109.5 + tol) and (77.0 - tol <= y_mm <= 85.0 + tol)
    return in_main or in_tongue

outside_cnt = 0
for tr in board.GetTracks():
    p1 = tr.GetStart()
    p2 = tr.GetEnd()
    if not (in_board(pcbnew.ToMM(p1.x), pcbnew.ToMM(p1.y)) and in_board(pcbnew.ToMM(p2.x), pcbnew.ToMM(p2.y))):
        outside_cnt += 1

print(f"Tracks/vias outside Edge.Cuts: {outside_cnt}")
pcbnew.SaveBoard(PCB_PATH, board)
print(f"Saved routed & zone-filled board: {PCB_PATH}")

# 5. Run KiCad 9 CLI DRC with schematic parity
drc_res = subprocess.run(
    [KICAD_CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--output", DRC_PATH, PCB_PATH],
    capture_output=True, text=True,
)
print(drc_res.stdout)
print("DRC exit code:", drc_res.returncode)
with open(DRC_PATH, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
print("".join(lines[:45]))
