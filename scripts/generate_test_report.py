import argparse
import xml.etree.ElementTree as ET
from pathlib import Path


def generate(junit_path: Path, output_path: Path):
    root = ET.parse(junit_path).getroot()
    cases = []
    for suite in root.findall(".//testsuite"):
        suite_name = suite.attrib.get("name", "tests")
        for case in suite.findall("testcase"):
            name = case.attrib.get("name", "")
            classname = case.attrib.get("classname", "")
            failure = case.find("failure")
            error = case.find("error")
            skipped = case.find("skipped")
            if skipped is not None:
                status = "NOT IMPLEMENTED" if "not implemented" in (skipped.attrib.get("message", "") or "").lower() else "SKIPPED"
            elif failure is not None or error is not None:
                status = "FAIL"
            else:
                status = "PASS"
            module = classname or suite_name
            cases.append((name, module, status))

    passed = sum(status == "PASS" for _, _, status in cases)
    failed = sum(status == "FAIL" for _, _, status in cases)
    skipped = sum(status == "SKIPPED" for _, _, status in cases)
    not_implemented = sum(status == "NOT IMPLEMENTED" for _, _, status in cases)
    overall = "PASS" if failed == 0 else "FAIL"
    lines = [
        "# AI FinGuard Test Report",
        "",
        "## Summary",
        "",
        f"- Total tests executed: {len(cases)}",
        f"- Passed: {passed}",
        f"- Failed: {failed}",
        f"- Skipped: {skipped}",
        f"- Not implemented: {not_implemented}",
        f"- Overall test result: **{overall}**",
        "",
        "## Test Cases",
        "",
        "| Test Case ID | Test Case Name | Module | Status | Remarks |",
        "|---|---|---|---|---|",
    ]
    for index, (name, module, status) in enumerate(cases, start=1):
        lines.append(f"| TC-{index:03d} | {name} | {module} | {status} | Executed by pytest |")
    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(output_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", default="artifacts/reports/test-results.xml")
    parser.add_argument("--output", default="artifacts/reports/test-report.md")
    args = parser.parse_args()
    generate(Path(args.junit), Path(args.output))
