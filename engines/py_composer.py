#!/usr/bin/env python3
"""
py_composer.py -- reference composition engine (lxml / XSLT 1.0).

Usage:
    python3 engines/py_composer.py --templates templates/good --data data/good --out out/baseline
    python3 engines/py_composer.py --templates templates/candidate --data data/candidate --out out/candidate

Each template file "T001_policy_notice.xsl" is matched to a data record
"T001_policy_notice.xml" by shared filename stem. Composed output goes to
<out>/<stem>.xml. Compile failures and runtime errors are caught per-file
so one broken template doesn't stop the whole batch -- same as a real
batch composition run.
"""
import argparse
import json
import os
import sys
import time

from lxml import etree


def compose_one(tpl_path: str, rec_path: str, out_path: str) -> dict:
    result = {"id": os.path.splitext(os.path.basename(tpl_path))[0], "status": None, "error": None}
    try:
        xslt_doc = etree.parse(tpl_path)
        transform = etree.XSLT(xslt_doc)
    except etree.XMLSyntaxError as e:
        result["status"] = "COMPILE_ERROR"
        result["error"] = f"template parse error: {e}"
        return result
    except etree.XSLTParseError as e:
        result["status"] = "COMPILE_ERROR"
        result["error"] = f"xslt compile error: {e}"
        return result

    try:
        source_doc = etree.parse(rec_path)
        output_doc = transform(source_doc)
        if transform.error_log:
            # non-fatal warnings still get surfaced
            result["warnings"] = [str(w) for w in transform.error_log]
        with open(out_path, "wb") as f:
            f.write(etree.tostring(output_doc, pretty_print=True, xml_declaration=True, encoding="UTF-8"))
        result["status"] = "OK"
    except etree.XMLSyntaxError as e:
        result["status"] = "DATA_ERROR"
        result["error"] = f"source record parse error: {e}"
    except etree.XSLTApplyError as e:
        result["status"] = "RUNTIME_ERROR"
        result["error"] = f"transform apply error: {e}"
    except Exception as e:  # pragma: no cover - defensive catch for batch robustness
        result["status"] = "RUNTIME_ERROR"
        result["error"] = f"unexpected error: {e!r}"
    return result


def run_batch(tpl_dir: str, data_dir: str, out_dir: str) -> list:
    os.makedirs(out_dir, exist_ok=True)
    results = []
    tpl_files = sorted(f for f in os.listdir(tpl_dir) if f.endswith(".xsl"))
    for tpl_file in tpl_files:
        stem = os.path.splitext(tpl_file)[0]
        tpl_path = os.path.join(tpl_dir, tpl_file)
        rec_path = os.path.join(data_dir, stem + ".xml")
        out_path = os.path.join(out_dir, stem + ".xml")
        if not os.path.exists(rec_path):
            results.append({"id": stem, "status": "MISSING_RECORD", "error": f"no matching record at {rec_path}"})
            continue
        results.append(compose_one(tpl_path, rec_path, out_path))
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--templates", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["batch", "ondemand"], default="batch",
                     help="batch: run the whole set and report at the end (default). "
                          "ondemand: run and print per-document status immediately, "
                          "simulating one-at-a-time real-time generation.")
    args = ap.parse_args()

    start = time.time()
    results = run_batch(args.templates, args.data, args.out)
    elapsed = time.time() - start

    if args.mode == "ondemand":
        for r in results:
            print(f"[{r['status']:>14}] {r['id']}" + (f" -- {r['error']}" if r.get("error") else ""))

    ok = sum(1 for r in results if r["status"] == "OK")
    print(f"\n{ok}/{len(results)} composed successfully in {elapsed:.2f}s (mode={args.mode})")

    report_path = os.path.join(args.out, "_compose_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump({"elapsed_seconds": elapsed, "mode": args.mode, "results": results}, f, indent=2)
    print(f"Report: {report_path}")

    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
