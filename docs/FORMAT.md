# Formato de um mapa (`maps/<nome>/`)

Todas as grades são texto com um caractere por hex. A primeira linha é o **norte** e a primeira coluna é o **oeste**. No jogo a linha 0 é o sul (`y = altura - 1 - linha`), e as linhas ímpares do jogo ficam deslocadas meio hex para leste.

## terrain.txt

| Char | Tile | | Char | Tile |
|---|---|---|---|---|
| `~` | oceano | | `^` | montanha (intransponível) |
| `.` | costa ou lago | | `=` | rio navegável |
| `g` / `G` | pradaria / colinas | | `p` / `P` | planície / colinas |
| `d` / `D` | deserto / colinas | | `j` / `J` | tropical / colinas |
| `t` / `T` | tundra / colinas | | | |

## region.txt (opcional)

`H` terra natal onde jogadores podem começar, `h` terra natal sem inícios (estados vizinhos), `D` Terras Distantes, `-` nenhuma.

`H` = terra natal, `D` = Distant Lands, `-` = nenhuma. Sem o arquivo, toda a terra é terra natal.

## features.txt (opcional)
`F` floresta, `R` floresta tropical, `M` mangue, `W` úmido (pântano), `S` savana arborizada, `T` taiga, `L` lótus (lagos), `C` recife, `.` nada.
Cada letra tem alternativas, e o jogo usa a primeira que existir e for válida no hex.

## rivers.json (opcional)
`[{"name": "Iguaçu", "kind": "navigable" | "minor", "path": [[col, linha], ...]}]`. O caminho vai da nascente à foz, com hexes vizinhos.

## cities.json (opcional)
`[{"name": "Curitiba", "hex": [col, linha]}]` em ordem de prioridade. É usado para renomear cidades fundadas perto.

## elevation.json (opcional)
Linhas de inteiros (0..2048) com o mesmo tamanho da grade. Só é enviado ao jogo com `options.paintElevation: true` (veja CIV7-NOTES).

## map.json
Nome, jogadores (`default`, `homeland`, `distant`, `min`, `max`), latitudes, `wrapX`, maravilhas, dicas de recursos e opções:

| Opção | Padrão | Efeito |
|---|---|---|
| `rivers` | true | o jogo gera rios aleatórios (desligado quando há rivers.json) |
| `features` | true | o jogo espalha vegetação aleatória |
| `resources` | true | recursos aleatórios do jogo (as dicas vêm por cima) |
| `discoveries` | true | descobertas do jogo |
| `lakes`, `autoHills`, `snow` | false/false/true | geradores do jogo |
| `paintElevation` | true | envia elevation.json ao jogo |
| `cliffs` | false | gera penhascos a partir da elevação |
