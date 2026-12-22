// As notas do Jarvis, vivas em volta da planta. Dois desenhos: "petalas" (partes da orquídea) e "laminas" (vidro dos painéis).
// Coordenadas no palco de 1536 × 864. Notas com z < 0 vão no canvas de trás, e o recorte da planta as cobre.
const C = { x: 767, y: 424 }, SEN = 0.36, GIRO = -0.13, CG = Math.cos(GIRO), SG = Math.sin(GIRO)
const FAIXAS = { sobre: [126, 156], skill: [182, 182], importante: [206, 246], conversa: [272, 322] }
// pétalas: nuvem solta em volta da planta; lâminas: anéis ordenados, um por tipo, em alturas diferentes
const NUVEM = { sobre: 190, skill: 130, importante: 250, conversa: 360 }
const ANEIS = { sobre: [150, 96], skill: [118, 10], importante: [226, -34], conversa: [306, -92] }
const FOCO = { x: 772, y: 372 }   // a lente da máquina: de onde saem os feixes de leitura
const acaso = (s) => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => ((h = Math.imul(h ^ (h >>> 15), 2246822507) + 0x9e3779b9 | 0) >>> 0) / 4294967296 }

export function criarOrbita({ atras, frente, planta, tipos, calmo }) {
  const ctx = { a: atras.getContext('2d'), f: frente.getContext('2d') }
  let k = 1, itens = [], ondas = [], vel = 1, alvoVel = 1, energia = 0, alvoEnergia = 0, foco = null, aberta = null, modo = 'petalas', lista = []
  const medir = () => { const r = frente.getBoundingClientRect(); k = r.width * Math.min(devicePixelRatio, 2) / 1536; for (const c of [atras, frente]) { c.width = 1536 * k; c.height = 864 * k } }
  new ResizeObserver(medir).observe(frente); medir()

  /* ---- desenhos: partes da orquídea (pétalas) ou plaquinhas de vidro (lâminas) ---- */
  const tela = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')] }
  const halo = {}
  for (const [t, { cor }] of Object.entries(tipos)) {
    const [c, x] = tela(128, 128), g = x.createRadialGradient(64, 64, 0, 64, 64, 64), rgb = cor.join(',')
    g.addColorStop(0, `rgba(${rgb},.8)`); g.addColorStop(.4, `rgba(${rgb},.28)`); g.addColorStop(1, `rgba(${rgb},0)`); x.fillStyle = g; x.fillRect(0, 0, 128, 128); halo[t] = c
  }
  const sombra = (img) => { const [c, x] = tela(img.width, img.height); x.drawImage(img, 0, 0); x.globalCompositeOperation = 'source-atop'; x.fillStyle = 'rgba(22,28,33,.62)'; x.fillRect(0, 0, c.width, c.height); return c }
  const FLORA = { importante: ['flor'], sobre: ['flor2'], skill: ['botao'], conversa: ['petala', 'petala2'] }, flora = {}
  for (const nome of new Set(Object.values(FLORA).flat())) { const m = new Image(); m.onload = () => { flora[nome] = { luz: m, sombra: sombra(m), prop: m.width / m.height } }; m.src = `assets/nota-${nome}.svg` }
  const vidro = {}
  const gravar = () => { for (const [t, { kanji, cor }] of Object.entries(tipos)) {
    const [c, x] = tela(96, 132), rgb = cor.join(','), g = x.createLinearGradient(0, 0, 96, 132)
    g.addColorStop(0, 'rgba(226,238,246,.62)'); g.addColorStop(.45, 'rgba(150,168,180,.34)'); g.addColorStop(1, 'rgba(186,204,216,.46)')
    x.beginPath(); x.roundRect(3, 3, 90, 126, 13); x.fillStyle = g; x.fill(); x.lineWidth = 3; x.strokeStyle = 'rgba(244,250,254,.9)'; x.stroke()
    x.fillStyle = t === 'skill' ? `rgb(${rgb})` : '#fff'; x.font = '400 50px "Noto Sans JP", sans-serif'; x.textAlign = 'center'; x.fillText(kanji, 48, 66)
    x.fillStyle = `rgba(${rgb},.85)`; x.fillRect(22, 88, 52, 4); x.fillRect(22, 101, 34, 4)
    vidro[t] = { luz: c, sombra: sombra(c), prop: 96 / 132 }
  } }
  gravar(); document.fonts?.load('400 50px "Noto Sans JP"', Object.values(tipos).map((t) => t.kanji).join('')).then(gravar)

  // máscara da planta: não deixa clicar numa nota escondida atrás dela
  let mascara = null
  const lerMascara = () => { const c = document.createElement('canvas'); c.width = 768; c.height = 432; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(planta, 0, 0, 768, 432); mascara = x.getImageData(0, 0, 768, 432).data }
  planta.complete && planta.naturalWidth ? lerMascara() : planta.addEventListener('load', lerMascara, { once: true })
  const coberta = (x, y) => mascara && mascara[((y / 2 | 0) * 768 + (x / 2 | 0)) * 4 + 3] > 140

  function criar(nota, i, total, nova) {
    const r = acaso(nota.id + 'n'), [de, ate] = FAIXAS[nota.tipo], solto = modo === 'petalas'
    const formas = FLORA[nota.tipo]
    return { nota, forma: formas[r() * formas.length | 0],
      raio: solto ? Math.min(ate - 6, de + 10 + (ate - de + 20) * r()) : ANEIS[nota.tipo][0], alt: solto ? (r() - .5) * NUVEM[nota.tipo] - 6 : ANEIS[nota.tipo][1],
      ang: (i / total) * 6.283 + (solto ? (r() - .5) * 3 / total : ANEIS[nota.tipo][0]), gira: r() * 6.283, sent: r() < .5 ? -1 : 1, fase: r() * 6.28,
      tam: solto ? { conversa: 23, skill: 27, sobre: 30, importante: 33 }[nota.tipo] + nota.uso * (nota.tipo === 'conversa' ? .9 : 1.5) : 37 + nota.uso * 1.1,
      luz: 0, alvo: 0, vida: nova ? 0 : 1, nasc: nova ? performance.now() : 0, morta: false, x: 0, y: 0, z: 0, w: 0, h: 0 }
  }
  function definir(notas) {
    lista = notas; const conta = {}, total = {}; notas.forEach((n) => { total[n.tipo] = (total[n.tipo] || 0) + 1 })
    itens = notas.map((n) => criar(n, conta[n.tipo] = (conta[n.tipo] ?? -1) + 1, total[n.tipo], false))
  }

  const proj = (r, a, h) => { const X = r * Math.cos(a), Z = r * Math.sin(a), s = 1 + Z / 1500, y = Z * SEN - h; return [C.x + (X * CG - y * SG) * s, C.y + (X * SG + y * CG) * s, Z, s] }
  const giro = (r) => .05 * (200 / r) ** 1.5

  let antes = performance.now()
  function quadro(t) {
    const dt = Math.min(.05, (t - antes) / 1000); antes = t
    vel += (alvoVel * (foco ? .12 : 1) - vel) * Math.min(1, dt * 4); energia += (alvoEnergia - energia) * Math.min(1, dt * 5); alvoEnergia *= Math.exp(-dt * 2.2)
    const passo = calmo ? 0 : dt * vel
    for (const c of [ctx.a, ctx.f]) { c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, 1536, 864); c.lineCap = 'round' }

    if (modo === 'laminas') for (const [r, h] of Object.values(ANEIS)) for (const [c, ini] of [[ctx.a, Math.PI], [ctx.f, 0]]) {   // trilhos finos
      c.beginPath(); for (let i = 0; i <= 40; i++) { const [x, y] = proj(r, ini + i / 40 * Math.PI, h - 23); i ? c.lineTo(x, y) : c.moveTo(x, y) }
      c.globalAlpha = 1; c.strokeStyle = `rgba(226,238,246,${.22 + energia * .3})`; c.lineWidth = .8; c.stroke()
    }
    ondas = ondas.filter((o) => (o.r += dt * 210) < 400)
    const naOnda = (r) => { let m = 0; for (const o of ondas) { const d = Math.abs(r - o.r); if (d < 40) m = Math.max(m, (1 - d / 40) * o.f) } return m }

    const ligadas = foco ? new Set([foco, ...foco.nota.liga, ...itens.filter((e) => e.nota.liga.includes(foco.nota.id)).map((e) => e.nota.id)]) : null
    itens = itens.filter((e) => !(e.morta && e.vida < .01))
    for (const e of itens) {
      e.ang += giro(e.raio) * passo
      e.vida += ((e.morta ? 0 : 1) - e.vida) * Math.min(1, dt * (e.nasc && t - e.nasc < 3000 ? 1.6 : 5))
      e.luz += (Math.max(e.alvo, e === foco || e === aberta ? 1 : 0) - e.luz) * Math.min(1, dt * 6)
      const [x, y, z, s] = proj(e.raio, e.ang, e.alt); e.x = x; e.y = y; e.z = z
      if (e.nasc && t - e.nasc < 3000) {   // a nota nova se solta da flor (ou sai da tela da máquina) e vai até o lugar dela
        const p = Math.min(1, (t - e.nasc) / 1700), q = 1 - (1 - p) ** 3; const [ox, oy] = modo === 'petalas' ? [985, 350] : [772, 275]; e.x = ox + (x - ox) * q; e.y = oy + (y - oy) * q - Math.sin(q * 3.14) * 60
      }
    }
    if (foco) for (const e of itens) if (e !== foco && ligadas.has(e.nota.id)) {
      ctx.f.globalAlpha = .5; ctx.f.strokeStyle = '#dff0ff'; ctx.f.lineWidth = .8; ctx.f.beginPath(); ctx.f.moveTo(foco.x, foco.y); ctx.f.quadraticCurveTo((foco.x + e.x) / 2, (foco.y + e.y) / 2 - 24, e.x, e.y); ctx.f.stroke()
    }
    for (const e of [...itens].sort((a, b) => a.z - b.z)) {
      const recente = e.nasc && t - e.nasc < 2600, c = e.z < 0 && !recente ? ctx.a : ctx.f
      if (e.alvo && e.luz > .05) {   // leitura: um feixe leva a nota até a lente da máquina
        const f = ctx.f, g = f.createLinearGradient(e.x, e.y, FOCO.x, FOCO.y), rgb = tipos[e.nota.tipo].cor.join(','); g.addColorStop(0, `rgba(${rgb},${.75 * e.luz})`); g.addColorStop(1, `rgba(${rgb},.08)`)
        const mx = (e.x + FOCO.x) / 2, my = (e.y + FOCO.y) / 2 - 34; f.globalAlpha = 1; f.strokeStyle = g; f.lineWidth = 1.1; f.beginPath(); f.moveTo(e.x, e.y); f.quadraticCurveTo(mx, my, FOCO.x, FOCO.y); f.stroke()
        for (let i = 0; i < 3; i++) { const p = calmo ? .5 : (t / 1100 + i / 3 + e.fase) % 1, u = 1 - p; f.globalAlpha = Math.sin(p * 3.14) * e.luz; const px = u * u * e.x + 2 * u * p * mx + p * p * FOCO.x, py = u * u * e.y + 2 * u * p * my + p * p * FOCO.y; f.drawImage(halo[e.nota.tipo], px - 5, py - 5, 10, 10) }
      }
      const arte = modo === 'petalas' ? flora[e.forma] : vidro[e.nota.tipo]; if (!arte) continue
      const m = naOnda(e.raio), lig = ligadas && !ligadas.has(e.nota.id) ? .35 : 1, s = 1 + e.z / 900, T = t / 1000
      const h = e.tam * s * (1 + e.luz * .45 + m * .15) * e.vida, w = h * arte.prop; e.h = h; e.w = w
      let giroZ, dobra = 1
      if (modo === 'petalas') {   // pétalas rodopiam; flores e botões só balançam
        const solta = e.nota.tipo === 'conversa', b = calmo ? 0 : T
        giroZ = solta ? e.gira + e.sent * b * .16 : Math.sin(e.gira) * .5 + Math.sin(b * .5 + e.fase) * .12
        if (solta) dobra = .45 + .55 * Math.abs(Math.cos(e.fase + b * .33)); if (e.luz > .01) dobra += (1 - dobra) * e.luz
      } else { giroZ = Math.sin(GIRO) * .5; dobra = Math.max(.16, Math.abs(Math.sin(e.ang))); dobra += (1 - dobra) * e.luz }
      const claro = Math.min(1, .72 + e.z / 560 + e.luz + m * .9 + energia * .3)
      if (e.luz > .02 || m > .02) { const R = h * 1.35; c.globalCompositeOperation = 'lighter'; c.globalAlpha = Math.min(1, e.luz * .85 + m * .5) * lig; c.drawImage(halo[e.nota.tipo], e.x - R, e.y - R, R * 2, R * 2); c.globalCompositeOperation = 'source-over' }
      c.save(); c.translate(e.x, e.y); c.rotate(giroZ); c.scale(dobra, 1)
      c.globalAlpha = Math.min(1, e.vida); c.drawImage(arte.sombra, -w / 2, -h / 2, w, h)
      c.globalAlpha = e.vida * lig * Math.max(0, claro); c.drawImage(arte.luz, -w / 2, -h / 2, w, h); c.restore()
    }
    ctx.a.globalAlpha = ctx.f.globalAlpha = 1
    requestAnimationFrame(quadro)
  }
  requestAnimationFrame(quadro)
  const achar = (id) => itens.find((e) => e.nota.id === id && !e.morta)
  return {
    definir, achar,
    desenho(m) { modo = m; foco = aberta = null; definir(lista) },
    nascer(nota) { const e = criar(nota, Math.random() * 10, 10, true); itens.push(e); if (!lista.includes(nota)) lista = [...lista, nota]; alvoEnergia = 1; return e },
    apagar(id) { const e = achar(id); if (e) { e.morta = true; lista = lista.filter((n) => n.id !== id); if (foco === e) foco = null; if (aberta === e) aberta = null } },
    ler(ids) { itens.forEach((e) => { e.alvo = ids.includes(e.nota.id) ? 1 : 0 }) },
    ritmo(v) { alvoVel = v },
    palavra(f = .6) { alvoEnergia = Math.min(1, alvoEnergia + f * .5); if (!calmo && (!ondas.length || ondas.at(-1).r > 175)) ondas.push({ r: 90, f }) },
    energia: () => energia,
    focar(id) { foco = id ? achar(id) || null : null; return foco },
    abrir(id) { aberta = id ? achar(id) || null : null },
    perto(x, y) { let m = null, d = 1; for (const e of itens) { const q = Math.hypot(e.x - x, e.y - y) / Math.max(13, e.h * .55); if (q < d && !e.morta && !(e.z < 0 && coberta(e.x, e.y))) { d = q; m = e } } return m },
  }
}
