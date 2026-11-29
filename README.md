# civ7-map-builder

Kit pequeno para criar mapas próprios do **Civilization VII (PC)**. Ele gera uma prévia em PNG e instala o mapa como mod na pasta do jogo.

```
maps/<nome>/terrain.txt  ──►  preview (PNG)
        │
        └──►  build  ──►  build/<mod-id>/  ──►  deploy  ──►  %LOCALAPPDATA%\Firaxis Games\Sid Meier's Civilization VII\Mods
```

## Instalação (Windows)

1. Python 3.10+ (python.org, marque "Add to PATH").
2. Nesta pasta, rode: `pip install -r requirements.txt`
3. Opcional: Node.js 18+, para rodar o teste do script fora do jogo.

## Comandos

| Comando | O que faz |
|---|---|
| `python civmap.py new "Ilha Teste" --distant` | Cria um mapa procedural em `maps/ilha-teste/` |
| `python civmap.py from-image "Parana" mapa.png --width 80 --height 50` | Cria um mapa a partir de uma imagem |
| `python civmap.py preview ilha-teste` | Gera `build/ilha-teste-preview.png` |
| `python civmap.py check ilha-teste` | Valida o mapa |
| `python civmap.py build ilha-teste` | Gera a pasta do mod em `build/` |
| `python civmap.py deploy ilha-teste` | Gera e copia para a pasta Mods do jogo |
| `python civmap.py pack ilha-teste` | Gera um `.zip` para compartilhar |
| `python civmap.py logs` | Mostra as linhas `[civmap]` do `Scripting.log` |
| `node tests/run-mock.mjs build/<mod-id>/maps/<nome>-map.js 4` | Roda o script num motor simulado |

## Formato do mapa

Cada mapa é uma pasta em `maps/<nome>/` com três arquivos.

**`terrain.txt`**: um caractere por hexágono, com o **norte no topo**.

| Char | Tile | | Char | Tile |
|---|---|---|---|---|
| `~` | oceano | | `^` | montanha |
| `.` | costa (dentro da terra vira lago) | | | |
| `g` / `G` | pradaria / colinas de pradaria | | `p` / `P` | planície / colinas |
| `d` / `D` | deserto / colinas | | `j` / `J` | tropical / colinas |
| `t` / `T` | tundra / colinas | | | |

**`region.txt`** (opcional): mesmo tamanho do `terrain.txt`. `H` marca a terra natal, onde os jogadores começam, e `D` marca as Distant Lands. Sem esse arquivo, toda a terra é terra natal.

**`map.json`**: nome, jogadores (`players.homeland` / `players.distant`), latitudes, opções (rios, recursos, features…) e `starts`.
`starts` é opcional e define inícios fixos como `[coluna, linha]` do `terrain.txt`. O primeiro é o jogador 0, que normalmente é você.

## Como funciona no jogo

O build gera um mod com:

- `.modinfo`
- `config/config.xml`: registra o mapa e um tamanho próprio na tela de criação de jogo
- `data/maps.xml`: o tamanho do mapa (grid, jogadores, maravilhas)
- `maps/<nome>-map.js`: o map script

O script pinta o terreno e os biomas do `terrain.txt`. Depois chama os geradores do próprio jogo (`base-standard`): elevação, rios, features, maravilhas naturais, recursos, posições iniciais e descobertas. Por isso o mapa joga como um mapa oficial. Ele também marca Terra Natal e Distant Lands com `setLandmassRegionId`, que é o que o sistema de recursos usa desde o patch 1.3.

Cada fase roda protegida. Se algo falhar, aparece `[civmap] FAILED <fase>` no `Scripting.log`, em vez de o jogo travar em silêncio. Use `python civmap.py logs` para ver.

## Primeiro teste no jogo

1. `python civmap.py deploy ilha-teste`
2. Abra o Civ VII. Vá em **Conteúdo adicional → Mods** e confirme que "Ilha Teste" está ativado.
3. **Criar jogo**: escolha Antiguidade, Tipo de mapa "Ilha Teste", tamanho "60 x 40" e 4 jogadores.
4. Jogue alguns turnos. Confira se aparecem rios, recursos e descobertas, e se a IA se move.
5. Se der problema: `python civmap.py logs`. Os arquivos `Modding.log` e `Scripting.log` ficam em `%LOCALAPPDATA%\Firaxis Games\Sid Meier's Civilization VII\Logs`.

> O mapa só aparece para jogos que começam na Antiguidade, assim como os mapas fixos do Civ7Map. Ele continua normalmente nas eras seguintes.

## Limitações conhecidas

- A integração com a API do jogo foi escrita a partir do YnAMP (v1.0.14, validado no Civ7 1.3.2) e dos exports do Civ7Map (1.5.1). Ela **ainda não foi rodada no jogo real**. O mock (`tests/run-mock.mjs`) só garante que não há erro de JavaScript e que a grade, as regiões e os inícios estão coerentes.
- Os rios são gerados pelo jogo a partir da elevação, então não ficam nos lugares reais. Pintar rios é o próximo passo.
- Features (florestas etc.) e recursos são aleatórios. Dá para fixar depois.

## Decisões

- O projeto não usa o [civ7-modding-tools](https://github.com/mateicanavra/civ7-modding-tools). É um monorepo grande (Bun, Nx, TypeScript) e pesado demais para o que precisamos aqui. Ele continua sendo uma boa referência.
- O formato `.Civ7Map` (SQLite do WorldBuilder, usado pelo Civ7Map) é uma alternativa. O map script em JS é mais simples e mais fácil de depurar.
- O formato texto (`terrain.txt`) foi escolhido de propósito: você ou o Claude Code conseguem editar à mão e ver o diff no git.

## Próximos passos

- [ ] Validar o primeiro mapa no jogo
- [ ] Gerador "Paraná": DEM real (Copernicus/SRTM) mais contorno do estado, convertidos para a grade
- [ ] Rios pintados (`setRiverInfo`) e nomes de rios
- [ ] Features e recursos fixos
