# Changelog



## 1.0 — 2026-11-29 (build e70fa08) — primeira versão jogável
- v8: Paraná como faixa larga de água contínua; último hex de cada rio aponta para a água onde deságua; junções rio↔represa alargadas; foz do Ribeira aberta para o mar.
- v9: ligações curtas entre represas viram água (Paranapanema e Iguaçu como cadeias contínuas).
- Ícone do mapa na tela de escolha (estilo dos mapas oficiais) e categoria Regional.
- Log do jogo: 0 penhascos entre águas, todos os rios navegáveis contínuos.
## v7 — 2026-11-29 (build a299366)
- Elevação reescrita do zero: cada hex de água fica 3 m acima do vizinho rumo à saída (mar, costura do wrap, borda do mapa). Lagos e represas são planos. Afluentes desembocam um degrau acima do rio principal. Verificado: nenhuma água presa, maior degrau entre águas 6 m, todos os rios navegáveis descem até a foz.
- Terra: altitude real, mas no máximo 90 m por hex acima da água e no mínimo 15 m acima dela nas margens.
- O script não roda mais `buildElevation` quando pinta a elevação (suspeita: era ele que deixava os 72–91 penhascos entre águas da v4–v6). Penhascos continuam desligados.
- Log novo `water <etapa>` mostra penhascos entre águas e se o jogo alterou a elevação em cada etapa.
## v6 (2026-11-29)
- O mapa não envia mais elevação própria. O jogo calcula a dele, porque a nossa quebrava os rios navegáveis (veja docs/CIV7-NOTES.md).
- Carimbo de build no log do jogo e em `BUILD.txt`.
- Diagnósticos no jogo: tipo de rio, elevação dos rios, continuidade da navegação.

## v5
- Penhascos desligados: estavam partindo os rios.

## v4
- Toda a água em elevação 0 e a terra subindo em degraus suaves (não resolveu).

## v3
- Superfície de água contínua e checagem de navegação no build e no jogo. O Iguaçu passa a começar na Serra do Mar. Regressão: rios secos.

## v2
- Sem moldura de montanhas: SP, SC, MS, Paraguai e Misiones ficam jogáveis. Mapa contínuo leste-oeste.
- 11 passagens na Serra do Mar e nas escarpas. Correção automática de penhascos.
- Maravilhas com alternativas e ajuste de terreno: Vila Velha e Guartelá passaram a entrar.

## v1.1
- Lótus nas represas, tiles úmidos onde há riachos, nomes de cidades do Paraguai e da Argentina.
- Correção: textos das maravilhas carregando depois das DLCs.

## v1
- Paraná com relevo ETOPO, rios HydroRIVERS, represas, baías, biomas, vegetação, maravilhas, recursos por região e nomes reais de cidades.

## v0
- Kit inicial: formato de mapa em texto, preview, build, deploy e motor simulado. Mapa de teste "Ilha Teste".
