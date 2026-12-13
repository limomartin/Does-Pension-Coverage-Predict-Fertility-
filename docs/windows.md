# Run the replication on Windows

These steps use PowerShell on 64-bit Windows (x64). Extract the repository to
a writable folder on a local NTFS drive, such as a new folder under your user
profile. The panel build uses hard links, which require filesystem support.
The commands run directly in PowerShell without administrator rights, a
PowerShell script, or a PATH change.

## Download and set up

1. Download and extract the [repository ZIP](https://github.com/limomartin/Does-Pension-Coverage-Predict-Fertility-/archive/refs/heads/main.zip).
   Open the extracted folder containing `pyproject.toml` and `uv.lock`.
2. Download Astral's [Windows x64 uv ZIP](https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip).
   Extract it and locate `uv.exe`.
3. Open PowerShell. Replace the first two paths below with the location of
   your `uv.exe` and the extracted repository folder. Keep the quotes around
   each path.

```powershell
$uv = 'C:\Users\YourName\uv\uv.exe'
Set-Location -LiteralPath 'C:\Users\YourName\pension\Does-Pension-Coverage-Predict-Fertility--main'
$env:PYTHONUTF8 = '1'
& $uv sync --locked
$python = '.\.venv\Scripts\python.exe'
```

Setup can download Python 3.13 and the locked dependencies. If it reports an
error, resolve it before continuing. Use the same PowerShell window for the
remaining commands.

## Build and run

The build downloads the pinned source files into `data/` and writes the panel
to `data/processed/replicationdata.dta`. This command explicitly opts into the
12 December 2026 ILOSTAT snapshot and the 2 July 2025 WDI archive as
substitutes for the unavailable historical releases. See the [data provenance
notes](data-sources.md).

```powershell
& $python build_panel.py --with-substitutes
```

After the build succeeds, run the analysis and then compare its results with
the paper.

```powershell
& $python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py
& $python verify_statistics.py --output-dir results
Get-ChildItem -LiteralPath results
```

The analysis writes `Table_1_OLS_FE.xlsx`,
`Figure_1_Importance_WBL_overall.pdf`,
`Figure_2_Importance_WBL_subcomponents.pdf`, and `statistics.json` in
`results/`. The comparison writes `verification.json` there and is expected
to exit nonzero for the substitute panel. For example, each regression has
721 observations in 182 economies, compared with the paper's 738 observations
in 183 economies. Check the report for the individual differences.
See the [comparison rules](published.md#verification-report).

## Use a local Stata panel

If you already have a compatible `.dta`, skip the build and pass the file
directly. The same setup and output paths apply. See the [Stata input
contract](stata-input.md).

```powershell
& $python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py --input 'C:\path\to\my panel.dta'
& $python verify_statistics.py --output-dir results
```

For the authors' panel, use `--authors-input` instead of `--input` and verify
with `--output-dir results/authors`. That run records input provenance and
puts all its outputs under `results/authors/`.

## If a command fails

- If PowerShell says it cannot find `uv.exe`, check the extracted location in
  the first command. If your organization blocks executables or downloads, ask
  IT for an approved way to run uv and Python or access the blocked source.
- If a provider has changed the pinned file or a download fails, the build
  reports the affected source. You can use an existing compatible `.dta` to
  skip the source downloads. If the build reports a different panel already
  at its output path, keep it and use it directly, or move it to a safe
  location before rebuilding.
