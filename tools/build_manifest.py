"""Release maintainer only. Use a reviewed, clean release source."""
import hashlib
import json
import runpy
from pathlib import Path

base=Path(__file__).resolve().parents[1]
c=base/"skills/core"
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

workflow=runpy.run_path(str(c/"develop/scripts/workflow.py"))
originals=workflow["upstream_files"](c)
for name,record in originals.items():
    if sha(c/name)!=workflow["release_hash"](record):
        raise SystemExit("拒绝打包与来源清单不符的文件 "+name)
files=workflow["LOCAL_FILES"] | originals.keys()
if {p.relative_to(c).as_posix() for p in c.rglob("SKILL.md")} != {k+"/SKILL.md" for k in workflow["CORE_SKILLS"]}:
    raise SystemExit("技能目录与调度清单不匹配")
version=(c/"VERSION").read_text(encoding="utf-8").strip()
if version != workflow["VERSION"]:
    raise SystemExit("VERSION 与 workflow.py 版本不一致")
payload=dict(version=version,launcher=sha(base/"dev.py"),files={p:sha(c/p) for p in sorted(files)})
with (c/"bundle.json").open("w",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(payload,indent=2)+"\n")
