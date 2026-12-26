#!/usr/bin/env python3
"""Check companies.csv, compare its counts with the words on the page, and put the data into index.html.

usage: python3 build.py
It stops, and writes nothing, if a line contradicts itself or the page says something other than the data. It does not compare a figure
with a filing. Python 3 alone is enough. Written with AI assistance (Claude Opus 5.6, Anthropic)."""
import csv
import io
import pathlib
import re
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
BLOCK = re.compile(r"(const CSV = `)(.*?)(`;)", re.DOTALL)


def number(s):
    return float(s) if s else None


def check_lines(lines):
    """Name every line that contradicts itself."""
    wrong, seen = [], set()
    for r in lines:
        who = r["tickers"]
        if r["cik"] in seen:
            wrong.append(f"{who}: two lines for one company")
        seen.add(r["cik"])
        tsr, peer, ahead = number(r["tsr"]), number(r["peer"]), number(r["ahead_by"])
        if None in (tsr, peer, ahead) or abs(tsr - peer - ahead) > 0.0001:
            wrong.append(f"{who}: ahead_by is not tsr less peer")
        first, last, count = int(r["first_fiscal_year"]), int(r["fiscal_year"]), int(r["fiscal_years"])
        if not 1 <= count <= last - first + 1:
            wrong.append(f"{who}: {count} years from {first} to {last}")
        if count == 1 and r["ceos_newest_year"] == "1" and r["granted_usd"] and number(r["granted_usd"]) != number(r["granted_all_years_usd"]):
            wrong.append(f"{who}: one year, but the sum is another figure")
        if r["accession"].replace("-", "") not in r["filing"]:
            wrong.append(f"{who}: the address does not belong to the filing")
        if r["filed"] <= r["year_end"]:
            wrong.append(f"{who}: filed before the year ended")
    return wrong


def highest(lines, key):
    """How many are in the highest quarter by one figure, and how many of them beat their peer index."""
    cut = statistics.quantiles([number(r[key]) for r in lines], n=4, method="inclusive")[2]
    top = [r for r in lines if number(r[key]) >= cut]
    return len(top), sum(number(r["ahead_by"]) > 0 for r in top)


def check_page(page, lines):
    """Name every count of the page that the data do not give."""
    paid, granted = highest(lines, "cap_all_years_usd"), highest(lines, "granted_all_years_usd")
    want = (f"for {len(lines)} companies",
            f'Of the {paid[0]} companies with the highest pay "actually paid", {paid[1]} beat their own peer index',
            f"Of the {granted[0]} with the highest granted pay, {granted[1]} did",
            f"Among all {len(lines)} it was {sum(number(r['ahead_by']) > 0 for r in lines)}")
    return [f"index.html does not say: {w}" for w in want if w not in page]


def main():
    text = (HERE / "companies.csv").read_text(encoding="utf-8").rstrip("\n")
    page = (HERE / "index.html").read_text(encoding="utf-8")
    lines = list(csv.DictReader(io.StringIO(text)))
    wrong = check_lines(lines) + check_page(page, lines)
    if re.search(r"`|\\|\$\{|</", text):
        wrong.append("companies.csv holds a sign that would break the page")
    if len(BLOCK.findall(page)) != 1:
        wrong.append("index.html has no single place for the data")
    if wrong:
        sys.exit("nothing written:\n  " + "\n  ".join(wrong))
    (HERE / "index.html").write_text(BLOCK.sub(lambda m: m[1] + text + m[3], page), encoding="utf-8")
    print(f"{len(lines)} companies checked and put into index.html. The figures were not compared with the filings here.")


if __name__ == "__main__":
    main()
