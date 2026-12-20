"""局部校验，不判断任意自然语言陈述的真假。"""
import re,unicodedata
from decimal import Decimal
from collections import defaultdict
import query as q

class Unsupported(ValueError):pass
def require(ok,why):
    if not ok:raise Unsupported(why)
def norm(s):
    return unicodedata.normalize('NFKC',s).replace('毫秒','ms').replace('秒','s').replace('～','~')
def slim(s):
    return re.sub(r'\s+','',norm(s)).replace('通讯','通信').upper()
number=r'[+-]?\d+(?:\.\d+)?'
units=r'ms|min|kHz|Hz|kW|mA|rpm|V|A|W|s|%|℃|°C'
def quantities(s):
    return [(Decimal(n),u) for n,u in re.findall('('+number+r')\s*('+units+r')?',norm(s))]
def without_ids(s):
    return q.ALARM.sub(' ',q.BROAD.sub(' ',norm(s)))
def param_check(question,a,b,code):
    require(q.params(b)=={code} and q.params(a)<={code},'参数行不匹配')
    line=norm(b).strip()
    require(line.upper().startswith(code),'未引用完整参数行')
    cols=[x.strip() for x in line.split('|')]
    # 功能码表和通信地址表有不同的列数，均从完整引用中提取。
    if len(cols)==4 and "\n" in cols[1]:cols[1:2]=cols[1].rsplit("\n",1)
    if len(cols)==5:
        allowed,default=cols[2:4]
    elif len(cols)==7 and re.search(r'0x[0-9a-fA-F]+$',cols[0]):
        allowed,default=cols[1:3]
    else:raise Unsupported('暂不支持该表格格式')
    require(not re.search('不是|并非|不为|不在|不能|不允许',a),'参数回答含否定，需复核')
    seen=quantities(without_ids(a))
    if '广播' in question:
        found=re.search(r'(\d+)\s*为广播地址',allowed)
        require(found and seen==[(Decimal(found[1]),'')] and '广播' in a,'广播地址不匹配')
    elif re.search('出厂值|默认值',question):
        require(re.fullmatch(number+r'\s*(?:'+units+')?',default),'默认值不明确')
        value,unit=quantities(default)[0]
        us={u for _,u in quantities(allowed) if u}
        require(len(us)<=1 and (not unit or not us or unit in us),'单位有歧义')
        expected=(value,unit or next(iter(us),''))
        require(seen==[expected] and re.search('默认|出厂',a),'默认值或单位不匹配')
    elif '范围' in question:
        ends=quantities(allowed)
        require(len(ends)==2 and '~' in allowed and seen==ends and re.search('~|至|到',norm(a)),'取值范围不匹配')
    else:
        require(set(seen)<=set(quantities(line)),'引用中找不到对应数值')

def check(question,a,b,text):
    codes={x.upper() for x in q.ALARM.findall(q.BROAD.sub(' ',q.FAMILY.sub(' ',q.clean(question))))}
    for code in codes:
        require(code in q.e.words(text),'引用片段缺少所问代码')
        if code not in q.e.words(b):
            require(b in text and text.count(b)==1,'无法定位摘录')
            before=text.split(b)[0]
            require(code in q.e.words(before) and not (set(q.ALARM.findall(before.upper()))-{code}),'摘录与代码的对应关系不明确')
    if '检查要点' in b and re.search('不是|无需|不属于|不用|不必|不需要',a) and not re.search('无需|不用|不必|不需要',b):
        raise Unsupported('排查项出现无依据的否定')
    if '电缆' in question and '电缆' in b:
        require('电缆' in a and all(x in b for x in ('输入','输出') if x in a),'电缆方向不符')
    require(q.params(a)<=q.params(b),'回答出现未引用的参数')
    for x in q.ALARM.findall(q.BROAD.sub(' ',norm(a))):
        require(x.upper() in q.e.words(b)|codes,'回答含无依据的代码')
    params=q.params(question)
    if len(params)==1 and not codes and re.search('出厂值|默认值|范围|广播',question):
        param_check(question,a,b,next(iter(params)))
    elif not set(quantities(without_ids(a)))<=set(quantities(without_ids(b))):
        raise Unsupported('回答出现引用外的数值或单位')
    # 只合并明确询问故障名称的句子，不合并排查条件。
    if len(codes)==1 and re.search('叫什么|怎么理解|什么含义|什么意思|什么名称',question):
        code=next(iter(codes))
        for line in b.splitlines():
            cols=[x.strip() for x in line.split('|')]
            if len(cols)>=4 and cols[0]=='操作面板显示' and slim(cols[1])==code:name=cols[3]
            elif len(cols)>=2 and slim(cols[0])==code:name=cols[1]
            else:continue
            require(name and slim(name) in slim(a) and code in slim(a),'代码名称与表格不符')
            return ('name',code,slim(name)),f'{code} 表示{name}。'
    return ('literal',a.strip()),a.strip()

def render(items,rows,question,source):
    require(isinstance(items,list) and 1<=len(items)<=5,'没有足够依据或返回条目异常')
    claims={};links=defaultdict(list);quotes=defaultdict(list);names={}
    for obj in items:
        i,a,b=obj['id'],obj['answer'],obj['quote']
        require(type(i)==int and 1<=i<=len(rows),'引用编号越界')
        require(isinstance(a,str) and a.strip() and not re.search(r'\[\d+\]',a),'回答为空或夹带编号')
        require(isinstance(b,str) and len(b.strip())>=4 and b in rows[i-1][-1],'原文不匹配')
        key,statement=check(question,a,b,rows[i-1][-1])
        if key[0]=='name':
            require(names.setdefault(key[1],key[2])==key[2],'同一故障码的名称冲突')
        claims.setdefault(key,statement)
        if i not in links[key]:links[key].append(i)
        if b not in quotes[i]:quotes[i].append(b)
    lines=[s+' '+''.join(f'[{i}]' for i in links[k]) for k,s in claims.items()]
    lines.extend(f'[{i}] '+source(rows[i-1])+'\n'+'\n'.join(quotes[i]) for i in sorted(quotes))
    return '\n\n'.join(lines)
