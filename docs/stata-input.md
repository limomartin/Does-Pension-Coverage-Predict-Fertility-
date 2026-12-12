# Stata input contract

The replication requires a Stata panel containing the following fields.

| Role | Required columns |
| --- | --- |
| Economy and year | `id`, `year` |
| Outcome and pension coverage | `tfr_c`, `t_covpen_ilo` |
| WBL overall score | `i_blaw_wdi` |
| WBL sub-indicators | `i_blaw_assets_wdi`, `i_blaw_entre_wdi`, `i_blaw_marri_wdi`, `i_blaw_mobil_wdi`, `i_blaw_parent_wdi`, `i_blaw_pay_wdi`, `i_blaw_work_wdi` |
| Controls in both specifications | `sexratio_c`, `t_lifexp_c`, `t_mort5_un`, `t_meanys_c`, `log_pop_wdi`, `log_popdens_c`, `pop_urb_wdi`, `log_gdppc_2015_wdi`, `pols_wdi`, `netmig_wdi` |

Every row needs a unique `(id, year)` key. Economy IDs may be finite numeric
codes or nonblank text, and years must be finite whole numbers. Pandas reads
Stata value-labelled fields as their underlying codes. Model fields must
have numeric types and can contain finite values and Stata numeric missings.
Additional fields are accepted.

The loader validates the full panel, including rows outside the analysis
years. Estimation uses 2000–2023 inclusive. Each OLS and fixed-effects pair
uses complete cases for its own specification. Both random forests use
the same rows, complete for the outcome and the union of both feature sets.
