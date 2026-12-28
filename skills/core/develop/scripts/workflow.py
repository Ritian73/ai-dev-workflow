"""AI Dev Workflow. Local only, stdlib, no network, no model credentials."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

CORE = Path(__file__).resolve().parents[2]
BASE = CORE.parents[2] if CORE.parent.parent.name == ".agents" else CORE.parent.parent
VERSION = "1.0.0"
ROUTES = {
    "plan": ("grill-with-docs", "domain-modeling", "research", "prototype", "architect", "arena",
             "to-spec", "to-tickets"),
    "execute": ("tdd", "diagnosing-bugs", "create-verification-skill", "maintain-verification-skill", "interrogate"),
    "finalize": ("blast-radius", "code-review", "retro", "improve-codebase-architecture"),
}
ENTRIES = ("develop", *ROUTES)
COMMANDS = (*ENTRIES, "verify")
CORE_SKILLS = tuple(skill for group in ROUTES.values() for skill in group)
UPSTREAM_LOCK = "shared/upstream.json"
UPSTREAM_SHA256 = "668ca536ba3255d51bcc6310e236f4b185b203875cf4ed69c7a9f6eea01d8aef"
PROJECT_DOCS = ("开发指南.md", "Skill适配说明.md")
EXPLICIT_SKILLS = ("architect", "arena", "blast-radius", "interrogate",
                   "create-verification-skill", "maintain-verification-skill")
LOCAL_FILES = {
    UPSTREAM_LOCK, "shared/WORKFLOW.md",
    "VERSION", "develop/scripts/workflow.py", "develop/references/admin.md",
    "develop/references/cli.md", "develop/references/git.md", "execute/references/roles.md",
    "shared/templates/AGENTS.md", "shared/templates/example.md",
} | {f"{name}/COMMAND.md" for name in COMMANDS}
LOCAL_FILES.update(f"shared/templates/{name}" for name in PROJECT_DOCS)
LOCAL_FILES.update(f"{name}/agents/openai.yaml" for name in EXPLICIT_SKILLS)
STAGES = ("plan", "execute", "finalize", "done")
DOCS = ["SPEC", "ARCHITECTURE", "GLOSSARY", "DECISIONS", "ACCEPTANCE"]
REPORTS = ["integration-test", "code-review", "acceptance-report", "retro"]
ID = r"(?:T|FIX-)\d{3,6}"
MARK = ".ai-dev/project.id"
DEFAULTS = {"parallel": 2, "max_retries": 3, "independent": True,
            "model_policy": "inherit-parent",
            "agents": {"plan": "current", "implement": "codex-subagent",
                       "verify": "fresh-codex-subagent", "finalize": "current",
                       "research": "codex-subagent", "arena": "parallel-codex-subagents",
                       "code-review": "parallel-codex-subagents"}}
class Problem(Exception):
    pass

def check(ok, msg):
    if not ok:
        raise Problem(msg)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def encode(x):
    return json.dumps(x, ensure_ascii=False, indent=2) + "\n"

def read(p):
    return p.read_text(encoding="utf-8-sig")

def load(p):
    return json.loads(read(p))

def link(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)

def plain(p):
    for q in [p, *p.parents]:
        if q.exists() or q.is_symlink():
            check(not link(q), f"拒绝链接或重解析点 {q}")
    return p

def put(p, body):
    plain(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=p.parent, delete=False, encoding="utf-8", newline="\n") as f:
        f.write(body if isinstance(body,str) else encode(body))
    os.replace(f.name, p)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def sha(p):
    return digest(plain(p).read_bytes())

def git(root, *args):
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    r = subprocess.run(["git","-C",str(root),*args], env=env, capture_output=True)
    check(r.returncode == 0, r.stderr.decode("utf-8","replace").strip() or "Git 操作失败")
    return r.stdout.decode("utf-8","replace").strip()

def repo(root):
    check(Path(git(root,"rev-parse","--show-toplevel")).resolve()==root.resolve(), "请从项目 Git 根目录操作")
    return git(root,"rev-parse","--verify","HEAD")

def clean(root):
    tip = repo(root)
    check(not git(root,"status","--porcelain","--untracked-files=all"), "工作区尚未提交，请核实本次改动并保留用户修改")
    return tip

def branch(root):
    name=git(root,"branch","--show-current")
    check(name,"当前为 detached HEAD，请先切回已确认的集成分支")
    return name

def require_branch(root,s):
    expected=s.get("integration_branch")
    check(expected,"项目缺少集成分支，核对规划交接与 Git 后用 bind --branch 分支名 --note 核对依据")
    actual=branch(root)
    check(actual==expected,f"集成分支不符，要求 {expected}，当前 {actual}。请核对现场后切回")

def ancestor(root, older, newer):
    check(re.fullmatch("[a-f0-9]{40,64}",older) and re.fullmatch("[a-f0-9]{40,64}",newer), "提交号无效")
    check(git(root,"merge-base",older,newer)==older, f"{older[:10]} 尚未进入 {newer[:10]}，请核实集成历史")

def upstream_files(core):
    lock=plain(core/UPSTREAM_LOCK)
    check(sha(lock)==UPSTREAM_SHA256,"上游清单与固定版本不符")
    return load(lock)["files"]

def release_hash(record):
    """Keep the source fingerprint separate from a reviewed local adaptation."""
    return record.get("local_sha256", record["sha256"])

def bundle(src):
    c = src/".agents/skills/core" if (src/MARK).exists() else src/"skills/core"
    index = load(plain(c/"bundle.json"))
    check(index["version"] == VERSION, "请使用新版发行包中的 dev.py update")
    originals=upstream_files(c)
    check(set(index["files"]) == LOCAL_FILES | originals.keys(), "通用文件清单与当前版本不符")
    for name, expected in index["files"].items():
        if name in originals:
            kind="本地适配" if "local_sha256" in originals[name] else "上游原件"
            check(expected==release_hash(originals[name]),kind+"与来源清单不符 "+name)
        check(sha(c/name)==expected, "通用文件已变化，请先校验或更新 "+name)
    check(sha(src/"dev.py")==index["launcher"], "dev.py 已变化")
    return c,index

def list_skills(root, name):
    core, _ = bundle(root)
    if name:
        check(name in CORE_SKILLS or name in COMMANDS, "请指定清单内的通用技能，运行 python dev.py skills 查看名称")
        file="COMMAND.md" if name in COMMANDS else "SKILL.md"
        sys.stdout.buffer.write((core/name/file).read_bytes())
        return
    project = core.parent/"project"
    custom = sorted(p.parent.name for p in project.glob("*/SKILL.md")) if (root/MARK).exists() else []
    extra = sorted({p.parent.name for p in core.glob("*/SKILL.md")}-set(CORE_SKILLS))
    print(encode(dict(version=VERSION, core=sorted(CORE_SKILLS), project=custom,
                      entries=ENTRIES, commands=COMMANDS, routes=ROUTES, unlisted=extra)))

# Only retire specific files shipped by the earlier distribution. Never delete
# arbitrary paths supplied by a project's old manifest.
LEGACY_FILES = {f"{k}/SKILL.md" for k in (*COMMANDS,"verification-map")} | {
    f"{k}/agents/openai.yaml" for k in (*COMMANDS,"verification-map","architect","arena",
                                        "blast-radius","interrogate")}
OLD_TEMPLATE = "5b7085ea46510114e838f56b37bf7d8c38f1c74dced40689740154434b207be8"

def install(src,target):
    c,index=bundle(src)
    dest=target/".agents/skills/core"
    retired=[]
    previous={}
    replacements={}
    if (target/MARK).exists():
        previous=load(plain(dest/"bundle.json"))["files"]
        config_path=plain(target/".ai-dev/config.yaml")
        if config_path.is_file():
            config=load(config_path)
            agents=config.get("agents",{})
            changed="model_policy" not in config
            config.setdefault("model_policy",DEFAULTS["model_policy"])
            for role in ("arena","code-review"):
                if isinstance(agents,dict) and agents.get(role)=="prefer-multiple-models":
                    agents[role]=DEFAULTS["agents"][role]
                    changed=True
            if changed:
                replacements[config_path]=config
        for name in LEGACY_FILES & previous.keys() - index["files"].keys():
            p=plain(dest/name)
            if p.exists():
                check(sha(p)==previous[name],"待移除的文件已修改，请先保留并核对 "+name)
                retired.append(p)
        agents=plain(target/"AGENTS.md")
        if agents.is_file() and sha(agents) in (OLD_TEMPLATE, previous.get("shared/templates/AGENTS.md")):
            replacements[agents]=read(c/"shared/templates/AGENTS.md")
        for name in index["files"].keys()-previous.keys():
            p=plain(dest/name)
            check(not p.exists() or sha(p)==index["files"][name],
                  "新增通用文件与本地自定义文件冲突，请先核对 "+name)
    # Compare against the installed template before replacing any core file.
    for name in PROJECT_DOCS:
        template="shared/templates/"+name
        path=plain(target/name)
        check(not path.exists() or path.is_file(), f"项目文档路径冲突，请先核对 {path}")
        if not path.exists() or sha(path)==previous.get(template):
            replacements[path]=read(c/template)
    for name in index["files"]:
        p=plain(dest/name)
        p.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(c/name,p)
    for path,body in replacements.items():
        put(path,body)
    for path in retired:
        path.unlink()
    shutil.copyfile(src/"dev.py",plain(target/"dev.py"))
    shutil.copyfile(c/"bundle.json",plain(dest/"bundle.json"))

def initial(uid):
    return dict(schema=1,project=uid,stage="plan",revision=0,items={},history=[],
                sealed={},notes="",paused=False,round=1,final_attempt=1)

def setup(src,target):
    install(src,target)
    data=target/".ai-dev"
    uid=uuid.uuid4().hex
    put(target/MARK, uid+"\n")
    for d in "planning tickets execution/reviews execution/evidence execution/results handoffs checkpoints reports logs".split():
        (data/d).mkdir(parents=True,exist_ok=True)
    (target/".agents/skills/project").mkdir()
    put(data/"config.yaml",DEFAULTS)
    put(data/"tickets/manifest.json",{"tickets":[]})
    put(target/"AGENTS.md",read(CORE/"shared/templates/AGENTS.md"))
    put(target/".gitignore",".ai-dev/\n.env\n.env.*\n!.env.example\n__pycache__/\n*.pyc\n")
    put(target/".gitattributes","/.agents/skills/core/** text eol=lf\n/dev.py text eol=lf\n")
    git(target,"init","-q")
    s=initial(uid)
    save(target,s,"初始化项目",DEFAULTS)

def new(src,target):
    plain(target)
    check(not target.exists() or (target.is_dir() and not any(target.iterdir())), "目标必须不存在或为空目录")
    check(not target.is_relative_to(src) or not (src/MARK).exists(), "请在当前项目外创建新目录")
    bundle(src)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.mkdir(exist_ok=True)
    setup(src,target)
    print("已初始化",target,"。在新项目中调用 $develop 或让 Agent 读取 AGENTS.md。")

def valid(root):
    check(root!=Path.home().resolve() and root.parent!=root and (root/MARK).is_file(),"只接受本包初始化的独立项目根目录")
    plain(root/MARK)
    uid=read(root/MARK).strip()
    check(re.fullmatch("[a-f0-9]{32}",uid), "项目标记无效")
    return uid

@contextmanager
def lock(root):
    # The persistent lock file contains no state. The OS releases the lock on process exit.
    p=plain(root/".ai-dev/workflow.lock")
    with p.open("a+b") as f:
        if not p.stat().st_size:
            f.write(b"0")
            f.flush()
        f.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield

def reset(root,token):
    uid=valid(root)
    bundle(root)
    check((root/".git").is_dir() and not link(root/".git"),"拒绝重置外部 Git 工作树")
    check(git(root,"worktree","list","--porcelain").count("worktree ")==1,"先收尾其他 Git 工作树")
    s=load(root/".ai-dev/state.json")
    check(not any(i["status"]=="IMPLEMENTING" for i in s["items"].values()),"仍有活跃任务，先交接或停止")
    names=sorted(x.name for x in root.iterdir())
    stamp=[(x,(root/x).lstat().st_mtime_ns) for x in names]
    code=digest(encode([str(root),uid,stamp,s["revision"]]).encode())[:12]
    print("重置目标",root,"\n将整体移入同级备份（含 Git 历史、源码和隐藏文件）",encode(names))
    if not token:
        print("确认后执行 python dev.py reset --confirm",code)
        return
    check(code==token, "确认码不匹配，请重新预览")
    backup=root.with_name(root.name+".backup-"+uuid.uuid4().hex[:10])
    fresh=root.with_name(root.name+".fresh-"+uuid.uuid4().hex[:10])
    fresh.mkdir()
    setup(root,fresh)
    backup.mkdir()
    old,newfiles=[],[]
    try:
        for n in names:
            (root/n).rename(backup/n)
            old.append(n)
        for p in list(fresh.iterdir()):
            p.rename(root/p.name)
            newfiles.append(p.name)
    except OSError:
        for n in reversed(newfiles):
            (root/n).rename(fresh/n)
        for n in reversed(old):
            (backup/n).rename(root/n)
        raise
    fresh.rmdir()
    print("已重置，原项目保存在",backup)

def valid_path(v):
    return (isinstance(v,str) and bool(v.strip()) and "\\" not in v and ":" not in v and
            not v.startswith("/") and not re.search(r"[\x00-\x1f*?]",v) and
            not set(v.rstrip("/").split("/")) & {"",".","..",".git",".ai-dev"})

def overlaps(a,b):
    x,y=a.rstrip("/").casefold(),b.rstrip("/").casefold()
    return x==y or x.startswith(y+"/") or y.startswith(x+"/")

def capture(root,ref):
    check(valid_path(ref),"证据路径必须相对于 .ai-dev 且不含 ..")
    p=plain(root/".ai-dev"/ref)
    check(p.is_file() and read(p).strip() and "[待填写]" not in read(p),"缺少有效文件 "+ref)
    return sha(p)

def link_acceptance(doc,rows,items):
    """Keep legacy manifests readable. A single mapped ticket opts in the whole plan."""
    if not any("acceptance" in row for row in rows):
        return
    ids=re.findall(r"^##[ \t]+(A[0-9]+)(?=[ \t]|$)",doc,re.M)
    check(ids,"ACCEPTANCE.md 需要形如 ## A1 标题 的二级标题")
    check(len(set(ids))==len(ids),"ACCEPTANCE.md 验收编号重复")
    known,covered=set(ids),set()
    for row in rows:
        k,refs=row["id"],row.get("acceptance")
        check(isinstance(refs,list) and refs and all(isinstance(x,str) for x in refs),
              k+" 需要非空的 acceptance 编号数组")
        check(len(set(refs))==len(refs),k+" 验收编号重复")
        unknown=set(refs)-known
        check(not unknown,k+" 未知验收编号 "+", ".join(sorted(unknown)))
        items[k]["acceptance"]=refs
        covered.update(refs)
    check(covered==known,"未分配到任务的验收编号 "+", ".join(sorted(known-covered)))

def spec(root):
    d=root/".ai-dev"
    frozen={f"planning/{n}.md":capture(root,f"planning/{n}.md") for n in DOCS}
    mf="tickets/manifest.json"
    frozen[mf]=capture(root,mf)
    rows=load(d/mf)["tickets"]
    check(isinstance(rows,list) and rows,"任务列表为空")
    out={}
    for row in rows:
        k=row["id"]
        check(isinstance(k,str) and re.fullmatch(ID,k) and k not in out,"票号重复或无效 "+str(k))
        deps,scope=row["depends_on"],row["write_scope"]
        check(isinstance(row["title"],str) and row["title"].strip() and "\n" not in row["title"],"缺少单行标题")
        check(isinstance(deps,list) and all(isinstance(x,str) for x in deps) and len(set(deps))==len(deps),k+" 依赖格式不正确")
        check(isinstance(scope,list) and scope and all(valid_path(v) for v in scope), k+" 写入范围应为项目相对文件或目录")
        check(not any(overlaps(v,".agents/skills/core") or overlaps(v,"dev.py") for v in scope), "业务票不能修改工作流")
        ref=f"tickets/{k}.md"
        frozen[ref]=capture(root,ref)
        for h in ("目标","验收","测试"):
            check(h in read(d/ref),ref+" 缺少“"+h+"”，请在正文明确写出目标、验收、测试")
        out[k]=dict(title=row["title"],deps=deps,scope=scope,status="PENDING",failures=0,attempt=0)
    link_acceptance(read(d/"planning/ACCEPTANCE.md"),rows,out)
    seen=set()
    while len(seen)<len(out):
        available={k for k,i in out.items() if k not in seen and set(i["deps"])<=seen}
        check(available,"存在循环依赖或未知依赖："+str(sorted(set(out)-seen)))
        seen.update(available)
    return out,frozen

def refresh(s):
    items=s["items"]
    for i in items.values():
        if i["status"] in ("PENDING","READY"):
            i["status"]="READY" if all(items[k]["status"]=="DONE" for k in i["deps"]) else "PENDING"

def active(i):
    return i["status"] in ("IMPLEMENTING","VERIFYING","APPROVED","FIXING","BLOCKED")

def blockers(s,k):
    item=s["items"][k]
    return [j for j,t in s["items"].items() if j!=k and active(t) and
            (t.get("tree")=="." or item.get("tree")=="." or
             any(overlaps(x,y) for x in item["scope"] for y in t["scope"]))]

def available_slots(s, config):
    running=sum(i["status"]=="IMPLEMENTING" for i in s["items"].values())
    return max(0, config["parallel"]-running)

def start_error(s, k, config, tree=True):
    item=s["items"][k]
    if item["status"] not in ("READY","FIXING"):
        return "任务无法领取："+item["status"]
    conflicts=blockers(s,k)
    if conflicts:
        return "写入范围与在途任务冲突 "+str(conflicts)
    if not available_slots(s,config):
        return "并发已满"
    if not tree and any(active(v) for j,v in s["items"].items() if j!=k):
        return "串行任务须独占协调目录，请先完成其他在途票或用 --tree"
    return None

def route(s,config):
    if s["stage"]=="plan":
        return "plan · 补齐规划文档和任务，确认后执行 seal"
    if s["stage"]=="finalize":
        return "finalize · 整体测试、代码审查、验收和复盘（第 %d 轮）"%s["final_attempt"]
    if s["stage"]=="done":
        return "done · 查看交付报告。新需求可用 next 开始下一轮"
    for st,label in [("VERIFYING","独立验收"),("APPROVED","集成与复测"),("FIXING","按报告返工"),
                     ("READY","启动实现"),("IMPLEMENTING","核实活跃任务后继续"),("BLOCKED","解除阻塞")]:
        for k,i in s["items"].items():
            if i["status"]==st and not (st in ("READY","FIXING") and start_error(s,k,config)):
                return f"execute · {label} {k}"
    return "execute · 检查依赖"

def summary(s,config):
    return {"stage":s["stage"],"paused":s["paused"],"revision":s["revision"],"next":route(s,config),
            "round":s["round"],"integration_branch":s.get("integration_branch"),"baseline":s.get("baseline"),
            "notes":s["notes"],"tickets":{k:i["status"] for k,i in s["items"].items()},
            "available_slots":available_slots(s,config),
            "ready":[k for k,i in s["items"].items() if i["status"]=="READY" and not start_error(s,k,config)],
            "conflicts":{k:blockers(s,k) for k,i in s["items"].items() if i["status"]=="READY" and blockers(s,k)}}

def view_text(s,config):
    board=["# 开发看板","","|编号|任务|状态|依赖|负责人|提交|失败次数|","|---|---|---|---|---|---|---|"]
    rows=[]
    for k,i in s["items"].items():
        row=[k,i["title"],i["status"],", ".join(i["deps"]),i.get("worker",""),i.get("commit","")[:10],str(i["failures"])]
        board.append("|"+"|".join(x.replace("|",r"\|") for x in row)+"|")
        if i["status"]!="DONE":
            rows.append(f"- {k} {i['status']} · 工作区 {i.get('tree','尚未分配')} · 最近证据 {i.get('latest','无')}")
    hand=f"""# 当前交接 · 第 {s['round']} 轮

版本 {s['revision']} · {s['history'][-1]['time']} · {s['stage']} · 暂停 {s['paused']}

集成分支 {s.get('integration_branch','未绑定')} · 基线 {s.get('baseline','未冻结')}

## 下一步
{route(s,config)}

## 交接说明
{s['notes'] or '无补充说明'}

## 最近动作
"""+"\n".join("- "+x["event"] for x in s["history"][-6:])+"\n\n## 未完成工作\n"+("\n".join(rows) or "无在途任务")+"\n\n先核对 state.json、planning/、tickets/BOARD.md 和 Git 实况。未提交的判断须用实际证据复核。\n"
    return "\n".join(board)+"\n",hand

def render(root,s,config,phase=None):
    d=root/".ai-dev"
    board,hand=view_text(s,config)
    put(d/"tickets/BOARD.md",board)
    put(d/"execution/progress.json",{"revision":s["revision"],"items":s["items"]})
    put(d/"handoffs/CURRENT.md",hand)
    if phase:
        ref=d/"handoffs"/phase
        put(ref,hand)
        put(d/"checkpoints"/("%05d-"%s["revision"]+phase),hand)

def advance(s,event):
    refresh(s)
    s["revision"]+=1
    s["history"].append(dict(time=now(),event=event))

def save(root,s,event,config,phase=None):
    advance(s,event)
    data=root/".ai-dev"
    put(data/"state.json",s)
    put(data/"checkpoints"/("%05d.json"%s["revision"]),s)
    render(root,s,config,phase)

def phase(s,name):
    check(s["stage"]==name,"当前阶段为 "+s["stage"]+"，不能执行此操作")

def audit(root,s,a):
    for name,val in s["sealed"].items():
        check(capture(root,name)==val,"已确认文件有变化，请核实并恢复对应版本："+name)
    if s["stage"]=="plan":
        return
    if a.cmd not in ("status","bind","pause","handoff"):
        require_branch(root,s)
    head=repo(root)
    ancestor(root,s["baseline"],head)
    for k,i in s["items"].items():
        if i["status"]=="DONE":
            ancestor(root,i["integrated"],head)
            for ref,h in i["proof"].items():
                check(capture(root,ref)==h,k+" 证据发生变化 "+ref)
        elif active(i):
            for ref,h in i.get("proof",{}).items():
                check(capture(root,ref)==h,k+" 证据发生变化 "+ref)
            if "commit" in i:
                git(root,"cat-file","-e",i["commit"]+"^{commit}")
    if s["stage"]=="done":
        final=s["final_head"]
        if a.cmd=="next":
            tip=clean(root)
            if tip!=final or a.at is not None:
                check(a.at==tip,"交付后有变更，请核对差异并以 next --at 当前完整HEAD --note 说明确认。旧验收不覆盖新提交")
                ancestor(root,final,tip)
        elif a.cmd not in ("status","bind"):
            check(final==clean(root),"最终验收后代码变化，请用 status 核对后再 next --at 当前完整HEAD")
        for name,val in s["reports"].items():
            check(capture(root,name)==val,"交付报告变化 "+name)

def validate_report(path,tip,result,ticket=None):
    lines=read(path).splitlines()
    check(lines and lines[0].strip()==result,f"{path.name} 首行应为 {result}")
    fields={}
    for line in lines[1:]:
        pair=re.fullmatch(r"(提交|票号|检查|预期|实测)\s*[:：]\s*(.*)",line.strip())
        if pair:
            key,value=pair.groups()
            check(key not in fields,f"{path.name} 重复字段 {key}")
            fields[key]=value.strip()
    check(fields.get("提交")==tip,f"{path.name} 提交字段须匹配完整 SHA {tip}")
    if ticket:
        check(fields.get("票号")==ticket,f"{path.name} 票号应为 {ticket}")
    for key in ("检查","预期","实测"):
        check(fields.get(key,"").casefold() not in ("","-","todo","待填写","pass","fail","blocked"),
              f"{path.name} 缺少具体的{key}，请按命令表填写")

def evidence(root,s,a,prefix,tip):
    i=s["items"][a.ticket]
    ref=a.evidence
    check(ref and ref.startswith("execution/"+prefix+"/") and ref.endswith(".md"),"请指定 --evidence execution/"+prefix+"/唯一文件.md")
    check(all(ref.casefold()!=old.casefold() for item in s["items"].values() for old in item.get("used",[])),
          "每次都需要新的证据文件")
    value=capture(root,ref)
    validate_report(root/".ai-dev"/ref,tip,a.result if prefix=="reviews" else "PASS",a.ticket)
    i.setdefault("used",[]).append(ref)
    i.setdefault("proof",{})[ref]=value
    i["latest"]=ref

def worker_dir(root,i):
    if i.get("tree",".")==".":
        return root
    name=i["tree"]
    check(re.fullmatch(r"[0-9a-f]{10}-(?:r\d+-)?"+ID+r"-\d+",name),"工作区名称无效")
    p=plain(root.parent/name)
    check(Path(git(p,"rev-parse","--path-format=absolute","--git-common-dir")).resolve()==(root/".git").resolve(),"工作树不属于当前仓库")
    return p

def amend(root,s,a):
    """Append a frozen ticket or a scoped addendum without rewriting sealed inputs."""
    phase(s,"execute")
    items,k=s["items"],a.ticket
    check(a.note and a.note.strip(),"请用 --note 记录用户确认的变更及影响")
    check(a.scope and all(valid_path(x) and not overlaps(x,".agents/skills/core") and
                          not overlaps(x,"dev.py") for x in a.scope),"需要有效的业务文件 --scope")
    if a.cmd=="amend":
        check(k and re.fullmatch(r"T\d{3,6}",k) and k not in items,"请给出新的 T 编号")
        check(a.title and a.title.strip() and len(a.title.splitlines())==1,"需要单行 --title")
        deps=a.depends or []
        check(len(set(deps))==len(deps) and set(deps)<=items.keys(),"重复或未知依赖")
        ref=f"tickets/{k}.md"
        items[k]=dict(title=a.title,deps=deps,scope=a.scope,status="PENDING",failures=0,attempt=0)
    else:
        check(k in items and items[k]["status"] in ("PENDING","READY","IMPLEMENTING","FIXING"),
              "仅可扩展待开发、实现中或返工中的票")
        check(not a.depends and not a.title,"extend 仅追加写入范围，不改变依赖与标题")
        item=items[k]
        changes=item.setdefault("extensions",[])
        ref=f"tickets/{k}-change-{len(changes)+1}.md"
        check(not any(overlaps(x,y) for x in a.scope for j,v in items.items() if j!=k and active(v)
                      for y in v["scope"]),"新范围与其他在途票冲突")
        changes.append(dict(ref=ref,scope=a.scope,note=a.note))
        item["scope"].extend(a.scope)
    s["sealed"][ref]=capture(root,ref)
    body=read(root/".ai-dev"/ref)
    check(all(h in body for h in ("目标","验收","测试")),ref+" 须写明目标、验收和测试")
    s["paused"]=True

CYCLE_DIRS=("planning","tickets","execution","handoffs","reports","checkpoints")
JOURNAL="next.pending.json"

def cycle_archive(d,number):
    check(type(number)==int and number>0,"轮次无效")
    return plain(d/"cycles"/str(number))

def recover_archive(root,s,config):
    # Atomic replacement of state.json is the commit point. Before it we can
    # restore every moved directory. After it only new-round views are pending.
    d=root/".ai-dev"
    journal=plain(d/JOURNAL)
    tx=load(journal)
    archive=cycle_archive(d,tx["round"])
    check(tx["project"]==s["project"],"归档项目不匹配")
    current=sha(d/"state.json")
    if current==tx["before"]:
        check(s["round"]==tx["round"] and s["stage"]=="done","归档轮次不匹配")
        snapshot=plain(archive/"state.json")
        if snapshot.exists():
            check(sha(snapshot)==tx["snapshot"],"归档副本变化，已保留")
        restore=[]
        for name in reversed(CYCLE_DIRS):
            src,dest=plain(archive/name),plain(d/name)
            check((src.is_dir() and not dest.exists()) or (dest.is_dir() and not src.exists()),
                  "归档目录缺失或冲突，请保留两处内容并核对 "+name)
            if src.exists():
                restore.append((src,dest))
        for src,dest in restore:
            src.rename(dest)
        if snapshot.exists():
            snapshot.unlink()
        if archive.exists():
            archive.rmdir()
    else:
        check(current==tx["after"] and s["round"]==tx["round"]+1 and
              sha(archive/"state.json")==tx["snapshot"],"归档状态不匹配，请核对快照")
        for name in CYCLE_DIRS:
            check(plain(archive/name).is_dir(),"旧轮目录缺失 "+name)
        for name in CYCLE_DIRS:
            plain(d/name).mkdir(exist_ok=True)
        for name in ("reviews","results","evidence"):
            plain(d/"execution"/name).mkdir(exist_ok=True)
        manifest=plain(d/"tickets/manifest.json")
        if not manifest.exists():
            put(manifest,{"tickets":[]})
        put(d/"checkpoints/00001.json",s)
        render(root,s,config)
    journal.unlink()

def archive_round(root,s,note,event,config):
    d=root/".ai-dev"
    archive=cycle_archive(d,s["round"])
    check(not archive.exists(),"已有归档，请核对状态")
    for name in CYCLE_DIRS:
        check(plain(d/name).is_dir(),"归档目录缺失 "+name)
    new_state=initial(s["project"])
    new_state.update(round=s["round"]+1,notes=note)
    advance(new_state,event+" · "+note)
    tx=dict(project=s["project"],round=s["round"],before=sha(d/"state.json"),
            snapshot=digest(encode(s).encode()),after=digest(encode(new_state).encode()))
    put(d/JOURNAL,tx)
    try:
        archive.mkdir(parents=True)
        put(archive/"state.json",s)
        for name in CYCLE_DIRS:
            (d/name).rename(archive/name)
        put(d/"state.json",new_state)
    except OSError:
        recover_archive(root,load(d/"state.json"),config)
        raise
    s.clear()
    s.update(new_state)
    recover_archive(root,s,config)

def operate(root,s,a,config):
    cmd,k=a.cmd,a.ticket
    d=root/".ai-dev"
    items=s["items"]
    event=cmd+" "+(k or "")+" "+(a.agent or "")
    boundary=None
    if cmd in ("pause","handoff","resume"):
        s["paused"]=cmd!="resume" or s["stage"]=="done"
        if cmd!="resume":
            check(a.note and a.note.strip(),"请用 --note 写明进度、决定和阻塞")
    elif cmd=="seal":
        phase(s,"plan")
        items,frozen=spec(root)
        s["baseline"]=clean(root)
        s["integration_branch"]=branch(root)
        s.update(items=items,sealed=frozen,stage="execute",paused=True)
        boundary="01-planning.md"
    elif cmd=="bind":
        check(s["stage"]!="plan" and not s.get("integration_branch"),"仅用于已冻结但未绑定分支的项目")
        check(a.note and a.note.strip() and a.branch==branch(root),"请核对旧交接，指定当前 --branch 并用 --note 说明依据")
        check(all(v["branch"]==a.branch for v in items.values() if active(v) and v.get("tree")=="."),
              "旧串行票与当前分支不匹配")
        s["integration_branch"]=a.branch
        event+=" "+a.branch
    elif cmd in ("amend","extend"):
        amend(root,s,a)
        event+=" "+" ".join(a.scope)
        boundary="01-change.md"
    elif cmd=="next":
        phase(s,"done")
        check(a.note and a.note.strip(),"--note 描述新需求")
        if a.at and a.at!=s["final_head"]:
            event+=f" 已确认上轮未验收的额外提交 {s['final_head']}..{a.at}"
            s["post_delivery"]={"head":a.at,"note":a.note}
        archive_round(root,s,a.note,event.strip(),config)
        return
    elif cmd=="fix":
        phase(s,"finalize")
        check(k and re.fullmatch(r"FIX-\d{3,6}",k) and k not in items,"需要新的 FIX-001 格式的修复票")
        check(a.title and a.scope and all(valid_path(x) and not overlaps(x,".agents/skills/core") and not overlaps(x,"dev.py") for x in a.scope),"提供 --title 与 --scope")
        name="tickets/"+k+".md"
        s["sealed"][name]=capture(root,name)
        check(all(h in read(d/name) for h in ("目标","验收","测试")),"请在修复票写明目标、验收和测试")
        items[k]={"title":a.title,"deps":list(items),"scope":a.scope,"status":"READY","failures":0,"attempt":0}
        attempt=d/"reports"/("attempt-"+str(s["final_attempt"]))
        plain(attempt).mkdir(exist_ok=True)
        for n in REPORTS:
            f=d/"reports"/(n+".md")
            if f.exists():
                plain(f).rename(attempt/f.name)
        s.update(stage="execute",paused=True,final_attempt=s["final_attempt"]+1)
        boundary="03-return.md"
    elif cmd=="finish":
        phase(s,"finalize")
        tip=clean(root)
        check(a.agent and a.agent.strip(),"需要 --agent 验收会话标识")
        refs={}
        for name in REPORTS:
            ref="reports/"+name+".md"
            refs[ref]=capture(root,ref)
            if name!="retro":
                validate_report(d/ref,tip,"PASS")
        s.update(stage="done",paused=True,final_head=tip,reports=refs)
        boundary="03-finalization.md"
    else:
        phase(s,"execute")
        check(k in items,"请指定存在的票号")
        i=items[k]
        st=i["status"]
        check(a.agent and a.agent.strip(),"需要 --agent 会话标识")
        if cmd=="start":
            fixing=st=="FIXING"
            isolated=i.get("tree",".")!="." if fixing else a.tree
            reason=start_error(s,k,config,isolated)
            check(not reason,reason)
            base=clean(root)
            i["attempt"]+=1
            if not fixing:
                tag=f"{s['project'][:10]}-r{s['round']}-{k}-{s['revision']}"
                i.update(base=base,tree=tag if isolated else ".",branch="task/"+tag if isolated else git(root,"branch","--show-current"))
                if isolated:
                    path=plain(root.parent/tag)
                    check(not path.exists(),"目标工作树已存在")
                    git(root,"worktree","add","-b",i["branch"],str(path),base)
            else:
                tree=worker_dir(root,i)
                previous=clean(tree)
                check(branch(tree)==i["branch"],"返工分支与领取时不一致")
                ancestor(root,i["commit"],previous)
            i.update(status="IMPLEMENTING",worker=a.agent)
            i.setdefault("proof",{})
        elif cmd=="submit":
            check(st=="IMPLEMENTING" and i["worker"]==a.agent,"只允许对应的实现会话提交")
            tree=worker_dir(root,i)
            tip=clean(tree)
            check(git(tree,"branch","--show-current")==i["branch"],"分支与领取时不一致")
            ancestor(root,i["base"],tip)
            check(tip!=i.get("commit",i["base"]),"缺少本次实现的新提交")
            files=git(root,"-c","core.quotepath=false","diff","--no-renames","--name-only","-z",i["base"],tip).strip("\0").split("\0")
            check(files and files[0],"无实际变更")
            for v in files:
                check(any(v==p.rstrip("/") or v.startswith(p.rstrip("/")+"/") for p in i["scope"]), "超出写入范围 "+v)
            evidence(root,s,a,"results",tip)
            i.update(status="VERIFYING",commit=tip,files=files)
        elif cmd=="review":
            check(st=="VERIFYING" and a.result in ("PASS","FAIL","BLOCKED"),"待验收任务需要 --result PASS/FAIL/BLOCKED")
            check(not config["independent"] or i["worker"]!=a.agent,"独立验收需要另一个会话标识")
            tree=worker_dir(root,i)
            check(branch(tree)==i["branch"],"验收分支与领取时不一致")
            check(a.at==i["commit"] and clean(tree)==a.at,"请核对实际验收提交并用 --at 完整提交号")
            evidence(root,s,a,"reviews",a.at)
            if a.result=="FAIL":
                i["failures"]+=1
            dest={"PASS":"APPROVED","FAIL":"FIXING","BLOCKED":"BLOCKED"}[a.result]
            if a.result=="FAIL" and i["failures"]>config["max_retries"]:
                dest="BLOCKED"
            i.update(status=dest,reviewer=a.agent,verdict=a.result)
            event+=" "+a.result
            i.setdefault("reviews",[]).append(dict(agent=a.agent,result=a.result,commit=a.at,ref=a.evidence))
        elif cmd=="integrate":
            check(st=="APPROVED","任务尚未验收通过")
            tip=clean(root)
            ancestor(root,i["commit"],tip)
            check(a.at==tip,"集成验收需用 --at 指定当前 HEAD")
            evidence(root,s,a,"evidence",tip)
            i.update(status="DONE",integrated=tip)
            if all(x["status"]=="DONE" for x in items.values()):
                s.update(stage="finalize",paused=True)
                boundary="02-execution.md"
        elif cmd=="rework":
            check(st in ("APPROVED","VERIFYING") and a.note,"仅可退回已提交但未集成的票，请填写原因")
            i["failures"]+=1
            i.update(status="FIXING" if i["failures"]<=config["max_retries"] else "BLOCKED",verdict="FAIL")
        elif cmd=="recover":
            check(st in ("IMPLEMENTING","BLOCKED") and a.note,"仅处理在途或阻塞的票，需要 --note 记录原因")
            if st=="IMPLEMENTING":
                i["worker"]=a.agent
            else:
                i["status"]="FIXING" if i.get("verdict")=="FAIL" else "VERIFYING"
        else:
            raise Problem("未知操作")
        if not boundary:
            s["paused"]=False
    if a.note:
        s["notes"]=a.note
        event+=" · "+a.note
    elif boundary:
        s["notes"]=route(s,config)
    save(root,s,event.strip(),config,boundary)

def read_config(d):
    cfg=load(plain(d/"config.yaml"))
    check(type(cfg["parallel"])==int and cfg["parallel"]>0 and
          type(cfg["max_retries"])==int and cfg["max_retries"]>=0 and
          type(cfg["independent"])==bool,"配置不合法")
    return cfg

def doctor(root):
    """Inspect without updating project state, even when normal audit cannot run."""
    errors=[]
    warnings=[]
    checks=[]
    def probe(label,action):
        try:
            result=action()
            checks.append(label)
            return result
        except (Problem,OSError,ValueError,KeyError,IndexError,TypeError,AttributeError) as exc:
            errors.append(f"{label} · {exc}")

    distribution=root==BASE and CORE.parent.parent.name!=".agents"
    probe("Python",lambda: check(sys.version_info>=(3,9),"需要 Python 3.9+"))
    if sys.version_info[:2]==(3,9):
        warnings.append("当前使用 Python 3.9 兼容模式，推荐使用 3.10+")
    probe("Git",lambda: git(root,"--version"))
    probe("通用文件",lambda: bundle(root))
    if not distribution:
        d=root/".ai-dev"
        def state():
            uid=valid(root)
            s=load(plain(d/"state.json"))
            check(s["project"]==uid and s["schema"]==1 and s["stage"] in STAGES and
                  isinstance(s["items"],dict) and type(s["revision"])==int and
                  type(s["round"])==int and s["round"]>0,"状态或项目标记无效")
            return s
        s=probe("状态",state)
        config=probe("配置",lambda: read_config(d))
        def repository():
            check(Path(git(root,"rev-parse","--show-toplevel")).resolve()==root,"Git 根目录不符")
            if git(root,"--no-optional-locks","status","--porcelain"):
                warnings.append("协调目录有未提交改动")
        def project_docs():
            for name in PROJECT_DOCS:
                path=plain(root/name)
                if not path.exists():
                    warnings.append(f"缺少项目文档 {name}，可通过发行包 update 补齐")
                else:
                    check(path.is_file(),f"项目文档路径冲突 {path}")
        probe("项目文档",project_docs)
        probe("仓库",repository)
        pending=probe("归档日志",lambda: plain(d/JOURNAL).exists())
        if pending:
            errors.append("归档中断，请保留现场并运行 python dev.py resume 自动恢复")
        elif s and pending is False:
            def views():
                progress=load(plain(d/"execution/progress.json"))
                board,hand=view_text(s,config or DEFAULTS)
                check(progress=={"revision":s["revision"],"items":s["items"]} and
                      read(plain(d/"tickets/BOARD.md"))==board and
                      (not config or read(plain(d/"handoffs/CURRENT.md"))==hand),
                      "派生文件不一致，可用 resume 重建")
            probe("交接与看板",views)
            probe("冻结文件与证据",lambda: audit(root,s,argparse.Namespace(cmd="status")))
            if s["stage"]!="plan":
                probe("集成分支",lambda: require_branch(root,s))
            if s["stage"]=="done":
                def delivery():
                    if repo(root)!=s["final_head"]:
                        warnings.append("交付后提交有变化，请核对 status")
                probe("交付提交",delivery)
            def inspect_worker(k,i):
                if active(i):
                    tree=worker_dir(root,i)
                    check(branch(tree)==i["branch"],"任务分支变化")
                    if i["status"]=="VERIFYING":
                        check(repo(tree)==i["commit"],"待验收提交变化")
                    if tree!=root and git(tree,"--no-optional-locks","status","--porcelain"):
                        warnings.append(k+" 工作树有未提交改动")
            for k,i in s["items"].items():
                probe("任务 "+k,lambda: inspect_worker(k,i))
    print(encode(dict(version=VERSION,mode="distribution" if distribution else "project",
                      ok=not errors,checks=checks,warnings=warnings,errors=errors)))
    if errors:
        raise SystemExit(1)

def main():
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,"reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser=argparse.ArgumentParser(description="AI Dev Workflow · Codex 项目管理。项目用法见开发指南.md")
    parser.add_argument("cmd",nargs="?",default="status",choices="new status doctor check seal bind amend extend pause handoff resume start submit review integrate recover rework fix finish next update reset skills".split())
    parser.add_argument("ticket",nargs="?",help="票号，new / update 时为目录，skills 时为通用技能名")
    for flag in ("agent","at","confirm","title","note","result","evidence","branch"):
        parser.add_argument("--"+flag)
    parser.add_argument("--scope",nargs="+")
    parser.add_argument("--depends",nargs="+")
    parser.add_argument("--tree",action="store_true")
    parser.add_argument("--dry-run",action="store_true")
    a=parser.parse_args()
    if a.cmd=="new":
        check(a.ticket and not a.dry_run,"用 new 新目录 创建，路径中有空格时加引号")
        new(BASE,Path(os.path.abspath(a.ticket)))
        return
    root=Path.cwd().resolve()
    check(not a.dry_run or a.cmd=="reset","--dry-run 仅用于 reset")
    if a.cmd=="doctor":
        doctor(root)
        return
    if a.cmd=="skills" and root==BASE and not (root/MARK).exists():
        list_skills(root,a.ticket)
        return
    uid=valid(root)
    if a.cmd=="reset":
        check(not plain(root/".ai-dev"/JOURNAL).exists(),"归档未完成，请先运行 resume")
        check(root==BASE,"只允许在项目根调用自己的 dev.py reset")
        reset(root,None if a.dry_run else a.confirm)
        return
    with lock(root):
        d=root/".ai-dev"
        s=load(plain(d/"state.json"))
        check(s["schema"]==1 and s["project"]==uid and s["stage"] in STAGES,"状态版本或项目标记不匹配")
        if plain(d/JOURNAL).exists():
            check(a.cmd=="resume","归档中断，请运行 doctor 查看，再用 resume 自动恢复")
            recover_archive(root,s,read_config(d))
        if a.cmd=="skills":
            list_skills(root,a.ticket)
            return
        if a.cmd=="update":
            check(a.ticket and Path(a.ticket).resolve()==root and BASE!=root,"请在目标根目录调用新发行包的 dev.py update .")
            check(not any(v["status"]=="IMPLEMENTING" for v in s["items"].values()),"先暂停并收尾实现者")
            check(not any(active(v) and v.get("tree")=="." for v in s["items"].values()),
                  "升级提交会改变串行票的验收现场，请先收尾该票")
            install(BASE,root)
            print("已更新通用文件和默认分工偏好，项目进度未变")
            return
        cfg=read_config(d)
        audit(root,s,a)
        if a.cmd=="check":
            phase(s,"plan")
            planned,_=spec(root)
            print("任务、文档与依赖图校验通过")
            if "acceptance" in next(iter(planned.values())):
                for k,i in planned.items():
                    print(k,"→",", ".join(i["acceptance"]))
            else:
                print("未检查验收编号覆盖。请为每票配置 acceptance。")
            return
        if a.cmd!="status":
            operate(root,s,a,cfg)
        result=summary(s,cfg)
        if a.cmd=="status":
            result["git_status"]=git(root,"status","--short")
            result["current_branch"]=git(root,"branch","--show-current")
            if s["stage"]!="plan":
                result["head"]=repo(root)
                result["branch_matches"]=result["current_branch"]==s.get("integration_branch")
                if not result["branch_matches"]:
                    result["next"]="请先核对集成分支，未绑定时参见 bind"
            if s["stage"]=="done":
                result["final_head"]=s["final_head"]
                result["delivery_changed"]=bool(result["git_status"] or result["head"]!=s["final_head"])
                if result["delivery_changed"] and result["branch_matches"]:
                    result["next"]="交付后有变化，先核对差异与工作区；新增提交需 next --at 完整HEAD --note 说明"
            result["in_flight"]={k:{**i,"path":str(worker_dir(root,i))} for k,i in s["items"].items()
                                 if i.get("tree") and i["status"]!="DONE"}
        if a.ticket in s["items"]:
            result["ticket"]=s["items"][a.ticket]
        print(encode(result))

if __name__=="__main__":
    try:
        main()
    except (Problem,OSError,KeyError,ValueError,TypeError,IndexError) as error:
        sys.exit("操作停止 · "+str(error))
