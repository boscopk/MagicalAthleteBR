# Magical Athlete BR — versão para jogar com os amigos

Fork ([boscopk/MagicalAthleteBR](https://github.com/boscopk/MagicalAthleteBR)) do
[Magical Athlete Online](https://github.com/xeonliu/MagicalAthelete), de **xeonliu**, que implementa no
navegador o jogo de tabuleiro *Magical Athlete*, da [CMYK](https://www.cmyk.games/products/magical-athlete).
O motor de regras incluído (`magsim`, de Philipp Schoneville) tem licença MIT, em
[apps/server/THIRD_PARTY_LICENSES](apps/server/THIRD_PARTY_LICENSES/magsim-LICENSE).

> **Projeto de fã, não oficial e sem fins comerciais.** Não tem nenhuma relação com a CMYK nem com a
> Asmodee. *Magical Athlete*, os personagens, as ilustrações, as peças, os tabuleiros e os textos das
> cartas pertencem à CMYK. Todo o crédito pelo jogo, pelas artes e pela implementação original é dos
> respectivos autores. Se você gostou, compre o jogo de tabuleiro.

## Como jogar

Requisitos: [Node.js 20+](https://nodejs.org) e Python 3.12+ (o script instala o resto).

```powershell
.\jogar.ps1
```

O navegador abre em `http://localhost:8080`. O script também mostra o endereço para os amigos da
mesma rede (ex.: `http://192.168.0.10:8080`). Na primeira vez, permita o acesso no Firewall do Windows.
Depois de mudar o código, rode `.\jogar.ps1 -Rebuild`.

- **Contra a CPU:** na tela inicial, escolha de 1 a 5 bots e clique em **Jogar contra CPU**. A sala é
  criada e a partida começa sozinha.
- **Com amigos:** clique em **Criar sala**, passe o código de 4 letras e, se quiser, complete as vagas
  com **Adicionar bot**.
- **Amigos fora da sua rede:** use uma VPN como o Tailscale (todos entram na mesma rede) ou um túnel
  HTTPS que aponte para a porta 8080. O servidor aceita conexões da própria página servida por ele.

## O que mudou em relação ao original

**Bots e dados**
- O servidor fazia os bots jogarem a cada 1,1 s, mas o cliente leva vários segundos para animar cada
  jogada (dado, movimento casa a casa, habilidades). Com 4 bots, a tela ficava cada vez mais atrasada e
  o cronômetro de 60 s do jogador humano corria enquanto ele ainda assistia a jogadas antigas. Agora o
  servidor estima o tempo de animação e espera por ele: os bots jogam no ritmo da tela, e o seu
  cronômetro só começa quando a animação termina.
- Se uma ação de bot falhasse, o bot parava de jogar sem aviso. Agora a falha é registrada e a ação é
  tentada de novo.
- No recrutamento e na escalação, os bots escolhiam ao acaso. Agora preferem corredores com mais pontos
  médios nas simulações do `magsim`, sem deixar de variar.
- Novo modo **Jogar contra CPU** com um clique.

**Peças (standees)**
- Todas as peças eram esticadas para o mesmo retângulo, deformando os personagens. Os recortes
  originais estão numa escala comum (personagem padrão com cerca de 239 px de altura; Legs mais alto,
  Huge Baby largo e baixo). Agora cada peça mantém a proporção do próprio recorte, como os standees
  do jogo físico, tanto na mesa 3D quanto na pista 2D.

**Jogar em rede e instalação**
- O servidor só aceitava conexões de `localhost`, então amigos entrando pelo IP da rede eram
  recusados. Agora ele aceita também a página servida por ele mesmo.
- O `docker compose` não compilava: o Dockerfile usava `--mode local`, um nome que o Vite proíbe. Foi
  trocado por `--mode selfhost`.
- Havia um `vite.config.js` compilado e desatualizado que o Vite carregava no lugar do
  `vite.config.ts`. Ele foi removido e o `.ts` ficou como única configuração.
- O servidor pode servir o site pronto (`MAGICAL_ATHLETE_STATIC_DIR`), então tudo roda numa porta só.

**Idioma**
- Tradução completa para **português (pt-BR)**, escolhida automaticamente em navegadores em
  português. Os nomes dos corredores ficam em inglês, como nas cartas.

**Mesa 3D, dados e cartas**
- Cada corredor virou uma peça grossa de madeira, recortada pelo contorno do próprio desenho, com a
  lateral pintada na cor da borda, sem base colorida e do tamanho de uma casa do tabuleiro, como no
  jogo físico. O Huge Baby ocupa uma casa inteira e é bem mais grosso. As peças ficam levemente viradas
  para a câmera, para a lateral aparecer.
- O anel que destaca a peça da vez fica no chão, em volta dela, e não atravessa mais o personagem.
- Cada jogador recebe por sorteio (o mesmo para todos na sala) um dos seis dados coloridos da caixa:
  amarelo, laranja, lilás, branco, rosa e azul-claro. O dado na mesa tem a cor de quem rola e números
  coloridos no lugar das bolinhas. A mesma cor aparece nos nomes, no placar e no anel da peça, que não
  troca mais de cor no meio da jogada.
- As cartas de draft e escolha usam a arte original de cada carta, com o poder numa caixa branca de
  borda arco-íris, como nas cartas impressas.

## Testes

```powershell
cd apps\server; uv run pytest                      # 170 testes
uv run python scripts\stress_bots.py --games 20    # partidas completas só com bots, 2 a 6 jogadores
cd ..\web; npm test                                # 130 testes
```
