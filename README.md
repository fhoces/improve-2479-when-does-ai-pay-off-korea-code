# Improvement of "When does AI pay off? AI-adoption intensity, complementary investments, and R&D strategy" (Lee, Kim, Choi and Kim)

Technovation 118 (2022) 102590, https://doi.org/10.1016/j.technovation.2022.102590

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from a survey export of high-tech ventures and their revenue records to the growth regressions of Tables 4 and 5
(the main result: revenue growth higher by 0.675 at 25 to 50 percent AI adoption and by 0.839 at 50 percent or more, Table 5, column 1), with
tests on made-up files. The code has never been run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials
and no data.

## Where to get the original materials

- **The paper and its online appendix**: https://doi.org/10.1016/j.technovation.2022.102590. The authors published no code and no data.
  Section 2 of the report lists the places searched.
- **The survey answers** (the authors' 2019 survey of 300 Korean high-tech ventures, carried out by Hankook Research): not public; held by the
  authors.
- **Revenue records, 2015 to 2019**: SMINFO, the Small Business Status Information System of the Korean Ministry of SMEs and Startups,
  http://sminfo.mss.go.kr (needs a sign-in).

## Running

Python 3 with pandas and numpy; statsmodels for the tests. From `improved/`:

    python3 test/make_fake.py test/fake               # made-up files of the layout the paper describes
    python3 code/run_all.py test/fake --made-up       # the chain on the made-up files
    python3 test/test_chain.py                        # the tests and planted errors

On the real files: map their column names in `code/columns.tsv`, then
`python3 code/run_all.py <folder with survey_export.csv and sminfo_revenue.csv> --targets test/targets.tsv`.
