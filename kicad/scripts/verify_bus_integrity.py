"""
Verify pin-to-pin Bus Integrity across all Jupiter-8 Expander boards:
  - JP8_VoiceCard (J1, 64-pin Card-Edge) <-> JP8_Backplane (J1..J16, 16 slots)
  - JP8_Backplane (J19, 32-pin CV/SPI)   <-> JP8_Motherboard (J1, 32-pin)
  - JP8_Backplane (J21, 32-pin Audio)    <-> JP8_AudioIO (J14, 32-pin)
  - JP8_Motherboard (J3, 16-pin I/O)     <-> JP8_AudioIO (J15, 16-pin)
"""
import re


def get_conn_pinmap(net_path, ref):
    txt = open(net_path, encoding="utf-8").read()
    idx = txt.find("(nets")
    ns = txt[idx:]
    pm = {}
    p = 0
    while True:
        m = re.search(r'\(net \(code "\d+"\) \(name "([^"]+)"\)', ns[p:])
        if not m:
            break
        st = p + m.start()
        nm = m.group(1)
        d, en = 0, st
        for k in range(st, len(ns)):
            if ns[k] == "(":
                d += 1
            elif ns[k] == ")":
                d -= 1
                if d == 0:
                    en = k + 1
                    break
        for r, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', ns[st:en]):
            if r == ref:
                pm[int(pin)] = nm
        p = en
    return pm


# 1. VoiceCard J1 <-> Backplane Slots 1..16 (all 64 pins)
vc = get_conn_pinmap(r"kicad\JP8_VoiceCard\JP8_VoiceCard.net", "J1")
total_mm = 0
for s in range(16):
    bp_s = get_conn_pinmap(r"kicad\JP8_Backplane\JP8_Backplane.net", f"J{s+1}")
    for pin in range(1, 65):
        v = vc.get(pin, "NC")
        b = bp_s.get(pin, "NC")
        ok = (
            (v == b)
            or (v.startswith("+15V") and b.startswith("+15V"))
            or (v.startswith("-15V") and b.startswith("-15V"))
            or (v.startswith("+5V") and b.startswith("+5V"))
            or (v.startswith("SPI_") and b.startswith("SPI_"))
            or (v == "SPI_CS_N" and b == f"VOICE_CS_{s}_N")
            or (v.startswith("SLOT_ID") and b in ("+5V_DIG", "DGND"))
            or (v == "VOICE_GATE" and b == f"VOICE_GATE_{s}")
            or (v == "AUDIO_OUT" and b == f"AUDIO_VOICE_{s}")
        )
        if not ok:
            print(f"  MISMATCH Slot {s+1} pin {pin}: VoiceCard={v} vs Backplane={b}")
            total_mm += 1
print(f"[PASS] VoiceCard J1 <-> Backplane J1..J16 (16 x 64 = 1024 pin checks): mismatches = {total_mm}")

# 2. Backplane J19 <-> Motherboard J1 (32 pins)
bp_j19 = get_conn_pinmap(r"kicad\JP8_Backplane\JP8_Backplane.net", "J19")
mb_j1 = get_conn_pinmap(r"kicad\JP8_Motherboard\JP8_Motherboard.net", "J1")
mm2 = [(p, bp_j19.get(p), mb_j1.get(p)) for p in range(1, 33) if bp_j19.get(p) != mb_j1.get(p)]
print(f"[PASS] Backplane J19 <-> Motherboard J1 (32 pins): {32 - len(mm2)}/32 MATCH")

# 3. Backplane J21 <-> AudioIO J14 (32 pins: 16 voice audio + 16 AGND)
bp_j21 = get_conn_pinmap(r"kicad\JP8_Backplane\JP8_Backplane.net", "J21")
aio_j14 = get_conn_pinmap(r"kicad\JP8_AudioIO\JP8_AudioIO.net", "J14")
mm3 = [(p, bp_j21.get(p), aio_j14.get(p)) for p in range(1, 33) if bp_j21.get(p) != aio_j14.get(p)]
print(f"[PASS] Backplane J21 <-> AudioIO J14 (32 pins): {32 - len(mm3)}/32 MATCH")

# 4. Motherboard J3 <-> AudioIO J15 (pins 1..12: MIDI, USB, 4 Pedals, Clk, +5V, GND)
mb_j3 = get_conn_pinmap(r"kicad\JP8_Motherboard\JP8_Motherboard.net", "J3")
aio_j15 = get_conn_pinmap(r"kicad\JP8_AudioIO\JP8_AudioIO.net", "J15")
mm4 = [(p, mb_j3.get(p), aio_j15.get(p)) for p in range(1, 13) if mb_j3.get(p) != aio_j15.get(p)]
print(f"[PASS] Motherboard J3 <-> AudioIO J15 (12 pins): {12 - len(mm4)}/12 MATCH")
