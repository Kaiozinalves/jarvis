"""Servidor do Jarvis: a tela, as notas e a conversa. Atende só este Mac, em http://localhost:8740/."""
import datetime, json, os, re, signal, subprocess, sys, threading, uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import motor, notas

PORTA = int(os.environ.get('JARVIS_PORTA') or 8740)   # a variável serve só para testes
WEB = Path(__file__).resolve().parent / 'web'
ESTADO, HISTORICO = motor.AGENTE / 'estado.json', motor.AGENTE / 'historico'
ORIGENS = {f'http://localhost:{PORTA}', f'http://127.0.0.1:{PORTA}'}
OCUPADO, TRAVA = threading.Lock(), threading.RLock()
atual = {'p': None, 'parar': False, 'pedido': None, 'resposta': None, 'chegou': threading.Event()}
vistos = {}   # endereços que vieram da busca ou do usuário, por sessão: só esses abrem sem perguntar
CENA = motor.AGENTE / 'cena.json'
ENDERECO = re.compile(r'https?://[^\s"\'<>\])}]+')
ESPERA = 600


def hoje(): return datetime.date.today().isoformat()
def hora(): return datetime.datetime.now().strftime('%H:%M')
def novo(): return {'sessao': str(uuid.uuid4()), 'dia': hoje(), 'iniciada': False, 'indice': '', 'mudancas': {}, 'mensagens': []}


def carregar():
    try:
        e = json.loads(ESTADO.read_text(encoding='utf-8'))
        if {'sessao', 'dia', 'mensagens'} <= e.keys(): return novo() | e
    except (OSError, ValueError): pass
    return novo()


estado = carregar()
def salvar():
    with TRAVA: notas.gravar(ESTADO, json.dumps(estado, ensure_ascii=False, indent=1))


def anotar(id, o_que):
    """O usuário mexeu numa nota pela tela: o Jarvis fica sabendo na próxima mensagem."""
    with TRAVA: estado['mudancas'][id] = o_que; salvar()


def matar(p):
    if p and p.poll() is None:
        try: os.killpg(p.pid, signal.SIGTERM)
        except ProcessLookupError: pass


def explicar(texto):
    t = (texto or '').lower()
    if 'limit' in t and any(x in t for x in ('usage', 'session', 'hit', 'reach', 'rate')): return 'O limite do seu plano Claude acabou por enquanto. Ele volta quando a cota renovar.'
    if any(x in t for x in ('login', 'authenticat', 'oauth', '401', 'api key')): return 'O Claude Code está sem login. Abra o Terminal, digite claude e entre na sua conta.'
    if any(x in t for x in ('connection', 'network', 'enotfound', 'timed out')): return 'Não consegui falar com o Claude. Confira a internet e tente de novo.'
    return 'O Claude Code não conseguiu responder. Tente de novo.'


def limpo(url): return url.split('#')[0].rstrip('/.,;')


def conhecido(url, sessao):
    """Abre sem perguntar o que a busca ou o usuário trouxe, e páginas simples desses mesmos sites. Endereço com dados embutidos sempre pergunta."""
    v = vistos.get(sessao, set())
    if limpo(url) in v: return True
    u = urlsplit(url)
    return u.scheme == 'https' and not u.query and not u.username and len(u.path) <= 80 and '%' not in u.path and u.netloc in {urlsplit(x).netloc for x in v}


def visivel(v):
    """Mostra o que é invisível: um comando não pode esconder parte dele de quem aprova."""
    return ''.join(c if c in '\n\t' or (c.isprintable() and not 0x2060 <= ord(c) <= 0x206F and not 0x200B <= ord(c) <= 0x200F) else f'\\u{{{ord(c):x}}}' for c in str(v))


def descrever(r):
    n, i = r['tool_name'], r.get('input') or {}; cuidado = ''
    if n == 'Bash':
        cmd = i.get('command', '')
        if re.search(r'\b(rm|rmdir|unlink|shred|trash|truncate)\b|-delete\b', cmd): cuidado = 'Este comando apaga arquivos.'
        elif re.search(r'\b(osascript|open|shortcuts)\b', cmd): cuidado = 'Este comando controla outros aplicativos.'
        elif re.search(r'\b(sudo|curl|wget|ssh|scp|rsync|git\s+push|mail)\b', cmd): cuidado = 'Este comando pode enviar ou baixar dados.'
        return {'titulo': 'Rodar um comando no Mac', 'motivo': visivel(i.get('description', '')), 'detalhe': visivel(cmd), 'cuidado': cuidado}
    if n in ('Write', 'Edit'):
        alvo = Path(motor.AGENTE / i.get('file_path', '')); existe = alvo.exists()
        det = i.get('content', '') if n == 'Write' else f"Trocar:\n{i.get('old_string', '')}\n\nPor:\n{i.get('new_string', '')}"
        return {'titulo': 'Alterar um arquivo' if existe else 'Criar um arquivo', 'motivo': visivel(alvo), 'detalhe': visivel(det), 'cuidado': 'O conteúdo atual será substituído.' if existe and n == 'Write' else ''}
    if n == 'WebFetch': return {'titulo': 'Abrir um site', 'motivo': 'Este endereço não veio de uma busca nem de você.', 'detalhe': visivel(i.get('url', '')), 'cuidado': ''}
    if n == 'SandboxNetworkAccess': return {'titulo': 'Conectar à internet', 'motivo': 'O comando quer falar com este endereço.', 'detalhe': visivel(i.get('host', '')), 'cuidado': ''}
    return {'titulo': f'Usar {n}', 'motivo': '', 'detalhe': visivel(json.dumps(i, ensure_ascii=False, indent=1)), 'cuidado': ''}


def perguntar(p, e, conversa, enviar):
    """Um pedido de permissão do Claude Code. Sem resposta do usuário, a resposta é não."""
    r = e['request']
    if r.get('subtype') != 'can_use_tool': return
    if r['tool_name'] == 'WebFetch' and conhecido(str((r.get('input') or {}).get('url', '')), conversa['sessao']): return motor.decidir(p, e, True)
    cmd = str((r.get('input') or {}).get('command', '')) if r['tool_name'] == 'Bash' else ''
    if str(motor.NOTAS) in cmd or re.search(r'(^|[\s"\'=/])notas/', cmd):   # não incomoda o usuário: há ferramentas próprias para isso
        return motor.decidir(p, e, False, 'As notas não são lidas nem escritas pelo terminal. Use Read, Glob, Grep, Write e Edit, que não precisam de permissão.')
    atual['chegou'].clear(); atual['resposta'] = None
    d = {'id': e['request_id'], **descrever(r)}; atual['pedido'] = d; enviar({'t': 'pedido', 'pedido': d})
    if not atual['parar']: atual['chegou'].wait(ESPERA)
    atual['pedido'] = None; ok = atual['resposta'] is True and not atual['parar']; enviar({'t': 'decidido', 'id': d['id'], 'ok': ok})
    motor.decidir(p, e, ok, *([] if atual['resposta'] is False else ['O usuário não respondeu ao pedido, então a resposta é não. Diga isso a ele.']))


def acao(n, i):
    alvo = i.get('file_path') or ''; id = notas.id_de(alvo) if alvo else None; nome = Path(alvo).name if alvo else ''
    if n == 'Skill': return {'acao': 'usando', 'id': f"skills/{i.get('skill', '')}", 'nome': i.get('skill', '')}
    if n == 'WebSearch': return {'acao': 'pesquisando', 'id': None, 'nome': i.get('query', '')}
    if n == 'WebFetch': return {'acao': 'abrindo', 'id': None, 'nome': re.sub(r'^https?://(www\.)?|/.*$', '', i.get('url', ''))}
    if n == 'Bash': return {'acao': 'rodando', 'id': None, 'nome': i.get('description') or 'um comando'}
    return {'acao': {'Read': 'lendo', 'Write': 'escrevendo', 'Edit': 'escrevendo'}.get(n, 'procurando'), 'id': id, 'nome': nome}


def rodar(texto, modelo, conversa, enviar, ferramentas=motor.FERRAMENTAS):
    """Uma volta do Claude Code. Chama enviar(evento) a cada novidade e devolve (texto, erro)."""
    def tentar(retomar):
        p = motor.abrir(texto, modelo=modelo, sessao=conversa['sessao'], retomar=retomar, indice=conversa['indice'], ferramentas=ferramentas)
        atual['p'] = p; ultimo = []; dreno = threading.Thread(target=lambda: ultimo.append(p.stderr.read()), daemon=True); dreno.start()
        blocos, final, erro, usos = [], None, None, {}
        try:
            if atual['parar']: matar(p)
            for e in motor.eventos(p):
                t = e.get('type')
                if t == 'stream_event':
                    ev = e['event']
                    if ev['type'] == 'content_block_start' and ev['content_block']['type'] == 'text': blocos.append(''); enviar({'t': 'bloco'})
                    elif ev['type'] == 'content_block_delta' and ev['delta']['type'] == 'text_delta': blocos[-1] += ev['delta']['text']; enviar({'t': 'texto', 'd': ev['delta']['text']})
                elif t == 'assistant':
                    for c in e['message']['content']:
                        if c.get('type') != 'tool_use': continue
                        n, i = c['name'], c['input']; usos[c['id']] = (n, i); enviar({'t': 'usa', **acao(n, i)})
                elif t == 'control_request': perguntar(p, e, conversa, enviar)
                elif t == 'user' and isinstance(e['message']['content'], list):
                    for c in e['message']['content']:
                        if not isinstance(c, dict) or c.get('type') != 'tool_result' or c.get('is_error'): continue
                        n, i = usos.get(c['tool_use_id'], ('', {})); alvo = i.get('file_path') or ''; id = f"skills/{i.get('skill')}" if n == 'Skill' else notas.id_de(alvo) if alvo else None
                        if n == 'WebSearch': vistos.setdefault(conversa['sessao'], set()).update(map(limpo, ENDERECO.findall(json.dumps(c['content'], ensure_ascii=False).replace('\\"', '"'))))
                        if id and n in ('Read', 'Write', 'Edit', 'Skill'): notas.contar(id)
                        if id and n in ('Write', 'Edit'): enviar({'t': 'gravou', 'id': id})
                        if n in ('Write', 'Edit') and (motor.AGENTE / alvo).resolve() == CENA:
                            try: luz = json.loads(CENA.read_text(encoding='utf-8')).get('luzes'); enviar({'t': 'cena', 'apagada': luz == 'apagadas'})
                            except (OSError, ValueError, AttributeError): pass
                            CENA.unlink(missing_ok=True)
                elif t == 'rate_limit_event':
                    j = (e.get('rate_limit_info', {}).get('unifiedWindows') or {}).get('five_hour')
                    if j: enviar({'t': 'cota', 'uso': j.get('utilization'), 'volta': j.get('resetsAt')})
                elif t == 'result':
                    if e.get('is_error'): erro = str(e.get('result') or e.get('errors') or e.get('subtype'))
                    else: final = e.get('result') or ''
                    p.stdin.close(); break
            try: p.wait(8)
            except subprocess.TimeoutExpired: matar(p); p.wait(5)
            dreno.join(2)
        finally:
            matar(p); atual['p'] = atual['pedido'] = None
        if final is None and erro is None: erro = ''.join(ultimo) or 'sem resposta'
        return '\n\n'.join(b.strip() for b in blocos if b.strip()) or (final or ''), erro
    r, erro = tentar(conversa['iniciada'])
    if erro and conversa['iniciada'] and 'No conversation found' in erro:   # o Claude Code limpa sessões antigas
        conversa['sessao'] = str(uuid.uuid4()); r, erro = tentar(False)
    return r, erro


def encerrar():
    """Guarda a conversa inteira no histórico e pede ao Claude o resumo, que vira uma nota. Roda com OCUPADO preso."""
    global estado
    velha = estado
    if not any(m['quem'] == 'voce' for m in velha['mensagens']): estado = novo(); salvar(); return None
    arq = HISTORICO / f"{velha['dia']}-{velha['sessao'][:8]}.json"; velha['resumida'] = False
    notas.gravar(arq, json.dumps(velha, ensure_ascii=False, indent=1)); estado = novo(); salvar()
    return resumir(arq)


def resumir(arq):
    c = json.loads(arq.read_text(encoding='utf-8'))
    fala = '\n'.join(f"{'Usuário' if m['quem'] == 'voce' else 'Jarvis'}: {m['texto']}" for m in c['mensagens'])[-40_000:]
    ids = ' '.join(n['id'] for n in notas.todas())[:6000]
    pedido = ('Resuma a conversa abaixo para a sua memória. Primeira linha: só um título de até 6 palavras. Depois, 1 a 5 frases com o que foi decidido, pedido ou ficou pendente, '
              'sem inventar. Se ela tocou em notas existentes, termine com uma linha "Ligada a: [[id]]". Se não há nada que valha lembrar, responda só NADA. Texto puro.\n'
              f"Data da conversa: {c['dia']}\nNotas existentes: {ids}\n\n<conversa>\n{fala}\n</conversa>")
    texto, erro = rodar(pedido, 'sonnet', {'sessao': str(uuid.uuid4()), 'iniciada': False, 'indice': ''}, lambda e: None, ferramentas='')
    if erro: return None   # fica pendente e é tentado na próxima vez
    c['resumida'] = True; notas.gravar(arq, json.dumps(c, ensure_ascii=False, indent=1))
    linhas = texto.strip().split('\n', 1)
    if linhas[0].strip(' .').upper() == 'NADA' or len(linhas) < 2: return None
    return notas.criar_conversa(linhas[0].strip('#* ')[:80], linhas[1], c['dia'])


def pendentes():
    """Ao abrir: fecha a conversa de outro dia e refaz resumos que falharam (até 3)."""
    with OCUPADO:
        atual['parar'] = False
        try:
            if estado['dia'] != hoje(): encerrar()
            falta = [a for a in sorted(HISTORICO.glob('*.json')) if not json.loads(a.read_text(encoding='utf-8')).get('resumida')]
            for a in falta[-3:]: resumir(a)
        except Exception as e: print('Resumo pendente falhou:', e, file=sys.stderr)


class Pedido(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(WEB), **k)
    def log_message(self, *a): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff'); self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; frame-ancestors 'none'")
        super().end_headers()

    def daqui(self):
        """Só a própria página fala com o motor: outro site aberto no navegador não consegue dar ordens ao Jarvis."""
        o = self.headers.get('Origin')
        return f"http://{self.headers.get('Host')}" in ORIGENS and (o in ORIGENS if self.command == 'POST' else o is None or o in ORIGENS)

    def json(self, d, codigo=200):
        b = json.dumps(d, ensure_ascii=False).encode(); self.send_response(codigo); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        if not self.daqui(): return self.json({'erro': 'Acesso negado.'}, 403)
        if self.path == '/api/estado': return self.json({'nome': motor.APELIDO, 'mensagens': estado['mensagens'], 'dia': estado['dia'], 'ocupado': OCUPADO.locked(), 'pedido': atual['pedido']})
        if self.path == '/api/notas': return self.json(notas.todas())
        super().do_GET()

    def do_POST(self):
        if not self.daqui() or not self.headers.get('Content-Type', '').startswith('application/json'): return self.json({'erro': 'Acesso negado.'}, 403)
        try:
            n = int(self.headers.get('Content-Length', 0)); assert 0 <= n < 1_000_000; d = json.loads(self.rfile.read(n) or b'{}'); assert isinstance(d, dict)
        except (ValueError, AssertionError): return self.json({'erro': 'Pedido inválido.'}, 400)
        try:
            if self.path == '/api/mensagem': return self.mensagem(d)
            if self.path == '/api/parar': atual['parar'] = True; atual['chegou'].set(); matar(atual['p']); return self.json({'ok': True})
            if self.path == '/api/permissao':
                q = atual['pedido']
                if not q or q['id'] != d.get('id') or not isinstance(d.get('ok'), bool): return self.json({'erro': 'Este pedido não está mais aberto.'}, 409)
                atual['resposta'] = d['ok']; atual['chegou'].set(); return self.json({'ok': True})
            if self.path == '/api/nova':
                if not OCUPADO.acquire(blocking=False): return self.json({'erro': 'Espere o Jarvis terminar.'}, 409)
                try: atual['parar'] = False; tinha = bool(estado['mensagens']); return self.json({'nota': encerrar(), 'tinha': tinha})
                finally: OCUPADO.release()
            if self.path == '/api/notas/editar': notas.editar(d.get('id'), d.get('texto'), float(d.get('quando') or 0)); anotar(d['id'], 'editada'); return self.json({'ok': True})
            if self.path == '/api/notas/apagar': ficha = notas.apagar(d.get('id')); anotar(d['id'], 'apagada'); return self.json({'ficha': ficha})
            if self.path == '/api/notas/restaurar': id = notas.restaurar(d.get('ficha')); anotar(id, 'restaurada'); return self.json({'id': id})
        except FileNotFoundError: return self.json({'erro': 'Esta nota não existe mais.'}, 404)
        except (ValueError, TypeError) as e: return self.json({'erro': str(e)}, 400)
        self.json({'erro': 'Não encontrado.'}, 404)

    def mensagem(self, d):
        texto, modelo, skill = str(d.get('texto') or '').strip(), d.get('modelo'), d.get('skill')
        if not texto or len(texto) > 20_000 or modelo not in motor.MODELOS or skill not in (None, *motor.SKILLS): return self.json({'erro': 'Mensagem inválida.'}, 400)
        if not OCUPADO.acquire(blocking=False): return self.json({'erro': 'O Jarvis ainda está ocupado. Tente em alguns segundos.'}, 409)
        try:
            atual['parar'] = False
            self.send_response(200); self.send_header('Content-Type', 'application/x-ndjson; charset=utf-8'); self.send_header('Connection', 'close'); self.end_headers(); self.close_connection = True
            def enviar(e):
                try: self.wfile.write((json.dumps(e, ensure_ascii=False) + '\n').encode()); self.wfile.flush()
                except OSError: pass   # a página fechou: ele termina e a resposta fica guardada
            if estado['dia'] != hoje(): enviar({'t': 'virada'}); encerrar()
            antes = notas.foto()
            if not estado['iniciada']: estado['indice'] = notas.indice()
            with TRAVA: mud, estado['mudancas'] = estado['mudancas'], {}
            aviso = '\n[Aviso do aplicativo: desde a sua última resposta, o usuário mexeu nestas notas pela tela: ' + ', '.join(f'notas/{i}.md ({q})' for i, q in mud.items()) + '. Leia de novo antes de usá-las.]' if mud and estado['iniciada'] else ''
            estado['mensagens'].append({'quem': 'voce', 'texto': texto, 'hora': hora(), **({'skill': skill} if skill else {})}); salvar()
            vistos.setdefault(estado['sessao'], set()).update(map(limpo, ENDERECO.findall(texto)))
            if skill: notas.contar(f'skills/{skill}'); enviar({'t': 'usa', **acao('Skill', {'skill': skill})})
            try: r, erro = rodar((f'/{skill} ' if skill else '') + f'[{datetime.datetime.now():%Y-%m-%d %H:%M}] {texto}{aviso}', modelo, estado, enviar)
            except FileNotFoundError: r, erro = '', 'login: claude não encontrado'
            if atual['parar']: erro = None; r = (r + '\n\n' if r else '') + '(interrompido)'
            else: print('erro do motor:', erro[:500], file=sys.stderr) if erro else None
            if erro: estado['mudancas'] = mud | estado['mudancas']
            if not erro: estado['iniciada'] = True
            elif not estado['iniciada']: estado['sessao'] = str(uuid.uuid4())
            fala = r if not erro else explicar(erro)
            estado['mensagens'].append({'quem': 'jarvis', 'texto': fala, 'hora': hora(), **({'erro': True} if erro else {})}); salvar(); notas.guardar_mudancas(antes)
            enviar({'t': 'fim', 'texto': fala, 'erro': bool(erro)})
        finally: OCUPADO.release()


if __name__ == '__main__':
    os.umask(0o077); HISTORICO.mkdir(parents=True, exist_ok=True); CENA.unlink(missing_ok=True)
    try: s = ThreadingHTTPServer(('127.0.0.1', PORTA), Pedido)
    except OSError: sys.exit(f'A porta {PORTA} já está em uso. O Jarvis já está aberto?')
    s.daemon_threads = True; threading.Thread(target=pendentes, daemon=True).start()
    print(f'Jarvis em http://localhost:{PORTA}/  (feche esta janela para desligar)')
    def sair(*_): matar(atual['p']); os._exit(0)
    signal.signal(signal.SIGTERM, sair); signal.signal(signal.SIGINT, sair); signal.signal(signal.SIGHUP, sair)
    s.serve_forever()
