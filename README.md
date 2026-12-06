# civ7-map-builder

Kit para criar mapas próprios do **Civilization VII (PC)**: gera um preview em PNG, empacota o mapa como mod e instala na pasta do jogo. Inclui um mapa do **Paraná** feito com dados geográficos reais: relevo, rios, represas, baías, biomas e cidades.

![Mapa do Paraná](docs/img/parana-map.png)

<sub>Mapa ilustrado gerado pelo próprio kit (`python -m civmap.render_pretty parana build/mapa.png atlas`). Versão com hexes no visual do Civ: [docs/img/parana-map-civ.png](docs/img/parana-map-civ.png) (estilo `civ`). O preview técnico, com hexes e legenda de terrenos, está em [docs/img/parana-preview.png](docs/img/parana-preview.png).</sub>

## Só quero jogar o mapa do Paraná

Não precisa de Python nem de nada além do jogo.

1. Baixe [`dist/joao-parana.zip`](dist/joao-parana.zip) (botão **Download raw file** na página do arquivo).
2. Feche o Civ VII.
3. Abra a pasta de mods: tecle `Win + R`, cole o caminho abaixo e dê Enter (crie a pasta `Mods` se não existir):
   ```
   %LOCALAPPDATA%\Firaxis Games\Sid Meier's Civilization VII\Mods
   ```
4. Extraia o zip ali dentro. Deve ficar `...\Mods\joao-parana\joao-parana.modinfo`.
5. Abra o jogo, vá em **Conteúdo adicional → Mods** e confira que **Paraná** está ativado.
6. **Criar jogo** → Era **Antiguidade** → mapa **Paraná** (categoria *Regional*). De 4 a 8 jogadores; o padrão é 6.

Para atualizar, apague a pasta `joao-parana` e repita os passos. Para desinstalar, só apague a pasta.
Testado no PC (Windows/Steam). Se o jogo acusar erro de configuração ao iniciar, desative outros mods de mapa e tente de novo.

**English:** download `dist/joao-parana.zip`, unzip it into `%LOCALAPPDATA%\Firaxis Games\Sid Meier's Civilization VII\Mods` (so you get `Mods\joao-parana\joao-parana.modinfo`), restart Civ VII, check the mod is enabled under *Additional Content → Mods*, then create an Antiquity game and pick the **Paraná** map (Regional). 4–8 players, 6 by default.

## Para desenvolver (Windows)

```bat
pip install -r requirements.txt
civmap list                      :: mapas disponíveis
civmap preview parana            :: build\parana-preview.png
civmap deploy parana             :: instala em %LOCALAPPDATA%\Firaxis Games\Sid Meier's Civilization VII\Mods
```

No jogo: **Conteúdo adicional → Mods**, ative o mapa. Depois crie um jogo (Antiguidade) e escolha o mapa e o tamanho.
O Civ só lê os mods ao iniciar, então **feche e abra o jogo** a cada nova versão.

## Comandos

| Comando | O que faz |
|---|---|
| `civmap new "Nome" [--distant]` | mapa procedural novo em `maps/<nome>/` |
| `civmap from-image "Nome" img.png` | mapa a partir de uma imagem |
| `civmap generate parana` | regera o Paraná a partir dos dados geográficos (precisa de `data/raw/`, veja [docs/DATA.md](docs/DATA.md)) |
| `civmap check <nome>` | valida: tamanho, passagens, espaço para cidades, navegação dos rios |
| `civmap preview <nome>` | gera o PNG técnico (hexes, terrenos, inícios) |
| `python -m civmap.render_pretty <nome> [saída.png] [atlas\|civ]` | gera o mapa ilustrado (relevo real sombreado, rios, cidades, maravilhas); precisa do ETOPO em `data/raw/` para o relevo fino |
| `civmap build <nome>` | gera o mod em `build/<mod-id>/` |
| `civmap deploy <nome>` | build e instalação no jogo |
| `civmap pack <nome>` | build em `.zip` para compartilhar (o do Paraná fica em `dist/`) |
| `civmap test [nome]` | roda o map script num motor simulado (precisa de Node 18+) |
| `civmap logs` | linhas `[civmap]` do log do jogo |
| `python -m pytest` | testes do lado Python |

Fora do Windows, use `python civmap.py …` no lugar de `civmap …`.

## Estrutura

```
civmap/              código (CLI em civmap.py)
  templates/         map script e script de nomes de cidade (JS que roda no jogo)
  geo/               geração a partir de dados reais (grade hexagonal, relevo, rios, Paraná)
  generators/        mapas procedurais e a partir de imagem
maps/<nome>/         cada mapa: terrain.txt, region.txt, features.txt, rivers.json, cities.json, map.json
mods/                mods auxiliares (revelar-mapa, para testes)
data/                dados geográficos públicos já recortados (data/raw/ fica fora do git)
tests/               pytest + motor simulado em Node (tests/js)
docs/                arquitetura, dados, notas sobre a engine do Civ VII, imagens
```

Mais detalhes:
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): como um mapa vira mod e o que o script faz no jogo
- [docs/FORMAT.md](docs/FORMAT.md): formato dos arquivos de mapa
- [docs/CIV7-NOTES.md](docs/CIV7-NOTES.md): o que aprendemos sobre a engine (rios, elevação, penhascos, textos)
- [docs/DATA.md](docs/DATA.md): fontes de dados e licenças
- [CHANGELOG.md](CHANGELOG.md)

## Mapa do Paraná

| | |
|---|---|
| Tamanho | 112 × 92 hexes (~7,3 km por hex), contínuo leste-oeste |
| Jogadores | 6 por padrão (4 começam no Paraná e 2 nas Distant Lands), de 4 a 8 |
| Distant Lands | só o oeste do rio Paraná (MS e Paraguai). SP, SC e Misiones são terra natal, livres desde o início. O Paraná tem ao menos 2 hexes de água em toda a extensão |
| Rios navegáveis | Paraná, Paranapanema, Iguaçu (desde a Serra do Mar), Ivaí, Tibagi, Piquiri, Cinzas, Itararé, Pirapó, Chopim, Ivinheima, Ribeira |
| Represas e baías | Itaipu, Porto Primavera, Capivara, Chavantes, as do Iguaçu; baías de Paranaguá, Guaratuba e Babitonga |
| Maravilhas | Cataratas do Iguaçu, Vila Velha, Cânion Guartelá, Pico Paraná, Floresta das Araucárias (com nomes reais) |
| Cidades | cidade que você funda recebe o nome da **maior** cidade real livre a até 4 hexes (população IBGE, piso de 15 mil; amplia a busca se não houver). Conquistadas mantêm o nome. 854 nomes |
| Ícone | ícone próprio na tela de escolha de mapa, categoria Regional |
