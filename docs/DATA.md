# Dados geográficos

## No repositório (`data/`)
| Arquivo | Fonte | Licença |
|---|---|---|
| `mun-41/35/42/50.json` | Malha municipal do IBGE (PR, SP, SC, MS) via [tbrugz/geodata-br](https://github.com/tbrugz/geodata-br) | dados públicos IBGE |
| `pop-municipios-2019.csv` | Estimativa de população 2019 do IBGE (tabela SIDRA 6579) para PR, SP, SC e MS, via [open-geodata/br_ibge_sidra](https://github.com/open-geodata/br_ibge_sidra) | dados públicos IBGE; repositório MIT |
| `ne_admin0/admin1/lakes/rivers.geojson` | [Natural Earth](https://www.naturalearthdata.com/) 1:10m, recortado para 58°W–45°W, 29°S–20°S | domínio público |

## Fora do git (`data/raw/`, baixar manualmente)
| Arquivo | Fonte | Como obter |
|---|---|---|
| `ETOPO_2022_v1_15s_S15W060_surface.nc` | NOAA NCEI, ETOPO 2022 (15″, superfície) | https://www.ngdc.noaa.gov/thredds/fileServer/global/ETOPO2022/15s/15s_surface_elev_netcdf/ETOPO_2022_v1_15s_S15W060_surface.nc (~34 MB) |
| `hydrorivers_region.json` | WWF HydroRIVERS v1.0, América do Sul | baixe `HydroRIVERS_v10_sa_shp.zip` em https://www.hydrosheds.org/products/hydrorivers e recorte com o script abaixo |

Recorte do HydroRIVERS (`pip install pyshp`):
```python
import shapefile, json
r = shapefile.Reader("HydroRIVERS_v10_sa_shp/HydroRIVERS_v10_sa")
W, S, E, N = -55.7, -27.4, -47.2, -21.8
out = []
for i, sh in enumerate(r.iterShapes()):
    b = sh.bbox
    if b[2] < W or b[0] > E or b[3] < S or b[1] > N:
        continue
    d = r.record(i).as_dict()
    if d["DIS_AV_CMS"] < 4:
        continue
    out.append({"id": d["HYRIV_ID"], "next": d["NEXT_DOWN"], "main": d["MAIN_RIV"], "dis": d["DIS_AV_CMS"],
                "ord": d["ORD_STRA"], "up": d["UPLAND_SKM"], "pts": [[round(x, 4), round(y, 4)] for x, y in sh.points]})
json.dump(out, open("data/raw/hydrorivers_region.json", "w"))
```

HydroRIVERS: Lehner & Grill (2013), licença própria do HydroSHEDS (uso livre com citação). ETOPO 2022: NOAA NCEI, domínio público.

## Feito à mão
`civmap/geo/parana_features.py` (baías, represas, ilhas, passagens, maravilhas, polígonos de vegetação, regiões de recursos) e `civmap/geo/cities.py` (ordem das cidades e as localidades do Paraguai e da Argentina, com coordenadas e populações aproximadas em `FOREIGN_POP`, usadas só para ordenar).
