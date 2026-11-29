# Contexto do projeto

Leia isto antes de mexer no projeto, seja pessoa ou IA. Aqui estão o que é o projeto, por que ele é como é, de onde vêm os dados e em que pé está.

## O que é
Um kit para criar mapas próprios do Civilization VII no PC, feito para iterar com IA de código (Claude Code). O objetivo principal é um **mapa fiel e bom de jogar do estado do Paraná**, para partidas de 4 a 8 civilizações contra a IA (multiplayer não é prioridade).

Dono: João (Curitiba). Jogo: Civ VII 1.5.x no Windows, com DLCs.

## Decisões de projeto (e por quê)

### Ferramental
| Decisão | Motivo |
|---|---|
| Map script em **JS** (não `.Civ7Map`/WorldBuilder) | Mais simples de gerar, depurar (log por etapa) e versionar. O `.Civ7Map` (SQLite, usado pelo Civ7Map) é a alternativa se for preciso. |
| Mapas em **arquivos de texto** (um caractere por hex) | Editáveis à mão ou por IA, com diff legível no git. |
| Geradores do **jogo** para recursos, inícios e descobertas | O mapa joga como um oficial. Só pintamos o que é geográfico. |
| Não usar o civ7-modding-tools (mateicanavra) | Monorepo grande (Bun/Nx/TS), pesado demais. Serve como referência. |
| Referências de API | YnAMP (Gedemon) para as APIs atuais de mapa, e o export do Civ7Map (vimontgames/civ7tools) para rios pintados e elevação. |
| Motor simulado em Node | Pega erros de JS e confere grade, rios e inícios sem abrir o jogo. |
| Carimbo de build | Garante que o jogo carregou a versão certa (aparece no log). |

### Mapa do Paraná (escolhas do João)
| Tema | Decisão |
|---|---|
| Recorte | O Paraná no centro, com SP, SC, MS, Paraguai, Misiones e o Atlântico em volta. Sem moldura de montanhas: o entorno é terreno normal, um pouco mais pobre. |
| Tamanho | 112×92 hexes (~7,3 km/hex). 128×80 ficaria quase o dobro do Huge do jogo. |
| Continuidade | `wrapX`: saindo do Paraguai para oeste se chega ao Atlântico. Há uma faixa de praia na emenda. |
| Jogadores | 6 por padrão (4 no Paraná e 2 nas Distant Lands), de 4 a 8. Inícios aleatórios. |
| Distant Lands | Tudo fora do Paraná (atrás dos rios de fronteira). Risco conhecido: não fica separado por oceano. |
| Rios | Navegáveis de ponta a ponta: Paraná (2 hexes de largura), Paranapanema, Iguaçu (da Serra do Mar a Foz), Ivaí, Tibagi, Piquiri, Cinzas, Itararé, Pirapó, Chopim, Ivinheima, Ribeira. Os demais são rios menores, e riachos viram tiles úmidos. |
| Represas e lagos | Ampliadas para o jogo: Itaipu, Porto Primavera, Rosana, Taquaruçu, Capivara, Chavantes, Foz do Areia, Segredo, Salto Santiago, Salto Osório, Salto Caxias, Mauá. Com lótus. |
| Baías e ilhas | Paranaguá, Laranjeiras, Antonina, Guaratuba, Babitonga, Guaraqueçaba. Ilhas: Mel, Peças, Superagui, Cardoso, Comprida e São Francisco. |
| Relevo | Exagerado e fiel ao macrorrelevo: Serra do Mar e três planaltos descendo para oeste, escarpas como colinas e montanhas, sempre com passagens (11 estradas reais garantidas). |
| Biomas | Mata Atlântica e Serra do Mar como tropical com floresta densa. Planaltos como pradaria com araucárias. Campos Gerais abertos. Norte e noroeste como planície fértil. |
| Maravilhas | Lugares reais com maravilhas do jogo, renomeadas: Cataratas do Iguaçu (Iguazu), Vila Velha (Zhangjiajie), Guartelá (Grand Canyon), Pico Paraná (Machapuchare), Araucárias (Redwood). Mais algumas aleatórias até completar 8. |
| Recursos | Aleatórios do jogo, mais ~50 plausíveis por região (cavalos e lã nos Campos Gerais, café e algodão no norte, peixe no litoral, chá onde há erva-mate…). |
| Cidades | Toda cidade fundada recebe o nome do município real mais próximo, em ordem de população (854 nomes de PR, SP, SC, MS, Paraguai e Misiones). Experimental. |
| Penhascos | Queríamos nas escarpas, com passagens. Estão **desligados** porque quebravam os rios (veja CIV7-NOTES). |

## Fontes de dados
Detalhes e licenças em [DATA.md](DATA.md).
- **Relevo:** NOAA ETOPO 2022, 15″ (~450 m), tile `S15W060`.
- **Rios:** WWF HydroRIVERS v1.0 (América do Sul), com vazão e rede de afluentes.
- **Fronteiras e municípios:** malha do IBGE (via tbrugz/geodata-br).
- **Costa, países, estados, lagos e rios grandes:** Natural Earth 1:10m.
- **Feito à mão** (`civmap/geo/parana_features.py`): baías, represas, ilhas, passagens, maravilhas, polígonos de vegetação (Campos Gerais, cerrado, Parque do Iguaçu), regiões de recursos, ordem de importância das cidades e cidades do Paraguai e da Argentina.

## Estado atual (v6) e pendências
- [ ] Confirmar no jogo que os rios navegáveis ficam contínuos com a elevação do próprio jogo (v6).
- [ ] Se a v6 funcionar, tentar devolver o relevo de forma segura (por exemplo só colinas e montanhas, ou elevação sem mexer nos hexes de água).
- [ ] Cataratas do Iguaçu: às vezes não entram (cataratas exigem geometria de rio e penhasco).
- [ ] Renomeador de cidades: confirmar que funciona e persiste no save.
- [ ] Nomes de continentes por estado ou ilha: não achamos API. Investigar.
- [ ] Penhascos nas escarpas sem quebrar rios.
- [ ] GitHub: falta conectar a conta e criar o repositório.

## Como trabalhar
1. Edite o gerador (`civmap/geo/…`) ou os arquivos do mapa, depois rode `civmap generate parana` (ou edite `maps/parana/` direto).
2. Rode `civmap check parana`, `python -m pytest` e `civmap test`.
3. Rode `civmap preview parana` e veja o PNG.
4. Rode `civmap deploy parana`, feche e abra o Civ e crie um jogo novo.
5. Rode `civmap logs`: confira o carimbo de build e as linhas `navigation check` e `FAILED`.
