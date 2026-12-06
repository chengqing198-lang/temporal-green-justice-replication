# Work schedules change which neighbourhoods appear well served by urban parks

Chenchen Wang (a,b,c,*)

- a. Center for Integrative Conservation & Yunnan Key Laboratory for Conservation of Tropical Rainforests and Asian Elephants, Xishuangbanna Tropical Botanical Garden, Chinese Academy of Sciences, Xishuangbanna 666303, China
- b. Yunnan International Joint Laboratory of Southeast Asia Biodiversity Conservation, Menglun 666303, China
- c. University of Chinese Academy of Sciences, Beijing 100049, China

* Corresponding author: wangchengzhi22@mails.ucas.ac.cn | ORCID: 0009-0005-4884-3861
    
## Reproduce the published comparisons

Create the environment from the repository root, then run the two scripts. Results appear in the local reproduced directory.

    conda env create -f environment.yml
    conda activate temporal-green-justice
    python -B scripts/reproduce.py
    python -B scripts/figures.py

The first script recalculates weighted Ginis and rank reversals from residential aggregates, checks fitted interaction contrasts against their uncertainty estimates and permutation draws, and calculates the matched change in Shanghai's evening commuter share. The second redraws all four vector figures, including the hexagonal rank-shift atlases and 800-dyad flow webs. The figure PDFs in figures/ provide the published comparison. Exact PDF bytes can depend on the graphics backend and font versions.

## Input tables

| Files in derived_data | Observation and units |
| --- | --- |
| Residential measures | One residential unit per row, without coordinates or identifiers. Population is the weight. B1/B2 are local supply measures. B3–B6 express daily visits per thousand residents. B5_net discounts trip distance. |
| Inequality, reversals and curves | City, cohort and measure summaries, weighted Lorenz coordinates and within-ring means of citywide ranks. |
| Districts, rail, rivers and water (km) | Municipal districts, OSM rail tracks, rivers and surface-water polygons in hexadecimal WKB using city-centred WGS84 azimuthal equidistant kilometres. Centres are Beijing (116.3974, 39.9087) and Shanghai (121.4737, 31.2304), longitude first. |
| fig2_hexbin_and_radial and landmark_points_km | Uniform hexagonal rank-shift aggregates (`1.5 km` radius in Beijing; `1.2 km` in Shanghai), outer-rail radial reversal bands and geocoded landmark anchors in projected kilometres. |
| fig3_od_rays_and_strips | Top 800 signed origin–park dyads per panel in projected kilometres (without raw origin identifiers or geographic coordinates) alongside full-sample distance-band shares across all signed pairs. |
| Destination totals and subdaily | Matched Beijing park-level daily means and Shanghai flow totals per segment and calendar regime. |
| Models, placebos and travel | Pair fixed-effects log coefficients, standard errors, reassigned-calendar coefficients and flow-weighted travel distances in kilometres. |
| Origins, parks, matched days and coverage | Derived classifications and eligible dates keyed to the versioned source deposits for the optional refits. |
| table_1, table_2 and table_S1 to table_S10 | Reported main and supplementary tables. Supplementary numeric fields preserve the precision of the published estimate records. |

## Refit the models from local source records

Place the seven original BeijingParkFlow v1 files together in local_raw/beijing/ or set BEIJINGPARKFLOW_DIR to their directory. Place the original GreenMove v1 archive in local_raw/GreenMove.zip or set GREENMOVE_ZIP to its path. Obtain both from the source deposits below. These operations create large local intermediate data files in reproduced/local_inputs. PARK_RESULTS_DIR can point to a separate working disk for model refits.

    python -B scripts/refit.py beijing
    python -B scripts/refit.py permutations
    python -B scripts/refit.py regular
    python -B scripts/refit.py shanghai

The Beijing command matches released positive flows to event strata and reconstructs active-pair support before fitting the matched models. Run it before the permutation command, which reuses its support files and deterministic draws. The regular-day command reads the Beijing source directly. The Shanghai command verifies the distributed archive checksum, reads complete network entries from local ZIP headers, and fits separate outcome models by calendar and period. Preserve the release-specific park and origin identifiers when reading the CSVs.

## Rights and attribution

BeijingParkFlow v1 and GreenMove v1 provide the source mobility records. Both deposits specify CC BY 4.0. The residential measures, model summaries and flow contrasts are derived from these deposits. District polygons were transformed from the DataV administrative boundaries. Rail relation geometries, named rivers and generalized surface-water polygons are credited to OpenStreetMap contributors under ODbL. The MIT license covers the author's original work. The source attributions and terms accompany the derived maps and tables.

- [BeijingParkFlow v1, Figshare](https://doi.org/10.6084/m9.figshare.35157523.v1)
- [GreenMove v1, Figshare](https://doi.org/10.6084/m9.figshare.28581515.v1)
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [OpenStreetMap attribution and ODbL](https://www.openstreetmap.org/copyright)
- [DataV district boundaries](https://geo.datav.aliyun.com/)
