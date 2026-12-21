<h1 align="center">Magical Athlete BR</h1>

<h3 align="center">A corrida mágica e caótica, para jogar no navegador com os amigos ou contra a CPU</h3>

<p align="center">
  <a href="https://boscopk.github.io/MagicalAthleteBR/"><b>▶ Jogar online</b></a> |
  <a href="#como-jogar"><b>Como jogar</b></a> |
  <a href="#o-que-mudou-em-relação-ao-original"><b>O que mudou</b></a> |
  <a href="#arquitetura"><b>Arquitetura</b></a> |
  <a href="README.en.md"><b>English</b></a> |
  <a href="README.zh-CN.md"><b>简体中文</b></a>
</p>

<p align="center">
  <img alt="Jogadores" src="https://img.shields.io/badge/jogadores-2--6-E34A36">
  <img alt="React 18" src="https://img.shields.io/badge/React-18-149ECA?logo=react&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-servidor_autoritativo-009688?logo=fastapi&logoColor=white">
  <img alt="Idioma" src="https://img.shields.io/badge/idioma-pt--BR-2f9a4a">
</p>

> **Projeto de fã, não oficial e sem fins comerciais.** Não tem nenhuma relação com a CMYK nem com a
> Asmodee. *Magical Athlete*, os personagens, as ilustrações, as peças, os tabuleiros e os textos das
> cartas pertencem à [CMYK](https://www.cmyk.games/products/magical-athlete). Se você gostou, compre o
> jogo de tabuleiro.

## Sobre

Este repositório é um fork do [Magical Athlete Online](https://github.com/xeonliu/MagicalAthelete), de
**xeonliu**, que implementa no navegador o jogo de tabuleiro *Magical Athlete*, da CMYK, com
**multijogador em tempo real para 2 a 6 pessoas**. O fork corrige bugs, deixa os bots jogando no ritmo
das animações, adiciona o modo **Jogar contra CPU** e aproxima a mesa 3D do jogo físico: peças de
madeira grossas, dados coloridos para cada jogador e cartas no estilo das impressas. Tudo traduzido
para o português.

Cada partida tem draft em serpente (ou distribuição automática), escolha secreta dos corredores e
quatro corridas: duas no **Mild Mile** e duas no **Wild Wilds**. Dados, movimento, habilidades,
pontuação e fases rodam no servidor, então todo mundo vê a mesma corrida.

## Destaques

- **Partida completa:** draft aberto em serpente, escolha secreta, quatro corridas fixas e pontuação
  acumulada. O anfitrião pode ligar a distribuição automática e pular o draft.
- **Jogar contra CPU com um clique:** escolha de 1 a 5 bots e a partida começa sozinha.
- **Bots que pensam:** rolam os próprios dados, recrutam preferindo os corredores mais fortes e
  resolvem todas as habilidades interativas pelo mesmo motor de regras, no ritmo das animações.
- **36 corredores mágicos:** baseados no motor de regras `magsim`, cada um com a sua habilidade.
- **Salas multijogador em tempo real:** WebSocket com reconexão, restauração de identidade e
  proteção contra ações duplicadas.
- **Regras no servidor:** o navegador não decide valores de dado nem pula fases.
- **Mesa 3D:** tabuleiros Mild Mile e Wild Wilds, peças de madeira com espessura e dados com física.
- **Câmera que segue a ação:** foca o corredor que se move ou ativa habilidade, mostra o movimento
  casa a casa e anuncia habilidades, tropeços e chegadas. Dá para trocar para a visão geral a qualquer
  momento.

## Capturas de tela

<p align="center">
  <img src="docs/assets/pt-board.png" alt="Corrida no Wild Wilds com peças de madeira e dado amarelo" width="100%">
</p>

<p align="center"><sub>Corrida no Wild Wilds: peças de madeira com a lateral na cor da borda, o Huge Baby do tamanho de uma casa, o dado na cor de quem rola e os anéis na cor de cada jogador.</sub></p>

<p align="center">
  <img src="docs/assets/pt-board-close.png" alt="Close no Mild Mile com dado laranja de números roxos" width="100%">
</p>

<p align="center"><sub>Close no Mild Mile: o dado laranja tem números roxos, como os dados da caixa, e o anel fica no chão, em volta da peça.</sub></p>

<p align="center">
  <img src="docs/assets/pt-draft.png" alt="Draft com as cartas no estilo das cartas impressas" width="100%">
</p>

<p align="center"><sub>O draft: as cartas usam a arte original, com o poder em português na caixa de borda arco-íris, e cada jogador já aparece com a cor do seu dado.</sub></p>

## Como jogar

### Online, sem instalar nada

Abra **[boscopk.github.io/MagicalAthleteBR](https://boscopk.github.io/MagicalAthleteBR/)**, digite seu
nome e crie uma sala, ou clique em **Jogar contra CPU**. Para jogar com amigos, mande o link da sala
(termina em `#/room/ABCD`) ou só o código de 4 letras.

### No Windows, com um comando

Requisitos: [Node.js 20+](https://nodejs.org) e Python 3.12+. O script instala o resto.

```powershell
.\jogar.ps1
```

O navegador abre em `http://localhost:8080`. O script também mostra o endereço para os amigos da mesma
rede (por exemplo, `http://192.168.0.10:8080`). Na primeira vez, permita o acesso no Firewall do
Windows. Depois de mudar o código, rode `.\jogar.ps1 -Rebuild`.

- **Contra a CPU:** na tela inicial, escolha de 1 a 5 bots e clique em **Jogar contra CPU**. Desmarque
  a distribuição automática se quiser fazer o draft.
- **Com amigos:** clique em **Criar sala**, passe o código de 4 letras e, se quiser, complete as vagas
  com **Adicionar bot**.
- **Amigos fora da sua rede:** use uma VPN como o Tailscale (todos entram na mesma rede) ou um túnel
  HTTPS que aponte para a porta 8080. O servidor aceita conexões da própria página servida por ele.

### Uma partida, passo a passo

1. Entre com um nome e crie uma sala (ou clique em **Jogar contra CPU**).
2. Com 2 a 6 jogadores na sala, o anfitrião começa. Faltou gente? O anfitrião adiciona bots.
3. Cada um rola dois dados para definir a ordem do draft. Depois, o time é montado em serpente.
   Com a distribuição automática, cada jogador recebe 4 cartas ao acaso (8 na variante de dois
   corredores).
4. Em cada corrida, escolha em segredo o seu corredor e confirme. Depois, rola-se para ver quem começa.
5. Na sua vez, clique em **Rolar** ou arraste o dado para dentro do tabuleiro e solte. Quando aparecer
   uma escolha de habilidade, decida antes do fim da contagem.
6. Depois das quatro corridas, vence quem tiver mais pontos.

Durante a corrida, **Seguir / Visão geral** troca a câmera e **Corredores e poderes** mostra as cartas
da corrida. Partidas com 2 jogadores usam dois corredores por pessoa; com 3, o anfitrião pode escolher
essa variante antes de começar.

### Docker Compose

Na raiz do repositório:

```bash
docker compose up --build
```

Abra [http://localhost:8080](http://localhost:8080). Para testar o multijogador sozinho, entre na mesma
sala por uma janela anônima ou por outro aparelho.

### A partir do código-fonte

Precisa de Node.js 20+ e Python 3.12+. Recomenda-se o [uv](https://docs.astral.sh/uv/).

```bash
# Terminal 1: servidor do jogo
cd apps/server
uv sync --extra dev
uv run uvicorn magical_athlete.main:app --reload

# Terminal 2: site
cd apps/web
npm ci
npm run dev
```

Abra [http://localhost:5173/](http://localhost:5173/). O Vite encaminha `/api` e `/ws` para
`localhost:8000`. Para ver só o tabuleiro, sem servidor, abra a
[pré-visualização 3D](http://localhost:5173/race3d-preview.html): ela alterna entre os dois tabuleiros,
a visão 3D e a de cima, e mostra movimentos e close-ups de demonstração.

## O que mudou em relação ao original

**Bots e dados**
- O servidor fazia os bots jogarem a cada 1,1 s, mas o navegador leva vários segundos para animar cada
  jogada. Com 4 bots, a tela ficava cada vez mais atrasada e o cronômetro de 60 s do jogador corria
  enquanto ele ainda assistia a jogadas antigas. Agora o servidor estima o tempo de animação e espera:
  os bots jogam no ritmo da tela, e o seu cronômetro só começa quando a animação termina.
- Se uma ação de bot falhasse, o bot parava de jogar sem aviso. Agora a falha é registrada e a ação é
  tentada de novo.
- No recrutamento e na escalação, os bots escolhiam ao acaso. Agora preferem corredores com mais pontos
  médios nas simulações do `magsim`, sem deixar de variar.
- Novo modo **Jogar contra CPU**.

**Mesa 3D, dados e cartas**
- Cada corredor virou uma peça grossa de madeira, recortada pelo contorno do próprio desenho, com a
  lateral pintada na cor da borda, sem base e do tamanho de uma casa do tabuleiro, como no jogo físico.
  O Huge Baby ocupa uma casa inteira e é bem mais grosso. As peças ficam levemente viradas para a
  câmera, para a lateral aparecer.
- O anel que destaca a peça da vez fica no chão, em volta dela, e não atravessa mais o personagem.
- Cada jogador recebe por sorteio (o mesmo para todos na sala) um dos seis dados coloridos da caixa:
  amarelo, laranja, lilás, branco, rosa e azul-claro. O dado na mesa tem a cor de quem rola e números
  coloridos no lugar das bolinhas. A mesma cor aparece nos nomes, no placar e no anel da peça, que não
  troca mais de cor no meio da jogada.
- As cartas de draft e escolha usam a arte original de cada carta, com o poder numa caixa branca de
  borda arco-íris, como nas cartas impressas.

**Rede e instalação**
- O servidor recusava amigos que entravam pelo IP da rede. Agora aceita a página servida por ele mesmo.
- O `docker compose` não compilava: o Dockerfile usava `--mode local`, um nome que o Vite proíbe.
  Foi trocado por `--mode selfhost`.
- Havia um `vite.config.js` antigo que o Vite carregava no lugar do `vite.config.ts`. Ele foi removido.
- O servidor pode servir o site pronto (`MAGICAL_ATHLETE_STATIC_DIR`), então tudo roda numa porta só,
  e o script `jogar.ps1` faz a instalação e a compilação.

**Idioma**
- Tradução completa para **português (pt-BR)**, escolhida automaticamente em navegadores em português.
  Os nomes dos corredores ficam em inglês, como nas cartas.

## Arquitetura

```text
┌──────────────────────────────────────────────────────────────┐
│  apps/web · React + TypeScript                               │
│  telas de sala e cartas · React Three Fiber · Rapier · PixiJS│
└───────────────────────────┬──────────────────────────────────┘
                            │ JSON / WebSocket
┌───────────────────────────▼──────────────────────────────────┐
│  apps/server · FastAPI / Cloudflare Worker                   │
│  RoomManager · conexões, reconexão, transmissão, salas, bots │
├──────────────────────────────────────────────────────────────┤
│  GameEngine · transições de estado puras                     │
│  MagsimGameEngine · 36 corredores e as regras do jogo        │
└───────────────────────────┬──────────────────────────────────┘
                            │ snapshots em produção
┌───────────────────────────▼──────────────────────────────────┐
│  Cloudflare Durable Objects · ações em série, salas salvas   │
└──────────────────────────────────────────────────────────────┘
```

| Pasta | Função |
| --- | --- |
| [`apps/web`](apps/web) | Telas de sala, draft, escolha, corrida e resultado; dados e corrida em 3D |
| [`apps/server`](apps/server) | Recebe as ações dos jogadores, avança o estado em série e transmite os eventos |
| [`apps/server/src/magsim`](apps/server/src/magsim) | Motor de regras incluído e as habilidades dos 36 corredores |
| [`docs`](docs) | Regras, protocolo, plano da mesa 3D e referência do jogo original (em chinês) |
| [`infra/Caddyfile`](infra/Caddyfile) | Proxy reverso de mesma origem para rodar em contêiner |

### Regras

As partidas usam draft aberto em serpente e quatro rodadas de escolha secreta (ou distribuição
automática), com os tabuleiros fixos `Standard, Standard, WildWilds, WildWilds`. Com 2 jogadores,
valem as regras de dois corredores; com 3, o anfitrião escolhe entre a regra normal e a de dois
corredores.

O servidor resolve sozinho as habilidades de início de turno e depois espera uma escolha de habilidade
ou o dado (`WAITING_FOR_ROLL`). Só o jogador da vez pode rolar. Movimento principal, reações, efeitos
das casas e fim do turno são resolvidos em ordem pela máquina de estados. A corrida termina assim que o
segundo corredor cruza a chegada.

## Testes

```powershell
cd apps\server; uv run pytest                      # 170 testes
uv run python scripts\stress_bots.py --games 20    # partidas completas só com bots, 2 a 6 jogadores
cd ..\web; npm test                                # 130 testes
```

Também dá para rodar `make test` na raiz, onde houver `make`.

## Publicação

O jogo fica no ar sem depender do seu PC, em duas partes gratuitas:

- **Site:** no GitHub Pages, publicado pelo [deploy.yml](.github/workflows/deploy.yml) a cada envio
  para a `main`, em `https://<usuário>.github.io/<repositório>/`.
- **Servidor das salas:** num Cloudflare Worker com Durable Objects ([wrangler.toml](wrangler.toml),
  código em [worker.py](apps/server/src/worker.py)). Publicado a partir do seu PC, só quando o servidor
  muda.

### 1. Servidor na Cloudflare (uma vez)

Precisa de uma conta grátis na [Cloudflare](https://dash.cloudflare.com/sign-up), do
[uv](https://docs.astral.sh/uv/) e do Node 20 ou 22. Na pasta do projeto:

```powershell
npm install                     # instala o wrangler 4
uv sync
uv run pywrangler login         # abre o navegador para autorizar sua conta
uv run pywrangler deploy
```

No fim, o deploy mostra o endereço do servidor, algo como
`https://magical-athlete-api.<seu-subdominio>.workers.dev`. Abra `.../api/health` nele: deve
aparecer `{"status": "ok"}`.

O servidor só aceita salas criadas pelos sites listados em `ALLOWED_ORIGINS`, no
[worker.py](apps/server/src/worker.py). `https://boscopk.github.io` já está lá. Para outro endereço,
coloque-o na variável `ALLOWED_ORIGINS` do [wrangler.toml](wrangler.toml) e publique de novo.

Para testar o servidor no PC antes de publicar: `uv run pywrangler dev` (fica em
`http://localhost:8787`).

### 2. Site no GitHub Pages (uma vez)

No repositório do GitHub:

1. **Settings › Secrets and variables › Actions › Variables:** crie `CLOUDFLARE_API_ORIGIN` com o
   endereço do servidor do passo 1 (sem `/` no final).
2. **Settings › Pages › Source:** escolha `GitHub Actions`.
3. **Actions:** se aparecer o aviso de fork, ative os workflows. Depois rode o
   "Test and deploy GitHub Pages" (ou envie algo para a `main`).

O site fica em `https://<usuário>.github.io/<repositório>/`, e o link de uma sala fica como
`.../#/room/ABCD`.

### Limites do plano grátis

A Cloudflare tem limites diários de uso no plano gratuito, mais do que suficientes para partidas entre
amigos. Salas paradas por 24 horas são apagadas sozinhas. Os passos originais, em inglês, estão no
[README em inglês](README.en.md#deployment).

## Créditos

- **Implementação original:** [xeonliu/MagicalAthelete](https://github.com/xeonliu/MagicalAthelete).
- **Motor de regras:** modificado de [`pschonev/magsim`](https://github.com/pschonev/magsim), de Philipp
  Schoneville, sob licença MIT ([`magsim-LICENSE`](apps/server/THIRD_PARTY_LICENSES/magsim-LICENSE)).
- **Jogo, nome, regras e artes:** *Magical Athlete*, da [CMYK](https://www.cmyk.games/products/magical-athlete).
