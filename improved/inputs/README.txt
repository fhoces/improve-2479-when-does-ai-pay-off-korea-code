No data of the study are here. The two inputs are private.
1. survey_export.csv: the authors' 2019 survey of high-tech ventures, one row per firm (300 answers). Held by the authors.
2. sminfo_revenue.csv: revenue by firm and fiscal year, 2015 to 2019, from SMINFO (Korean Ministry of SMEs and Startups),
   keyed by business registration number. The site needs a sign-in.
A holder of the two files maps their column names in code/columns.tsv and runs
    python3 code/run_all.py <folder with the two files> --targets test/targets.tsv
Made-up files of the same layout: python3 test/make_fake.py <folder>
