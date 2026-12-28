"""Integration tests on disposable local Git repositories. No model or network needed."""
import hashlib
import json
import os
import re
import runpy
from unittest.mock import Mock, patch
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACK=Path(__file__).resolve().parents[1]
def command(cwd,*args,fail=False):
    p=subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    text=p.stdout.decode("utf-8","replace")
    error=p.stderr.decode("utf-8","replace")
    if (p.returncode!=0)!=fail:
        raise AssertionError(str(args)+"\n"+text+"\n"+error)
    return error if fail else text

def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(data if isinstance(data,str) else json.dumps(data),encoding="utf-8")
def read(p):
    return json.loads(p.read_text(encoding="utf-8"))
def git(p,*args):
    return command(p,"git",*args).strip()
def commit(p,msg):
    git(p,"add","-A")
    git(p,"-c","user.name=Workflow Test","-c","user.email=test@example.invalid","commit","-qm",msg)
    return git(p,"rev-parse","HEAD")

class TestWorkflow(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp=Path(td.name).resolve()
        self.p=self.tmp/"项目 A"
        self.d=self.p/".ai-dev"
        command(self.tmp,sys.executable,PACK/"dev.py","new",self.p)
    def wf(self,*args,fail=False):
        return command(self.p,sys.executable,"dev.py",*args,fail=fail)
    def state(self):
        return read(self.d/"state.json")
    def plan(self,parallel=False):
        for title in ("SPEC","ARCHITECTURE","GLOSSARY","DECISIONS","ACCEPTANCE"):
            write(self.d/"planning"/(title+".md"),"# "+title+"\nGiven 2 return 4")
        rows=[]
        for n,deps,paths in [("T001",[],["calc.py"]),("T002",[],["extra.py"]),("T003",["T001"],["calc.py"])]:
            rows.append(dict(id=n,title=n,depends_on=deps,write_scope=paths))
            write(self.d/f"tickets/{n}.md","目标 双倍\n验收 2 -> 4\n测试 测算")
            if not parallel:
                break
        write(self.d/"tickets/manifest.json",dict(tickets=rows))
        commit(self.p,"base")
        git(self.p,"switch","-qc","integration")
    def report(self,tip,k=None,result="PASS"):
        ticket=f"票号：{k}\n" if k else ""
        observed={"PASS":"twice(2) 返回 4","FAIL":"实际返回 2","BLOCKED":"测试环境缺失"}[result]
        return f"{result}\n{ticket}提交：{tip}\n检查：调用 twice(2)\n预期：返回 4\n实测：{observed}\n"
    def reports(self,tip):
        for name in ("integration-test","acceptance-report","code-review","retro"):
            write(self.d/f"reports/{name}.md",self.report(tip))
    def ev(self,where,name,body="test result"):
        ref=f"execution/{where}/{name}.md"
        write(self.d/ref,body)
        return ref
    def review(self,k,tip,verdict="PASS",agent="qa",fail=False):
        return self.wf("review",k,"--agent",agent,"--result",verdict,"--at",tip,
                       "--evidence",self.ev("reviews",k+verdict+tip[:6],self.report(tip,k,verdict)),fail=fail)
    def integrate(self,k):
        tip=git(self.p,"rev-parse","HEAD")
        return self.wf("integrate",k,"--agent","lead","--at",tip,
                       "--evidence",self.ev("evidence",k,self.report(tip,k)))
    def deliver(self,k,code="return x*2",filename="calc.py",agent="ds",tree=None):
        p=tree or self.p
        write(p/filename,"def twice(x):\n    "+code+"\n")
        tip=commit(p,k)
        self.wf("submit",k,"--agent",agent,"--evidence",self.ev("results",k+tip[:6],self.report(tip,k)))
        return tip

    def test_recovery_reject_fix_finish(self):
        self.plan()
        self.wf("check")
        self.wf("seal")
        self.wf("start","T001","--agent","lost")
        self.wf("pause","--note","stopped")
        self.wf("resume")
        self.wf("recover","T001","--agent","ds","--note","old session stopped")
        bad=self.deliver("T001","return x")
        probe="from calc import twice; assert twice(2)==4"
        command(self.p,sys.executable,"-B","-c",probe,fail=True)
        self.review("T001",bad,agent="ds",fail=True)
        self.review("T001",bad,"FAIL")
        self.assertEqual(self.state()["items"]["T001"]["status"],"FIXING")
        self.wf("start","T001","--agent","worker-2")
        previous=self.d/self.state()["items"]["T001"]["reviews"][0]["ref"]
        original=previous.read_bytes()
        write(previous,"overwritten")
        self.wf("status",fail=True)
        previous.write_bytes(original)
        good=self.deliver("T001",agent="worker-2")
        command(self.p,sys.executable,"-B","-c",probe)
        self.review("T001",bad,fail=True)
        self.review("T001",good)
        self.integrate("T001")
        self.assertEqual(self.state()["stage"],"finalize")
        self.wf("finish","--agent","fresh",fail=True)
        write(self.d/"tickets/FIX-001.md","目标 支持字符串，验收 A->AA，测试 回归")
        self.wf("fix","FIX-001","--scope","calc.py","--title","strings")
        self.wf("start","FIX-001","--agent","ds")
        tip=self.deliver("FIX-001","return x+x")
        command(self.p,sys.executable,"-B","-c",probe+"; assert twice('A')=='AA'")
        self.review("FIX-001",tip)
        self.integrate("FIX-001")
        self.reports(tip)
        self.wf("finish","--agent","fresh")
        self.assertEqual(json.loads(self.wf("status"))["stage"],"done")
        self.wf("next","--note","new goal")
        self.assertEqual(self.state()["stage"],"plan")
        self.assertTrue((self.d/"cycles/1/reports/retro.md").is_file())

    def test_branch_binding_and_tree_rounds(self):
        self.plan()
        git(self.p,"switch","--detach")
        self.wf("seal",fail=True)
        git(self.p,"switch","integration")
        self.wf("seal")
        git(self.p,"switch","-qc","other")
        self.wf("start","T001","--agent","ds","--tree",fail=True)
        self.assertFalse(json.loads(self.wf("status"))["branch_matches"])
        git(self.p,"switch","integration")
        self.wf("start","T001","--agent","ds","--tree")
        first=self.state()["items"]["T001"]["tree"]
        tree=self.p.parent/first
        tip=self.deliver("T001",tree=tree)
        git(tree,"switch","-qc","wrong-task")
        self.review("T001",tip,fail=True)
        git(tree,"switch","task/"+first)
        self.review("T001",tip)
        git(self.p,"switch","other")
        git(self.p,"merge","--ff-only",tip)
        proof=self.ev("evidence","T001",self.report(tip,"T001"))
        self.wf("integrate","T001","--agent","lead","--at",tip,"--evidence",proof,fail=True)
        git(self.p,"switch","integration")
        git(self.p,"merge","--ff-only",tip)
        self.integrate("T001")
        self.reports(tip)
        git(self.p,"switch","other")
        self.wf("finish","--agent","final",fail=True)
        git(self.p,"switch","integration")
        self.wf("finish","--agent","final")
        self.wf("next","--note","round two")
        for folder in ("planning","tickets"):
            for f in (self.d/"cycles/1"/folder).iterdir():
                if f.name!="BOARD.md":
                    write(self.d/folder/f.name,f.read_text(encoding="utf8"))
        self.wf("seal")
        self.wf("start","T001","--agent","ds","--tree")
        second=self.state()["items"]["T001"]["tree"]
        self.assertIn("-r2-",second)
        self.assertTrue(tree.is_dir() and (self.p.parent/second).is_dir())

    def test_serial_exclusive_until_integrated(self):
        self.plan(True)
        self.wf("seal")
        self.wf("start","T001","--agent","ds")
        tip=self.deliver("T001")
        command(self.p,sys.executable,PACK/"dev.py","update",".",fail=True)
        for flags in [[],["--tree"]]:
            self.wf("start","T002","--agent","two",*flags,fail=True)
        self.review("T001",tip,"BLOCKED")
        self.wf("start","T002","--agent","two",fail=True)
        self.wf("recover","T001","--agent","qa","--note","resolved")
        self.review("T001",tip)
        self.wf("start","T002","--agent","two",fail=True)
        self.integrate("T001")
        self.wf("start","T002","--agent","two","--tree")
        self.wf("start","T003","--agent","three",fail=True)

    def test_change_and_scope_extension(self):
        self.plan()
        self.wf("seal")
        write(self.d/"tickets/T004.md","目标 增加输出\n验收 A4\n测试 输出")
        args=["amend","T004","--scope","ui.py","--title","output","--note","confirmed"]
        self.wf(*args,"--depends","T099",fail=True)
        self.wf(*args,"--depends","T001")
        self.assertEqual(self.state()["items"]["T004"]["status"],"PENDING")
        self.wf("start","T001","--agent","ds","--tree")
        change=self.d/"tickets/T001-change-1.md"
        write(change,"目标 增加测试路径\n验收 A1\n测试 双倍")
        self.wf("extend","T001","--scope","dev.py","--note","invalid",fail=True)
        self.wf("extend","T001","--scope","tests","--note","confirmed")
        p=self.p.parent/self.state()["items"]["T001"]["tree"]
        write(p/"tests/test_calc.py","from calc import twice\nassert twice(2)==4")
        tip=self.deliver("T001",tree=p)
        self.wf("extend","T001","--scope","other","--note","late",fail=True)
        self.review("T001",tip)
        git(self.p,"merge","--ff-only",tip)
        self.integrate("T001")
        self.assertEqual(json.loads(self.wf("status"))["ready"],["T004"])
        write(change,"edited")
        self.wf("status",fail=True)

    def test_report_and_post_delivery(self):
        self.plan()
        self.wf("seal")
        self.wf("start","T001","--agent","ds")
        write(self.p/"calc.py","def twice(x): return x*2")
        tip=commit(self.p,"feature")
        for body in ["PASS\n"+tip,self.report(tip,"T002"),self.report("0"*40,"T001"),
                     self.report(tip,"T001").replace("实测：","")]:
            self.wf("submit","T001","--agent","ds","--evidence",self.ev("results","bad",body),fail=True)
        self.wf("submit","T001","--agent","ds","--evidence",self.ev("results","ok",self.report(tip,"T001")))
        self.wf("review","T001","--agent","qa","--result","PASS","--at",tip,
                "--evidence",self.ev("reviews","bad",self.report(tip,"T001","FAIL")),fail=True)
        self.review("T001",tip)
        self.integrate("T001")
        self.reports(tip)
        write(self.d/"reports/code-review.md","PASS\n"+tip)
        self.wf("finish","--agent","final",fail=True)
        self.reports(tip)
        self.wf("finish","--agent","final")
        write(self.p/"extra.md","docs")
        self.wf("next","--note","dirty","--at",tip,fail=True)
        after=commit(self.p,"docs")
        self.assertTrue(json.loads(self.wf("status"))["delivery_changed"])
        self.wf("next","--note","without explicit sha",fail=True)
        self.wf("next","--note","wrong sha","--at",tip,fail=True)
        self.wf("next","--note","checked docs","--at",after)
        old=read(self.d/"cycles/1/state.json")
        self.assertEqual(old["final_head"],tip)
        self.assertEqual(old["post_delivery"]["head"],after)

    def test_blocked_tree_keeps_scope(self):
        self.plan(True)
        self.wf("seal")
        self.wf("start","T001","--agent","ds","--tree")
        tree=self.p.parent/self.state()["items"]["T001"]["tree"]
        tip=self.deliver("T001",tree=tree)
        self.review("T001",tip,"BLOCKED")
        write(self.d/"tickets/T004.md","目标 修复计算，验收 A4，测试 回归")
        self.wf("amend","T004","--scope","calc.py","--title","calc","--note","confirmed")
        self.assertEqual(json.loads(self.wf("status"))["conflicts"]["T004"],["T001"])
        self.wf("start","T004","--agent","two","--tree",fail=True)
        self.wf("start","T002","--agent","two","--tree")
        write(self.d/"tickets/T002-change-1.md","目标 增加路径，验收 A2，测试 回归")
        self.wf("extend","T002","--scope","calc.py","--note","conflict",fail=True)

    def test_bind_legacy_once(self):
        self.plan()
        self.wf("seal")
        s=self.state()
        del s["integration_branch"]
        write(self.d/"state.json",s)
        self.wf("start","T001","--agent","ds",fail=True)
        self.wf("bind","--branch","wrong","--note","checked",fail=True)
        self.wf("bind","--branch","integration","--note","checked")
        self.wf("bind","--branch","integration","--note","again",fail=True)
        self.wf("start","T001","--agent","ds")

    def test_parallel_git_and_conflicts(self):
        self.plan(True)
        self.wf("seal")
        self.wf("start","T003","--agent","ds","--tree",fail=True)
        for k in ("T001","T002"):
            self.wf("start",k,"--agent","ds","--tree")
        self.wf("reset","--dry-run",fail=True)
        for k,filename in [("T001","calc.py"),("T002","extra.py")]:
            p=self.p.parent/self.state()["items"][k]["tree"]
            tip=self.deliver(k,filename=filename,tree=p)
            self.review(k,tip)
            self.wf("integrate",k,"--agent","lead","--at",tip,fail=True)
            git(self.p,"-c","user.name=Test","-c","user.email=test@example.invalid","merge","--no-edit",tip)
            self.integrate(k)
        self.assertEqual(json.loads(self.wf("status"))["ready"],["T003"])
        write(self.d/"planning/SPEC.md","unreviewed changes")
        self.wf("status",fail=True)

    def test_cycle_and_overlap(self):
        self.plan(True)
        mf=self.d/"tickets/manifest.json"
        manifest=read(mf)
        manifest["tickets"][0]["depends_on"]=["T003"]
        write(mf,manifest)
        self.wf("check",fail=True)
        manifest["tickets"][0]["depends_on"]=[]
        manifest["tickets"][1]["write_scope"]=["calc.py"]
        write(mf,manifest)
        self.wf("seal")
        self.wf("start","T001","--agent","one","--tree")
        self.wf("start","T002","--agent","two","--tree",fail=True)

    def test_codex_release_copy(self):
        self.wf("adapter","cursor",fail=True)
        self.assertFalse((self.p/".cursor").exists())
        self.assertEqual(json.loads(self.wf("skills"))["entries"],["develop","plan","execute","finalize"])
        git(self.p,"config","core.autocrlf","true")
        commit(self.p,"portable")
        git(self.p,"-c","core.autocrlf=true","checkout-index","-f","-a")
        self.wf("new",self.tmp/"derived")
        write(self.p/".agents/skills/core/plan/COMMAND.md","overwritten")
        self.wf("new",self.tmp/"rejected",fail=True)
        self.assertFalse((self.tmp/"rejected").exists())

    def test_source_and_adapted_bytes_and_command_separation(self):
        core=self.p/".agents/skills/core"
        catalog=json.loads(self.wf("skills"))
        self.assertEqual(len(catalog["core"]),17)
        self.assertEqual(catalog["commands"],["develop","plan","execute","finalize","verify"])
        self.assertEqual({p.parent.name for p in core.rglob("SKILL.md")},set(catalog["core"]))
        self.assertFalse((core/"verification-map").exists())
        for name in catalog["commands"]:
            self.assertTrue(self.wf("skills",name).startswith("# "))
            self.assertFalse((core/name/"agents/openai.yaml").exists())
        lock=read(core/"shared/upstream.json")
        self.assertEqual(lock["files"]["tdd/SKILL.md"]["repo"],"matt")
        for name,info in lock["files"].items():
            data=(core/name).read_bytes()
            self.assertEqual(data,(PACK/"skills/core"/name).read_bytes(),name)
            digest=hashlib.sha256(data).hexdigest()
            if "local_sha256" in info:
                self.assertNotEqual(digest,info["sha256"],name)
                self.assertEqual(digest,info["local_sha256"],name)
            else:
                self.assertEqual(digest,info["sha256"],name)
                blob=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
                self.assertEqual(blob,info["blob"],name)
        for name in catalog["core"]:
            self.assertIn(name+"/SKILL.md",lock["files"])
        for file in list(core.rglob("*.md"))+list(self.p.glob("*.md")):
            prose=re.sub(r"```.*?```","",file.read_text(encoding="utf-8"),flags=re.S)
            for link in re.findall(r"\]\(([^)]+)\)",prose):
                if link.startswith(("http:", "https:", "#")):
                    continue
                self.assertTrue((file.parent/link.split("#")[0]).exists(),(file,link))

    def test_reject_resealed_adaptation(self):
        core=self.p/".agents/skills/core"
        key="arena/SKILL.md"
        write(core/key,"unreviewed")
        manifest=read(core/"bundle.json")
        manifest["files"][key]=hashlib.sha256((core/key).read_bytes()).hexdigest()
        write(core/"bundle.json",manifest)
        self.assertIn("本地适配",self.wf("skills",fail=True))
        self.doctor(False)

    def test_project_guides_new_update_and_reset(self):
        guides=("开发指南.md","Skill适配说明.md")
        templates=PACK/"skills/core/shared/templates"
        def check_guides(target):
            for name in guides:
                self.assertEqual((target/name).read_bytes(),(templates/name).read_bytes())
                self.assertIn(name,(target/"AGENTS.md").read_text(encoding="utf-8"))
                self.assertIn(name,git(target,"-c","core.quotepath=false","ls-files","--others","--exclude-standard"))
        check_guides(self.p)
        write(self.p/guides[0],"项目私有说明")
        (self.p/guides[1]).unlink()
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        self.assertEqual((self.p/guides[0]).read_text(encoding="utf-8"),"项目私有说明")
        self.assertEqual((self.p/guides[1]).read_bytes(),(templates/guides[1]).read_bytes())
        self.wf("new",self.tmp/"derived")
        check_guides(self.tmp/"derived")
        token=self.wf("reset","--dry-run").split()[-1]
        self.wf("reset","--confirm",token)
        check_guides(self.p)
        self.doctor(True)

    def test_guide_conflict_and_local_formatting(self):
        guide=self.p/"开发指南.md"
        formatted=b"\xef\xbb\xbf"+guide.read_bytes().replace(b"\n",b"\r\n")
        guide.write_bytes(formatted)
        notes=self.p/"Skill适配说明.md"
        notes.unlink()
        self.assertIn(notes.name,str(self.doctor(True)["warnings"]))
        notes.mkdir()
        self.assertIn("项目文档路径冲突",str(self.doctor(False)["errors"]))
        self.assertIn("项目文档路径冲突",command(self.p,sys.executable,PACK/"dev.py","update",".",fail=True))
        notes.rmdir()
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        self.assertEqual(guide.read_bytes(),formatted)
        self.assertTrue(notes.is_file())
        self.doctor(True)

    def test_update_replaces_only_unmodified_project_templates(self):
        core=self.p/".agents/skills/core"
        manifest=read(core/"bundle.json")
        for name in ("开发指南.md","Skill适配说明.md","AGENTS.md"):
            key="shared/templates/"+name
            write(self.p/name,"installed template")
            write(core/key,"installed template")
            manifest["files"][key]=hashlib.sha256((core/key).read_bytes()).hexdigest()
        write(core/"bundle.json",manifest)
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        for name in ("开发指南.md","Skill适配说明.md","AGENTS.md"):
            self.assertEqual((self.p/name).read_bytes(),(PACK/"skills/core/shared/templates"/name).read_bytes())

    def test_codex_defaults_and_guide_catalog(self):
        cfg=read(self.d/"config.yaml")
        self.assertTrue(cfg["independent"])
        self.assertEqual(cfg["agents"]["verify"],"fresh-codex-subagent")
        self.assertEqual(cfg["model_policy"],"inherit-parent")
        for key in ("arena","code-review"):
            self.assertEqual(cfg["agents"][key],"parallel-codex-subagents")
        guide=(self.p/"开发指南.md").read_text(encoding="utf-8")
        notes=(self.p/"Skill适配说明.md").read_text(encoding="utf-8")
        for name in json.loads(self.wf("skills"))["core"]:
            self.assertIn("`"+name+"`",guide)
            self.assertIn(name,notes)
        for folder in (".cursor",".claude",".opencode"):
            self.assertFalse((self.p/folder).exists())

    def test_update_syncs_agent_defaults_and_preserves_overrides(self):
        path=self.d/"config.yaml"
        cfg=read(path)
        del cfg["model_policy"]
        cfg["parallel"]=4
        cfg["agents"]["arena"]="prefer-multiple-models"
        cfg["agents"]["code-review"]="custom-review"
        write(path,cfg)
        before=self.state()
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        cfg["model_policy"]="inherit-parent"
        cfg["agents"]["arena"]="parallel-codex-subagents"
        self.assertEqual(read(path),cfg)
        self.assertEqual(self.state(),before)
        current=path.read_bytes()
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        self.assertEqual(path.read_bytes(),current)
        self.doctor(True)

    def test_delegation_policy_in_distributed_instructions(self):
        core=self.p/".agents/skills/core"
        for p in [self.p/"AGENTS.md",core/"shared/WORKFLOW.md",
                  core/"arena/SKILL.md",core/"code-review/SKILL.md",
                  core/"interrogate/SKILL.md",core/"verify/COMMAND.md"]:
            self.assertRegex(p.read_text(encoding="utf-8"),r"继承主会话(当前)?模型",p)
        for p in core.rglob("*.md"):
            self.assertNotRegex(p.read_text(encoding="utf-8"),
                                r"优先多模型|分配不同模型|不同的可用模型|different available models",p)

    def test_reject_resealed_upstream_edit(self):
        core=self.p/".agents/skills/core"
        file=core/"tdd/tests.md"
        write(file,"edited")
        manifest=read(core/"bundle.json")
        manifest["files"]["tdd/tests.md"]=hashlib.sha256(file.read_bytes()).hexdigest()
        write(core/"bundle.json",manifest)
        self.assertIn("上游原件",self.wf("skills",fail=True))

    def test_legacy_command_upgrade(self):
        core=self.p/".agents/skills/core"
        manifest=read(core/"bundle.json")
        old=core/"develop/SKILL.md"
        write(old,"legacy")
        manifest["files"]["develop/SKILL.md"]=hashlib.sha256(old.read_bytes()).hexdigest()
        write(core/"bundle.json",manifest)
        write(self.p/"AGENTS.md","custom")
        f=self.p/".cursor/commands/develop.md"
        write(f,"unrelated custom command")
        expected=f.read_bytes()
        write(old,"local edits")
        command(self.p,sys.executable,PACK/"dev.py","update",".",fail=True)
        self.assertEqual(old.read_bytes(),b"local edits")
        write(old,"legacy")
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        self.assertFalse(old.exists())
        self.assertEqual(f.read_bytes(),expected)
        self.assertEqual((self.p/"AGENTS.md").read_bytes(),b"custom")
        self.doctor(True)

    def test_skill_catalog_and_handoff(self):
        expected={
            "plan":["grill-with-docs","domain-modeling","research","prototype","architect","arena","to-spec","to-tickets"],
            "execute":["tdd","diagnosing-bugs","create-verification-skill","maintain-verification-skill","interrogate"],
            "finalize":["blast-radius","code-review","retro","improve-codebase-architecture"],
        }
        catalog=json.loads(command(PACK,sys.executable,"dev.py","skills"))
        self.assertEqual(catalog["routes"],expected)
        self.assertEqual(catalog["core"],sorted(sum(expected.values(),[])))
        write(self.p/".agents/skills/project/local/SKILL.md","local")
        self.assertEqual(json.loads(self.wf("skills")),dict(catalog,project=["local"]))
        core=self.p/".agents/skills/core"
        write(core/"personal/SKILL.md","unlisted")
        self.assertEqual(json.loads(self.wf("skills"))["unlisted"],["personal"])
        self.wf("new",self.tmp/"clean")
        self.assertEqual(json.loads(command(self.tmp/"clean",sys.executable,"dev.py","skills")),catalog)
        for stage,names in expected.items():
            links=re.findall(r"\]\(\.\./([a-z-]+)/SKILL.md\)",(core/stage/"COMMAND.md").read_text(encoding="utf-8"))
            self.assertCountEqual(links,names)
        for name in catalog["core"]:
            body=(core/name/"SKILL.md").read_text(encoding="utf-8")
            self.assertEqual(body.splitlines()[1],"name: "+name)
            self.assertEqual(self.wf("skills",name),body)
            for link in re.findall(r"\]\(([^)]+\.md)\)",body):
                self.assertTrue((core/name/link).resolve().is_file(),(name,link))
        self.plan()
        self.wf("seal")
        self.wf("start","T001","--agent","ds")
        tip=self.deliver("T001")
        before=self.state()
        self.assertEqual(self.wf("skills","verify").strip().splitlines(),
                         (core/"verify/COMMAND.md").read_text(encoding="utf-8").strip().splitlines())
        self.wf("skills","../plan",fail=True)
        self.assertEqual(self.state(),before)
        self.review("T001",tip)
        self.integrate("T001")
        self.assertEqual(self.state()["stage"],"finalize")

    def test_example_acceptance_and_ready_frontier(self):
        self.plan()
        example=(self.p/".agents/skills/core/shared/templates/example.md").read_text(encoding="utf-8")
        rows=json.loads(example.split("```json")[1].split("```")[0])
        write(self.d/"tickets/manifest.json",rows)
        write(self.d/"planning/ACCEPTANCE.md",example.split("## 任务清单")[0])
        for row in rows["tickets"]:
            name=row["id"]+".md"
            write(self.d/"tickets"/name,example.split("### "+name)[1].split("### ")[0])
        self.assertIn("A3",self.wf("check"))
        self.wf("seal")
        self.assertEqual(json.loads(self.wf("status"))["ready"],["T001"])
        self.wf("start","T001","--agent","ds")
        tip=self.deliver("T001",filename="src/store.py")
        self.review("T001",tip)
        self.integrate("T001")
        self.assertEqual(json.loads(self.wf("status"))["ready"],["T002","T003"])
        self.assertEqual(json.loads(self.wf("status","T002"))["ticket"]["acceptance"],["A2"])

    def test_readable_ticket_errors(self):
        self.plan()
        write(self.d/"tickets/T001.md","完成双倍计算。验收和测试用 2 得 4。")
        result=subprocess.run([sys.executable,"dev.py","check"],cwd=self.p,capture_output=True,
                              env=dict(os.environ,PYTHONIOENCODING="gbk"))
        self.assertNotEqual(result.returncode,0)
        self.assertIn("目标",result.stderr.decode("utf8"))

    def test_acceptance_coverage_and_legacy(self):
        self.plan(parallel=True)
        self.assertIn("未检查验收编号",self.wf("check"))
        doc=self.d/"planning/ACCEPTANCE.md"
        mf=self.d/"tickets/manifest.json"
        rows=read(mf)["tickets"]
        for row in rows:
            row["acceptance"]=["A1"]
        write(mf,dict(tickets=rows))
        for invalid in ("no headings","## A1 x\n## A1 y","## A1 x\n## A2 y"):
            write(doc,invalid)
            self.wf("check",fail=True)
            self.wf("seal",fail=True)
            self.assertEqual(self.state()["stage"],"plan")
        for invalid in ([],["A2","A2"],["A2","A9"],"A2",[{}],None):
            rows[1]["acceptance"]=invalid
            write(mf,dict(tickets=rows))
            self.wf("check",fail=True)
        del rows[1]["acceptance"]
        write(mf,dict(tickets=rows))
        self.wf("check",fail=True)
        rows[1]["acceptance"]=["A1","A2"]
        write(mf,dict(tickets=rows))
        self.wf("check")
        self.wf("seal")
        self.assertEqual(self.state()["items"]["T002"]["acceptance"],["A1","A2"])
        write(doc,"## A1 changed")
        self.wf("status",fail=True)

    def test_skill_upgrade_collision_and_integrity(self):
        core=self.p/".agents/skills/core"
        index=read(core/"bundle.json")
        del index["files"]["tdd/SKILL.md"]
        write(core/"bundle.json",index)
        self.wf("skills",fail=True)
        custom=core/"tdd/SKILL.md"
        write(custom,"local custom skill")
        command(self.p,sys.executable,PACK/"dev.py","update",".",fail=True)
        self.assertEqual(custom.read_text(),"local custom skill")
        custom.rename(self.tmp/"saved.md")
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        self.assertEqual(custom.read_bytes(),(PACK/"skills/core/tdd/SKILL.md").read_bytes())
        self.assertIn("tdd",json.loads(self.wf("skills"))["core"])
        write(custom,"changed")
        self.wf("new",self.tmp/"bad-copy",fail=True)
        self.assertFalse((self.tmp/"bad-copy").exists())

    def test_scope_and_retry_limit(self):
        self.plan()
        cfg=read(self.d/"config.yaml")
        cfg["max_retries"]=0
        write(self.d/"config.yaml",cfg)
        self.wf("seal")
        self.wf("start","T001","--agent","d")
        write(self.p/"other.txt","wrong")
        commit(self.p,"out-of-scope")
        self.wf("submit","T001","--agent","d","--evidence",self.ev("results","wrong"),fail=True)
        git(self.p,"rm","other.txt")
        tip=self.deliver("T001",agent="d")
        self.review("T001",tip,"FAIL")
        self.assertEqual(self.state()["items"]["T001"]["status"],"BLOCKED")
        self.wf("start","T001","--agent","two",fail=True)

    def test_clean_new_reset_upgrade(self):
        prior=self.state()["project"]
        write(self.p/"secret.txt","old")
        write(self.p/".env","fake")
        write(self.p/".agents/skills/project/my-only/SKILL.md","project data")
        write(self.p/".agents/skills/core/extra.txt","unlisted")
        other=self.tmp/"new"
        self.wf("new",other)
        self.wf("new",other,fail=True)
        self.assertFalse((other/".agents/skills/core/extra.txt").exists())
        command(self.p,sys.executable,PACK/"dev.py","update",".")
        self.assertTrue((self.p/".agents/skills/project/my-only/SKILL.md").exists())
        self.wf("reset","--confirm","wrong",fail=True)
        token=self.wf("reset","--dry-run").split()[-1]
        self.wf("reset","--confirm",token)
        self.assertNotEqual(self.state()["project"],prior)
        for p in (self.p,other):
            self.assertFalse((p/".env").exists())
            self.assertFalse((p/"secret.txt").exists())
            self.assertFalse((p/".agents/skills/project/my-only").exists())
        self.assertEqual(len(list(self.tmp.glob("*.backup-*/secret.txt"))),1)

    def test_manual_retry_can_pass_after_limit(self):
        self.plan()
        cfg=read(self.d/"config.yaml")
        cfg["max_retries"]=0
        write(self.d/"config.yaml",cfg)
        self.wf("seal")
        self.wf("start","T001","--agent","ds")
        self.review("T001",self.deliver("T001","return x"),"FAIL")
        self.wf("recover","T001","--agent","lead","--note","允许一次人工返工")
        self.wf("start","T001","--agent","ds")
        tip=self.deliver("T001")
        self.review("T001",tip,"BLOCKED")
        self.wf("recover","T001","--agent","lead","--note","环境已恢复")
        self.review("T001",tip)
        self.integrate("T001")
        self.assertEqual(self.state()["items"]["T001"]["failures"],1)
        self.assertEqual(self.state()["stage"],"finalize")

    def test_capacity_for_ready_and_fixing(self):
        self.plan(True)
        cfg=read(self.d/"config.yaml")
        cfg["parallel"]=1
        write(self.d/"config.yaml",cfg)
        self.wf("seal")
        self.wf("start","T001","--agent","ds","--tree")
        info=json.loads(self.wf("status"))
        self.assertEqual((info["ready"],info["available_slots"]),([],0))
        self.assertNotIn("T002",info["next"])
        self.assertEqual(info["tickets"]["T002"],"READY")
        self.assertIn("并发已满",self.wf("start","T002","--agent","other","--tree",fail=True))
        tip=self.deliver("T001",tree=Path(info["in_flight"]["T001"]["path"]))
        self.assertEqual(json.loads(self.wf("status"))["ready"],["T002"])
        self.wf("start","T002","--agent","other","--tree")
        info=json.loads(self.review("T001",tip,"FAIL"))
        self.assertNotIn("返工",info["next"])
        self.assertIn(info["next"],(self.d/"handoffs/CURRENT.md").read_text(encoding="utf-8"))
        self.assertIn("并发已满",self.wf("start","T001","--agent","ds",fail=True))
        cfg["parallel"]=2
        write(self.d/"config.yaml",cfg)
        self.assertIn("返工",json.loads(self.wf("status"))["next"])
        self.wf("start","T001","--agent","ds")

    def doctor(self,healthy):
        r=subprocess.run([sys.executable,"dev.py","doctor"],cwd=self.p,capture_output=True)
        self.assertEqual(r.returncode,0 if healthy else 1,r.stdout+r.stderr)
        data=json.loads(r.stdout)
        self.assertEqual(data["ok"],healthy)
        return data

    def test_doctor_is_read_only_and_aggregates_errors(self):
        release=json.loads(command(PACK,sys.executable,"dev.py","doctor"))
        self.assertTrue(release["ok"])
        self.assertEqual(release["mode"],"distribution")
        self.assertEqual(self.doctor(True)["mode"],"project")
        self.plan()
        self.wf("seal")
        before=self.state()
        write(self.d/"config.yaml",{"parallel":0})
        write(self.d/"planning/SPEC.md","edited")
        write(self.d/"execution/progress.json",{})
        git(self.p,"switch","-qc","other")
        errors=self.doctor(False)["errors"]
        for text in ("配置","SPEC","派生","集成分支"):
            self.assertIn(text,str(errors))
        self.assertEqual(self.state(),before)
        self.assertEqual(read(self.d/"execution/progress.json"),{})
        write(self.d/"state.json","{")
        self.assertIn("状态",str(self.doctor(False)["errors"]))

    def test_doctor_detects_missing_tree(self):
        self.plan()
        self.wf("seal")
        self.wf("start","T001","--agent","a","--tree")
        self.doctor(True)
        p=self.tmp/self.state()["items"]["T001"]["tree"]
        p.rename(self.tmp/"moved")
        self.assertIn("T001",str(self.doctor(False)["errors"]))

    def completed_round(self):
        self.plan()
        self.wf("seal")
        self.wf("start","T001","--agent","ds")
        tip=self.deliver("T001")
        self.review("T001",tip)
        self.integrate("T001")
        self.reports(tip)
        self.wf("finish","--agent","final")
        return runpy.run_path(str(PACK/"skills/core/develop/scripts/workflow.py"))

    def interrupt_next(self,w,error):
        rename=Path.rename
        def interrupt(src,dst):
            if src==self.d/"tickets":
                raise error("模拟中断")
            return rename(src,dst)
        with patch.object(Path,"rename",interrupt),self.assertRaises(error):
            w["archive_round"](self.p,self.state(),"next","next",w["DEFAULTS"])

    def test_archive_io_failure_rolls_back(self):
        w=self.completed_round()
        before=self.state()
        self.interrupt_next(w,OSError)
        self.assertEqual(self.state(),before)
        self.assertFalse((self.d/"cycles/1").exists())
        self.doctor(True)
        self.wf("next","--note","retry")
        self.assertEqual(self.state()["round"],2)

    def test_resume_before_archive_commit(self):
        w=self.completed_round()
        before=self.state()
        self.interrupt_next(w,KeyboardInterrupt)
        self.assertIn("resume",str(self.doctor(False)["errors"]))
        for args in [("status",),("reset","--dry-run"),("next","--note","again")]:
            self.assertIn("resume",self.wf(*args,fail=True))
        self.wf("resume")
        self.doctor(True)
        self.assertEqual(self.state()["stage"],"done")
        self.assertEqual(self.state()["sealed"],before["sealed"])
        self.wf("next","--note","retry")
        self.assertEqual(read(self.d/"cycles/1/state.json")["reports"],before["reports"])

    def test_resume_after_archive_commit(self):
        w=self.completed_round()
        old=self.state()
        archive=w["archive_round"]
        with patch.dict(archive.__globals__,render=Mock(side_effect=KeyboardInterrupt)),self.assertRaises(KeyboardInterrupt):
            archive(self.p,self.state(),"new target","next",w["DEFAULTS"])
        self.doctor(False)
        self.wf("resume")
        self.doctor(True)
        self.assertEqual(read(self.d/"cycles/1/state.json"),old)
        self.assertEqual(self.state()["notes"],"new target")
        self.assertEqual(self.state()["round"],2)
        self.assertEqual(self.state()["stage"],"plan")
        self.assertEqual(read(self.d/"tickets/manifest.json"),{"tickets":[]})
        self.wf("resume")
        self.assertEqual(self.state()["round"],2)

    def test_archive_conflict_preserves_both_directories(self):
        w=self.completed_round()
        self.interrupt_next(w,KeyboardInterrupt)
        write(self.d/"planning/SPEC.md","local")
        self.wf("resume",fail=True)
        self.assertEqual((self.d/"planning/SPEC.md").read_text(encoding="utf-8"),"local")
        self.assertIn("Given",(self.d/"cycles/1/planning/SPEC.md").read_text(encoding="utf-8"))
        self.assertTrue((self.d/w["JOURNAL"]).exists())

    def test_reject_link_in_target_path(self):
        if os.name=="nt":
            self.skipTest("Windows link creation may require elevated privileges")
        (self.tmp/"linked").symlink_to(self.p,target_is_directory=True)
        self.assertIn("拒绝链接",self.wf("new",self.tmp/"linked"/"nested",fail=True))
        self.assertFalse((self.p/"nested").exists())

if __name__=="__main__":
    unittest.main(verbosity=2)
