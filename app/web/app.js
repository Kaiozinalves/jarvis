// A tela do Jarvis: conversa com o motor local (app/servidor.py) e mostra as notas de agente/notas/.
import { criarOrbita } from './orbita.js'
const TIPOS = {
  sobre: { nome: 'Sobre você', cor: [255, 190, 120], kanji: '私' },
  skill: { nome: 'Skill', cor: [255, 74, 88], kanji: '技' },
  importante: { nome: 'Importante', cor: [255, 255, 255], kanji: '要' },
  conversa: { nome: 'Conversa', cor: [186, 214, 230], kanji: '話' },
}
const $ = (s) => document.querySelector(s), stage = $('#stage')
const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches
const el = (tag, classe, texto) => { const e = document.createElement(tag); if (classe) e.className = classe; if (texto != null) e.textContent = texto; return e }
const botao = (classe, texto, fn) => { const b = el('button', classe, texto); b.type = 'button'; b.onclick = fn; return b }
const cor = (e, tipo) => { e.style.setProperty('--cor', TIPOS[tipo].cor.join(' ')); return e }
async function api(caminho, dados) {
  let r; try { r = await fetch(`/api/${caminho}`, dados && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dados) }) } catch { throw new Error('O motor do Jarvis está desligado. Abra o “Abrir Jarvis” de novo.') }
  const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.erro || 'Algo deu errado. Tente de novo.'); return j
}

let notas = []
const orbita = criarOrbita({ atras: $('#atras'), frente: $('#frente'), planta: $('#planta'), tipos: TIPOS, calmo })
const achar = (id) => notas.find((n) => n.id === id)

/* ---------- estado ---------- */
const VISOR = { repouso: '待機', pensando: '思考', falando: '発話' }
let estado = 'repouso'
function mudarEstado(e) { estado = e; stage.dataset.estado = e; $('#visor-estado').textContent = VISOR[e]; orbita.ritmo(e === 'pensando' ? 4.5 : e === 'falando' ? 1.8 : 1) }

/* ---------- notas ---------- */
const minhas = () => notas.filter((n) => n.tipo !== 'skill')
function listar() {
  $('#email-corpo').replaceChildren(...minhas().sort((a, b) => b.quando - a.quando).slice(0, 4).map((n) => {
    const b = cor(botao('linha', null, () => abrir(n.id)), n.tipo), t = el('span'); t.append(el('b', '', n.titulo), el('small', '', TIPOS[n.tipo].nome)); b.append(el('i'), t)
    b.onpointerenter = b.onfocus = () => orbita.focar(n.id); b.onpointerleave = b.onblur = () => orbita.focar(null)
    return b
  }))
}
/** Busca as notas no disco: as novas nascem na cena, as apagadas somem e as alteradas se atualizam. */
let primeira = true, apelido = ''
async function sincronizar() {
  const vindas = (await api('notas')).map((n) => ({ ...n, vezes: n.uso, uso: Math.min(10, 2 + 2 * Math.log2(1 + n.uso)) })), ids = new Set(vindas.map((n) => n.id))
  for (const n of notas.filter((n) => !ids.has(n.id))) { orbita.apagar(n.id); if (aberta === n) fechar() }
  notas = vindas.map((v) => { const n = achar(v.id); return n ? Object.assign(n, v) : v })
  if (primeira) { orbita.definir(notas); primeira = false } else for (const n of notas) if (!orbita.achar(n.id)) orbita.nascer(n)
  listar(); desenharMes(); if (!minhas().length) $('#email-corpo').replaceChildren(el('p', 'sem-notas', 'Nenhuma nota ainda. Conte algo sobre você na conversa, e a primeira flor nasce aqui.'))
  if (aberta && $('#nota-campo').hidden) { $('#nota-titulo').textContent = aberta.titulo; $('#nota-texto').textContent = aberta.texto; marcaEvento(aberta) }
}
let aberta = null, voltarFoco = null
function abrir(id) {
  const n = achar(id); if (!n) return
  if (!aberta) voltarFoco = document.activeElement
  const e = orbita.achar(id); aberta = n; orbita.abrir(id); orbita.focar(null); dica(null)
  const p = $('#painel-nota'); p.hidden = false; cor(p, n.tipo)
  $('#nota-tipo').textContent = TIPOS[n.tipo].nome; $('#nota-titulo').textContent = n.titulo; $('#nota-texto').textContent = n.texto; marcaEvento(n)
  modoEdicao(false)
  const ligas = [...new Set([...n.liga, ...notas.filter((m) => m.liga.includes(id)).map((m) => m.id)])].map(achar).filter(Boolean).slice(0, 5)
  $('#nota-ligas').replaceChildren(...(ligas.length ? ligas.map((m) => { const b = cor(botao('pilula', null, () => abrir(m.id)), m.tipo); b.append(el('i'), m.titulo); return b }) : [el('small', '', 'Nenhuma nota ainda.')]))
  $('#nota-apagar').hidden = n.tipo === 'skill'
  $('#nota-titulo').focus({ preventScroll: true })
  if (e && !calmo) {   // a nota voa até o painel
    const v = cor(el('span', 'voa'), n.tipo); stage.append(v)
    const a = { left: `${e.x / 15.36}%`, top: `${e.y / 8.64}%` }
    v.animate([{ ...a, transform: 'scale(1)' }, { left: '4.4%', top: '13.6%', transform: 'scale(.6)' }], { duration: 520, easing: 'cubic-bezier(.4,0,.2,1)' }).onfinish = () => v.remove()
  }
}
function fechar() { if (!aberta) return; aberta = null; orbita.abrir(null); $('#painel-nota').hidden = true; voltarFoco?.isConnected && voltarFoco.focus({ preventScroll: true }) }
function marcaEvento(n) {
  const e = n.evento; $('#nota-quando').hidden = !e; if (!e) return
  $('#nota-quando').textContent = `${dataDe(e.dia).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' })}${e.hora ? `, às ${e.hora}` : ''}${e.repete ? `, repetição ${e.repete === 'diaria' ? 'diária' : e.repete}` : ''}`
}
let versao = 0
function modoEdicao(sim) { $('#nota-campo').hidden = !sim; $('#nota-texto').hidden = sim; $('#nota-editar').textContent = sim ? 'Salvar' : 'Editar'; if (sim) { versao = aberta.quando; $('#nota-campo').value = aberta.texto; $('#nota-campo').focus() } }
$('#nota-editar').onclick = async () => {
  if ($('#nota-campo').hidden) return modoEdicao(true)
  try { await api('notas/editar', { id: aberta.id, texto: $('#nota-campo').value, quando: versao }); modoEdicao(false); await sincronizar() } catch (e) { avisar(e.message) }
}
$('#nota-fechar').onclick = fechar
$('#nota-conversar').onclick = () => { const t = aberta.titulo, s = aberta.tipo === 'skill' && aberta.id.split('/')[1]; fechar(); if (s && s in PEDE) { usar(s); return } $('#texto').value = `Sobre “${t}”: `; $('#texto').focus() }
let sumir
function avisar(texto, desfazer) {
  const a = $('#aviso'), b = a.lastElementChild; a.hidden = false; a.firstElementChild.textContent = texto; b.hidden = !desfazer
  b.onclick = () => { a.hidden = true; desfazer() }; clearTimeout(sumir); sumir = setTimeout(() => { a.hidden = true }, 8000)
}
$('#nota-apagar').onclick = async () => {
  const n = aberta
  try {
    const { ficha } = await api('notas/apagar', { id: n.id }); fechar(); await sincronizar()
    avisar(`“${n.titulo}” foi para a lixeira.`, () => api('notas/restaurar', { ficha }).then(sincronizar).catch((e) => avisar(e.message)))
  } catch (e) { avisar(e.message) }
}
addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (aberta) fechar(); else if (skill) usar(null) } })

/* ---------- visual das notas: pétalas ou lâminas, com a escolha guardada neste navegador ---------- */
function desenho(modo) {
  dica(null); orbita.desenho(modo)
  document.querySelectorAll('[data-modo]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.modo === modo))
}
document.querySelectorAll('[data-modo]').forEach((b) => { b.onclick = () => { desenho(b.dataset.modo); try { localStorage.setItem('jarvis-visual', b.dataset.modo) } catch {} } })
try { if (localStorage.getItem('jarvis-visual') === 'laminas') desenho('laminas') } catch {}

/* ---------- mouse nas notas ---------- */
function dica(e) {
  const d = $('#dica'); d.classList.toggle('on', !!e); stage.classList.toggle('mira', !!e); if (!e) return
  d.replaceChildren(e.nota.titulo, el('small', '', TIPOS[e.nota.tipo].nome)); d.style.transform = `translate(calc(${e.x} * var(--px) - 50%), calc(${e.y + 20} * var(--px)))`
}
const livre = (alvo) => !alvo.closest('.painel, .skill, .teste, .aviso')
const ponto = (ev) => { const r = stage.getBoundingClientRect(); return [(ev.clientX - r.left) / r.width * 1536, (ev.clientY - r.top) / r.height * 864] }
let sobreNota = false
stage.addEventListener('pointermove', (ev) => { if (!livre(ev.target)) { if (sobreNota) { orbita.focar(null); dica(null); sobreNota = false } return } const e = orbita.perto(...ponto(ev)); orbita.focar(e && e.nota.id); dica(e); sobreNota = true })
stage.addEventListener('click', (ev) => { if (!livre(ev.target)) return; const e = orbita.perto(...ponto(ev)); e ? abrir(e.nota.id) : fechar() })

/* ---------- calendário: toda nota com o campo "quando" ---------- */
const hoje = new Date(); hoje.setHours(0, 0, 0, 0)
const chave = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`, dataDe = (c) => new Date(`${c}T00:00`)
const doDia = (d) => minhas().filter(({ evento: e }) => {
  if (!e) return false; const c = chave(d); if (c === e.dia) return true; if (!e.repete || c < e.dia) return false; const i = dataDe(e.dia)
  return e.repete === 'diaria' || (e.repete === 'semanal' ? i.getDay() === d.getDay() : i.getDate() === d.getDate() && (e.repete === 'mensal' || i.getMonth() === d.getMonth()))
}).sort((a, b) => a.evento.hora.localeCompare(b.evento.hora))
const deHoje = () => { const l = doDia(hoje); return l.length ? `Hoje você tem ${l.map((n) => `${n.titulo}${n.evento.hora ? ` às ${n.evento.hora}` : ''}`).join(', ')}. ` : '' }
setInterval(() => { const d = new Date(); d.setHours(0, 0, 0, 0); if (+d !== +hoje) { hoje.setTime(+d); dia = new Date(d); mes = new Date(d.getFullYear(), d.getMonth(), 1); desenharMes() } }, 60000)
let mes = new Date(hoje.getFullYear(), hoje.getMonth(), 1), dia = hoje
function desenharMes() {
  const nome = mes.toLocaleDateString('pt-BR', { month: 'long' }); $('#mes-nome').textContent = nome[0].toUpperCase() + nome.slice(1) + (mes.getFullYear() === hoje.getFullYear() ? '' : ` ${mes.getFullYear()}`)
  const total = new Date(mes.getFullYear(), mes.getMonth() + 1, 0).getDate()
  $('#dias').replaceChildren(...Array.from({ length: mes.getDay() }, () => el('span')), ...Array.from({ length: total }, (_, i) => {
    const d = new Date(mes.getFullYear(), mes.getMonth(), i + 1), c = chave(d), b = botao(`dia${c === chave(hoje) ? ' hoje' : ''}${doDia(d).length ? ' tem' : ''}`, null, () => { dia = d; desenharMes(); $('#dias [aria-pressed="true"]').focus() })
    b.append(el('span', '', i + 1)); b.setAttribute('aria-pressed', c === chave(dia)); b.setAttribute('aria-label', d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long' })); return b
  }))
  const l = doDia(dia), novo = botao('marcar', dia < hoje ? '' : '+ Marcar', () => { usar('lembrar'); $('#texto').value = `No dia ${dia.toLocaleDateString('pt-BR')} tenho `; $('#texto').focus() })
  $('#eventos').replaceChildren(...l.map((n) => { const li = el('li'), b = botao('evento', null, () => abrir(n.id)); b.append(el('time', '', n.evento.hora || 'dia'), el('span', '', n.titulo)); li.append(b); return li }), ...(l.length ? [] : [el('li', 'vazio', 'Nada marcado neste dia.')]), ...(dia < hoje ? [] : [novo]))
}
$('#mes-ant').onclick = () => { mes = new Date(mes.getFullYear(), mes.getMonth() - 1, 1); desenharMes() }
$('#mes-prox').onclick = () => { mes = new Date(mes.getFullYear(), mes.getMonth() + 1, 1); desenharMes() }

/* ---------- conversa ---------- */
const caixa = $('#mensagens'), rolar = () => { caixa.scrollTop = caixa.scrollHeight }
const agora = () => new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
/** Texto puro na tela: tira marcas de markdown que escaparem e deixa os endereços clicáveis, sempre por inteiro. */
function escrever(fala, texto) {
  fala.replaceChildren(...texto.replace(/\*\*(.+?)\*\*/g, '$1').replace(/`([^`\n]+)`/g, '$1').split(/(https?:\/\/[^\s<>"')\]]*[^\s<>"')\].,;:!?])/).map((p, i) => { if (i % 2 === 0) return p; const a = el('a', '', p); a.href = p; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a }))
}
function mensagem(quem, texto, hora = agora(), usou = null) {
  const m = el('div', `msg ${quem}`), q = el('div', 'quem', quem === 'voce' ? 'Você' : 'Jarvis'), fala = el('div', 'fala')
  q.append(el('time', '', hora)); if (usou) q.prepend(el('em', '', `${NOMES[usou]} · `)); if (quem === 'jarvis') escrever(fala, texto); else fala.textContent = texto; m.append(el('span', 'avatar'), q, fala); caixa.append(m); rolar(); return fala
}
const NOMES = { lembrar: 'Lembrar', pesquisar: 'Pesquisar', planejar: 'Planejar', escrever: 'Escrever', luzes: 'Luzes' }
/** O pedido de permissão: nada acontece até o clique. */
let pedindo = null
function pedir(p) {
  if (pedindo?.id === p.id) return
  largar(); const c = el('div', 'pedido'), a = el('div', 'pedido-acoes'); c.setAttribute('role', 'alertdialog'); c.setAttribute('aria-label', `Permissão: ${p.titulo}`)
  const responder = (ok) => { a.querySelectorAll('button').forEach((b) => { b.disabled = true }); api('permissao', { id: p.id, ok }).then(() => decidido(p.id, ok)).catch((e) => { largar(); avisar(e.message) }) }
  c.append(el('small', '', 'O Jarvis pede a sua permissão'), el('b', '', p.titulo)); if (p.motivo) c.append(el('p', '', p.motivo))
  c.append(el('pre', '', p.detalhe)); if (p.cuidado) c.append(el('p', 'cuidado', p.cuidado))
  a.append(botao('pilula', 'Recusar', () => responder(false)), botao('pilula forte', 'Permitir uma vez', () => responder(true))); c.append(a)
  caixa.append(c); pedindo = { id: p.id, c, titulo: p.titulo }; rolar(); c.querySelector('pre').tabIndex = 0; a.firstChild.focus({ preventScroll: true })
}
function decidido(id, ok) { if (pedindo?.id !== id) return; const t = pedindo.titulo; largar(); caixa.append(el('p', 'decisao', `${ok ? 'Permitido' : 'Recusado'}: ${t[0].toLowerCase()}${t.slice(1)}`)); rolar() }
function largar() { pedindo?.c.remove(); pedindo = null }
let ocupado = false, lendo = [], acalmar
function ocupar(sim) {
  ocupado = sim; $('#acao').classList.toggle('parar', sim); $('#acao').setAttribute('aria-label', sim ? 'Parar resposta' : 'Enviar'); $('#acao').title = sim ? 'Parar' : 'Enviar'; $('#nova').disabled = sim
  $('#sugestoes').hidden = sim || caixa.querySelector('.voce') !== null
}
function acender(id) { clearTimeout(acalmar); if (id && !lendo.includes(id)) lendo.push(id); orbita.ler(lendo) }
function calma() { mudarEstado('repouso'); clearTimeout(acalmar); acalmar = setTimeout(() => { lendo = []; orbita.ler([]) }, 1800) }
function saudar() {
  const h = new Date().getHours(), oi = h < 5 || h >= 18 ? 'Boa noite' : h < 12 ? 'Bom dia' : 'Boa tarde'
  mensagem('jarvis', minhas().length ? `${oi}${apelido}. ${deHoje()}Por onde começamos?` : `${oi}${apelido}. Ainda não sei nada sobre você. Me conte algo, e eu guardo a primeira nota.`)
}

let opus = false
function modelo(sim) { opus = sim; $('#opus').setAttribute('aria-pressed', sim) }
$('#opus').onclick = () => { modelo(!opus); $('#texto').focus() }

const FAZ = { lendo: 'Lendo', escrevendo: 'Escrevendo', usando: 'Usando a skill', pesquisando: 'Pesquisando', abrindo: 'Abrindo', rodando: 'No Mac:' }
async function enviar(texto) {
  if (ocupado) return
  const campo = $('#texto'); campo.value = ''; const com = skill; mensagem('voce', texto, undefined, com); usar(null); ocupar(true); mudarEstado('pensando')
  let fala = mensagem('jarvis', ''); fala.classList.add('pensando'); fala.textContent = 'Pensando…'
  let dito = '', fim = false
  const trata = async (e) => {
    if (e.t === 'texto') { if (fala.classList.replace('pensando', 'dizendo')) mudarEstado('falando'); dito += e.d; escrever(fala, dito.trimStart()); orbita.palavra(.25 + Math.min(.6, e.d.length / 30)); rolar() }
    else if (e.t === 'bloco') { if (dito) dito += '\n\n' }
    else if (e.t === 'usa') {
      mudarEstado('pensando'); orbita.palavra(.5); acender(e.id); const n = achar(e.id)
      if (!dito) { fala.textContent = e.acao === 'procurando' ? 'Procurando nas notas…' : e.id && !n ? 'Escrevendo uma nota nova…' : `${FAZ[e.acao]} “${n ? n.titulo : e.nome}”…`; rolar() }
    }
    else if (e.t === 'pedido') { mudarEstado('repouso'); pedir(e.pedido) }
    else if (e.t === 'decidido') { decidido(e.id, e.ok); mudarEstado('pensando'); if (!dito) caixa.append(fala.parentElement); rolar() }
    else if (e.t === 'cena') luzes(e.apagada)
    else if (e.t === 'gravou') { await sincronizar(); acender(e.id) }
    else if (e.t === 'cota' && e.uso != null) { const c = $('#cota'); c.textContent = `limite ${Math.round(e.uso * 100)}%`; c.title = `Limite de 5 horas do seu plano${e.volta ? `, renova às ${new Date(e.volta * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}` : ''}` }
    else if (e.t === 'virada') { fala.textContent = 'Guardando a conversa de ontem…' }
    else if (e.t === 'fim') { fim = true; fala.classList.remove('pensando', 'dizendo'); escrever(fala, e.texto); fala.classList.toggle('falhou', e.erro); rolar() }
  }
  try {
    const r = await fetch('/api/mensagem', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ texto, modelo: opus ? 'opus' : 'sonnet', skill: com }) })
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).erro)
    modelo(false)
    const leitor = r.body.getReader(), dec = new TextDecoder(); let resto = ''
    for (;;) { const { done, value } = await leitor.read(); if (done) break; resto += dec.decode(value, { stream: true }); const ls = resto.split('\n'); resto = ls.pop(); for (const l of ls) if (l) await trata(JSON.parse(l)) }
    if (!fim) throw new Error()
  } catch (e) {
    fala.classList.remove('pensando', 'dizendo'); fala.classList.add('falhou')
    fala.textContent = e.message && !/fetch|load failed|network/i.test(e.message) ? e.message : 'Perdi o contato com o motor. Abra o “Abrir Jarvis” de novo.'; if (!dito) campo.value ||= texto
  }
  largar(); ocupar(false); calma(); sincronizar().catch(() => {})
}
$('#entrada').onsubmit = (e) => { e.preventDefault(); if (ocupado) { api('parar', {}).catch(() => {}); return } const t = $('#texto').value.trim(); if (t) enviar(t) }
$('#sugestoes').append(...['O que você sabe sobre mim?', 'O que você já faz?'].map((t) => botao('pilula', t, () => enviar(t))))
$('#nova').onclick = async () => {
  if (ocupado) return
  if (!caixa.querySelector('.voce')) return $('#texto').focus()
  ocupar(true); mudarEstado('pensando'); mensagem('jarvis', 'Guardando o resumo desta conversa…').classList.add('pensando')
  try { const { nota } = await api('nova', {}); caixa.replaceChildren(); await sincronizar(); acender(nota); saudar() } catch (e) { caixa.lastElementChild?.remove(); avisar(e.message) }
  ocupar(false); calma(); $('#texto').focus()
}
async function iniciar() {
  try {
    await sincronizar(); const e = await api('estado'); apelido = e.nome ? `, ${e.nome}` : ''; if (e.pedido && pedindo?.id === e.pedido.id) { setTimeout(iniciar, 1500); return }
    caixa.replaceChildren()
    if (!e.mensagens.length) saudar()
    for (const m of e.mensagens) mensagem(m.quem, m.texto, m.hora, m.skill).classList.toggle('falhou', !!m.erro)
    ocupar(e.ocupado); if (e.pedido) { pedindo = null; pedir(e.pedido) }; if (e.ocupado) { mudarEstado('pensando'); setTimeout(iniciar, 1500) } else calma()
  } catch (e) { caixa.replaceChildren(); mensagem('jarvis', e.message).classList.add('falhou') }
}

/* ---------- skills ---------- */
const PEDE = { lembrar: 'O que devo lembrar?', pesquisar: 'O que devo pesquisar?', planejar: 'O que vamos planejar?', escrever: 'O que devo escrever?' }
const XS = { lembrar: 559.5, pesquisar: 663.5, planejar: 767.5, escrever: 871.5 }
let skill = null, viagem = 0
function luzes(apagada) { stage.classList.toggle('apagada', apagada); document.querySelector('[data-skill="luzes"]').setAttribute('aria-pressed', apagada) }
/** Escolhe a skill da próxima mensagem; null volta à conversa comum. */
function usar(nova) {
  const de = XS[skill ?? nova]; skill = nova; const v = ++viagem, f = $('#faisca'); f.style.opacity = 0
  $('#skill-nome').textContent = nova ? NOMES[nova] : 'Skills'; $('#texto').placeholder = nova ? PEDE[nova] : 'Fale com o Jarvis'
  const marcar = () => document.querySelectorAll('.skill:not([data-skill="luzes"])').forEach((x) => x.setAttribute('aria-pressed', x.dataset.skill === nova)); if (!ocupado) acender(null)
  if (!nova) return marcar()
  $('#texto').focus(); if (!ocupado) { lendo = []; acender(`skills/${nova}`); acalmar = setTimeout(() => { lendo = []; orbita.ler([]) }, 2200) }
  const ate = XS[nova]; if (calmo || de === ate) return marcar()
  const t0 = performance.now(), dur = 260 + Math.abs(ate - de); f.style.opacity = 1
  const passo = (t) => { if (v !== viagem) return; const p = Math.min(1, Math.max(0, (t - t0) / dur)), x = de + (ate - de) * (p * p * (3 - 2 * p)); f.setAttribute('cx', x); f.setAttribute('cy', 77 + .00071 * (x - 767.5) ** 2); if (p < 1) requestAnimationFrame(passo); else { f.style.opacity = 0; marcar() } }
  requestAnimationFrame(passo)
}
document.querySelectorAll('.skill').forEach((b) => { b.onclick = () => { const s = b.dataset.skill; s === 'luzes' ? luzes(!stage.classList.contains('apagada')) : usar(skill === s ? null : s) } })

/* ---------- visor e luz ---------- */
const lc = $('#linhas').getContext('2d'); let linhas = [], cont = 0, antes = performance.now()
const nova = () => { const ps = []; let x = Math.random() < .3 ? 24 : 0; const fim = 130 + Math.random() * 145; while (x < fim) { const w = 8 + Math.random() * 34; ps.push([x, Math.min(w, fim - x)]); x += w + 5 } return { ps, fim, n: 0 } }
linhas = Array.from({ length: 7 }, () => { const l = nova(); l.n = l.fim; return l })
function quadro(t) {
  const dt = Math.min(.05, (t - antes) / 1000), l = linhas.at(-1); antes = t
  l.n += dt * (calmo ? 0 : estado === 'pensando' ? 1500 : estado === 'falando' ? 600 : 110); if (l.n > l.fim + 40) { linhas.push(nova()); if (linhas.length > 8) linhas.shift() }
  lc.clearRect(0, 0, 280, 190); linhas.forEach((q, i) => { lc.fillStyle = `rgba(255,${i === linhas.length - 1 ? 96 : 48},80,${.45 + i * .07})`; q.ps.forEach(([x, w]) => x < q.n && lc.fillRect(x, i * 23 + 6, Math.min(w, q.n - x), 9)) })
  const base = calmo ? 0 : estado === 'repouso' ? .06 + .06 * Math.sin(t / 1600) : estado === 'pensando' ? .35 + .25 * Math.sin(t / 320) : .15
  if (cont++ % 2) stage.style.setProperty('--fala', Math.min(1, base + orbita.energia() * (estado === 'repouso' ? .3 : .75)).toFixed(3))
  requestAnimationFrame(quadro)
}
requestAnimationFrame(quadro)
desenharMes(); iniciar()
