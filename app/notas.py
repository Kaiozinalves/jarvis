"""As notas em markdown: ler, editar, mandar para a lixeira e trazer de volta. Só mexe dentro de agente/."""
import datetime, json, os, re, shutil, threading, time, unicodedata
from motor import AGENTE, NOTAS

PASTAS = {'sobre': 'sobre', 'skills': 'skill', 'importantes': 'importante', 'conversas': 'conversa'}
LIXEIRA, USO = AGENTE / 'lixeira', AGENTE / 'uso.json'
SKILLS = AGENTE / '.claude' / 'skills'   # as skills são as do próprio Claude Code; na tela, viram botões da orquídea
ID = re.compile(r'(sobre|skills|importantes|conversas)/[^\W_][\w-]{0,80}')
TRAVA = threading.RLock()


def gravar(caminho, texto):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_name(f'.{caminho.name}.{time.time_ns()}.tmp'); tmp.write_text(texto, encoding='utf-8'); os.replace(tmp, caminho)


def caminho(id):
    if not isinstance(id, str) or not ID.fullmatch(id): raise ValueError('Nota inválida.')
    pasta, nome = id.split('/'); p = SKILLS / nome / 'SKILL.md' if pasta == 'skills' else NOTAS / f'{id}.md'
    if p.is_symlink() or not p.parent.resolve().is_relative_to((SKILLS if pasta == 'skills' else NOTAS).resolve()): raise ValueError('Nota inválida.')
    return p


def id_de(arquivo):
    """Do caminho que o Claude usou para o id da nota, ou None se não for uma nota."""
    p = (AGENTE / str(arquivo)).resolve()
    if p.name == 'SKILL.md' and p.parent.parent == SKILLS.resolve(): return f'skills/{p.parent.name}'
    try: r = p.relative_to(NOTAS.resolve())
    except ValueError: return None
    i = r.with_suffix('').as_posix()
    return i if r.suffix == '.md' and ID.fullmatch(i) and not i.startswith('skills/') else None


def slug(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:50].strip('-') or 'nota'


def separar(bruto):
    m = re.match(r'\ufeff?---\s*\n(.*?)\n---\s*(?:\n|$)', bruto, re.S)
    return (m.group(0), m.group(1), bruto[m.end():].strip()) if m else ('', '', bruto.strip())


def usos():
    try: return json.loads(USO.read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}


def contar(id):
    with TRAVA: u = usos(); u[id] = u.get(id, 0) + 1; gravar(USO, json.dumps(u, ensure_ascii=False, indent=1))


def campo(topo, nome):
    m = re.search(rf'^{nome}:[ \t]*(.+)$', topo, re.M | re.I)
    return m.group(1).strip().strip('"\'') if m else ''


def evento(topo):
    """O campo "quando" põe a nota no calendário. Data errada é ignorada, em vez de quebrar a tela."""
    m = re.fullmatch(r'(\d{4}-\d\d-\d\d)(?:[ T](\d\d:\d\d))?(?::\d\d)?', campo(topo, 'quando'))
    if not m: return None
    try: datetime.datetime.fromisoformat(m[1] + 'T' + (m[2] or '00:00'))
    except ValueError: return None
    r = campo(topo, 'repete').lower()
    return {'dia': m[1], 'hora': m[2] or '', 'repete': r if r in ('diaria', 'semanal', 'mensal', 'anual') else ''}


def ler(id, u):
    p = caminho(id); bruto = p.read_text(encoding='utf-8', errors='replace'); pasta, nome = id.split('/')
    _, topo, corpo = separar(bruto); titulo = nome.capitalize() if pasta == 'skills' else campo(topo, 't[ií]tulo') or nome.replace('-', ' ').capitalize()
    return {'id': id, 'tipo': PASTAS[pasta], 'titulo': titulo, 'texto': corpo, 'resumo': campo(topo, 'description'), 'evento': evento(topo) if pasta == 'importantes' else None,
            'cru': re.findall(r'\[\[([^\]|]+)', corpo), 'uso': u.get(id, 0), 'quando': p.stat().st_mtime_ns / 1e6}


def todas():
    with TRAVA:
        u, l = usos(), []
        nomes = [f'skills/{p.parent.name}' for p in sorted(SKILLS.glob('*/SKILL.md'))] + [f'{a}/{p.stem}' for a in PASTAS if a != 'skills' for p in sorted((NOTAS / a).glob('*.md'))]
        for id in nomes:
            try: l.append(ler(id, u))
            except (OSError, ValueError): continue
    ids = {n['id'] for n in l}; nomes = {i.split('/')[1]: i for i in ids}
    for n in l:
        alvos = [a.strip().removesuffix('.md') for a in n.pop('cru')]
        n['liga'] = sorted({a if a in ids else nomes.get(a) for a in alvos} - {None, n['id']})
    return l


def guardar_versao(id, bruto):
    gravar(LIXEIRA / 'versoes' / f"{id.replace('/', '__')}__{time.strftime('%Y%m%d-%H%M%S')}.md", bruto)


def editar(id, texto, quando):
    if not isinstance(texto, str) or len(texto) > 200_000: raise ValueError('Texto inválido.')
    with TRAVA:
        p = caminho(id); bruto = p.read_text(encoding='utf-8')
        if abs(p.stat().st_mtime_ns / 1e6 - quando) > 1: raise ValueError('O Jarvis mudou esta nota enquanto você editava. Copie o seu texto, feche e abra a nota de novo.')
        guardar_versao(id, bruto); gravar(p, separar(bruto)[0].rstrip() + '\n' + texto.strip() + '\n')


def apagar(id):
    with TRAVA:
        p = caminho(id)
        if id.startswith('skills/'): raise ValueError('Skills não são apagadas por aqui.')
        ficha = f"{id.replace('/', '__')}__{time.time_ns()}.md"; LIXEIRA.mkdir(exist_ok=True); shutil.move(p, LIXEIRA / ficha)
    return ficha


def restaurar(ficha):
    if not isinstance(ficha, str) or not re.fullmatch(r'[\w-]+__\d+\.md', ficha): raise ValueError('Nota inválida.')
    with TRAVA:
        pasta, resto = ficha.split('__', 1); id = f"{pasta}/{resto.rsplit('__', 1)[0]}"; p = caminho(id)
        if p.exists(): raise ValueError('Já existe outra nota com esse nome.')
        shutil.move(LIXEIRA / ficha, p)
    return id


def foto():
    return {n: caminho(n).read_text(encoding='utf-8', errors='replace') for n in (x['id'] for x in todas())}


def guardar_mudancas(antes):
    """Depois de cada resposta: guarda a versão anterior do que o Jarvis alterou."""
    agora = foto()
    for id, t in antes.items():
        if id in agora and agora[id] != t: guardar_versao(id, t)


def criar_conversa(titulo, corpo, dia):
    with TRAVA:
        base, i = f'conversas/{dia}-{slug(titulo)}', 1; id = base
        while caminho(id).exists(): i += 1; id = f'{base}-{i}'
        gravar(caminho(id), f"---\ntitulo: {' '.join(titulo.split())}\n---\n{corpo.strip()}\n")
    return id


def indice():
    l = [n for n in todas() if n['tipo'] != 'skill']
    if not l: return '\n\nVocê ainda não tem nenhuma nota.'
    l.sort(key=lambda n: -n['quando'])
    return '\n\nSuas notas no início desta conversa (arquivo: título). Para mais, use Glob e Grep em notas/.\n' + '\n'.join(f"notas/{n['id']}.md: {n['titulo'][:90]}" + (f" (quando: {n['evento']['dia']} {n['evento']['hora']} {n['evento']['repete']}".rstrip() + ')' if n['evento'] else '') for n in l[:150])
