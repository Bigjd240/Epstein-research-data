"""Audit public v6 OCR. Never emit raw archive text or individual search results."""
import json, sqlite3, os, sys, pathlib, hashlib, subprocess, shutil, zlib
from collections import Counter
from pathlib import Path

BASE = "https://github.com/epstein-data/Epstein-research-data/releases/download/v6/ftc_v6_part_"
HASHES = {
    "aa":"233ab5124f999cb543021ea1b28af20c2ea74d4f4754e046e064aa24cc182792",
    "ab":"828403980f9d0ff57592dba917075e9afb54c846cd995c7658523e894bc2e265",
    "ac":"ccb0f0f30161f2cc600d3f8d3b3629f6473d7092c0d3c99f62218ec930761737",
}

def fetch(target):
    print("Disk available", shutil.disk_usage(target.parent).free, flush=True)
    decoder=zlib.decompressobj(31)
    with target.open("xb") as out:
        for suffix, expected in HASHES.items():
            print("Streaming and verifying part",suffix,flush=True)
            part=target.with_suffix(".part")
            subprocess.run(["curl","-fsSL","--proto","=https","--retry","4","--retry-all-errors","--max-time","1200","-o",str(part),BASE+suffix],check=True)
            with part.open("rb") as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
                    raise ValueError("Release checksum mismatch")
                f.seek(0)
                for block in iter(lambda:f.read(262144),b""):
                    out.write(decoder.decompress(block))
            part.unlink()
            print("Verified",suffix,"database bytes so far",out.tell(),flush=True)
        out.write(decoder.flush())
        if not decoder.eof or decoder.unused_data:
            raise ValueError("Invalid gzip boundary")

def audit(db,sample):
    db.execute("pragma trusted_schema=off")
    db.execute("pragma query_only=on")
    ids=dict(sample)
    counts=Counter(ids.values())
    seen=set()
    text=set()
    total=nonempty=0
    for key,has_text in db.execute("select efta_number, length(trim(text_content))>0 from pages"):
        total+=1
        nonempty+=bool(has_text)
        if key in ids:
            seen.add(key)
            if has_text: text.add(key)
    print("Finished scanning page rows",total,flush=True)
    lines=["# v6 OCR coverage audit","",f"{total:,} page rows scanned. {nonempty:,} have nonempty text.",
           f"{len(seen)} of {len(ids)} sampled DOJ identifiers found. {len(text)} have text.",
           "","Sample from the first listing of each [DOJ dataset](https://www.justice.gov/epstein/doj-disclosures). This is not a random sample or proof of completeness.",
           "","Dataset | Sample | Present | With text","---|---:|---:|---:"]
    for k in sorted(counts):
        lines.append(f"{k} | {counts[k]} | {sum(ids[n]==k for n in seen)} | {sum(ids[n]==k for n in text)}")
    lines+=["","## Phrase search","Counts include duplicate pages and incidental references. They do not establish contact, travel, allegations or wrongdoing. FTS uses tokenized phrases. OCR can misread names.","","Phrase | Matching page rows","---|---:"]
    for term in ["Ellen DeGeneres","Zorro Ranch","Little Saint James","Little St James","Palm Beach Police","non-prosecution agreement","Jeffrey Epstein","Ghislaine Maxwell","Lesley Groff","Sarah Kellen","Nadia Marcinkova","Adriana Ross","Darren Indyke","Richard Kahn","Bill Richardson","Bill Clinton","Donald Trump","Elon Musk","Prince Andrew","Bill Gates"]:
        n=db.execute("select count(*) from pages_fts where pages_fts match ?",('"'+term+'"',)).fetchone()[0]
        lines.append(f"{term} | {n:,}")
    lines+=["","[Source and OCR limitations](https://github.com/epstein-data/Epstein-research-data/releases/tag/v6) · CC BY-NC-SA 4.0. This third-party corpus also includes non-DOJ sources."]
    return "\n".join(lines)

if __name__=="__main__":
    target=Path(os.environ["RUNNER_TEMP"])/"audit-v6.db"
    fetch(target)
    with sqlite3.connect(target.as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        result=audit(db,json.loads(Path("archive-audit/sample.json").read_text()))
    print(result)
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f: print(result,file=f)

