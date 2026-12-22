"""O motor do Jarvis: chama o Claude Code na pasta isolada do agente, pela conta do plano (sem chave de API)."""
import json, os, shutil, subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
AGENTE = Path(os.environ.get('JARVIS_AGENTE') or RAIZ / 'agente').resolve()   # a variável serve só para testes
NOTAS = AGENTE / 'notas'


def nome():
    """Como o Jarvis chama você: vem do config.json, que não vai para o repositório."""
    try: n = str(json.loads((RAIZ / 'config.json').read_text(encoding='utf-8'))['nome'])
    except (OSError, ValueError, KeyError, TypeError): return ''
    return ' '.join(''.join(c for c in n if c.isalpha() or c in " '-").split())[:40]


APELIDO = nome()
MODELOS = {'sonnet', 'opus'}
SKILLS = ('lembrar', 'pesquisar', 'planejar', 'escrever', 'luzes')
FERRAMENTAS = 'Read,Glob,Grep,Write,Edit,Bash,WebSearch,WebFetch,Skill'
SISTEMA = (f'A pessoa com quem você conversa se chama {APELIDO}. ' if APELIDO else '') + 'Você é o Jarvis, um agente pessoal. Siga o CLAUDE.md desta pasta. A sua resposta final vai direto para o painel de conversa, em texto puro, sem asteriscos nem crases. Para ler e gravar notas, use Read, Glob, Grep, Write e Edit, nunca o terminal.'

# Bloqueados sempre, mesmo que uma permissão mais larga exista. "//" é caminho absoluto; "~/" é a pasta do usuário.
SEGREDOS = [
    '//**/.env', '//**/.env.*', '//**/*.pem', '//**/*.key', '//**/*.p12', '//**/*.pfx', '//**/*.kdbx', '//**/id_rsa*', '//**/id_ed25519*', '//**/id_ecdsa*',
    '//**/.netrc', '//**/.npmrc', '//**/.pypirc', '//**/.git-credentials', '//**/credentials', '//**/credentials.json', '//**/.credentials.json', '//**/secrets.*', '//**/*.keychain*',
    '~/.ssh/**', '~/.aws/**', '~/.gnupg/**', '~/.config/**', '~/.docker/**', '~/.kube/**', '~/.claude/**', '~/.claude.json', '~/.zsh_history', '~/.bash_history', '~/.zshrc', '~/.zprofile', '~/.zshenv',
    '~/Library/Keychains/**', '~/Library/Cookies/**', '~/Library/Application Support/**', '~/Library/Containers/**', '~/Library/Group Containers/**', '~/Library/Safari/**', '~/Library/Messages/**', '~/Library/Mail/**',
]


def regras():
    """Lê e pesquisa sem perguntar. O que não está em allow nem em deny vira um pedido na tela."""
    a, app, casa = f'/{AGENTE}', f'/{RAIZ / "app"}', str(Path.home())   # f'/{caminho}' vira "//Users/…"
    protegidos = [str(RAIZ / 'app'), str(AGENTE)]
    return {'permissions': {
        'allow': ['Read', 'Glob', 'Grep', 'WebSearch', *(f'Skill({s})' for s in SKILLS), *(f'Skill({s}:*)' for s in SKILLS),
                  f'Edit({a}/notas/sobre/**)', f'Edit({a}/notas/importantes/**)', f'Edit({a}/cena.json)'],
        'deny': [f'{f}({p})' for p in SEGREDOS for f in ('Read', 'Edit')]
                + [f'Edit({p})' for p in (f'{app}/**', f'{a}/.claude/**', f'{a}/CLAUDE.md', f'{a}/estado.json', f'{a}/uso.json', f'{a}/historico/**', f'{a}/lixeira/**', f'{a}/notas/conversas/**', f'{a}/notas/skills/**', '~/Library/LaunchAgents/**')],
        'additionalDirectories': [casa],
    }, 'sandbox': {   # a caixa de areia do macOS: vale para qualquer programa que um comando aprovado abrir
        'enabled': True, 'failIfUnavailable': True, 'autoAllowBashIfSandboxed': False, 'allowUnsandboxedCommands': False,
        'filesystem': {'allowWrite': [casa, '/tmp', '/private/tmp'], 'denyWrite': protegidos + [f'{casa}/Library/LaunchAgents', f'{casa}/.claude', f'{casa}/.ssh', f'{casa}/.zshrc', f'{casa}/.zprofile', f'{casa}/.zshenv', f'{casa}/.gitconfig'],
                       'denyRead': [p[1:] if p.startswith('//') else p for p in SEGREDOS]},
    }, 'disableAllHooks': True, 'disableBundledSkills': True, 'autoMemoryEnabled': False}


def ambiente():
    """Sem variáveis de API nem de outra sessão do Claude Code: assim ele usa sempre o login do plano."""
    e = {k: v for k, v in os.environ.items() if not k.startswith(('ANTHROPIC_', 'CLAUDE', 'AWS_', 'GOOGLE_', 'OPENROUTER', 'FAL_'))}
    e['CLAUDE_CODE_DISABLE_AUTO_MEMORY'] = '1'
    e['PATH'] = f"{Path.home()}/.local/bin:/opt/homebrew/bin:/usr/local/bin:" + e.get('PATH', '/usr/bin:/bin')
    return e


def comando(modelo, sessao, retomar, indice='', ferramentas=FERRAMENTAS):
    """Conversa pelo protocolo stream-json: os pedidos de permissão chegam pela saída e são respondidos pela entrada."""
    env = ambiente(); claude = shutil.which('claude', path=env['PATH'])
    if not claude: raise FileNotFoundError('claude')
    return [claude, '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--include-partial-messages', '--verbose',
            '--model', modelo, '--resume' if retomar else '--session-id', sessao,
            '--tools', ferramentas, '--permission-mode', 'default', '--permission-prompt-tool', 'stdio', '--settings', json.dumps(regras()),
            '--setting-sources', 'project', '--strict-mcp-config',
            '--system-prompt', SISTEMA + indice], env


def mandar(p, dado):
    p.stdin.write(json.dumps(dado, ensure_ascii=False) + '\n'); p.stdin.flush()


def abrir(texto, **k):
    """Abre o processo e entrega a mensagem pela entrada padrão, nunca pela linha de comando."""
    cmd, env = comando(**k)
    p = subprocess.Popen(cmd, cwd=AGENTE, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', start_new_session=True)
    try: mandar(p, {'type': 'user', 'message': {'role': 'user', 'content': texto}})
    except BrokenPipeError: pass
    return p


def decidir(p, pedido, ok, motivo='O usuário recusou. Não tente outro caminho para fazer a mesma coisa.'):
    r = {'behavior': 'allow', 'updatedInput': pedido['request']['input']} if ok else {'behavior': 'deny', 'message': motivo}
    try: mandar(p, {'type': 'control_response', 'response': {'subtype': 'success', 'request_id': pedido['request_id'], 'response': r}})
    except (BrokenPipeError, ValueError): pass


def eventos(p):
    for linha in p.stdout:
        try: yield json.loads(linha)
        except ValueError: continue
