# Waiting for Home

Time to adoption for 79,284 shelter dogs: a survival analysis of Austin Animal Center records, 2013 to 2025.

**Slides:** https://katrinastephenson.github.io/shelter-dog-adoption/

Final project for STA 7719 Survival Analysis, University of Central Florida, Fall 2026.

## Question

Which characteristics of a dog at intake are associated with how long it waits to be adopted?

## Data

City of Austin Open Data Portal, Austin Animal Center [Intakes](https://data.austintexas.gov/d/wter-evkm) and [Outcomes](https://data.austintexas.gov/d/9t4d-g238), October 2013 to May 2025. The raw files are not stored here; download both as CSV to rebuild the analysis file.

`data/shelter_dogs.csv` is the analysis file: one row per dog (first stay), with days from intake, an adoption indicator, and intake characteristics. Dogs that left another way (returned to owner, transferred, euthanized) are censored. `data/cleaning_log.txt` gives the counts at each cleaning step.

## Methods

Kaplan-Meier curves and log-rank tests, then Cox proportional hazards models fit in SAS. The final models are stratified by intake type and intake period, with separate hazard ratios for intake condition in the first 14 days and afterward.

## Files

| File | What it is |
|---|---|
| `index.html`, `img/` | Slide page (self-contained) |
| `code/clean_shelter.py` | Builds `data/shelter_dogs.csv` from the two raw files (Python) |
| `code/STA7719_Project.sas` | The full analysis (SAS) |
| `code/make_slide_data.py` | Rebuilds the numbers in the slide page from the analysis file and the SAS results (Python) |
| `data/shelter_dogs.csv` | Analysis file, 79,284 dogs |
| `data/cleaning_log.txt` | Counts at each cleaning step |

## Reproduce

1. Download the two raw CSV files into `data/raw/` as `Austin_Animal_Center_Intakes.csv` and `Austin_Animal_Center_Outcomes.csv`.
2. `python code/clean_shelter.py`
3. Upload `data/shelter_dogs.csv` to SAS, set the path in the `INFILE` statement, and run `code/STA7719_Project.sas`.
