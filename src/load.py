"""Read NHTSA's tab-delimited flat files (no header row) into DuckDB."""
import csv

import duckdb
import pandas as pd

# column position (0-based) -> name. Only the fields this project needs.
CMPL_COLS = {1: "odino", 3: "make", 4: "model", 5: "model_year", 6: "crash",
             8: "fire", 11: "component", 16: "received", 19: "description",
             45: "prod_type"}
RCL_COLS = {1: "campno", 2: "make", 3: "model", 4: "model_year", 6: "component",
            10: "recall_type", 15: "received"}


def read_chunks(path, cols):
    return pd.read_csv(
        path, sep="\t", header=None, usecols=list(cols), dtype=str,
        encoding="latin-1", quoting=csv.QUOTE_NONE, on_bad_lines="warn",
        chunksize=200_000, compression="infer",
    )


def load_table(con, table, files, cols, type_col, min_year, max_year):
    names = [cols[i] for i in sorted(cols)]
    con.execute(f"DROP TABLE IF EXISTS {table}")
    con.execute(f"CREATE TABLE {table} ({', '.join(n + ' VARCHAR' for n in names)})")
    for path in files:
        print(f"Loading {path.name} ...")
        for chunk in read_chunks(path, cols):
            chunk = chunk.rename(columns=cols)[names]
            year = pd.to_numeric(chunk["model_year"], errors="coerce")
            keep = (chunk[type_col] == "V") & year.between(min_year, max_year)
            con.register("chunk", chunk[keep])
            con.execute(f"INSERT INTO {table} SELECT * FROM chunk")
            con.unregister("chunk")
    rows = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"  {table}: {rows:,} vehicle rows kept")
    if rows == 0:
        raise SystemExit(f"No rows in {table}. Check the files in the data folder.")


def load(data_dir, db_path, min_year, max_year):
    def find(prefix):
        files = sorted(p for p in data_dir.glob(f"{prefix}*")
                       if p.suffix.lower() in {".zip", ".txt"})
        # if a file is there both zipped and unzipped, read it only once
        unique = {p.stem.upper(): p for p in files}
        if not unique:
            raise SystemExit(f"Put {prefix}*.zip in {data_dir} first (see README).")
        return list(unique.values())

    con = duckdb.connect(str(db_path))
    load_table(con, "complaints_raw", find("FLAT_CMPL"), CMPL_COLS,
               "prod_type", min_year, max_year)
    load_table(con, "recalls_raw", find("FLAT_RCL"), RCL_COLS,
               "recall_type", min_year, max_year)
    return con
