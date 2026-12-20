"""Generate the demo index from a local Ren'Py game directory. Python 3.9+."""
from pathlib import Path
import ast, collections, hashlib, html, re, sys
root = Path(__file__).resolve().parent
src = Path(sys.argv[1])
files = {f.name:f.read_text('utf-8-sig') for f in sorted(src.glob('*.rpy'))}
esc = html.escape
stamp = hashlib.sha256(''.join(k+'\0'+v for k,v in files.items()).encode()).hexdigest()[:12]
version = re.search(r'config.version\s*=\s*"([^"]+)"',files['options.rpy'])[1]
def page(name,title,desc,body):
    text = f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | Вий</title><link rel="stylesheet" href="style7.css">
<style>summary{{cursor:pointer;font-weight:600;padding:.55em 0}}details{{border-top:1px solid #ddd;padding:5px 0}}code{{overflow-wrap:anywhere;white-space:normal}}.row{{padding:.7em 0;border-bottom:1px solid #ecebf2}}.tag{{color:#65519b;font-size:.88em}}input,select{{padding:.6em;border:1px solid #bbb;border-radius:6px;max-width:100%;font:inherit}}.tools{{display:flex;gap:10px;flex-wrap:wrap;align-items:center}}[hidden]{{display:none!important}}.muted{{overflow-wrap:anywhere}}article{{scroll-margin-top:12px}}.card h2{{margin-top:0}}.row p{{margin:.25em 0}}</style></head>
<body><header class="site"><div class="wrap"><h1>{title}</h1><p>{desc}</p>
<nav class="crumbs"><a href="index.html">Все схемы</a> · <a href="snapshot.html">Сцены</a> · <a href="balance.html">Характеристики</a> · <a href="ends.html">Коллекция</a> · <a href="paths.html">Прохождения</a></nav></div></header>
<main>{body}<p class="muted">Вий {esc(version)} · {len(files)} файлов .rpy · срез {stamp}. Строки относятся к локальной версии игры.</p></main>
<script>
const q=document.querySelector('#q'), f=document.querySelector('#filter');
function refresh(){{
 let n=0;
 for(const r of document.querySelectorAll('[data-kind]')){{
 r.hidden=!!((f.value&&!r.dataset.kind.split(' ').includes(f.value))||!r.textContent.toLowerCase().includes(q.value.trim().toLowerCase()));
 if(!r.hidden)n++;
 }}
 document.querySelector('#count').textContent='Найдено '+n;
}}
if(q){{q.oninput=f.onchange=refresh;refresh()}}
function reveal(){{const r=document.getElementById(location.hash.slice(1));if(r&&r.tagName==='DETAILS'){{if(r.hidden){{q.value=f.value='';refresh()}}r.open=true;r.scrollIntoView()}}}}
window.addEventListener('hashchange',reveal);reveal();
</script></body></html>'''
    (root/name).write_text(text,encoding='utf8',newline='\n')
def tools(opts):
    return '<div class="tools"><input type="search" id="q" aria-label="Поиск" placeholder="Поиск по тексту или метке"><select id="filter" aria-label="Раздел"><option value="">Все</option>'+''.join(f'<option value="{k}">{v}</option>' for k,v in opts.items())+'</select><span id="count"></span></div>'
def card(title,content):
    return f'<section class="card"><h2>{title}</h2>{content}</section>\n'
def catalog(key):
    return ast.literal_eval('{'+files['Diary_text.rpy'].split('_'+key+'_data = {')[1].split('    }')[0]+'}')
ends,deaths=catalog('ends'),catalog('deaths')
places=collections.defaultdict(list)
labels={}
stats=[]
totals=collections.Counter()
for fn,v in files.items():
    label=None
    choices=[]
    for no,line in enumerate(v.splitlines(),1):
        t=line.strip()
        if not t or t.startswith('#'): continue
        m=re.match(r'label\s+(\w+)',t)
        if m:
            label=m[1]
            labels[label]=[fn,no,[],[]]
            choices=[]
        indent=len(line)-len(line.lstrip())
        while choices and choices[-1][0]>=indent: choices.pop()
        choice=re.match(r'"((?:\\.|[^"\\])*)"\s*(?:if .*)?:\s*(?:#.*)?$',t)
        if choice:
            name=re.sub(r'\{[^}]*\}','',choice[1]).replace(r'\n',' ').replace(r'\"','"')
            choices.append((indent,name))
            if label: labels[label][2].append((no,name))
        loc=f'{fn}:{no}'
        if label:
            dest=re.match(r'(?:jump|call)\s+(\w+)',t)
            if dest and dest[1] not in ('screen','expression'):labels[label][3].append(dest[1])
        for key in re.findall(r'viy_unlock\("([^"]+)"',t):places[key].append((label,loc))
        if not label or label.startswith('dev_'):continue
        delta=[]
        for stat,num in re.findall(r'\badd_(mad|logic)\(\s*([+-]?\d+)',t):
            delta.append((stat,int(num)))
        for sign,num in re.findall(r'sanity\.moral\s*([+-])=\s*(\d+)',t):delta.append(('moral',int(sign+num)))
        for key,num in delta:totals[key,num>0]+=1
        if delta:
            stats.append((loc,label,'change',delta,choices[-1][1] if choices else ''))
        if re.search(r'sanity\.(?:get_level|mad\b|logic\b|moral\b|ratio)|\b(?:logic_l|mad_l|mad_over_logic)\s*\(',t) and re.search(r'\b(?:if|elif|while)\b',t):
            stats.append((loc,label,'check',[],t))
assert set(places)==set(ends)|set(deaths)
def anchor(label):
    return f'<a href="snapshot.html#{label}">{label}</a>'
paths={'sleep':[14],'airat__dont':[7],'airat__notclean':[8],'airat__pods':[9],'airat__notclean2':[10],'clock':[6],'less_eat':[1,2,15],'blood':[3],'tsh':[13],'osh':[12],'kill_n':[19],'vosp':[0],'meal':[4],'eat_him':[16],'samur':[17],'lost':[18],'joke':[11]}
groups=len({k.split('__')[0] for k in ends})
body=card('Как считается прогресс',f'В игре {groups} основных групп и {len(ends)} вариантов. Первый открытый вариант даёт группу. Остальные увеличивают только число вариантов. Смерти считаются отдельно. Прежние отметки сохраняются. Неотмеченные в прежних версиях исходы задним числом не восстанавливаются. В тесте Адро смерть за подкуп не засчитывается.')
for title,items in [('Концовки',ends),('Смерти',deaths)]:
    out=''
    for key,(name,note) in items.items():
        links=' · '.join(anchor(label)+' '+esc(loc) for label,loc in places[key])
        steps=' '.join(f'<a href="paths.html#pc{i}">Шаги №{i}</a>' for i in ([5] if key.startswith('church__') else paths.get(key,[])))
        out+=f'<article class="row" id="{key}"><b>{esc(name)}</b> <code>{key}</code><p>{esc(note)}</p><div class="muted">{links} {steps}</div></article>\n'
    body+=card(f'{title} ({len(items)})',out)
body+=card('Вне коллекции','Предварительный финал <code>doroga3</code> и недостижимый текст после перехода в начале <code>script3_gubert.rpy</code> не дают записей. <a href="paths.html">Старые маршруты по шагам</a> описывают только часть исходов.')
page('ends.html','Концовки и смерти','Названия и подписи из Diary_text.rpy. Места открытия найдены по вызовам viy_unlock.',body)
names={'mad':'Безумие','logic':'Логика','moral':'Мораль'}
body=card('Правила в игре','''В начале все три значения равны нулю. Логика и безумие независимы. Уровни от 0 до 3 повышаются при достижении порогов. Мораль сравнивается напрямую.
<p><b>Безумие</b> от −10 до 20. Пороги 3, 6, 9.<br><b>Логика</b> от −10 до 15. Пороги 2, 4, 6.</p>
<p>В script.rpy достижение любой границы блокирует даже движение в обратную сторону. Одинаковое непустое объяснение блокирует повторное изменение той же характеристики. При проверке if sanity.logic отрицательное число тоже истинно.</p>
<p>Уровень и соотношение дают разные ответы. При логике 4 и безумии 6 доступны оба вторых уровня, а ratio() равен 0,4. Это пример расчёта, не доказательство достижимости пары.</p>
<a href="stats.html">Прежние оценки по сценам</a>''')
body+=card('Что проверять перед сменой шкалы','''В церкви ответы Муриссе и жрецу зависят от разных уровней. В финале Айрата независимы логика, мораль и улика о лжи. <a href="snapshot.html#script_5_airat_statue_2">Церковь</a> · <a href="snapshot.html#airat_end_dev">Айрат</a>.
<p><b>Идея для обсуждения, в игре пока не реализована.</b> Одна шкала с нулём в центре. За одно решение сдвигать её один раз. Улики, память и мораль хранить отдельно. Сравнить доступность ответов на реальных маршрутах до смены порогов.</p>''')
pairs=collections.Counter()
for v in files.values():
    lines=v.splitlines()
    for a,b in zip(lines,lines[1:]):
        x,y=[re.search(r'add_(mad|logic)\(\s*([-+]?\d+)',line) if not line.strip().startswith('#') else None for line in (a,b)]
        if x and y and x[1]!=y[1] and int(x[2])==-int(y[2]):
            pairs[abs(int(x[2]))]+=1
body+=card('Парные сдвиги',f'Найдено пар соседних строк с равными противоположными изменениями: {sum(pairs.values())}. Распределение по величине сдвига: '+', '.join(f'±{k} ({v})' for k,v in sorted(pairs.items()))+'. Это статический подсчёт. При прямом вычитании один такой выбор получит двойной вес.')
out='<p>Число операций в тексте сценария, не очки за прохождение. Взаимоисключающие варианты показаны вместе. Повторы и доступность не моделируются. Указан ближайший внешний выбор в пределах метки, если он есть.</p>'
for k,name in names.items():out+=f'<b>{name}</b> · повышений {totals[k,True]}, снижений {totals[k,False]}<br>'
out+=tools(dict(names,change='Начисления',check='Проверки'))
for loc,label,kind,delta,text in stats:
    tags=[k for k in names if any(i==k for i,_ in delta) or (kind=='check' and (k in text or (k!='moral' and 'ratio' in text)))]
    what=' · '.join(f'{names[k]} {v:+d}' for k,v in delta) or 'Условие'
    out+=f'<div class="row" data-kind="{kind} {" ".join(tags)}"><b>{what}</b> {esc(text)}<div class="muted">{anchor(label)} · {esc(loc)}</div></div>\n'
page('balance.html','Логика, безумие и мораль','Изменения и условия в сценарии. Метки dev_ исключены.',body+card('Поиск по сценам',out))
out=tools({'choice':'С выбором','end':'С финалом','stats':'С характеристиками'})
affected={r[1] for r in stats}
finals=collections.defaultdict(list)
for key,refs in places.items():
    for label,loc in refs:finals[label].append(key)
for label,(fn,no,choices,dests) in labels.items():
    tags=('choice ' if choices else '')+('end ' if label in finals else '')+('stats' if label in affected else '')
    links=' · '.join(f'<a href="#{k}">{k}</a>' if k in labels else f'<code>{k} (?)</code>' for k in dict.fromkeys(dests))
    out+=f'<details id="{label}" data-kind="{tags}"><summary>{label} <span class="muted"> · {esc(fn)}:{no} · вариантов {len(choices)}</span></summary>'
    out+=''.join(f'<p><span class="tag">{i}</span> {esc(name)}</p>' for i,name in choices)
    if links:out+='<p>Прямые переходы · '+links+'</p>'
    for key in dict.fromkeys(finals[label]):out+=f'<a href="ends.html#{key}">Финал · {key}</a> '
    out+='</details>\n'
body=card('Изменения в демке','''<p><b>Старт.</b> В релизе после выбора режима открывается пробуждение. Служебное меню и кнопка "Тык" доступны при разработке.</p>
<p><b>Айрат.</b> <a href="#ky_first_pull">Первый рывок</a> → <a href="#ky_airat_here">котёнок на правой улице</a> → <a href="#kitten_minigame">6 петель и 14 витков</a>. Нить видна днём и ночью. Можно уйти и продолжить. За первое спасение в сюжете +1 морали, после него нить исчезает. <a href="#skam_enter">Скамейка</a> · <a href="#luiza_night_church_repeat">Луиза у церкви</a>.</p>
<p><b>Адро.</b> <a href="#adro_father_letter">Письмо отца</a> · <a href="#adro_money">монеты</a> · <a href="#adro_table_chaos">табличка</a> · <a href="#adro_amul">амулет</a>. Исход с монетами записывается в смерти.</p>''')
page('snapshot.html','Сцены и выборы',f'{len(labels)} меток. Показаны текстовые варианты и явные jump/call до следующей метки. Переходы через экраны, Python и продолжение по порядку файла не отслеживаются. Знак (?) означает, что метка не найдена.',body+card('Указатель',out))
print(stamp,len(labels),len(stats),totals)
