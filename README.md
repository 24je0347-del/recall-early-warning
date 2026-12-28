# Could this car recall have been spotted earlier?

Do owner complaints about a vehicle system spike **before** NHTSA receives a recall
for it, and if so, how early? Built with Python, DuckDB (SQL), pandas and Streamlit.

## Results 
| Measure | Value |
|---|---|
| Alerts followed by a recall within 12 months | 5.7% |
| Same for a random month | 4.1% |
| Same for a random busy month | 6.5% |
| Recalls warned in advance | 1.9% |
| Median warning for correct alerts | 6 months |

**Conclusion:** Complaint spikes did better than random months, but not better
than random busy months. With this method, spikes are not a useful early warning.

## Run it

1. Python 3.10 or newer: `pip install -r requirements.txt`
2. Test the setup on fake data: `python run.py --sample`
3. From [NHTSA Datasets and APIs](https://www.nhtsa.gov/nhtsa-datasets-and-apis), download the
   five-year **complaints** files (2005 to 2026) and both **recalls** files (pre-2010 and post-2010).
   Rename `COMPLAINTS_RECEIVED_...zip` to `FLAT_CMPL_...zip`.
   Put the zips, unextracted, in `data/raw/`.
4. `python run.py` (the files are large, so give it several minutes and some free disk)
5. `streamlit run app.py`

## Method

1. Keep vehicle records for model years 2010-2022.
2. Group by make, model, model year and system (brakes, engine, ...).
3. Count unique complaints per month, by the date NHTSA **received** them.
4. Alert when a month has at least `min_count` complaints and is `k` deviations above
   the previous 12 months. Alerts within 6 months of each other count once.
5. An alert is right if a recall for the same group follows in 1-12 months.
6. Choose `k` and `min_count` on data before 2020, then report on 2020 onwards.
7. Compare with random months, including random **busy** months, to check that a
   spike says more than "this car gets many complaints".

Alerts in the 6 months after a recall are left out of precision, because recall
publicity itself can cause complaints.

## Files

| File | What it does |
|---|---|
| `src/load.py` | reads the raw files into DuckDB |
| `sql/01_clean.sql` | cleans, deduplicates, groups components |
| `sql/02_monthly.sql` | zero-filled monthly counts and rolling baseline |
| `src/detect.py` | alerts and evaluation |
| `app.py` | dashboard |
| `outputs/alerts.csv` | usable in Tableau or Power BI too |

## Limitations

- No sales figures, so popular cars naturally get more complaints.
- Matching relies on NHTSA's model names and a coarse system grouping. A match does not
  prove the complaints and the recall describe the same defect.
- Many recalls start from manufacturer testing, so complaints cannot predict all of them.
- The files are today's snapshot; records may have been edited since first filed.
- Keyword matching is simple and misses negation ("did not stall").
