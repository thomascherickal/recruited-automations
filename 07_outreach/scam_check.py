"""Chapter 7 automation: the Scam Check. Rules for the warning signs in the chapter.

It flags risk. It cannot clear a message as safe, so you still check anything
that matters through the company's own website.
"""
import argparse
import json
import pathlib
import re
import sys

RULES = {
    "asks for money": r"\b(fee|deposit|pay (for|a)|registration charge|processing charge|security amount)\b",
    "asks for sensitive documents early": r"\b(passport|aadhaar|pan card|bank (account|details)|ssn|social security)\b",
    "moves you off the platform": r"\b(whatsapp|telegram|signal app|text me on)\b",
    "pressure to decide fast": r"\b(within (an|one|1) hour|immediately|act now|today only|urgent(ly)?)\b",
    "pay that sounds too good": r"\b(earn|salary of) .{0,20}(per (day|week)|weekly) .{0,20}(from home|no experience)\b",
}


def check(message, sender=None, company_domain=None):
    low = message.lower()
    flags = [name for name, rx in RULES.items() if re.search(rx, low)]
    if sender and company_domain:
        domain = sender.rsplit("@", 1)[-1].lower()
        if domain != company_domain.lower() and not domain.endswith("." + company_domain.lower()):
            flags.append("email domain does not match the company")
    risk = "high" if len(flags) >= 2 else "medium" if flags else "low"
    return {"risk": risk, "flags": flags}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Flag common fake-job warning signs in a message.")
    ap.add_argument("message_file")
    ap.add_argument("--sender", help="The sender's email address")
    ap.add_argument("--company-domain", help="The company's real domain, e.g. example.com")
    a = ap.parse_args(argv)
    report = check(pathlib.Path(a.message_file).read_text(encoding="utf-8"), a.sender, a.company_domain)
    print(json.dumps(report, indent=2))
    return 0 if report["risk"] == "low" else 1


if __name__ == "__main__":
    sys.exit(main())
