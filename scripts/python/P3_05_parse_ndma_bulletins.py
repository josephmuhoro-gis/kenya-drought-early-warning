#!/usr/bin/env python3
"""
P3-05  Extract county drought phases from NDMA National Drought Early Warning Bulletins
Project 3: Kenya ASAL drought early-warning and food-security exposure

Reads the PDFs of the NDMA national monthly bulletins (data/raw/ndma_bulletins/*.pdf, downloaded from
knowledgeweb.ndma.go.ke) and extracts, for each bulletin, the phase of every one of the 23 ASAL counties.

Method
  1. Text of pages 1-3 with pdftotext (poppler).
  2. Reference month: read from the phase-classification caption ("Drought Phase Classification,
     February 2021"); if absent, the month in the bulletin title.
  3. Phases: if the bulletin has a phase table (county names listed under a status row), the table is
     read; otherwise the overview narrative is read clause by clause: counties named before a phase
     keyword ("... are in Alarm drought phase") take that phase.
  4. Every bulletin must assign each of the 23 counties exactly once. Bulletins that do not are written
     to the review list instead of the output.

Outputs
  data/processed/ndma_phase_labels.csv     county, month, phase, source_file
  data/processed/ndma_phase_review.csv     bulletins that failed the checks, with the reason

Usage: python P3_05_parse_ndma_bulletins.py <pdf dir> <data/processed>
Requires: pdftotext (poppler-utils)
"""
import sys, os, re, glob, subprocess
import pandas as pd

PDF_DIR = sys.argv[1] if len(sys.argv) > 1 else "data/raw/ndma_bulletins"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/processed"

COUNTIES = ["Baringo", "Embu", "Garissa", "Isiolo", "Kajiado", "Kilifi", "Kitui", "Kwale", "Laikipia", "Lamu",
            "Makueni", "Mandera", "Marsabit", "Meru", "Narok", "Nyeri", "Samburu", "Taita Taveta", "Tana River",
            "Tharaka Nithi", "Turkana", "Wajir", "West Pokot"]
CPAT = {
    "Taita Taveta": r"Taita[\s\-]*Taveta", "Tana River": r"Tana[\s\-]*River", "Tharaka Nithi": r"Tharaka(?:[\s\-]*Nithi)?",
    "West Pokot": r"West[\s\-]*Pokot", "Meru": r"Meru(?:\s+North)?", "Nyeri": r"Nyeri(?:\s*\(Kieni\))?",
    "Embu": r"Embu(?:\s*\(Mbeere\))?",
}
for c in COUNTIES:
    CPAT.setdefault(c, re.escape(c))
CRE = re.compile("(" + "|".join(CPAT[c] for c in COUNTIES) + ")", re.I)
PHASES = {"pre-alert": "Pre-Alert", "pre alert": "Pre-Alert", "prealert": "Pre-Alert", "alert": "Alert", "alarm": "Alarm",
          "emergency": "Emergency", "normal": "Normal", "recovery": "Recovery"}
PRE = r"(Pre[\s\-]?Alert|Alert|Alarm|Emergency|Normal|Recovery)"
KEY = re.compile(PRE + r"\s+(?:[A-Za-z]+\s+){0,2}?(?:phase|stage|status|category)\b", re.I)
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
MRE = r"(" + "|".join(m.capitalize() for m in MONTHS) + r"|" + "|".join(m[:3].capitalize() for m in MONTHS) + r"|Sept)\.?"


def canon_county(s):
    for c in COUNTIES:
        if re.fullmatch(CPAT[c], s.strip(), re.I):
            return c
    s2 = s.lower()
    for c in COUNTIES:
        if s2.startswith(c.lower().split()[0]):
            return c
    return None


def month_num(name):
    n = name.lower()[:3]
    return [m[:3] for m in MONTHS].index(n) + 1


def read_text(path, layout=False, first=1, last=3):
    args = ["pdftotext", "-f", str(first), "-l", str(last)] + (["-layout"] if layout else []) + [path, "-"]
    return subprocess.run(args, capture_output=True, text=True).stdout


def reference_month(txt, fname):
    flat = re.sub(r"\s+", " ", txt)
    pats = [
        r"Phase\s+Classification\s*[,\-–:]*\s*(?:for\s+)?" + MRE + r"\s*,?\s*(20\d\d)",
        MRE + r"\s*,?\s*(20\d\d)\s+(?:Early Warning\s+)?(?:Drought\s+)?Phase\s+Classification",
        r"Drought\s+Phase\s+Classification\s*[,\-–:]*\s*" + MRE + r"\s*(20\d\d)",
    ]
    for p in pats:
        m = re.search(p, flat, re.I)
        if m:
            return int(m.group(2)), month_num(m.group(1)), "caption"
    m = re.search(r"(?:BULLETIN|Bulletin|Update|UPDATE)[\s\-–:_]*" + MRE + r"[\s,]*(20\d\d)", flat[:900])
    if m:
        return int(m.group(2)), month_num(m.group(1)), "title"
    m = re.search(MRE + r"[\s_\-,]*(20\d\d)", fname)
    if m:
        return int(m.group(2)), month_num(m.group(1)), "filename"
    return None, None, "none"


TITLE_OVERRIDE = {   # titles as listed by NDMA for files whose names carry no month
    "National_Monthly_Drought_Update_20230825124446.pdf": (2023, 7),
    "National_Drought_Early_Warning_Drought-Ocotober_202220221123120334.pdf": (2022, 10),
}


def filename_month(fname):
    if fname in TITLE_OVERRIDE:
        return TITLE_OVERRIDE[fname]
    m = re.search(MRE + r"[\s_\-,]*(20\d\d)", fname)
    return (int(m.group(2)), month_num(m.group(1))) if m else (None, None)


def parse_table(layout_txt):
    """Phase table: a status label at the start of a row, county names in the same and following rows."""
    lines = layout_txt.splitlines()
    start = None
    for i, l in enumerate(lines):
        if re.search(r"phase\s+classification", l, re.I) and any(
                re.match(r"\s*(Normal|Alert|Alarm)\b", x) for x in lines[i + 1:i + 8]):
            start = i
            break
    if start is None:
        return None
    cur, res = None, {}
    for l in lines[start + 1:start + 40]:
        m = re.match(r"\s*(Normal|Pre[\s\-]?Alert|Alert|Alarm|Emergency|Recovery)\b", l, re.I)
        if m:
            cur = PHASES[re.sub(r"\s+", " ", m.group(1).lower().replace("pre-alert", "pre-alert"))]
        if cur is None:
            continue
        for mm in CRE.finditer(l):
            c = canon_county(mm.group(1))
            if c:
                res.setdefault(c, cur)
        if re.match(r"\s*\d+\.\d", l):
            break
    return res


NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
       "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
       "eighteen": 18, "nineteen": 19, "twenty": 20, "twenty-one": 21, "twenty-two": 22, "twenty-three": 23}


def stated_number(clause):
    m = re.search(r"\b(\d{1,2})\b", clause)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(" + "|".join(sorted(NUM, key=len, reverse=True)) + r")\b", clause, re.I)
    return NUM[m.group(1).lower()] if m else None


def parse_narrative(txt):
    """Returns (assignments, conflicts). A county named under two different phases is a conflict."""
    txt = re.sub(r"[\u2018\u2019\u201c\u201d\x27\"]", " ", txt)
    t = re.sub(r"-\s*\n\s*", "-", txt)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\b(namely|including|include|includes)\s*[;:]", r"\1:", t)
    m = re.search(r"(?:DROUGHT SITUATION OVERVIEW|Overview|OVERVIEW|KEY HIGHLIGHTS)", t)
    t = t[m.start():] if m else t
    t = t[:6000]
    res, conflicts, countless = {}, [], []
    pending = None

    def put(cn, ph):
        if cn in res and res[cn] != ph:
            conflicts.append(f"{cn}: {res[cn]} / {ph}")
        res.setdefault(cn, ph)

    for s_ in re.split(r"(?<=[.!?])\s+(?=[A-Z])", t):
        for clause in re.split(r"\bwhile\b|\bwhereas\b|;|\bbut\b", s_):
            keys = list(KEY.finditer(clause))
            cts = list(CRE.finditer(clause))
            if keys:
                k = keys[-1]
                last = re.findall(PRE, k.group(0), re.I)[-1]          # "improved from Alarm to Alert phase" -> Alert
                ph = PHASES[re.sub(r"[\s\-]+", " ", last.lower()).replace("pre alert", "pre-alert")]
                before = [c for c in cts if c.start() < k.start()]
                after = [c for c in cts if c.start() >= k.end()]
                use = before or after
                for c in use:
                    cn = canon_county(c.group(1))
                    if cn:
                        put(cn, ph)
                if not use:
                    pending = ph
                    n = stated_number(clause[:k.start()])
                    if n:
                        countless.append((ph, n))
                else:
                    pending = None
            elif cts and pending and re.search(r"\b(include|including|namely|these|are|:)\b", clause, re.I):
                for c in cts:
                    cn = canon_county(c.group(1))
                    if cn:
                        put(cn, pending)
                pending = None
    flat = t
    mm = re.search(r"(?:all (?:the )?(?:23 )?(?:ASAL )?counties|(?:twenty[\s\-]three|23)\s*(?:\(23\))?\s*(?:ASAL )?counties)[^.]{0,120}?" + KEY.pattern, flat, re.I)
    if mm and len(res) < 23:
        ph = PHASES[re.sub(r"[\s\-]+", " ", mm.group(1).lower()).replace("pre alert", "pre-alert")]
        for c in COUNTIES:
            res.setdefault(c, ph)
    # a stated number of counties in a phase, with the rest unassigned and the numbers agreeing
    left = 23 - len(res)
    for ph, n in countless:
        if left and n == left:
            for c in COUNTIES:
                res.setdefault(c, ph)
    mm = re.search(r"(?:remaining|other|rest of the)[^.]{0,60}?counties[^.]{0,120}?" + KEY.pattern, flat, re.I)
    if mm and len(res) < 23:
        ph = PHASES[re.sub(r"[\s\-]+", " ", mm.group(1).lower()).replace("pre alert", "pre-alert")]
        for c in COUNTIES:
            res.setdefault(c, ph)
    return res, conflicts


def main():
    rows, review = [], []
    conflicts = []
    for p in sorted(glob.glob(f"{PDF_DIR}/*.pdf")):
        f = os.path.basename(p)
        txt = read_text(p)
        lay = read_text(p, layout=True)
        y, m, how = reference_month(txt + "\n" + lay, f)
        fy, fm = filename_month(f)
        if fy and (how != "caption" or y is None or abs((y * 12 + m) - (fy * 12 + fm)) > 1):
            y, m, how = fy, fm, "filename"
        res = parse_table(lay)
        method = "table"
        if not res or len(res) < 23:
            nar, conflicts = parse_narrative(txt)
            if res:
                for k, v in nar.items():
                    res.setdefault(k, v)
            else:
                res = nar
            method = "narrative"
        miss = [c for c in COUNTIES if c not in res]
        conflicts = conflicts if method == "narrative" else []
        if conflicts:
            review.append({"file": f, "month": f"{y}-{m}" if y else None, "reason": "conflict: " + "; ".join(conflicts), "found": len(res)})
            continue
        if y is None or miss:
            review.append({"file": f, "month": f"{y}-{m}" if y else None, "reason": f"missing {len(miss)}: {', '.join(miss)}" if miss else "no month",
                           "found": len(res)})
            continue
        for c in COUNTIES:
            rows.append({"county": c, "month": f"{y}-{m:02d}-01", "phase": res[c], "month_source": how, "method": method, "source_file": f})
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUT}/ndma_phase_labels.csv", index=False)
    pd.DataFrame(review).to_csv(f"{OUT}/ndma_phase_review.csv", index=False)
    print(f"bulletins parsed: {out.source_file.nunique()}  review: {len(review)}")
    print(out.drop_duplicates("source_file").method.value_counts().to_dict(), out.drop_duplicates("source_file").month_source.value_counts().to_dict())
    return out, review


if __name__ == "__main__":
    main()
