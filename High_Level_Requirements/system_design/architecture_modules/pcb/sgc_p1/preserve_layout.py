#!/usr/bin/env python3
# preserve_layout.py - keep JP's manual symbol placements across generator rebuilds.
#
# Workflow (see README):
#   python3 preserve_layout.py preserve   # BEFORE regen: harvest current positions -> layout_positions.json
#   python3 gen_symbols.py
#   python3 gen_schematic.py
#   python3 preserve_layout.py apply      # AFTER regen: re-apply saved positions onto fresh files
#   python3 validate_sgc_p1.py
#
# What is preserved per (sheet, ref): position (x, y), angle, mirror flags, plus Reference/Value field text positions.
# What is preserved at root level: sheet box (at + size) per Sheetname.
# New refs added in the netlist keep the generator's default position.
# Refs removed from the netlist keep their saved entry (harmless, ignored).
# PCB placement is NOT affected by any of this - it comes from PLACEMENT_PLAN.md / placement_check.py.
import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "layout_positions.json")
SHEETS = ["sch_power.kicad_sch", "sch_mcu.kicad_sch", "sch_sensors.kicad_sch",
          "sch_storage.kicad_sch", "sch_boost_led.kicad_sch", "sch_connectors.kicad_sch"]
ROOT = "sgc_p1.kicad_sch"
DQ = chr(34)
TB_TOKEN = "(text_box " + DQ
UD_TOKEN = "(uuid " + DQ

def first_field(s, tag):
    i = s.find("(" + tag + " ")
    if i < 0:
        return None
    return s[i + len(tag) + 2:s.find(")", i)].strip()

def field_at(chunk, fname):
    key = chr(34) + fname + chr(34) + " " + chr(34)
    k = chunk.find(key)
    if k < 0:
        return None
    nxt = chunk.find("(property", k + len(key))
    stop = nxt if nxt >= 0 else len(chunk)
    a = chunk.find("(at ", k, stop)
    if a < 0:
        return None
    return chunk[a + 4:chunk.find(")", a)].strip()

TB_RX = re.compile(r'\(text_box\s+"((?:[^"\\]|\\.)*)"')

def harvest_text_boxes():
    """Update text_box_layout.json from CURRENT sheets - JP's manual box
    moves/resizes survive the next regen (matched by text prefix, same key
    gen_schematic.py uses to re-apply geometry). 2026-12-01."""
    layout = {}
    for fname in SHEETS:
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        t = open(path, encoding="utf-8").read()
        boxes = []
        for m in TB_RX.finditer(t):
            i = m.start(); depth = 0; j = i
            while j < len(t):
                if t[j] == "(": depth += 1
                elif t[j] == ")":
                    depth -= 1
                    if depth == 0: break
                j += 1
            blk = t[i:j+1]
            ma = re.search(r"\(at\s+([\d.-]+)\s+([\d.-]+)", blk)
            ms = re.search(r"\(size\s+([\d.-]+)\s+([\d.-]+)", blk)
            if not (ma and ms):
                continue
            boxes.append({"match": m.group(1)[:60], "x": float(ma.group(1)), "y": float(ma.group(2)),
                          "w": float(ms.group(1)), "h": float(ms.group(2))})
        if boxes:
            layout[fname] = boxes
    out = os.path.join(HERE, "text_box_layout.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(layout, f, indent=1, ensure_ascii=False)
    print("text boxes:", sum(len(v) for v in layout.values()), "in", len(layout), "sheets ->", os.path.basename(out))

def harvest():
    harvest_text_boxes()
    data = {"symbols": {}, "sheets": {}}
    for fname in SHEETS:
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        sheet = fname.replace("sch_", "").replace(".kicad_sch", "")
        t = open(path, encoding="utf-8").read()
        # skip lib_symbols definitions: instances all come after the last (lib_symbols) close;
        # robust discriminator: an instance chunk contains a Reference property whose value has a digit
        for chunk in t.split("(symbol")[1:]:
            head = chunk[:(chunk.find("(property") if chunk.find("(property") > 0 else 400)]
            at = first_field(head, "at")
            if at is None:
                continue
            ri = chunk.find('"Reference" "')
            if ri < 0:
                continue
            ref = chunk[ri + 13:chunk.find(chr(34), ri + 13)]
            if not any(ch.isdigit() for ch in ref):
                continue  # lib definition placeholder (e.g. REF**), skip
            mx = "(mirror x" in head
            my = "(mirror y" in head
            data["symbols"][sheet + ":" + ref] = {"at": at, "mx": mx, "my": my}
            if ref.startswith("#PWR"):
                li = head.find('(lib_id "')
                if li >= 0:
                    rail = head[li + 9:head.find(chr(34), li + 9)].split(":")[-1]
                    # stable rail key: survives #PWR renumbering between generator runs
                    data["symbols"][sheet + ":PWR:" + rail] = {"at": at, "mx": mx, "my": my}
            flds = {}
            for fname in ("Reference", "Value"):
                fa = field_at(chunk, fname)
                if fa:
                    flds[fname] = fa
            if flds:
                data["symbols"][sheet + ":" + ref]["fields"] = flds
    rt = open(os.path.join(HERE, ROOT), encoding="utf-8").read()
    for chunk in rt.split("(sheet")[1:]:
        at = first_field(chunk, "at")
        size = first_field(chunk, "size")
        ni = chunk.find('"Sheetname" "')
        if at and size and ni >= 0:
            nm = chunk[ni + 13:chunk.find(chr(34), ni + 13)]
            data["sheets"][nm] = {"at": at, "size": size}
    for fname in SHEETS:
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        sheet = fname.replace("sch_", "").replace(".kicad_sch", "")
        t = open(path, encoding="utf-8").read()
        k = 0
        while True:
            i = t.find(TB_TOKEN, k)
            if i < 0: break
            u = t.find(UD_TOKEN, i)
            if u < 0: k = i + 10; continue
            uuid = t[u + 6:t.find(DQ, u + 6)]
            a = t.find("(at ", i, u)
            at = t[a + 4:t.find(")", a)].strip() if a >= 0 else None
            if at:
                data.setdefault("textboxes", {})[sheet + ":" + uuid] = {"at": at}
            k = u + 10
    json.dump(data, open(JSON_PATH, "w", encoding="utf-8"), indent=1, sort_keys=True)
    print("preserved:", len(data["symbols"]), "symbols,", len(data["sheets"]), "sheet boxes ->", os.path.basename(JSON_PATH))

def apply():
    data = json.load(open(JSON_PATH, encoding="utf-8"))
    fixed = 0
    for fname in SHEETS:
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        sheet = fname.replace("sch_", "").replace(".kicad_sch", "")
        t = open(path, encoding="utf-8").read()
        parts = t.split("(symbol")
        changed = False
        for i in range(1, len(parts)):
            c = parts[i]
            head_end = c.find("(property")
            head = c[:head_end if head_end > 0 else 400]
            ri = c.find('"Reference" "')
            if ri < 0:
                continue
            ref = c[ri + 13:c.find(chr(34), ri + 13)]
            if not any(ch.isdigit() for ch in ref):
                continue
            saved = data["symbols"].get(sheet + ":" + ref)
            if not saved:
                continue
            at = first_field(head, "at")
            if at is None or at == saved["at"]:
                continue
            ai = head.find("(at ")
            end = head.find(")", ai)
            parts[i] = head[:ai] + "(at " + saved["at"] + ")" + head[end + 1:]
            changed = True
            fixed += 1
        if changed:
            open(path, "w", encoding="utf-8").write("(symbol".join(parts))
    rt = open(os.path.join(HERE, ROOT), encoding="utf-8").read()
    parts = rt.split("(sheet")
    changed = False
    for i in range(1, len(parts)):
        c = parts[i]
        ni = c.find('"Sheetname" "')
        if ni < 0:
            continue
        nm = c[ni + 13:c.find(chr(34), ni + 13)]
        saved = data["sheets"].get(nm)
        if not saved:
            continue
        at = first_field(c, "at")
        size = first_field(c, "size")
        if (at != saved["at"]) or (size != saved["size"]):
            ai = c.find("(at ")
            end = c.find(")", ai)
            c2 = c[:ai] + "(at " + saved["at"] + ")" + c[end + 1:]
            si = c2.find("(size ")
            if si >= 0:
                end2 = c2.find(")", si)
                c2 = c2[:si] + "(size " + saved["size"] + ")" + c2[end2 + 1:]
            parts[i] = c2
            changed = True
            fixed += 1
    if changed:
        open(os.path.join(HERE, ROOT), "w", encoding="utf-8").write("(sheet".join(parts))
    print("applied:", fixed, "restored placements")
    tb = data.get("textboxes", {})
    if tb:
        for fname in SHEETS:
            path = os.path.join(HERE, fname)
            if not os.path.exists(path):
                continue
            sheet = fname.replace("sch_", "").replace(".kicad_sch", "")
            t = open(path, encoding="utf-8").read()
            reps = []
            k = 0
            while True:
                i = t.find(TB_TOKEN, k)
                if i < 0:
                    break
                u = t.find(UD_TOKEN, i)
                if u < 0:
                    k = i + 10
                    continue
                uuid = t[u + 6:t.find(DQ, u + 6)]
                saved = tb.get(sheet + ":" + uuid)
                if saved:
                    a = t.find("(at ", i, u)
                    if a >= 0:
                        at_end = t.find(")", a)
                        cur = t[a + 4:at_end].strip()
                        if cur != saved["at"]:
                            reps.append((a + 4, at_end, saved["at"]))
                k = u + 10
            if reps:
                for st, en, val in sorted(reps, reverse=True):
                    t = t[:st] + val + t[en:]
                open(path, "w", encoding="utf-8").write(t)
                print("text boxes re-positioned on", fname)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "preserve":
        harvest()
    elif mode == "apply":
        apply()
    else:
        print("usage: preserve_layout.py preserve|apply")
        sys.exit(2)
