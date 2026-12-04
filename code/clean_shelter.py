"""Build one-row-per-dog analysis file from Austin Animal Center intakes and outcomes.

Usage: python clean_shelter.py [folder with the two raw CSV files]
The raw folder defaults to data/raw. Output goes to data/.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw"
OUT = ROOT / "data"
DATA_END = pd.Timestamp("2025-05-05")

log = []

SMALL = {
    "Chihuahua Shorthair", "Chihuahua Longhair", "Dachshund", "Dachshund Longhair",
    "Dachshund Wirehair", "Dachshund Stan", "Miniature Poodle", "Toy Poodle",
    "Yorkshire Terrier", "Miniature Schnauzer", "Jack Russell Terrier", "Rat Terrier",
    "Cairn Terrier", "Shih Tzu", "Maltese", "Pug", "Miniature Pinscher", "Border Terrier",
    "Pomeranian", "Boston Terrier", "Lhasa Apso", "Manchester Terrier", "Norfolk Terrier",
    "Pekingese", "Wire Hair Fox Terrier", "French Bulldog", "Bichon Frise", "West Highland",
    "Papillon", "Norwich Terrier", "Smooth Fox Terrier", "Bruss Griffon",
    "Parson Russell Terrier", "Scottish Terrier", "Cavalier Span", "Tibetan Spaniel",
    "Havanese", "Toy Fox Terrier", "Italian Greyhound", "Feist", "Australian Terrier",
    "Silky Terrier", "Chinese Crested", "Patterdale Terr", "Schipperke", "Affenpinscher",
    "Japanese Chin", "Dandie Dinmont", "Coton De Tulear", "Podengo Pequeno", "Lowchen",
    "Alaskan Klee Kai", "Eng Toy Spaniel", "Lakeland Terrier", "Sealyham Terr",
    "Skye Terrier", "Mexican Hairless", "Welsh Terrier", "Shetland Sheepdog",
    "Bedlington Terr",
}
MEDIUM = {
    "Pit Bull", "Staffordshire", "American Pit Bull Terrier", "American Staffordshire Terrier",
    "Australian Cattle Dog", "Queensland Heeler", "Border Collie", "Australian Shepherd",
    "Australian Kelpie", "Beagle", "Siberian Husky", "Alaskan Husky", "Blue Lacy",
    "Basset Hound", "Cocker Spaniel", "Chinese Sharpei", "Chow Chow", "Cardigan Welsh Corgi",
    "Pembroke Welsh Corgi", "English Bulldog", "Bulldog", "Old English Bulldog",
    "Bull Terrier", "Bull Terrier Miniature", "Carolina Dog", "Whippet", "Standard Schnauzer",
    "Harrier", "Basenji", "Dalmatian", "Vizsla", "Soft Coated Wheaten Terrier", "Shiba Inu",
    "Brittany", "English Springer Spaniel", "Finnish Spitz", "Pharaoh Hound",
    "American Eskimo", "Tibetan Terrier", "Pbgv", "Irish Terrier", "German Pinscher",
    "Glen Of Imaal", "Swedish Vallhund", "Treeing Cur", "Field Spaniel", "Canaan Dog",
    "Jindo", "Samoyed", "Nova Scotia Duck Tolling Retriever", "English Shepherd", "Keeshond",
    "Boykin Span", "Treeing Tennesse Brindle", "English Cocker Spaniel",
    "Welsh Springer Spaniel", "Port Water Dog", "Norwegian Elkhound", "Entlebucher",
    "Swiss Hound", "Bernese Hound", "Sussex Span", "Spanish Water Dog", "Bearded Collie",
    "Ibizan Hound", "Saluki", "Grand Basset Griffon Vendeen", "Clumber Spaniel",
}
DETAIL = [
    ("Pit Bull|Staffordshire|American Bully", "Pit bull type"),
    ("Labrador", "Labrador retriever"),
    ("Chihuahua", "Chihuahua"),
    ("German Shepherd", "German shepherd"),
    ("Australian Cattle Dog|Queensland Heeler", "Australian cattle dog"),
    ("Dachshund", "Dachshund"),
    ("Siberian Husky", "Siberian husky"),
    ("Border Collie", "Border collie"),
    ("Boxer", "Boxer"),
    ("Great Pyrenees", "Great Pyrenees"),
    ("Miniature Poodle", "Miniature poodle"),
    ("Australian Shepherd", "Australian shepherd"),
    ("Yorkshire Terrier", "Yorkshire terrier"),
    ("Catahoula", "Catahoula"),
    ("Beagle", "Beagle"),
]


def note(label, n):
    log.append(f"{label}: {n:,}")


def parse_age_years(s):
    num, unit = s.split()
    num = float(num)
    if num < 0:
        return float("nan")
    per_year = {"day": 365.25, "week": 52.18, "month": 12.0, "year": 1.0}
    return num / per_year[unit.rstrip("s")]


intakes = pd.read_csv(RAW / "Austin_Animal_Center_Intakes.csv")
outcomes = pd.read_csv(RAW / "Austin_Animal_Center_Outcomes.csv")
note("Intake records, all animals", len(intakes))
note("Outcome records, all animals", len(outcomes))

intakes = intakes[intakes["Animal Type"] == "Dog"].drop_duplicates()
intakes["Breed"] = intakes["Breed"].str.replace("Black/Tan Hound", "Black and Tan Hound")
outcomes = outcomes[outcomes["Animal Type"] == "Dog"].drop_duplicates()
note("Dog intake records", len(intakes))
note("Dog outcome records", len(outcomes))

intakes["dt"] = pd.to_datetime(intakes["DateTime"], format="%m/%d/%Y %I:%M:%S %p")
outcomes["dt"] = pd.to_datetime(outcomes["DateTime"].str.slice(0, 19), format="%Y-%m-%dT%H:%M:%S")

# First intake per dog, then the first outcome at or after that intake date.
first = intakes.sort_values("dt").drop_duplicates("Animal ID", keep="first")
note("Unique dogs (first intake kept)", len(first))

m = first.merge(outcomes[["Animal ID", "dt", "Outcome Type", "Outcome Subtype"]],
                on="Animal ID", how="left", suffixes=("_in", "_out"))
m = m[m["dt_out"].isna() | (m["dt_out"].dt.normalize() >= m["dt_in"].dt.normalize())]
m = m.sort_values("dt_out").drop_duplicates("Animal ID", keep="first")
d = first.rename(columns={"dt": "dt_in"}).merge(
    m[["Animal ID", "dt_out", "Outcome Type", "Outcome Subtype"]], on="Animal ID", how="left")

# Time in days by calendar date; same-day outcomes get half a day.
has_out = d["dt_out"].notna()
end = d["dt_out"].where(has_out, DATA_END)
d["time"] = (end.dt.normalize() - d["dt_in"].dt.normalize()).dt.days.astype(float)
d.loc[d["time"] == 0, "time"] = 0.5

d["outcome"] = d["Outcome Type"].fillna("Unknown")
d.loc[~has_out, "outcome"] = "Still in shelter"
d["outcome"] = d["outcome"].replace({
    "Rto-Adopt": "Return to Owner", "Died": "Died/Other", "Disposal": "Died/Other",
    "Missing": "Died/Other", "Stolen": "Died/Other", "Relocate": "Died/Other",
    "Lost": "Died/Other", "Unknown": "Died/Other"})
d["adopted"] = (d["outcome"] == "Adoption").astype(int)
# event_type: 0 censored, 1 adoption, 2 transfer, 3 return to owner, 4 euthanasia/died/other
d["event_type"] = d["outcome"].map({
    "Still in shelter": 0, "Adoption": 1, "Transfer": 2, "Return to Owner": 3,
    "Euthanasia": 4, "Died/Other": 4})

d["age_years"] = d["Age upon Intake"].map(parse_age_years)
d["age_group"] = pd.cut(d["age_years"], [-0.01, 0.999, 2.999, 7.999, 100],
                        labels=["<1 year", "1-2 years", "3-7 years", "8+ years"])

sex = d["Sex upon Intake"].fillna("Unknown")
d["sex"] = sex.map(lambda s: "Male" if "Male" in s else "Female" if "Female" in s else "Unknown")
d["fixed"] = sex.map(lambda s: 1 if s.startswith(("Neutered", "Spayed")) else 0 if s.startswith("Intact") else None)

d["intake_type"] = d["Intake Type"]

sick = ["Sick", "Medical", "Med Attn", "Med Urgent", "Parvo", "Neurologic", "Agonal", "Congenital"]
d["intake_condition"] = "Other"
d.loc[d["Intake Condition"] == "Normal", "intake_condition"] = "Normal"
d.loc[d["Intake Condition"] == "Injured", "intake_condition"] = "Injured"
d.loc[d["Intake Condition"].isin(sick), "intake_condition"] = "Sick"

primary = d["Breed"].str.split("/").str[0].str.replace(" Mix", "", regex=False).str.strip()
d["breed_group"] = "Other"
d.loc[primary.str.contains("Pit Bull|Staffordshire|American Bully", case=False), "breed_group"] = "Pit bull type"
d.loc[primary.str.contains("Labrador", case=False), "breed_group"] = "Labrador retriever"
d.loc[primary.str.contains("Chihuahua", case=False), "breed_group"] = "Chihuahua"
d.loc[primary.str.contains("German Shepherd", case=False), "breed_group"] = "German shepherd"
d["breed_detail"] = "Other"
for pattern, label in DETAIL:
    d.loc[primary.str.contains(pattern, case=False), "breed_detail"] = label
d["size"] = "Large"
d.loc[primary.isin(MEDIUM), "size"] = "Medium"
d.loc[primary.isin(SMALL), "size"] = "Small"
d.loc[primary == "Unknown", "size"] = "Unknown"
d["mixed_breed"] = d["Breed"].str.contains("Mix|/", regex=True).astype(int)
d["black_coat"] = d["Color"].str.split("/").str[0].str.strip().eq("Black").astype(int)
d["intake_year"] = d["dt_in"].dt.year

n0 = len(d)
d = d[d["intake_type"].isin(["Stray", "Owner Surrender", "Public Assist", "Abandoned"])]
note("Excluded: euthanasia request or wildlife intake", n0 - len(d))
note("Abandoned intakes merged into Stray", int((d["intake_type"] == "Abandoned").sum()))
d["intake_type"] = d["intake_type"].replace({"Abandoned": "Stray"})
n0 = len(d)
d = d[d["age_group"].notna()]
note("Excluded: invalid (negative) age", n0 - len(d))
n0 = len(d)
d = d[(d["sex"] != "Unknown") & d["fixed"].notna()]
note("Excluded: unknown sex or spay/neuter status", n0 - len(d))
n0 = len(d)
d = d[d["size"] != "Unknown"]
note("Excluded: unknown breed", n0 - len(d))
n0 = len(d)
d = d[d["time"] > 0]
note("Excluded: outcome before intake", n0 - len(d))
note("Final analysis cohort (dogs)", len(d))
note("Adoptions (events)", int(d["adopted"].sum()))
for k, v in d["outcome"].value_counts().items():
    note(f"  outcome = {k}", v)

d["fixed"] = d["fixed"].astype(int)
d["intake_date"] = d["dt_in"].dt.strftime("%Y-%m-%d")
d = d.rename(columns={"Animal ID": "animal_id"})
cols = ["animal_id", "intake_date", "intake_year", "time", "adopted", "event_type", "outcome",
        "age_years", "age_group", "sex", "fixed", "intake_type", "intake_condition",
        "breed_group", "mixed_breed", "black_coat", "breed_detail", "size"]
d["age_years"] = d["age_years"].round(3)
d[cols].sort_values("animal_id").to_csv(OUT / "shelter_dogs.csv", index=False)
(OUT / "cleaning_log.txt").write_text("\n".join(log) + "\n")
print("\n".join(log))
