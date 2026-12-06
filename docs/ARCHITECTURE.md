# Arquitetura

```
dados reais (data/)          maps/<nome>/ (texto)            build/<mod-id>/ (mod)              Civ VII
 relevo, rios, cidades  ──►  terrain/region/features  ──►   .modinfo, config.xml,      ──►  map script roda na
 civmap/geo/parana.py         rivers/cities/map.json          data/maps.xml, maps/*.js        criação do jogo
                                     │                        ui/city-names.js, text/
                                     └─► preview PNG (civmap/preview.py)
```

## Python (build)
- `project.py`: carrega, valida e salva um mapa.
- `build.py`: preenche `templates/map-script.js` com os dados do mapa e gera os XML do mod. Grava um carimbo de build (`BUILD.txt` e no log do jogo) para conferir qual versão carregou.
- `checks.py`: bolsões de terra sem passagem (corrigidos automaticamente), espaço para cidades.
- `elevation.py`: elevação jogável, passagens e o relatório de navegação dos rios.
- `geo/`: grade hexagonal georreferenciada (`grid.py`), relevo ETOPO (`relief.py`), rios HydroRIVERS (`rivers.py`) e o gerador do Paraná (`parana.py`). Os dados feitos à mão (baías, represas, passagens, maravilhas, recursos) ficam em `parana_features.py`.

## JavaScript (no jogo)
`templates/map-script.js` pinta terreno e biomas, depois chama os geradores do próprio jogo (`base-standard`) para recursos, inícios, descobertas e afins. Cada etapa roda em `step()`, que registra `[civmap] … ok` ou `[civmap] FAILED …` no `Scripting.log`, em vez de travar em silêncio. No fim, `checkNavigation()` verifica no jogo de verdade se os rios ficaram contínuos.

`templates/city-names.js` é um UI script que renomeia cidades recém-fundadas com o município real mais próximo.

## Testes
- `python -m pytest`: grade, contiguidade de rios, rede de água e o build do mod.
- `civmap test`: roda o map script gerado num motor simulado (`tests/js/run-mock.mjs`) com 4, 6 e 8 jogadores.

## Scripts de UI (rodam durante o jogo, não na geração)
- `ui/city-names.js`: renomeia cidades fundadas pelo jogador (comando `NAME_CITY`, o mesmo da caixa de nome). Regras em `TIERS`; ver CONTEXT.md.
- `ui/map-icon.js` (escopo shell): põe o ícone do mapa no cartão da tela de escolha.
