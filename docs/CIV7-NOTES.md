# Notas sobre a engine do Civ VII (aprendidas testando)

Versão do jogo nos testes: 1.5.x, com DLCs (inclusive as maravilhas de montanha).

## Mod e carregamento
- O jogo lê os mods **só ao iniciar**. A cada nova versão: fechar o jogo, abrir e criar um jogo novo. Um save antigo mantém o mapa antigo.
- Textos que trocam nomes de coisas do jogo (por exemplo `LOC_FEATURE_*_NAME`) precisam carregar **depois** das DLCs (`<LoadOrder>5000</LoadOrder>` num ActionGroup próprio). Caso contrário a DLC tenta inserir o mesmo texto, dá `UNIQUE constraint failed: LocalizedText` e o jogo desativa **todos** os mods ("Content configuration validation failed").
- Um tamanho de mapa próprio = `Types` + `Maps` (data/maps.xml, escopo game) + `MapSizes` + `SupportedValuesByMap` (config.xml, escopo shell).
- `LakeSizeCutoff` define até que tamanho uma água interna conta como lago. No Paraná usamos 250, para as represas serem lagos (água doce, lótus).

## Rios navegáveis e elevação ⚠️
- Pintar rio navegável funciona: `TERRAIN_NAVIGABLE_RIVER` no terreno + `TerrainBuilder.setRiverInfo(x, y, direção, RiverTypes.RIVER_NAVIGABLE)`. O jogo confirma o tipo pelo `GameplayMap.getRiverType`.
- **Pintar elevação própria (`TerrainBuilder.setElevation`) estragou os rios em todas as tentativas:**
  - v1: água em 0 e terra com a altitude real → penhascos profundos ao longo dos rios.
  - v3: água no nível do vale → trechos de rio aparecem como leito seco e o jogo vê dezenas de "penhascos" entre hexes de água.
  - v4/v5: água em 0 e terra subindo devagar → ainda 87–91 "penhascos" entre hexes de água, mesmo **sem** `generateCliffsFromElevation`.
  - O jogo arredonda os valores em degraus (por exemplo 91 → 128) e altera a altitude de alguns hexes de rio.
- v7 (teste): pinta a elevação sem chamar `buildElevation` antes, com a água descendo de 3 em 3 m até a saída. Hipótese: os penhascos entre águas da v4–v6 vinham do `buildElevation`, não da nossa elevação. Confirmar pelas linhas `water ...` do log.
- v6: não enviamos elevação (`paintElevation: false`) e deixamos `TerrainBuilder.buildElevation()` do jogo calcular. O relevo aparece pelas colinas e montanhas.
- `TerrainBuilder.defineNamedRivers` não existe na 1.5 (o script chama só se existir).

## Penhascos
- `generateCliffsFromElevation()` cria penhascos onde há desnível, e eles bloqueiam a passagem, inclusive de barcos entre hexes de água. Por isso ficam desligados (`cliffs: false`).

## Maravilhas naturais
- Use `canHaveFeatureParam` + `setFeatureType({Feature, Direction, Elevation})` e confira depois com `getFeatureType`.
- Cataratas (Iguazu, Gullfoss) quase nunca aceitam posição fixa: precisam de colina tropical/tundra + rio + uma geometria de penhasco que o script não controla. Zhangjiajie e Grand Canyon entram depois que o terreno em volta é ajustado ("prepare"). O Grand Canyon não aceita rio vizinho.

## Outros
- Regiões: terra natal = `LANDMASS_REGION_WEST`, Distant Lands = `LANDMASS_REGION_EAST` (`TerrainBuilder.setLandmassRegionId`). Os recursos dependem disso desde a 1.3.
- Revelar o mapa: `WorldBuilder.MapPlots.setAllRevealed(playerId, true)` num UI script (veja `mods/revelar-mapa`).
- Logs: `%LOCALAPPDATA%\Firaxis Games\Sid Meier's Civilization VII\Logs` (`Scripting.log`, `Modding.log`, `Database.log`).


## Tela de escolha de mapa
- Categoria: coluna `MapCategoryType` em `Maps` (MAP_CATEGORY_STANDARD / REGIONAL / LEGACY / UNCATEGORIZED).
- Ícone: `core/ui-next/screens/create-game/create-game-setup-model.js` usa uma lista fixa nome → `blp:MapTypes_*.png`; mapa de mod fica com `blp:.png`. Contornado com `ui/map-icon.js` (UIScripts no escopo shell) + `ImportFiles` do PNG, servido em `fs://game/<mod-id>/icons/...`.
- A ponte de arquivos re-encoda PNGs (md5 muda, pixels iguais): conferir PNG por pixels, não por md5.
- A pasta do jogo e a de AppData aparecem montadas como `common--…` e `Firaxis Games--…` no shell do PC.

## Rios navegáveis e Terras Distantes
- Hex de rio navegável conta como **terra** (`isWater` = false) e recebia a região da terra ao redor. Na Antiguidade nenhuma unidade entra em hex de Terras Distantes (LANDMASS_REGION_EAST), então os rios de divisa viravam parede para barcos: o galley parava em (87,44)→(87,45) no Ribeira (`AStar_GC.csv`, checksum `ffffffff` = sem caminho).
- Correção: `stampRegions` dá região neutra (DEFAULT) a todo rio navegável, como lagos e mar. Log: `navigable river tiles by landmass region`.
- Para investigar movimento: `Logs/AStar_GC.csv` lista cada pedido de caminho (unidade, de, para); `ffffffff` no checksum = sem caminho.
- Região neutra (DEFAULT) em rio navegável NÃO serve: unidades terrestres deixam de atravessar o rio (visto no jogo, build 78bbf20). Regra final: rio navegável que encosta na terra natal é terra natal em todo o trecho contínuo; rio que nunca encosta fica Terras Distantes.

## Maravilhas naturais aleatórias
- O `addNaturalWonders` do jogo pôs Thera (vulcão-ilha no mar) no canal de 2 hexes da costura e fechou a passagem para barcos. Trocado por `placeRandomWonders`: nunca a menos de 2 hexes de água ou rio navegável, e a pelo menos 6 de outra maravilha.

## Nomes de cidades
- `CityInitialized` dispara também em cidade conquistada e ao carregar o save. Renomear só quando `city.originalOwner === city.owner` e o nome cru ainda é chave `LOC_` (nome padrão).
- `maps/<key>/city-restore.json`: reparo pontual de um jogo antigo ("x,y" → nome original), aplicado só a cidades conquistadas que ainda têm o nome que demos.

## Penalidades de expansão (dados do jogo)
- `TRAIT_MOD_NEGATIVE_INFLUENCE_RAZED_SETTLEMENTS` e `..._CONQUERED_SETTLEMENTS`: −2 influência/turno por assentamento arrasado ou conquistado, `ScaleByGameAge` (maior a cada era). Aparecem como "Other" no relatório de rendimentos.
- `TRAIT_MOD_PENALTY_OVER_SETTLEMENT_CAP_SETTLEMENTS`: −5 felicidade em cada assentamento por assentamento acima do limite.
- Remover de `TraitModifiers` (LoadOrder alto, depois dos módulos de era) só vale em jogo novo: o save guarda os modificadores já aplicados (testado no turno 301).
