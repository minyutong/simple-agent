from pathlib import Path
import sys,os,json,traceback
root=Path.cwd()
sys.path.insert(0,str(root))
import launch
launch.prepare(False)
from streamlit import config
config.get_config_options(force_reparse=True,options_from_flags={"global.developmentMode":False,"server.fileWatcherType":"none","browser.gatherUsageStats":False})
from streamlit.testing.v1 import AppTest
def check(at):
 if at.error: raise AssertionError([str(s.value)[:300] for s in at.error])
 if at.exception:raise AssertionError([s.value for s in at.exception])
 print("errors", [v.value[:120] for v in at.error],flush=True)
def jump(at,txt):
 b=next(t for t in at.button if txt in t.label)
 assert not b.disabled,txt
 b.click().run(timeout=240);check(at)
a=AppTest.from_file(str(root/'app.py'),default_timeout=150).run()
check(a)
assert any("2.4.1" in c.value for c in a.caption)
print('default home',[(r.label,r.value) for r in a.radio],flush=True)
a.radio(key='source').set_value("PMC 真实案例").run();check(a)
jump(a,'扫描并分流')
jump(a,'确认以上通道并分析')
infos=[v.value[:120] for v in a.info if '已计算' in v.value]
print('PMC results',infos,flush=True)
assert any('已计算 6' in i and '处理失败 0' in i for i in infos),infos
a.radio(key="module").set_value('practice').run()
check(a)
assert any('N22' in str(v.value) for v in [*a.title,*a.header,*a.markdown,*a.subheader,*a.caption])
print('N22 passed',flush=True)
(Path(sys.argv[1])/'ui_result.json').write_text(json.dumps(dict(verified='AppTest',pmc=infos,n22='PASS',version='2.4.1'),ensure_ascii=False),'utf8')