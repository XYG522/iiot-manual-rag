"""用几条手工整理的索引项演示编号归一和术语规则。无网络请求。"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))
from normalize import compact, normalize
from terms import expand

EXAMPLES = {
    ('MD630', 'Fd-07'): 'Modbus 本机地址，范围 1～247。参数手册 PDF 第 86 页。',
    ('V1000', 'Err12'): '输入缺相。使用手册 PDF 第 84 页。',
    ('V1000', 'Err13'): '输出缺相。使用手册 PDF 第 84 页。',
}
aliases = {compact(k[1]): {k} for k in EXAMPLES}
models = ('MD630', 'V1000', 'FR-D800')

def lookup(text):
    fixed = normalize(text, '', models, aliases)
    selected = [m for m in models if m in fixed.upper()]
    if len(selected) > 1:
        return '请指定一个设备型号。'
    model = selected[0] if selected else ''
    matches = [(m, c, info) for (m, c), info in EXAMPLES.items()
               if (not model or m == model) and c.upper() in fixed.upper().replace('，',' ').split()]
    if len(matches) == 1:
        m, code, info = matches[0]
        return f'{m} {code} ｜ {info}'
    if model == 'V1000' and fixed.endswith('，缺相'):
        return '请确认是输入侧缺相还是输出侧缺相。'
    result, changes, warning = expand(model, fixed, lambda _, s: s)
    return warning or (f'术语改写后为 {result}' if changes else '小样例未收录该问题。')

if __name__ == '__main__':
    queries = [' '.join(sys.argv[1:])] if len(sys.argv)>1 else [
        'MD630 fd07', 'V1000 err，。1，2', 'V1000 缺相', 'FR-D800 升速时过流']
    for q in queries:
        print(q, lookup(q), sep='\n  ')
