#!/usr/bin/env python3
"""
Score the LLM and the keyword baseline against the hand-labelled gold set.

Reports, for both methods on the same 102 titles:
  - per-label precision, recall, F1
  - micro and macro averaged F1
  - exact-match accuracy of the whole label set
and, between the two human labellers:
  - Cohen's kappa per label and averaged, on the RAW labels

Gold column. Both annotators labelled the sample independently; labels_hima
and labels_atharv are those two independent passes, and the kappa reported here is 
computed between those raw passes, before reconciliation; computing it afterwards
 would return 1.0 by construction and measure nothing. The five titles we
disagreed on were then settled together by citing clauses of
LABELLING_RULES.md, which was . All five
resolved to the value already in labels_hima, so that column is the agreed
consensus set and is used as the scoring reference. No separate labels_final
column was needed, and no rescoring was required.


    pip install pandas scikit-learn
    python3 evaluate.py --gold gold_sample.csv --labels title_labels.csv
"""

import argparse
import csv
from pathlib import Path

from keyword_baseline import keyword_labels, LABELS


def split(cell):
    return [x.strip() for x in str(cell).split("|") if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", default="gold_sample.csv")
    ap.add_argument("--labels", default="title_labels.csv",
                    help="the model's output")
    ap.add_argument("--gold-column", default=None,
                    help="score against this single column (e.g. labels_final "
                         "after reconciling); default uses labels_hima")
    ap.add_argument("--outdir", default="eval")
    args = ap.parse_args()

    import pandas as pd
    from sklearn.preprocessing import MultiLabelBinarizer
    from sklearn.metrics import classification_report, cohen_kappa_score

    gold = pd.read_csv(args.gold, dtype=str).fillna("")
    model = pd.read_csv(args.labels, dtype=str).fillna("")
    model_by_title = dict(zip(model["title"].str.strip(), model["labels"]))

    gcol = args.gold_column or "labels_hima"
    if gcol not in gold.columns:
        raise SystemExit(f"column {gcol} not in {args.gold}")

    rows = gold[gold[gcol].str.strip() != ""]
    missing = len(gold) - len(rows)
    if missing:
        print(f"warning: {missing} titles have no value in {gcol}; skipped\n")

    titles   = rows["title"].str.strip().tolist()
    y_gold   = [split(v) for v in rows[gcol]]
    y_llm    = [split(model_by_title.get(t, "other")) for t in titles]
    y_kw     = [keyword_labels(t) for t in titles]

    not_found = [t for t in titles if t not in model_by_title]
    if not_found:
        print(f"warning: {len(not_found)} gold titles absent from "
              f"{args.labels}; treated as 'other'\n")

    mlb = MultiLabelBinarizer(classes=LABELS)
    Y = mlb.fit_transform(y_gold)

    out = Path(args.outdir); out.mkdir(parents=True, exist_ok=True)
    report_rows = []

    for name, pred in (("LLM", y_llm), ("keyword", y_kw)):
        P = mlb.transform(pred)
        print("=" * 62)
        print(f"{name}  (n = {len(titles)}, gold column = {gcol})")
        print("=" * 62)
        print(classification_report(Y, P, target_names=LABELS,
                                    zero_division=0, digits=3))
        exact = sum(1 for g, p in zip(y_gold, pred)
                    if sorted(set(g)) == sorted(set(p)))
        print(f"exact-match accuracy: {exact}/{len(titles)} "
              f"= {exact/len(titles):.3f}\n")

        rep = classification_report(Y, P, target_names=LABELS, zero_division=0,
                                    output_dict=True)
        for lab in LABELS:
            d = rep.get(lab, {})
            report_rows.append({
                "method": name, "label": lab,
                "precision": round(d.get("precision", 0), 3),
                "recall":    round(d.get("recall", 0), 3),
                "f1":        round(d.get("f1-score", 0), 3),
                "support":   int(d.get("support", 0)),
            })
        for avg in ("micro avg", "macro avg"):
            d = rep.get(avg, {})
            report_rows.append({
                "method": name, "label": avg,
                "precision": round(d.get("precision", 0), 3),
                "recall":    round(d.get("recall", 0), 3),
                "f1":        round(d.get("f1-score", 0), 3),
                "support":   int(d.get("support", 0)),
            })

    # ------------------------------------------------ inter-annotator agreement
    if "labels_atharv" in gold.columns and gold["labels_atharv"].str.strip().any():
        both = gold[(gold["labels_hima"].str.strip() != "") &
                    (gold["labels_atharv"].str.strip() != "")]
        A = mlb.transform([split(v) for v in both["labels_hima"]])
        B = mlb.transform([split(v) for v in both["labels_atharv"]])
        print("=" * 62)
        print(f"Cohen's kappa, Hima vs Atharv  (n = {len(both)}, raw labels)")
        print("=" * 62)
        kappas = []
        for i, lab in enumerate(LABELS):
            if A[:, i].sum() == 0 and B[:, i].sum() == 0:
                print(f"  {lab:<16}    —  (neither labeller used it)")
                continue
            k = cohen_kappa_score(A[:, i], B[:, i])
            kappas.append(k)
            print(f"  {lab:<16}{k:>7.3f}")
        if kappas:
            print(f"\n  mean kappa across used labels: {sum(kappas)/len(kappas):.3f}")
        agree = sum(1 for a, b in zip(both["labels_hima"], both["labels_atharv"])
                    if sorted(set(split(a))) == sorted(set(split(b))))
        print(f"  whole-label-set agreement: {agree}/{len(both)} "
              f"= {agree/len(both):.3f}")

        dis = [(t, a, b) for t, a, b in zip(both["title"], both["labels_hima"],
                                            both["labels_atharv"])
               if sorted(set(split(a))) != sorted(set(split(b)))]
        if dis:
            with (out / "disagreements.csv").open("w", newline="",
                                                  encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["title", "labels_hima", "labels_atharv"])
                w.writerows(dis)
            print(f"\n  {len(dis)} disagreements -> {out/'disagreements.csv'}")
            print("  settle these together, add a labels_final column, then")
            print("  re-run with --gold-column labels_final")
    else:
        print("labels_atharv is empty — kappa skipped. Both columns must be "
              "filled independently first.")

    with (out / "llm_metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["method", "label", "precision",
                                           "recall", "f1", "support"])
        w.writeheader(); w.writerows(report_rows)
    print(f"\nwrote {out/'llm_metrics.csv'}")


if __name__ == "__main__":
    main()