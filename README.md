# Holiday schedules, work obligations and travel-time pricing divide urban park access

Chenchen Wang · [ORCID 0009-0005-4884-3861](https://orcid.org/0009-0005-4884-3861) · wangchengzhi22@mails.ucas.ac.cn

Version 2.2.0 · [Preprint series](https://doi.org/10.5281/zenodo.24886150) · [Software series](https://doi.org/10.5281/zenodo.24886551)

A public holiday gives residents a common date but different opportunities to visit parks. Across 269 regions in six OECD countries, daily park mobility averaged 23.11 percentage points higher on three-day breaks than on two-day weekends. The corresponding contrast was 15.60 points for complete holiday-centred weeks. In 536 US metropolitan counties, lower-income counties gained 7.30 points less on holiday weekdays. Beijing’s six working weekends revealed a negative interaction between outer location and low income for central pocket parks (−0.239 log points). Yet the total contrast for this group was near zero (−0.007). Pricing travel time by residential housing prices moved Shanghai’s estimated high-to-low surplus ratio from 0.640 to 1.120. The latter interval included parity. An assessment of holiday access depends on the days counted, the destinations reached and the price assigned to travel.

## Reproduce the results

Use the Python environment in `environment.yml`. Run from this directory. Install Times New Roman for the publication drawings. The scripts use local inputs. The two large 2018 and 2019 weekly files are stored in binary parts for browser upload. The reader rejoins each stream in memory and checks its original SHA-256 before decompression. The default destination is `v2_replication/reproduced`. Set REPLICATION_OUTPUT to an absolute directory to redirect that run.

```text
python -B v2_replication/replicate_analysis.py
python -B v2_replication/scripts/build_paper2b_figures_pro.py
python -B scripts/reproduce.py
```

The first command re-estimates 61 models and 311 coefficients, checks numerical agreement, builds the calendar and six tables, checks both bootstrap designs, estimates the weekday and event sensitivities and draws Figure 6. Files under `v2_replication/outputs` give reference results. The second command renders the full set using the reference model records and the new bootstrap results. The final command checks the original two-city aggregate comparisons under `reproduced`. The four files under `figures` describe those earlier analyses. The eight current article figures are under `figures_transcontinental`.

## Inputs and scope

[BeijingParkFlow v1](https://doi.org/10.6084/m9.figshare.35157523.v1) by Xiaoqin Yan and Shuliang Ren (CC BY 4.0) covers 28 April 2025 through 1 June 2026. There are 152,100,844 daily unit–park records on 400 dates. Of 8,021 units and 1,086 parks, 8,010 and 966 are active. Derived inputs aggregate flows and select park classes.

The bundled unit_housing_price_anjuke2025_scale_yuan_m2 field uses Anjuke complex medians where available. Source counts are 1,585 with both sources, 918 with Anjuke alone, 201 with 2019 Lianjia alone and 5,317 unpriced. The [dictionary](https://github.com/kkxiaoqin/BeijingParkFlow/blob/main/schema/data_dictionary.csv) and [construction code](https://github.com/kkxiaoqin/BeijingParkFlow/blob/main/code/attributes/origins.py) specify a 2025 scale and no collection month. The 201 Lianjia-only medians use the overlap median ratio 0.908805. With fixed strata, removing them leaves 2,503 origins and changes the price endpoints from 1.475 and 2.038 to 1.487 and 2.046.

[GreenMove](https://doi.org/10.6084/m9.figshare.28581515.v1) supplies Shanghai flows. The single Qingming episode includes 6 and 7 April 2014. Missing dates from 2 through 5 April preclude a complete centred week. Shanghai valuation uses 96 of 127 large parks. [US weekly participation](https://doi.org/10.7910/DVN/K71AJS) spans 382 matched metropolitan areas. Other inputs include Google Community Mobility Reports, Census and CDC/ATSDR variables, OpenStreetMap, DataV and Natural Earth.

The six-country rest-day sample has 269 regions from 271 retained. US weekday estimates cover 536 of 589 eligible metropolitan counties, with 512 direct within-month comparisons. Recoding the two Fridays after Thanksgiving gives −7.75 and −7.40 pp, while deletion gives −7.76 and −7.36 pp. Complete centred weeks retain 408 counties versus 585 for harmonized rest days.

The files in `inputs/additional` under `v2_replication` supply origin-level sufficient statistics, destination counts, calendars and fixed decay coefficients. The bootstrap resamples priced origins, holds ordinary rest-day trips fixed and varies time prices. The two-class coverage measure also requires positive visits in both classes. In exurban Beijing it covers 562 of 3,762 units and 44.7% of residents. The six-event interaction is distinct from the group total of −0.00712 log points (P = 0.746).

## Analysis files

| Script | Output |
|---|---|
| institutions.py | Seven-country calendar with eight series |
| windows.py | Daily, natural-week and holiday-centred comparisons |
| events.py | Matched event omissions and weather exclusions |
| support.py | Unit, population and area coverage by ring |
| bootstrap.py and direct_check.py | 2,000 resamples per design, paired changes and 336 cells per city |
| sensitivity.py | State and date clusters, holiday definitions, event clusters, group total and price-source restriction |
| figure6.py | Two price grids and separate log and percentage-point contrasts |

The optional `derive_origins.py` takes the root of a prepared two-city upstream archive as its argument. It regenerates the four origin files from the raw networks, enriched parks and residential metrics. These large upstream networks and the original vendor price transactions are outside this distribution. Use a working copy for that optional reconstruction. The standard run starts with the supplied summaries. The fitted travel parameters, historical conditional permutations and original curve fits are retained inputs.

## Declarations

This research received no external funding.

The author declares no competing interests.

Code is available under the MIT licence. Source data retain their respective terms. SHA256SUMS.txt covers the other files in this distribution.
