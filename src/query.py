"""离线检索入口。只返回原文候选，不生成维修建议。"""
import re,sys,unicodedata,tempfile,subprocess
from pathlib import Path
import engine as e
import numpy as np

from terms import expand,entries
term_codes={}
for model,kind,code,name,*_ in e.csvread(e.D/'术语词典/第三版/型号词典.csv'):
    term_codes.setdefault((model,kind,name),set()).add(code.upper())
old_intent=e.intent
def classify(m,s):
    s=unicodedata.normalize('NFKC',s)
    if re.search(r'排查|原因|检查|核对|处理办法|怎么修|如何排除|为什么|怎么回事|导致|引起',s):
        return '排查'
    if e.words(s)&e.codes[m] and re.search('与.*有关|和.*有关|触发条件',s):
        return '排查'
    if re.search(r'状态值|设定值|设置值|出厂值|出厂默认|本机地址|站号|地址范围|参数编号|取值范围|最多能填|最少能填|怎么设置|如何配置|波特率.*多少',s):
        return '参数'
    if (params(s) or any(r[0]==m and r[3]=='参数' and r[2] in s for r in entries)) and not e.words(s)&e.codes[m]:
        return '参数'
    return old_intent(m,s)
e.intent=classify

from functools import lru_cache

# 先提取完整串，再按型号查证。保留原有中文标点，避免改变问题向量。
WIDTH=str.maketrans({chr(i):chr(i-65248) for i in range(65281,65375) if chr(i) not in '，？！：；'})
FAMILY=re.compile(r'(?<![A-Z0-9])(?:FR[- ]?[A-Z]\d{3}|MD\d{3}|V\d{4})[A-Z0-9]*(?:-[A-Z0-9]+)*',re.I)
ALARM=re.compile(r'(?<![A-Z0-9])(?:ERR\d|E\.[A-Z0-9]|E\d|[ALN]\d{3})[A-Z0-9]*(?:[.-][A-Z0-9]+)*',re.I)
BROAD=re.compile(r'(?<![A-Z0-9])(?!(?:RS-485|RS-232|RS-422)(?![A-Z0-9]))(?:[A-Z][A-Z0-9]-\d+|PR\.\s*\d+)[A-Z0-9]*(?:[.-][A-Z0-9]+)*',re.I)
def clean(s):
    s=s.translate(WIDTH).strip()
    s=re.sub(r'(?i)(?<![A-Z0-9.])E\.[ \t]+(?=1(?:0)?(?![A-Z0-9.]))','E.',s)
    s=re.sub(r'(?i)(?<![a-z0-9])pr\.\s+(?=\d)','Pr.',s)
    return re.sub(r'(?<=[a-zA-Z0-9])\.(?=\s|$|[，。？！一-鿿])','',s)
def key(s):
    return re.sub(r'\s+','',s.upper())
@lru_cache(None)
def param_index(m):
    # 只表示该型号手册里确实出现过，不保证每处都是参数定义。
    return frozenset(x for i in e.models[m] for x in params(e.docs[i][4]))
def validate(m,s):
    tokens={key(x) for x in BROAD.findall(s)}
    if tokens-param_index(m):
        return '本型号手册中未核实该参数编号，请检查型号和完整编号。'
    if len(tokens)>1:return '请指定一个要查询的参数编号。'
    alarms={key(x) for x in ALARM.findall(BROAD.sub(' ',s))}
    if alarms-e.codes[m]:
        return '该型号的故障词表未收录输入中的部分代码，请核对型号和完整显示。'
    if len(alarms)>1:return '请指明要查询的一个报警代码。'
    return ''

def route(s,model=None,trace=None):
    s=clean(s)
    found=set()
    for m in filter(None,e.models):
        pattern=r'(?<![A-Z0-9])'+re.escape(m).replace(r'\-',r'[- ]?')+r'(?![A-Z0-9-])'
        if re.search(pattern,s,re.I):
            found.add(m)
            s=re.sub(pattern,'',s,flags=re.I)
    if FAMILY.search(s):return None,s,'有型号不在当前手册范围内，请确认要查的完整型号。'
    if model:found.add(model)
    if len(found)>1:return None,s,'提到了多个型号，请指定这次要查的型号。'
    if not found or not found<=e.models.keys():
        if re.search('屏|人机界面',s):return None,s,'请确认断开的是哪两台设备之间的连接，并提供变频器型号。'
        if '地址' in s:return None,s,'请提供变频器型号、接口和通信协议。'
        return None,s,'请提供厂家和完整型号，以及面板显示的原文或完整代码。'
    m=found.pop()
    s=s.strip(' ，,。:：')
    if not s:return m,s,'想查哪个参数或报警？'
    warning=validate(m,s)
    if warning:return m,s,warning
    if params(s) and not ALARM.search(BROAD.sub(' ',s)):
        s=re.sub(r'^(?:没有报警|不是查故障码)[，,。 ]+','',s)
    if re.search('(?<!是)不是|并非|(?<!有)没有|并未|未发生|还是|或者',s) and re.search(r'过流|过载|缺相|故障码|跳闸|过电流|报警|[Ee]rr|[Ee]\.',s):
        return m,s,'请确认实际出现的现象或代码，排除项和备选项不能当成已发生的故障。'
    if re.search('没报|未报|未出现|排除掉|并不是',s) and re.search('过流|过压|缺相|超载|过载',s):
        return m,s,'请说明实际发生的报警，排除的故障不能作为检索条件。'
    if not params(s) and not e.words(s)&e.codes[m]:
        if re.search('通[讯信].*(老断|时断时续|断断续续|不上|总断|频繁掉线)',s):
            return m,s,'请补充通信协议、连接对象和面板报警，单凭断连无法确定故障。'
        if re.search('过压|过电压|过流|过电流',s):
            phases=sum(bool(re.search(p,s)) for p in ('加速|升速|提速','减速|降速','恒速|稳速|匀速'))
            if phases>1 or (phases==0 and re.search('过压|过电压',s)):
                return m,s,'请确认报警发生在加速、恒速还是减速时，或提供代码。'
        if re.search('缺相|少一相',s) and re.search('输入|进线|电源侧',s) and re.search('输出|出线|电机侧',s):
            return m,s,'请明确具体缺相的一侧。'
    t,changes,warning=expand(m,s,e.rewrite)
    if warning:return m,s,warning
    if changes and changes[0][-1]=='参数' and e.words(s)&e.codes[m]:
        t=s;changes=[]
    for _,name,_,_,_,kind in changes:
        stated=params(s) if kind=='参数' else e.words(s)&e.codes[m]
        if stated and not stated & term_codes[m,kind,name]:
            return m,s,'提供的编号和描述在该型号手册中不一致，请核对面板代码或参数号。'
    if trace is not None:trace.extend(changes)
    if len(params(t))>1:return m,s,'请指定一个要查询的参数编号。'
    known=e.words(t)&e.codes[m]
    if len(known)>1:return m,s,'请指明要查询的一个报警代码。'
    if not known:
        if '缺相' in t and not re.search('输入|输出',t):return m,s,'请确认是输入侧还是输出侧缺相，或提供报警代码。'
        if re.search('过载|超载',t) and not re.search('马达|电机|变频器过载|逆变器过载',t):return m,s,'过载提示指电机还是变频器？请提供面板显示。'
        if re.search('过流|过电流',t) and not re.search('加速|恒速|减速|辨识|起动|启动',t):return m,s,'发生在加速、恒速还是减速时？请提供面板显示。'
        if re.search('通[讯信].*(超时|不上|中断|掉线)|连不上|老断',t) and not e.protocols(t) and classify(m,t)!='参数':
            return m,s,'请提供通信协议、连接的设备和面板提示。'
        if '跳闸' in s and not re.search('过流|过电流',s):return m,s,'仅凭跳闸无法确定故障，请提供面板显示及发生时的运行状态。'
        if classify(m,t)=='未知' and not e.extract(m,t)[1]:return m,s,'请补充具体的报警显示、参数编号或要查的内容。'
    return m,t,''

PARAM=re.compile(r'(?<![A-Z0-9])(?:[A-Z][A-Z0-9]-[0-9]{2}|PR\.\s*\d+)(?![A-Z0-9.-])',re.I)
def params(s):
    return {re.sub(r'\s+','',x.upper()) for x in PARAM.findall(unicodedata.normalize('NFKC',s))}
def reorder(m,s,tag,ids):
    # 只在现有候选内按完整标识符分组，同组保留融合名次。
    keys=params(s) if tag=='参数' else e.words(s)&e.codes[m]
    if len(keys)!=1:return ids
    def priority(i):
        text=e.docs[i][4]
        if not keys & (params(text) if tag=='参数' else e.words(text)):
            return 0
        # 只有目标代码所在的故障说明块可获得额外优先级。
        if tag=='排查':
            for block in re.split(r'(?=操作面板显示\s*[|：:])',text):
                if not block.startswith('操作面板显示'):continue
                if keys & e.words(block.splitlines()[0]) and '检查要点' in block:
                    return 2
        return 1
    return sorted(ids,key=priority,reverse=True)

def query(s):
    trace=[]
    m,t,ask=route(s,trace=trace)
    if ask:
        print('需要补充信息：',ask)
        return
    for original,name,f,start,end,kind in trace:
        print('术语对照',original,'→',name,'依据',f,'PDF页',start if start==end else start+'至'+end)
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'q.npy'
        subprocess.run([sys.executable,Path(__file__).with_name('questions_bge.py'),t,path],check=True)
        tag,_,_,res=e.rank(m,t,np.load(path))
    print('型号',m,'意图',tag,'检索词',t)
    for i in reorder(m,t,tag,res['联合'][0])[:5]:
        _,f,p,k,txt,_=e.docs[i]
        print(f,'PDF页',p,'印刷页',e.pages[f,p],'段',k)
        print(txt)
if __name__=='__main__':query(' '.join(sys.argv[1:]))
