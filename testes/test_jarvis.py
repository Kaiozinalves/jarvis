"""Testes do Jarvis. Não chamam a IA nem tocam nas suas notas. Rode: python3 -m unittest discover testes"""
import http.client, json, os, shutil, sys, tempfile, threading, unittest
from pathlib import Path

PASTA = Path(tempfile.mkdtemp()).resolve(); os.environ['JARVIS_AGENTE'] = str(PASTA)
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'app'))
import motor, notas, servidor


def criar(id, texto):
    p = notas.NOTAS / f'{id}.md'; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(texto, encoding='utf-8'); return id


def achar(id): return next((n for n in notas.todas() if n['id'] == id), None)


class Base(unittest.TestCase):
    def setUp(self):
        for p in PASTA.iterdir(): shutil.rmtree(p) if p.is_dir() else p.unlink()
        servidor.estado = servidor.novo()


class Notas(Base):
    def test_le_titulo_ligacoes_e_compromisso(self):
        criar('sobre/rotina', '---\ntitulo: Rotina\n---\nManhãs livres.')
        criar('importantes/dentista', '---\ntitulo: Dentista\nquando: 2026-12-24 15:00\nrepete: anual\n---\nLevar exames.\n\nLigada a: [[sobre/rotina]] [[nao/existe]]')
        n = achar('importantes/dentista')
        self.assertEqual((n['titulo'], n['liga']), ('Dentista', ['sobre/rotina']))
        self.assertEqual(n['evento'], {'dia': '2026-12-24', 'hora': '15:00', 'repete': 'anual'})

    def test_data_invalida_nao_quebra(self):
        criar('importantes/x', '---\ntitulo: X\nquando: 2026-02-31\n---\noi'); self.assertIsNone(achar('importantes/x')['evento'])

    def test_recusa_caminhos_de_fora(self):
        for id in ('../motor', 'sobre/../../CLAUDE', 'sobre/a/b', '/etc/passwd', 'outra/nota', '', None):
            with self.subTest(id=id), self.assertRaises(ValueError): notas.caminho(id)

    def test_edicao_guarda_versao_e_detecta_conflito(self):
        id = criar('sobre/a', '---\ntitulo: A\n---\nantigo'); quando = achar(id)['quando']
        notas.editar(id, 'novo', quando); self.assertEqual((achar(id)['titulo'], achar(id)['texto']), ('A', 'novo'))
        self.assertEqual(len(list((notas.LIXEIRA / 'versoes').glob('*.md'))), 1)
        with self.assertRaises(ValueError): notas.editar(id, 'outro', quando - 5000)

    def test_lixeira_ida_e_volta(self):
        id = criar('sobre/a', 'texto'); ficha = notas.apagar(id); self.assertIsNone(achar(id))
        self.assertEqual(notas.restaurar(ficha), id); self.assertEqual(achar(id)['texto'], 'texto')
        with self.assertRaises(ValueError): notas.restaurar('../estado.json')


class Permissoes(Base):
    def test_segredos_bloqueados_nas_ferramentas_e_no_sistema(self):
        r = motor.regras()
        for p in ('//**/.env', '~/.ssh/**'): self.assertIn(f'Read({p})', r['permissions']['deny'])
        self.assertIn('/**/.env', r['sandbox']['filesystem']['denyRead'])
        self.assertFalse(r['sandbox']['allowUnsandboxedCommands']); self.assertFalse(r['sandbox']['autoAllowBashIfSandboxed'])
        self.assertFalse(any(x.startswith(('Bash', 'WebFetch', 'Write')) or x == 'Edit' for x in r['permissions']['allow']))

    def test_ambiente_sem_chaves_de_api(self):
        os.environ['ANTHROPIC_API_KEY'] = 'falsa'
        try: self.assertNotIn('ANTHROPIC_API_KEY', motor.ambiente())
        finally: del os.environ['ANTHROPIC_API_KEY']

    def test_sites_conhecidos(self):
        servidor.vistos['s'] = {'https://www.python.org/downloads'}
        for url, ok in (('https://www.python.org/downloads/#x', True), ('https://www.python.org/about/', True), ('https://www.python.org/?d=segredo', False),
                        ('https://www.python.org@mal.example/', False), ('http://www.python.org/x', False), ('https://mal.example/', False)):
            with self.subTest(url=url): self.assertEqual(servidor.conhecido(url, 's'), ok)

    def test_cartao_mostra_o_comando_inteiro_e_avisa(self):
        d = servidor.descrever({'tool_name': 'Bash', 'input': {'command': 'rm a\u202eb', 'description': 'x'}})
        self.assertEqual(d['detalhe'], 'rm a\\u{202e}b'); self.assertIn('apaga', d['cuidado'])


class Http(Base):
    @classmethod
    def setUpClass(cls):
        cls.s = servidor.ThreadingHTTPServer(('127.0.0.1', 0), servidor.Pedido); cls.porta = cls.s.server_address[1]
        cls.antigas = servidor.ORIGENS; servidor.ORIGENS = {f'http://127.0.0.1:{cls.porta}'}; threading.Thread(target=cls.s.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.s.shutdown(); cls.s.server_close(); servidor.ORIGENS = cls.antigas

    def pedir(self, metodo, caminho, dados=None, **cab):
        c = http.client.HTTPConnection('127.0.0.1', self.porta, timeout=5); h = {'Content-Type': 'application/json', **{k.replace('_', '-'): v for k, v in cab.items()}}
        c.request(metodo, caminho, json.dumps(dados) if dados is not None else None, h); r = c.getresponse(); corpo = r.read(); c.close(); return r.status, corpo

    def test_outro_site_nao_da_ordens(self):
        for cab in ({}, {'Origin': 'https://mal.example'}): self.assertEqual(self.pedir('POST', '/api/mensagem', {'texto': 'oi', 'modelo': 'sonnet'}, **cab)[0], 403)
        self.assertEqual(self.pedir('GET', '/api/notas', Host='mal.example')[0], 403)

    def test_pagina_edita_e_o_jarvis_fica_sabendo(self):
        id = criar('sobre/a', 'antes'); o = f'http://127.0.0.1:{self.porta}'
        self.assertEqual(self.pedir('POST', '/api/notas/editar', {'id': id, 'texto': 'depois', 'quando': achar(id)['quando']}, Origin=o)[0], 200)
        self.assertEqual((achar(id)['texto'], servidor.estado['mudancas']), ('depois', {id: 'editada'}))

    def test_permissao_forjada_e_arquivos_de_fora(self):
        self.assertEqual(self.pedir('POST', '/api/permissao', {'id': 'x', 'ok': True}, Origin=f'http://127.0.0.1:{self.porta}')[0], 409)
        self.assertEqual(self.pedir('GET', '/../motor.py')[0], 404); self.assertEqual(self.pedir('GET', '/%2e%2e/motor.py')[0], 404)


def tearDownModule(): shutil.rmtree(PASTA, ignore_errors=True)


if __name__ == '__main__': unittest.main()
