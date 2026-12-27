#!/usr/bin/env python3
"""Strict CSV auditor for predeclared, balanced, paired software timings."""
import argparse
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
from math import comb
import json
import re
from pathlib import Path
import sys

HEADER = ["pair","order","baseline_ms","candidate_ms","baseline_check","candidate_check"]
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
class Invalid(Exception):
    pass

def number(raw, label):
    if not isinstance(raw,str) or len(raw)>128 or not DECIMAL.fullmatch(raw):
        raise Invalid(f"{label}: expected a finite decimal number")
    d=Decimal(raw)
    if not d.is_finite() or d<=0 or len(d.as_tuple().digits)>50 or abs(d.as_tuple().exponent)>1000:
        raise Invalid(f"{label}: positive finite number within supported precision/range required")
    return Fraction(d)

def read_rows(path, n):
    rows=[]
    with Path(path).open("r",encoding="utf-8",newline="") as f:
        reader=csv.reader(f,strict=True)
        if next(reader,None)!=HEADER:
            raise Invalid("CSV header does not match required columns")
        for row in reader:
            i=len(rows)+1
            if i>n:
                raise Invalid("more recorded pairs than declared")
            if len(row)!=len(HEADER):
                raise Invalid(f"pair {i}: expected six columns")
            pair,order,baseline,candidate,bc,cc=row
            if pair!=str(i):
                raise Invalid(f"pair {i}: IDs must be consecutive from 1; missing or duplicate pair")
            if order not in ("AB","BA"):
                raise Invalid(f"pair {i}: order must be AB or BA")
            if bc not in ("PASS","FAIL") or cc not in ("PASS","FAIL"):
                raise Invalid(f"pair {i}: check values must be PASS or FAIL")
            b=number(baseline,f"pair {i} baseline")
            c=number(candidate,f"pair {i} candidate")
            rows.append((i,order,b,c,bc,cc,baseline,candidate))
    if len(rows)!=n:
        raise Invalid(f"recorded {len(rows)} pairs, declared {n}")
    ab=sum(row[1]=="AB" for row in rows)
    ba=n-ab
    if not ab or not ba or abs(ab-ba)>1:
        raise Invalid(f"unbalanced execution order: AB={ab}, BA={ba}")
    return rows

def median(xs):
    xs=sorted(xs)
    n=len(xs)
    return xs[n//2] if n%2 else (xs[n//2-1]+xs[n//2])/2

def fmt(x):
    with localcontext() as context:
        context.prec=16
        return str(Decimal(x.numerator)/Decimal(x.denominator))

def audit(rows,threshold,alpha):
    n=len(rows)
    records=[dict(pair=i,order=o,baseline_ms=bt,candidate_ms=ct,
                  baseline_check=bc,candidate_check=cc)
              for i,o,_,_,bc,cc,bt,ct in rows]
    ab=sum(row[1]=="AB" for row in rows)
    result=dict(status="PASS",criteria=dict(declared_pairs=n,minimum_speedup=fmt(threshold),alpha=fmt(alpha)),
                order_counts={"AB":ab,"BA":n-ab},pairs=records,
                correctness_failed_pairs=[r[0] for r in rows if r[4]!="PASS" or r[5]!="PASS"],
                timing_statistics=None,failures=[],
                limitation="Conditional evidence on supplied independent paired measurements; not a runtime, deployment or hardware validation.")
    if result["correctness_failed_pairs"]:
        result["status"]="FAIL"
        result["failures"]=["correctness check failed; performance statistics withheld"]
        return result
    ratios=[r[2]/r[3] for r in rows]
    for rec,value in zip(records,ratios):
        rec["paired_speedup"]=fmt(value)
    med=median(ratios)
    groups={o:median([v for r,v in zip(rows,ratios) if r[1]==o]) for o in ("AB","BA")}
    wins=sum(r>threshold for r in ratios)
    ties=sum(r==threshold for r in ratios)
    p=Fraction(sum(comb(n,k) for k in range(wins,n+1)),2**n)
    # Exact decisions occur before display rounding.
    result["timing_statistics"]=dict(median_speedup=fmt(med),min_speedup=fmt(min(ratios)),
        max_speedup=fmt(max(ratios)),order_median_speedup={o:fmt(v) for o,v in groups.items()},
        above_threshold=wins,equal_threshold=ties,below_threshold=n-wins-ties,
        one_sided_sign_test_p=fmt(p),one_sided_sign_test_exact=str(p))
    if med<threshold:
        result["failures"].append("overall median below minimum practical speedup")
    for o,v in groups.items():
        if v<threshold:
            result["failures"].append(f"{o} median below minimum practical speedup")
    if p>alpha:
        result["failures"].append("exact sign test does not meet declared alpha")
    if result["failures"]:
        result["status"]="FAIL"
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--declared-pairs",required=True,type=int)
    p.add_argument("--minimum-speedup",required=True)
    p.add_argument("--alpha",required=True)
    args=p.parse_args()
    try:
        if not 6<=args.declared_pairs<=1000:
            raise Invalid("declared pair count must be 6..1000")
        target=number(args.minimum_speedup,"minimum speedup")
        if target<=1:
            raise Invalid("minimum speedup must exceed 1")
        alpha=number(args.alpha,"alpha")
        if alpha>=Fraction(1,2):
            raise Invalid("alpha must be greater than 0 and less than 0.5")
        result=audit(read_rows(args.csv,args.declared_pairs),target,alpha)
    except (Invalid,ValueError,ArithmeticError,OSError,UnicodeError,csv.Error) as exc:
        print(json.dumps(dict(status="INVALID",reason=str(exc)),sort_keys=True))
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if result["status"]=="PASS" else 1

if __name__=="__main__":
    sys.exit(main())
