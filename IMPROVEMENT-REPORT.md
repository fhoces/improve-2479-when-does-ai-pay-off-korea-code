# Improvement report: code for the growth regression of the study of AI adoption intensity in Korean high-tech ventures

| | |
|---|---|
| Study | When does AI pay off? AI-adoption intensity, complementary investments, and R&D strategy |
| Authors | Yong Suk Lee, Taekyun Kim, Sukwoong Choi and Wonjoon Kim, 2022 |
| Version used | Technovation 118 (2022) 102590, published journal version, with its online appendix A, https://doi.org/10.1016/j.technovation.2022.102590 |
| Census score before | 2 of 6: method described in detail: a survey of 300 Korean high-tech ventures joined to their revenue in a government database, and a regression of growth on AI adoption for 160 of them; no code or data published |
| Census score after | 3 of 6: the code now exists; it cannot run on the authors' data, which are private; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Opus 5.5 (search, code and tests; a second Opus 5.5 agent made the second check), under the census project's improvement protocol |
| Cost | 5.87 dollars at API list prices: 2.89 for the searches, the code and its checks and 2.98 for the second check and this repository |

## 1. Summary
The paper describes its method in detail, and no code or data have been published: the survey answers belong to the authors and the revenue records come from a Korean government database behind a sign-in. This improvement adds Python code, written from the paper, that goes from a survey export and a revenue file, as the paper describes them, to its main result: Table 5, column 1, where annual revenue growth is higher than in firms without AI by 0.675 (standard error 0.153) at 25 to 50 percent adoption and by 0.839 (0.193) at 50 percent or more, with nothing significant at lower levels. **It has no result: it has never been run on the authors' data, and the made-up files it was tested on give no number of the paper.** The score moves from 2 to 3 because the code now exists, and for no other reason.

## 2. What the authors published
The article and an online appendix of tables and figures (Figures A1 to A3, Tables A1 to A9). No code, no data, no questionnaire, and no statement on data access. Places searched when the study was scored (25 December 2026): the article page (refused the script), the authors' pages (two refused the script, others opened with no materials), GitHub, Zenodo, DataCite, Hugging Face, two web searches; OSF and Harvard Dataverse refused the script. Searched again on 29 December 2026: GitHub repositories and code (only copies of the citation in other people's reading lists), DataCite (nothing). No package of the authors was found.

## 3. What was improved
`code/chain.py` builds the analysis file and runs the regressions. From the survey: the sample of firms created in 2015 or before; the drop of firms with a missing answer; AI intensity as the highest of the three answers on language, image and machine-learning technology (six categories, from no adoption to 50 percent or more); five dummies for testing, 0 to 5, 5 to 25, 25 to 50 and 50 percent or more; dummies for database and cloud computing (any adoption) and for ERP (above 5 percent); firm age, the chief executive's gender, age and prior startup; dummies for business stage, valuation, business model, firm type, size at the start, 12 industries and 3 regions; the log of funding at the start. From the revenue file: revenue in 2019 and in 2015 (or the founding year, if later), joined on the business registration number; firms with no revenue leave the sample. Growth is the log change divided by the years between. The regression is ordinary least squares with robust standard errors (HC1), for Table 5 columns 1 to 4 (any AI, then each technology alone) and Table 4 columns 1 to 4 (one dummy for any adoption).

`code/run_all.py` runs everything with one command, writes the analysis file, the counts at each step of the sample, the tables and the choices used, and with `--targets test/targets.tsv` compares the result with the printed numbers. `code/columns.tsv` maps each variable to a column name, with what the question asks in our words; a holder of the real files changes only the names. `code/settings.tsv` holds every choice the paper leaves open.

`test/make_fake.py` writes made-up files of the same layout: 300 answers, 211 firms created by 2015, 37 with a missing answer, 14 closed firms with no later revenue, registration numbers written with and without hyphens, firm names shared by different firms, and firms in the revenue file that did not answer the survey. The effects of AI in these files are the generator's own values, not the paper's. `test/test_chain.py` runs the tests below.

## 4. How it was checked
All checks ran on made-up files; the results are in `test/results.txt` and `out/checks.txt`.
- The analysis file built from the raw made-up files equals the generator's own file, built by separate code: 160 firms, largest difference 2e-16.
- Coefficients and robust errors equal those of statsmodels on the generator's file, for all eight columns: largest gaps 6e-14 and 2e-14 (relative).
- The counts at each step of the sample are those of the generator: 300, 211, 174, 160.
- On a large made-up sample (16,000 firms in the regression), the estimates lie within 0.7 standard errors of the generator's own effects.
- The command stops with a clear message when an input is missing; the comparison with targets passes on its own rounded output and fails when the targets are moved 5 percent.
- Eight planted errors were each caught: firms created before 2015 only; AI intensity as the mean of the three answers; revenue joined on firm name; growth to 2018; testing counted as adoption; classical errors; ERP from any adoption; the registration number kept with its hyphens.
- A copy of the code in an empty folder made the same made-up files and the same outputs, byte for byte.
- Every alternative of every choice runs. Two of them stop on the made-up files with a clear message. Funding on a plain log scale drops every firm with no funding (13 of 211 firms are left); Table 1 prints Ln (Funding) for all 160 firms, with a minimum of 0 and a mean of 0.154, which fits ln(1 + amount) with many firms at zero. A blank funding answer read as missing drops every firm with a blank in any one source (no firm is left); it can run only on a file that writes 0 for no funding. Neither stop comes from the made-up files: on files of the paper's description the same would happen.
- A second agent, which did not write the code, wrote its own version of the main step from the paper and the note of choices fixed before any run, ran it on the same made-up files, and got the same analysis file and the same coefficients and errors to six decimals. It planted two further errors, a join on firm name built so that it raises no stop (123 firms instead of 160: caught by the counts and the analysis file) and funding as the largest source instead of the sum (caught by the analysis file and the coefficients).
- Not done: the comparison with Table 5. It needs the authors' data.

## 5. What it does not do
It does not give any number of the paper, and no number it prints on made-up files says anything about the study. It does not hold the survey questions: the questionnaire is not published, and the variables are described in our own words. It does not rebuild Tables 6 to 10 (the splits and interactions with complementary technology and R&D strategy), Table 3 (the determinants of adoption) or the robustness tables of the appendix, except that the cutoff years of Tables A2 and A3 are a switch. It does not check that a holder's files follow the layout beyond the names of the columns.

## 6. Choices the paper does not state
Each is a switch in `code/settings.tsv`, with its place in the paper; the values used are written to `out/choices.tsv`.
- Base year of the initial controls: 2014, from the definition in section 3.2.4 (the year the firm was established, or 2014 if earlier). Equation 2 writes them for 2015, which is the alternative.
- Groups of firm size at the start: those named in Table 3 (10 or less, 11 to 20, 21 to 30, 31 to 40, 41 or more). The text of section 3.2.4 names other groups; they are the alternative.
- Funding at the start: the sum over sources of amounts received up to the base year, as ln(1 + amount); unit of the amount set by a divisor; a blank amount means no funding.
- Firm age counted to 2019, the survey year. The year chosen moves every firm's age by the same amount, so it does not change the AI coefficients (checked with 2015: identical). It only changes the mean age. Table 1 prints a minimum age of 1 and a mean of 3.6, which age counted to 2019 does not give for firms created in 2015 or before; this is not settled here.
- Regions: Seoul and Gyeonggi-do, Daejeon, and the rest (footnote 7); Daejeon with Chungcheong and Incheon in the capital group are alternatives.
- Missing answers: firms with a blank in any variable of the regression leave the sample before the revenue join.
- Zero or negative revenue: the firm leaves the sample (log of zero is undefined).
- Join key: the business registration number, as ten digits of text.
- Robust errors: HC1, the default of Stata's robust option.
- Cutoff year: 2015; 2014 and 2016 (appendix Tables A2 and A3) are alternatives.

## 7. How to get the data
The survey answers are held by the authors (the survey was carried out for them by Hankook Research in 2019); access would be by request to them. The revenue records are in SMINFO, the Small Business Status Information System of the Korean Ministry of SMEs and Startups (sminfo.mss.go.kr), which needs a sign-in. Neither was obtained. The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2 and numpy 1.26; statsmodels 0.14 for the tests only. From the folder `improved/`:
- Made-up files and the tests: `python3 test/make_fake.py test/fake` then `python3 test/test_chain.py`.
- The chain on made-up files: `python3 code/run_all.py test/fake --made-up`.
- On the real files, after mapping the column names in `code/columns.tsv`: `python3 code/run_all.py <folder> --targets test/targets.tsv`. It exits 1 when 0.675 or 0.839 misses under the match rule: within 4 percent and the same sign, and, for a number of one or two digits, rounding to the printed digits.

## 9. Files
- `improved/code/`: `chain.py`, `run_all.py`, `settings.tsv`, `columns.tsv`.
- `improved/test/`: `make_fake.py`, `test_chain.py`, `targets.tsv` (the printed numbers of Tables 4 and 5), `results.txt`.
- `improved/inputs/`: `README.txt` and `SOURCES.tsv` (no data).
- `improved/out/`: outputs on made-up files (`main.txt` and `sample.txt` say so; `analysis.csv`, `tables.tsv` and `choices.tsv` come from the same run) and `checks.txt`.
- `improved/log/`: `frozen.txt` (the choices fixed before any code ran), `datacite.tsv` (the search for a package: no hit).
- Made-up input files are not included: `python3 test/make_fake.py test/fake` writes them again, the same byte for byte.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 3 of 6, does not change.
