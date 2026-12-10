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
| Continuidade | `wrapX`. Na emenda há um canal de mar de 2 hexes (para o Paraguai, Distant Lands, não encostar por terra em SP); navios atravessam. |
| Jogadores | 6 por padrão, de 4 a 8. Inícios aleatórios: os da terra natal só **dentro do Paraná** (região `H`), os outros 2 a oeste do rio Paraná. |
| Distant Lands | Só o que fica a oeste do rio Paraná (MS e Paraguai). SP, SC e Misiones são terra natal sem inícios (região `h`). O Paraná é água aberta com ≥2 hexes em toda a extensão, para as duas regiões nunca se tocarem por terra (o build falha se tocarem). Rios navegáveis que encostam na terra natal são terra natal em todo o trecho. |
| Rios | Navegáveis de ponta a ponta: Paraná (2 hexes de largura), Paranapanema, Iguaçu (da Serra do Mar a Foz), Ivaí, Tibagi, Piquiri, Cinzas, Itararé, Pirapó, Chopim, Ivinheima, Ribeira. Os demais são rios menores, e riachos viram tiles úmidos. |
| Represas e lagos | Ampliadas para o jogo: Itaipu, Porto Primavera, Rosana, Taquaruçu, Capivara, Chavantes, Foz do Areia, Segredo, Salto Santiago, Salto Osório, Salto Caxias, Mauá. Com lótus. |
| Baías e ilhas | Paranaguá, Laranjeiras, Antonina, Guaratuba, Babitonga, Guaraqueçaba. Ilhas: Mel, Peças, Superagui, Cardoso, Comprida e São Francisco. |
| Relevo | Exagerado e fiel ao macrorrelevo: Serra do Mar e três planaltos descendo para oeste, escarpas como colinas e montanhas, sempre com passagens (11 estradas reais garantidas). |
| Biomas | Mata Atlântica e Serra do Mar como tropical com floresta densa. Planaltos como pradaria com araucárias. Campos Gerais abertos. Norte e noroeste como planície fértil. |
| Maravilhas | Lugares reais com maravilhas do jogo, renomeadas: Cataratas do Iguaçu (Iguazu), Vila Velha (Zhangjiajie), Guartelá (Grand Canyon), Pico Paraná (Machapuchare), Araucárias (Redwood). Mais algumas aleatórias, sempre longe de água (a ≥2 hexes de mar, lago ou rio navegável). |
| Recursos | Aleatórios do jogo, mais ~50 plausíveis por região (cavalos e lã nos Campos Gerais, café e algodão no norte, peixe no litoral, chá onde há erva-mate…). |
| Cidades | Cidade fundada por você recebe o nome da maior cidade real livre: ≥15 mil hab. a até 4 hexes; senão ≥15 mil a até 7; senão qualquer tamanho a até 4, 7, 12. Só nomes do mesmo lado da divisa. Conquistadas e nomes já definidos não mudam. IA não pode ser renomeada (o jogo só deixa o dono). 854 nomes de PR, SP, SC, MS, Paraguai e Misiones. |
| Regras opcionais | `map.json` → `rules`: sem penalidade de influência por arrasar ou conquistar, e sem a penalidade de felicidade por passar do limite de assentamentos (−5 em cada assentamento por excedente). Removem os modificadores dos traços de civilização; valem só para jogos novos. Pedido do João para jogar conquistando depois de desligar as vitórias. |
| Ícone | Ícone no estilo dos mapas oficiais na tela de escolha (script de UI, o jogo não tem campo de ícone para mod) e categoria Regional. |
| Penhascos | Queríamos nas escarpas, com passagens. Estão **desligados** porque quebravam os rios (veja CIV7-NOTES). |

## Fontes de dados
Detalhes e licenças em [DATA.md](DATA.md).
- **Relevo:** NOAA ETOPO 2022, 15″ (~450 m), tile `S15W060`.
- **Rios:** WWF HydroRIVERS v1.0 (América do Sul), com vazão e rede de afluentes.
- **Fronteiras e municípios:** malha do IBGE (via tbrugz/geodata-br).
- **Costa, países, estados, lagos e rios grandes:** Natural Earth 1:10m.
- **Feito à mão** (`civmap/geo/parana_features.py`): baías, represas, ilhas, passagens, maravilhas, polígonos de vegetação (Campos Gerais, cerrado, Parque do Iguaçu), regiões de recursos, ordem de importância das cidades e cidades do Paraguai e da Argentina.

## Estado atual (dez/2026) e pendências
Jogável: uma partida inteira (turno 237, Era Moderna) jogada com a build de 30/11.
- [ ] Confirmar no jogo a nova regra de nomes (maior cidade no raio de 4) e a restauração dos nomes das cidades conquistadas (`maps/parana/city-restore.json`).
- [ ] Recursos bônus: poucos no interior (o jogo põe a maioria na costa). Opção: garantir alguns por região na lista fixa.
- [ ] Cataratas do Iguaçu: às vezes não entram (exigem geometria de rio e penhasco).
- [ ] Nomes de continentes por estado ou ilha: não achamos API.
- [ ] Penhascos nas escarpas sem quebrar rios.

## Como trabalhar
1. Edite o gerador (`civmap/geo/…`) ou os arquivos do mapa, depois rode `civmap generate parana` (ou edite `maps/parana/` direto).
2. Rode `civmap check parana`, `python -m pytest` e `civmap test`.
3. Rode `civmap preview parana` e veja o PNG.
4. Rode `civmap deploy parana`, feche e abra o Civ e crie um jogo novo.
5. Rode `civmap logs`: confira o carimbo de build e as linhas `navigation check` e `FAILED`.
