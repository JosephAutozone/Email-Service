"""Safe HTML renderer for a restricted set of formatting tags."""
import html
import json
import re
from pathlib import Path
TOKEN = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)\}')
STYLES = ('bold','italic','underline')

def validate_runs(runs):
    if not isinstance(runs,list) or not runs:
        raise ValueError('Rich body requires runs.')
    for r in runs:
        if not isinstance(r,dict) or not isinstance(r.get('text'),str) or not isinstance(r.get('styles'),list) or any(s not in STYLES for s in r['styles']):
            raise ValueError('Invalid rich text run.')

def plain(runs):
    validate_runs(runs)
    return ''.join(r['text'] for r in runs)

def load(path):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('schema_version')!=1:
        raise ValueError('Unsupported rich body version.')
    validate_runs(data['runs'])
    return data['runs']

def serialize(runs):
    validate_runs(runs)
    return json.dumps({'schema_version':1,'runs':runs},ensure_ascii=False,indent=2)+'\n'

def render(runs,values,registry=None):
    validate_runs(runs)
    used=set(TOKEN.findall(plain(runs)))
    if registry is not None and used-set(registry):
        raise ValueError('Unknown variables: '+', '.join(sorted(used-set(registry))))
    if used-set(values):
        raise ValueError('Missing variables: '+', '.join(sorted(used-set(values))))
    out=[]
    for r in runs:
        escaped=html.escape(TOKEN.sub(lambda m: str(values[m.group(1)]),r['text']),quote=True).replace('\n','<br>')
        for style,tag in [('bold','strong'),('italic','em'),('underline','u')]:
            if style in r['styles']:
                escaped=f'<{tag}>{escaped}</{tag}>'
        out.append(escaped)
    return '<html><body><div style="font-family:Arial,sans-serif;font-size:11pt">'+''.join(out)+'</div></body></html>'

def extract(widget):
    runs=[]
    i='1.0'
    end=widget.index('end-1c')
    while widget.compare(i,'<',end):
        char=widget.get(i,f'{i}+1c')
        styles=[x for x in STYLES if x in widget.tag_names(i)]
        if runs and runs[-1]['styles']==styles:
            runs[-1]['text']+=char
        else:
            runs.append({'text':char,'styles':styles})
        i=widget.index(f'{i}+1c')
    return runs or [{'text':'','styles':[]}]

def insert(widget,runs):
    validate_runs(runs)
    widget.delete('1.0','end')
    for r in runs:
        widget.insert('end',r['text'],tuple(r['styles']))
