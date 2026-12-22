# Jarvis

Um agente pessoal que roda no seu Mac, usa o **Claude Code como motor** e guarda o que aprende em **notas markdown**. Cada nota vira uma flor em volta de uma orquídea-máquina, e a cena acende quando ele lê, escreve ou responde.

![Print do Jarvis em uso, com notas fictícias](docs/tela.jpg)

*Print da minha versão pessoal, com notas fictícias. O código deste repositório traz [outra cena](#a-cena), desenhada em SVG.*

## Veja funcionando

![O Jarvis marca um dentista no calendário e pede permissão para criar uma pasta](docs/demo.gif)

*Gravação real, com notas fictícias, acelerada em 1,4×: um pedido vira nota e compromisso, e um comando no Mac espera a permissão.*

## O que ele faz

- **Conversa com memória:** guarda o que importa e resume cada conversa em uma nota.
- **Notas vivas:** pétalas soltas são conversas, flores são projetos e preferências, botões são skills. Há também um visual em lâminas de vidro.
- **Skills reais do Claude Code:** lembrar, pesquisar, planejar, escrever e controlar as luzes da cena.
- **Calendário:** toda nota com o campo `quando` aparece no dia certo, com repetição.
- **Permissão na tela:** antes de alterar arquivos ou rodar um comando que muda algo, mostra o comando inteiro e espera o clique.

## Como funciona

```
navegador  ──  servidor local (Python, sem dependências)  ──  Claude Code
app/web        app/servidor.py                                app/motor.py
                      │
               agente/notas/*.md  (app/notas.py)
```

1. A página envia a mensagem ao servidor, que só atende em `localhost`.
2. O servidor abre o Claude Code na pasta isolada `agente/`, com regras próprias, e conversa com ele em JSON, linha a linha.
3. Cada evento (texto, nota lida, pedido de permissão) volta na hora para a tela, que anima a cena.

## A cena

A minha versão usa uma imagem gerada por IA a partir de uma referência visual de terceiros, por isso o arquivo não está aqui. Quem baixa o projeto recebe uma cena própria, desenhada em código por `arte/gerar_cena.py`, com o mesmo comportamento:

![A cena em SVG incluída no repositório](docs/tela-svg.jpg)

## Decisões

| Decisão | Motivo |
|---|---|
| Notas em markdown, sem banco de dados | Dá para ler, editar e copiar sem o app |
| Claude Code em vez da API direta | Já traz ferramentas, skills e permissões, e usa o login de quem roda |
| Uma conversa por dia, com resumo | O histórico não cresce sem fim nem gasta o limite à toa |
| Visual nascido da cena | A primeira versão usava estrelas em órbita e foi descartada: não combinava com o resto |

## Segurança

Um agente que lê o computador precisa de freios:

- Só escreve sem perguntar nas próprias notas. Sem resposta em 10 minutos, um pedido vale como "não".
- Os locais comuns de senhas e chaves são bloqueados nas ferramentas **e** pelo sandbox do macOS. A segunda camada nasceu de um teste: `cat .env` era barrado, mas um script Python aprovado conseguia ler o mesmo arquivo.
- Outros sites abertos no navegador não conseguem falar com o servidor, que confere a origem de cada pedido.
- Endereços que não vieram de uma busca nem do usuário pedem permissão, para uma página maliciosa não levar dados embora.

**Limites:** uma senha escrita em um arquivo comum não é reconhecida, e o que o agente lê é enviado ao Claude para gerar a resposta. É um projeto pessoal, sem auditoria de segurança.

## Como rodar

Precisa de macOS, Python 3.9 ou mais novo e do [Claude Code](https://code.claude.com/docs) instalado e com login feito.

```bash
cp config.example.json config.json   # ponha o seu nome
python3 app/servidor.py
```

Abra http://localhost:8740/. No Finder, também dá para usar dois cliques em `Abrir Jarvis.command`. O uso consome o limite da sua conta do Claude.

Os testes não chamam a IA:

```bash
python3 -m unittest discover testes
```

## Como foi feito

Desenvolvi este projeto com assistência de IA. Defini o produto, a experiência, os requisitos e as prioridades, avaliei os protótipos e decidi o que mudar. O código foi escrito pelo Claude Code sob essa direção.

O processo foi por etapas: entrevista de requisitos, protótipo visual, motor, e depois skills, calendário e permissões, com avaliação entre elas.

## Próximos passos

- Entrevista inicial para o agente conhecer quem o usa
- Lembretes na hora do compromisso
- E-mail e voz

## Licença

[MIT](LICENSE) para o código e a cena em SVG. A imagem de fundo que aparece no print e na gravação da versão pessoal não faz parte da licença.
