"""Desenha a cena do Jarvis em SVG: sala, luz, orquídea-máquina e as peças que viram notas.

Arte original, feita só de formas geométricas. Para mudar: edite e rode `python3 arte/gerar_cena.py`.
Coordenadas no palco de 1536 × 864, o mesmo do CSS. A tela da máquina fica em (731, 213), 84 × 118.
"""
import math, random
from pathlib import Path

SAIDA = Path(__file__).resolve().parent.parent / 'app' / 'web' / 'assets'
random.seed(7)

DEFS = '''<defs>
<radialGradient id="pet" cx="50%" cy="85%" r="95%"><stop offset="0" stop-color="#e9dfe6"/><stop offset=".45" stop-color="#f7f8fa"/><stop offset="1" stop-color="#c9d3db"/></radialGradient>
<radialGradient id="sep" cx="50%" cy="80%" r="95%"><stop offset="0" stop-color="#d8d3cf"/><stop offset="1" stop-color="#a9adb0"/></radialGradient>
<linearGradient id="lab" x2="0" y2="1"><stop offset="0" stop-color="#ffb23e"/><stop offset=".55" stop-color="#e8502a"/><stop offset="1" stop-color="#a5121f"/></linearGradient>
<linearGradient id="bot" x2="1" y2="1"><stop offset="0" stop-color="#d9606c"/><stop offset="1" stop-color="#6e1220"/></linearGradient>
<linearGradient id="fol" x2="1" y2="1"><stop offset="0" stop-color="#6f8f5c"/><stop offset=".5" stop-color="#36522f"/><stop offset="1" stop-color="#1b2a1b"/></linearGradient>
<linearGradient id="aco" x2="1"><stop offset="0" stop-color="#20262b"/><stop offset=".3" stop-color="#9aa6af"/><stop offset=".45" stop-color="#4b555d"/><stop offset="1" stop-color="#171b1f"/></linearGradient>
<linearGradient id="acov" x2="0" y2="1"><stop offset="0" stop-color="#8d99a2"/><stop offset=".4" stop-color="#3a434a"/><stop offset="1" stop-color="#15191c"/></linearGradient>
<linearGradient id="vid" x2="1"><stop offset="0" stop-color="#dfeaf1" stop-opacity=".34"/><stop offset=".25" stop-color="#dfeaf1" stop-opacity=".06"/><stop offset=".8" stop-color="#dfeaf1" stop-opacity=".05"/><stop offset="1" stop-color="#dfeaf1" stop-opacity=".3"/></linearGradient>
<linearGradient id="par" x2="0" y2="1"><stop offset="0" stop-color="#3a434b"/><stop offset="1" stop-color="#20262b"/></linearGradient>
<linearGradient id="mes" x2="0" y2="1"><stop offset="0" stop-color="#5b666f"/><stop offset=".25" stop-color="#363f46"/><stop offset="1" stop-color="#14181b"/></linearGradient>
<filter id="b6" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="b28" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="28"/></filter>
</defs>'''


def salvar(nome, corpo, w=1536, h=864, caixa=None):
    (SAIDA / nome).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{caixa or f"0 0 {w} {h}"}">{DEFS}{corpo}</svg>\n', encoding='utf-8')


def veios(n, largura, altura, cor='#8d8fa3'):
    return ''.join(f'<path d="M0 0Q{largura * (i / n) * .55:.1f} {-altura * .45:.1f} {largura * (i / n):.1f} {-altura * (.92 - .25 * abs(i / n)):.1f}" fill="none" stroke="{cor}" stroke-width=".5" opacity=".4"/>' for i in range(-n, n + 1))


SEPALA = 'M0 0C-17 -14 -17 -42 0 -56C17 -42 17 -14 0 0Z'
LARGA = 'M0 0C-30 -8 -46 -34 -30 -56C-14 -70 18 -70 32 -54C46 -34 28 -8 0 0Z'


def petala(): return f'<path d="{LARGA}" fill="url(#pet)" stroke="#eef3f6" stroke-width=".7"/>{veios(5, 34, 62)}'


def flor(x, y, e=1, giro=0, achata=1):
    s = f'<g transform="translate({x} {y}) rotate({giro}) scale({e * achata} {e})">'
    for a in (0, 132, 228): s += f'<g transform="rotate({a})"><path d="{SEPALA}" fill="url(#sep)" stroke="#e3e6e8" stroke-width=".6"/>{veios(2, 9, 52)}</g>'
    for a in (-76, 76): s += f'<g transform="rotate({a})">{petala()}</g>'
    s += '<path d="M-13 2C-17 -8 -6 -13 0 -7C6 -13 17 -8 13 2C15 12 7 20 0 26C-7 20 -15 12 -13 2Z" fill="url(#lab)"/>'
    s += '<path d="M-5 -6C-5 -13 5 -13 5 -6C5 0 -5 0 -5 -6Z" fill="#fff6ea"/><path d="M0 4V18M-5 5L-7 13M5 5L7 13" stroke="#7d0d18" stroke-width="1" fill="none" opacity=".7"/></g>'
    return s


def botao(x, y, e=1, giro=0):
    return f'<g transform="translate({x} {y}) rotate({giro}) scale({e})"><path d="M0 -15C10 -9 12 8 0 17C-12 8 -10 -9 0 -15Z" fill="url(#bot)"/><path d="M0 -14C3 -4 3 8 0 16M-4 -10C-7 -2 -6 6 -2 13" stroke="#f0a3aa" stroke-width=".7" fill="none" opacity=".6"/><path d="M0 -15V-21" stroke="#5d7a4b" stroke-width="2.4"/></g>'


def folha(d, nervo): return f'<path d="{d}" fill="url(#fol)" stroke="#89a478" stroke-width=".7"/><path d="{nervo}" fill="none" stroke="#a9c096" stroke-width=".9" opacity=".55"/>'


def ret(x, y, w, h, f, r=0, extra=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" {extra}/>'


# a sala
s = ret(0, 0, 1536, 690, 'url(#par)')
for x, w, f in ((0, 104, '#1a1f23'), (104, 6, '#0d1012'), (190, 230, '#2b333a'), (420, 10, '#0f1315'), (1080, 10, '#0f1315'), (1160, 200, '#2b333a'), (1430, 106, '#1a1f23')): s += ret(x, 0, w, 690, f, extra='opacity=".75"')
for x in (512, 960, 1294): s += ret(x, 0, 14, 690, '#dcebf5', extra='opacity=".28" filter="url(#b6)"') + ret(x + 5, 0, 3, 690, '#eef7fd', extra='opacity=".6"')
circ = '<circle cx="768" cy="352" r="{}" fill="none" stroke="{}" stroke-width="{}" opacity="{}" {}/>'
s += circ.format(236, '#cfe3f0', 34, .34, 'filter="url(#b28)"') + circ.format(236, '#e6f3fb', 13, .75, 'filter="url(#b6)"') + circ.format(236, '#fbfeff', 5, .95, '')
s += ret(0, 684, 1536, 180, 'url(#mes)') + ret(0, 684, 1536, 1.5, '#a9b7c1', extra='opacity=".7"')
for _ in range(70): s += ret(round(random.uniform(0, 1500)), round(random.uniform(692, 860)), round(random.uniform(40, 240)), .8, '#cfdde6', extra=f'opacity="{random.uniform(.03, .11):.2f}"')
s += '<ellipse cx="768" cy="752" rx="230" ry="20" fill="#0a0c0e" opacity=".75" filter="url(#b6)"/>'
salvar('cena.svg', s)

salvar('luz.svg', circ.format(236, '#cfe8f8', 60, .8, 'filter="url(#b28)"') + circ.format(236, '#f4fbff', 16, 1, 'filter="url(#b6)"'))
salvar('reflexo.svg', '<ellipse cx="768" cy="742" rx="300" ry="34" fill="#cfe6f5" opacity=".55" filter="url(#b28)"/><ellipse cx="768" cy="712" rx="210" ry="7" fill="#f2faff" opacity=".7" filter="url(#b6)"/>')

# a orquídea-máquina
p = folha('M752 640C700 560 590 510 470 548C570 556 650 610 738 660Z', 'M746 648C690 580 590 535 482 548')
p += folha('M786 640C850 566 950 560 1040 634C950 604 866 622 800 664Z', 'M792 648C860 590 950 580 1030 628')
p += folha('M758 648C716 610 676 602 610 628C672 630 712 652 750 676Z', 'M752 660C712 624 676 614 622 627') + folha('M782 646C812 588 856 556 902 552C868 588 836 622 798 668Z', 'M788 656C820 604 856 572 896 555')
for d in ('M752 650C700 520 716 420 650 330C634 306 624 296 624 290', 'M716 452C660 400 560 420 512 372', 'M786 650C850 540 830 440 900 386C936 360 962 356 984 352', 'M866 420C930 420 966 432 1004 452'):
    p += f'<path d="{d}" fill="none" stroke="#263a22" stroke-width="7" stroke-linecap="round"/><path d="{d}" fill="none" stroke="#7c9a68" stroke-width="2.2" stroke-linecap="round"/>'
p += ret(762, 340, 12, 330, 'url(#aco)') + ''.join(ret(756, y, 24, 9, 'url(#aco)', 2) for y in (420, 500, 580))
for d in ('M780 384C826 420 800 500 776 560', 'M756 388C716 420 742 520 760 590'): p += f'<path d="{d}" fill="none" stroke="#7e1420" stroke-width="3"/><path d="{d}" fill="none" stroke="#e77d86" stroke-width=".8" opacity=".7"/>'
# cabeça: tela arredondada com aletas de resfriamento e antena
p += ''.join(ret(x, y, 18, 5, 'url(#acov)', 2) for x in (703, 825) for y in range(224, 322, 11))
p += ret(717, 196, 112, 148, 'url(#acov)', 24, 'stroke="#a9b6bf" stroke-width="1.2"') + ret(726, 207, 94, 128, '#07090b', 15, 'stroke="#3d474f" stroke-width="2"')
p += '<path d="M734 214H790L744 326H734Z" fill="#fff" opacity=".04"/>' + ''.join(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#1a1f23" stroke="#93a0a9" stroke-width=".8"/>' for x in (725, 821) for y in (203, 338))
p += ret(770, 160, 5, 36, 'url(#aco)') + '<circle cx="772.5" cy="156" r="6" fill="url(#acov)" stroke="#a9b6bf"/><circle cx="772.5" cy="156" r="2.4" fill="#ff4b57"/>' + ret(738, 178, 70, 4, 'url(#aco)', 2)
# lente: é para onde vão as notas lidas
p += ret(748, 344, 48, 14, 'url(#aco)', 3) + '<circle cx="772" cy="374" r="25" fill="url(#acov)" stroke="#a9b6bf" stroke-width="1.2"/><circle cx="772" cy="374" r="17" fill="#0a0d0f" stroke="#5f6b74" stroke-width="2"/><circle cx="772" cy="374" r="9" fill="#5c0e18"/><circle cx="772" cy="374" r="4" fill="#ff5a65"/><path d="M760 366A15 15 0 0 1 773 359" stroke="#fff" stroke-width="1.6" fill="none" opacity=".7"/>'
# vaso de vidro e base
p += '<path d="M700 640L712 742H832L844 640Z" fill="#12171a" opacity=".55"/>'
for _ in range(120): p += f'<ellipse cx="{random.uniform(716, 828):.0f}" cy="{random.uniform(676, 734):.0f}" rx="{random.uniform(4, 9):.1f}" ry="{random.uniform(3, 6):.1f}" fill="{random.choice(("#3b2f28", "#54443a", "#2a221d", "#6a584b"))}" transform="rotate({random.uniform(-9, 9):.1f} 772 700)"/>'
p += '<path d="M700 640L712 742H832L844 640Z" fill="url(#vid)" stroke="#dcebf5" stroke-opacity=".55" stroke-width="1.3"/><ellipse cx="772" cy="640" rx="72" ry="7" fill="none" stroke="#eaf4fa" stroke-opacity=".7" stroke-width="1.4"/>'
p += '<path d="M676 742H868L886 774H658Z" fill="url(#acov)" stroke="#a9b6bf" stroke-width="1"/>' + ret(658, 774, 228, 8, '#0c0f11', 2) + '<circle cx="772" cy="758" r="3.4" fill="#ff4b57"/>'
p += flor(512, 366, .95, -14, .92) + flor(624, 290, 1.12, 6) + flor(586, 412, .62, -30, .8) + flor(986, 350, 1.16, -5) + flor(898, 392, .6, 22, .8)
p += botao(1008, 470, .95, -24) + botao(690, 372, .7, 30) + botao(846, 446, .65, -14)
salvar('planta.svg', p)

# as notas
salvar('nota-flor.svg', flor(75, 68, 1), 286, 246, '0 0 150 129')
salvar('nota-flor2.svg', flor(75, 68, 1, 14, .82), 286, 246, '0 0 150 129')
salvar('nota-botao.svg', botao(18, 25, 1), 72, 92, '0 0 36 46')
salvar('nota-petala.svg', f'<g transform="translate(44 72)">{petala()}</g>', 176, 152, '0 0 88 76')
salvar('nota-petala2.svg', f'<g transform="translate(44 72) scale(-.86 1) rotate(8)">{petala()}</g>', 176, 152, '0 0 88 76')
print('cena pronta em', SAIDA)
