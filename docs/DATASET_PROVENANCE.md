# Dataset Provenance & Integrity Verification

## 1. Source Provenance
- **Raw File:** `ml/data/raw/crop_yield.csv`
- **Processed File:** `ml/data/processed/cleaned_crop_yield.csv`
- **Acquisition Code:** `download_dataset()` in [ml/preprocessing/clean_data.py](file:///d:/AgriTech/ml/preprocessing/clean_data.py#L16-L24)
- **Upstream URL:** `https://raw.githubusercontent.com/Aswins10/Agricultural-Crop-Yield-in-Indian-States-Dataset/main/crop_yield.csv` (compiled from Ministry of Agriculture & Farmers Welfare DES-MoAFW state agricultural tables and IMD annual rainfall series, 1997–2020).

---

## 2. Verified Preprocessing Flow & Exact Counts

Audited directly from `crop_yield.csv` and `cleaned_crop_yield.csv` via independent verification script:

1. **Raw Ingestion:** **19,689 rows × 10 columns** (`Crop`, `Crop_Year`, `Season`, `State`, `Area`, `Production`, `Annual_Rainfall`, `Fertilizer`, `Pesticide`, `Yield`).
   - Categorical spans: **55 unique crops**, **30 states**, **6 seasons**, **24 consecutive years (`1997–2020`)**.
   - Null cells: **0** (`0` across all 10 columns). Exact duplicate rows: **0**.
2. **String Normalization:** Leading/trailing whitespace stripped on `Crop`, `Season`, and `State`.
3. **Coconut Exclusion (`df['Crop'] != 'Coconut'`):** **172 Coconut rows** removed (`Yield` min `0.00`, median `8,466.32`, max `21,105.00` nuts/ha), leaving **19,517 rows** across **54 crops**.
4. **Domain Boundary Filters:**
   - `Area > 0`: `0` rows dropped.
   - `Yield > 0` & `Yield <= 250`: **105 rows** with `Yield <= 0` dropped; **5 rows** with `Yield > 250` dropped (`Cashewnut` TN 2008 `338.55`, `Onion` AP 2017 `381.42`, `Maize` MH 1997 `989.87`, `Potato` Delhi 2010 `311.02`, `Potato` Delhi 2011 `311.00`).
   - Non-negative `Annual_Rainfall`, `Fertilizer`, `Pesticide`: `0` rows dropped.
5. **Final Processed Corpus:** **19,407 rows × 13 columns** (`10` raw + `Fertilizer_per_Ha`, `Pesticide_per_Ha`, `Log_Area`), **0 nulls**, **0 rows with `Yield <= 0`**, **15 rows with `Yield <= 0.05 t/ha`** (`6` in the 20% test split).

---

## 3. Verified Feature Construction & Upstream Target Caveat

- **Constructed Columns (`clean_data.py` lines 76–85):**
  - `Fertilizer_per_Ha = Fertilizer / Area` (rounded to 4 decimals; max check error `0.000000`).
  - `Pesticide_per_Ha = Pesticide / Area` (rounded to 4 decimals; max check error `0.000000`).
  - `Log_Area = np.log1p(Area)` (saved in `cleaned_crop_yield.csv` for EDA; unused by `train_and_evaluate.py` pipeline).
- **Important Upstream Data Integrity Finding (`Yield` vs `Production / Area`):**
  - `clean_data.py` preserves the upstream `Yield` column from `crop_yield.csv` **without recomputing** `Production / Area`.
  - Across `19,407` cleaned records, `|Production / Area - Yield| > 0.1` in **7,093 rows (36.55%)**, `> 1.0` in **1,288 rows (6.64%)**, and relative deviation `> 10%` in **6,209 rows (31.99%)** (e.g., `Onion, Andhra Pradesh, Kharif 2018` lists `Production / Area = 27.36` vs upstream `Yield = 247.5727`).
  - **What Is Available vs. Unavailable Locally:** Only the already-compiled state-season CSV (`ml/data/raw/crop_yield.csv`) and cleaned CSV (`ml/data/processed/cleaned_crop_yield.csv`) are present in this repository. Prior district-level DES-MoAFW source tables and the third-party preprocessing/aggregation scripts from the upstream mirror (`Aswins10/Agricultural-Crop-Yield-in-Indian-States-Dataset`) are **unavailable** locally; therefore, the exact upstream aggregation rule that produced the diverging `Yield` column cannot be reconstructed from repository artifacts alone.
  - **Research Disclosure:** All benchmarked models in this repository predict the **upstream `Yield` target column** verbatim; papers and UI descriptions must explicitly report this `Yield` vs `Production / Area` discrepancy without guessing the unobserved upstream aggregation method.
