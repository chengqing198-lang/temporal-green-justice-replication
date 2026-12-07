# Longer breaks raise park activity while work schedules divide access

[![Zenodo Preprint Concept DOI](https://img.shields.io/badge/Zenodo%20Preprint-10.5281%2Fzenodo.24886150-1682D4)](https://doi.org/10.5281/zenodo.24886150)
[![Zenodo Software Concept DOI](https://img.shields.io/badge/Zenodo%20Software-10.5281%2Fzenodo.24886551-1F6E5C)](https://doi.org/10.5281/zenodo.24886551)
[![License: MIT](https://img.shields.io/badge/license-MIT-386951)](LICENSE)

**Chenchen Wang · Preprint 2.1.0 · Replication release v2.1.0 · December 2026**  
Center for Integrative Conservation & Yunnan Key Laboratory for Conservation of Tropical Rainforests and Asian Elephants, Xishuangbanna Tropical Botanical Garden, Chinese Academy of Sciences | Yunnan International Joint Laboratory of Southeast Asia Biodiversity Conservation | University of Chinese Academy of Sciences  
Corresponding author: `wangchengzhi22@mails.ucas.ac.cn` · [ORCID 0009-0005-4884-3861](https://orcid.org/0009-0005-4884-3861)

A shared holiday can raise regional park activity while lower-income neighbourhoods see smaller gains. Across six OECD countries (271 regions), daily park mobility rose by +23.11 percentage points (pp; 95% CI 17.35 to 28.87) on three-day breaks and +28.40 pp (15.73 to 41.07) on four-day breaks relative to ordinary two-day weekends. Beijing weekends reassigned to work revealed a further penalty in central park welfare for low-income outer areas (−0.239 log points, *P* = 4.96×10⁻⁶). Across 589 US metropolitan counties, lower-income counties gained 7.30 pp less park activity on federal weekday holidays (−6.88 pp after conditioning on concurrent workplace mobility), while suburban low-income counties retained +1.95 pp higher workplace mobility during three-day breaks. Negative long-break contrasts over US Thanksgiving (−14.90 pp daily; −1.126 pp weekly) and Beijing's eight-day Golden Week (−0.182 log points) show that break duration is non-monotonic. Holding observed park journeys fixed, switching from equal-time to wage-weighted travel-time valuation flips outer Shanghai across parity (0.640 to 1.120) and widens Beijing's advantage (1.475 to 2.038).

## What is new in v2.1.0

1. **Transcontinental 7-country econometric suite (`v2_replication/`)**: Self-contained replication of all **61 fixed-effect models and 311 coefficients** across six OECD national panels (271 regions), 589 US metropolitan counties (daily mobility), 813 CONUS counties & 2,044 Chicago tracts (spatial atlas), 382 US metropolitan areas (weekly participation extensive margin, `+0.095 pp, P = 0.496`), and Beijing & Shanghai origin–destination park flows, matched working weekends, and travel-time valuation surfaces.
2. **Upgraded publication-grade vector cartography (`figures_transcontinental/`)**: Complete 8-figure pure-vector plate (`Fig1`–`Fig6`, `ED_Fig1`–`ED_Fig2`, `159.20 mm`, embedded Times New Roman, `0` raster elements, `0` overlapping labels), incorporating US Census 1:500,000 state/county boundaries and Natural Earth 50m/10m coastlines and lakes (Lake Michigan & IL/IN/WI borders in the multi-scale global/CONUS/Chicago spatial atlas `Fig3_Global_US_Chicago_Spatial_Atlas.pdf`).
3. **Full backwards compatibility with v1.0.0 (`derived_data/`, `scripts/reproduce.py`, `figures/`)**: All original Beijing & Shanghai baseline inequality, outer-rail reversal (`31.7%` / `39.4%`), and 200-permutation tests remain intact and runnable.

## Reproduce all published results

### 1. Transcontinental suite (61 models / 311 coefficients)

```sh
cd v2_replication
python -B replicate_analysis.py
```

Reads bundled de-identified panels (`inputs/`, with gzip-compressed US tract weekly ratios under 33 MB per file for standard Git hosting), re-estimates all 61 fixed-effect models and 311 coefficients, writes `reproduced/comparison.json`, and verifies exact identity against `outputs/V2_FLAGSHIP_ECONOMETRIC_MASTER.json`.

### 2. Baseline Beijing & Shanghai v1.0.0 checks

```sh
python -B scripts/reproduce.py
```

Recalculates population-weighted residential Ginis (`+0.2586` Beijing; `+0.2225` Shanghai), outer-rail rank reversals, matched working-weekend permutations (`P = 0.00498` core pocket; `P = 0.1194` ecological), and Shanghai evening commuter share shifts (`+3.53 pp`).

## Repository layout

| Path | Contents |
|---|---|
| `v2_replication/replicate_analysis.py` | End-to-end driver re-estimating all 61 models and 311 coefficients and verifying exact match |
| `v2_replication/scripts/` | Econometric master builder (`build_v2_strict_fe_master.py`) and vector figure scripts |
| `v2_replication/inputs/` | De-identified multi-country daily, weekly, and Chinese welfare panels (all files `< 33 MB`) |
| `v2_replication/outputs/` | Audited `V2_FLAGSHIP_ECONOMETRIC_MASTER.json` and 7 plotting CSV datasets (`plot_data/`) |
| `v2_replication/data/boundaries/` | Public-domain US Census 1:500k and Natural Earth 50m/10m cartographic boundaries |
| `figures_transcontinental/` | Complete 8-figure publication pure-vector PDF plate (`159.20 mm` Times New Roman, incl. upgraded `Fig3` spatial atlas) |
| `derived_data/`, `scripts/`, `figures/` | Preserved v1.0.0 Beijing & Shanghai baseline replication assets |

## Empirical boundaries, declarations & attribution

- **Scope & inference bounds**: Daily and weekly US panels are not individually linked (within-person rescheduling is unobserved); Beijing `anjuke2025` housing prices postdate mobility by one year and US ACS pools `2017–2021`; Haversine residual semivariograms (`1,424 km` across `813` CONUS counties; `83.8 km` across `2,038` Chicago tracts) motivate conservative two-way clustered standard errors; transit/shift-work policy bars in Fig. 6 represent illustrative scenario assumptions.
- **Funding**: This research received no external funding.
- **Competing interests**: The author declares no competing interests.
- **Source data attribution**: [BeijingParkFlow v1 (Figshare)](https://doi.org/10.6084/m9.figshare.35157523.v1) · [GreenMove v1 (Figshare)](https://doi.org/10.6084/m9.figshare.28581515.v1) · [US Smartphone Park Use (Harvard Dataverse)](https://doi.org/10.7910/DVN/7Y8T11) · Google COVID-19 Community Mobility Reports · OpenStreetMap (ODbL) · US Census Bureau & Natural Earth (public domain). Code is released under the MIT License.
