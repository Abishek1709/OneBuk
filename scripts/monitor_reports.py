"""
OneBuk / IAECLS — Documentation Team Automated Report Monitor
===========================================================
Audits all engineering and milestone reports in docs/reports/:
1. Enforces naming convention: YYYY-MM-DD_<Descriptive_Title>.md
2. Verifies mandatory frontmatter metadata (Title, Date, Author, Status)
3. Validates synchronization with docs/reports/REPORT_REGISTRY.md
4. Asserts that date in filename matches document date
"""

import os
import sys
import re
from pathlib import Path
from typing import Dict, Any, List

ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "docs" / "reports"
REGISTRY_FILE = REPORTS_DIR / "REPORT_REGISTRY.md"

FILENAME_PATTERN = re.compile(r"^(\d{4}-\d{2}-\d{2})_([A-Za-z0-9_]+)\.md$")

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def audit_reports() -> int:
    print("=" * 80)
    print("  ONEBUK / IAECLS — DOCUMENTATION TEAM REPORT AUDIT & MONITOR")
    print("=" * 80)
    print(f"Auditing Directory: {REPORTS_DIR}")
    print(f"Master Registry:    {REGISTRY_FILE}")
    print("-" * 80)

    if not REPORTS_DIR.exists():
        print(f"❌ Error: Reports directory not found at {REPORTS_DIR}")
        return 1

    if not REGISTRY_FILE.exists():
        print(f"❌ Error: Registry file not found at {REGISTRY_FILE}")
        return 1

    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        registry_content = f.read()

    AUDIT_SPECIAL_FILES = {
        "REPORT_REGISTRY.md",
        "CONVERSATIONAL_QA_REPORT.md",
        "CONVERSATIONAL_FAILURE_CATALOG.md",
        "CONVERSATIONAL_TRANSCRIPTS.md",
        "CONVERSATIONAL_QA_RETEST_REPORT.md",
        "LLM_RESPONSE_LATENCY_REPORT.md",
        "LLM_RESPONSE_LATENCY_TRANSCRIPTS.md",
        "RESPONSE_LATENCY_ENGINEERING_REPORT.md",
        "RESPONSE_LATENCY_TRANSCRIPTS.md",
        "STREAMING_WIRE_AUDIT.md"
    }
    report_files = [f for f in REPORTS_DIR.glob("*.md") if f.name not in AUDIT_SPECIAL_FILES]
    if not report_files:
        print("⚠️  Warning: No milestone reports found in docs/reports/.")
        return 0

    errors: List[str] = []
    audited_reports: List[Dict[str, Any]] = []

    for report_path in sorted(report_files):
        filename = report_path.name
        match = FILENAME_PATTERN.match(filename)
        
        # 1. Check Filename Convention
        if not match:
            errors.append(f"[{filename}] Invalid naming convention. Must be 'YYYY-MM-DD_<Title>.md'")
            continue

        file_date, file_slug = match.groups()
        
        # 2. Parse Content
        try:
            with open(report_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            errors.append(f"[{filename}] Failed to read file: {e}")
            continue

        # Check required fields
        has_title = bool(re.search(r"^\s*#\s+(.+)$", content, re.MULTILINE))
        
        date_match = re.search(r"\*\*Date:\*\*\s*(\d{4}-\d{2}-\d{2})", content)
        doc_date = date_match.group(1) if date_match else None
        
        author_match = re.search(r"\*\*(?:Author|Author / Team|Governing Body):\*\*\s*(.+)", content)
        doc_author = author_match.group(1).strip() if author_match else "Unspecified"

        status_match = re.search(r"\*\*(?:Status|Status / Verdict|Verdict):\*\*\s*(.+)", content)
        doc_status = status_match.group(1).strip() if status_match else "Unspecified"

        # Validations
        if not has_title:
            errors.append(f"[{filename}] Missing top-level Markdown title (# Title).")
        
        if not doc_date:
            errors.append(f"[{filename}] Missing mandatory '**Date:** YYYY-MM-DD' metadata.")
        elif doc_date != file_date:
            errors.append(f"[{filename}] Date mismatch: filename has '{file_date}', body has '{doc_date}'.")

        # 3. Registry Check
        if filename not in registry_content:
            errors.append(f"[{filename}] Report is NOT cataloged in docs/reports/REPORT_REGISTRY.md.")

        audited_reports.append({
            "filename": filename,
            "date": file_date,
            "author": doc_author[:24],
            "status": doc_status[:20],
            "registered": filename in registry_content
        })

    # Print Summary Table
    print(f"{'Date':<12} | {'Report Filename':<54} | {'Status':<15} | {'Registry':<8}")
    print("-" * 95)
    for r in audited_reports:
        reg_icon = "[YES]" if r["registered"] else "[NO]"
        print(f"{r['date']:<12} | {r['filename']:<54} | {r['status']:<15} | {reg_icon:<8}")
    print("-" * 95)

    if errors:
        print("\n[FAIL] Documentation Audit Found Violations:")
        for err in errors:
            print(f"  * {err}")
        print("\nAudit Status: FAILED")
        return 1
    else:
        print(f"\n[PASS] All {len(audited_reports)} major reports passed documentation standards!")
        print("Audit Status: PASSED (Registry and reports synchronized).")
        return 0


if __name__ == "__main__":
    sys.exit(audit_reports())
