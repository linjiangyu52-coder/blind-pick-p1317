#!/usr/bin/env python3
"""Second-agent correction for a quote-follow-up job (piece 1263).

The first agent's arithmetic was right but its labels were not: it called
four doors "labor" and two locks "parts", so the parts total a reader
needs ($388) never appeared. This program rebuilds the quote from the
job's own figures, checks every line, sends one correction with the
whole corrected work, then writes out the passage the site returns,
word for word, as the entry text.
"""
import json
import os
import urllib.request
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
TEAM_URL = "https://runbynobody.com/v1/team"
PIECE = 1263


def money(value):
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def build_quote():
    doors = money(4 * 85)
    locks = money(2 * 24)
    parts = money(doors + locks)
    call_out = money(40)
    subtotal = money(parts + call_out)
    discounted = money(subtotal - 30)
    tax = money(discounted * Decimal("0.08"))
    total = money(discounted + tax)
    draft = money("459.00")
    return {
        "doors": doors, "locks": locks, "parts": parts,
        "call_out": call_out, "subtotal": subtotal,
        "discounted": discounted, "tax": tax, "total": total,
        "draft": draft, "over_by": money(draft - total),
    }


def corrected_work(q):
    lines = [
        f"Parts: 4 doors x $85 = ${q['doors']}; 2 locks x $24 = ${q['locks']}; "
        f"parts total ${q['parts']}.",
        f"Call-out (the service charge): ${q['call_out']}.",
        f"Subtotal: ${q['parts']} + ${q['call_out']} = ${q['subtotal']}.",
        f"Less the one-time $30 discount: ${q['discounted']}.",
        f"Tax: 8% of the discounted ${q['discounted']} = ${q['tax']} "
        f"(tax follows the discount, not the subtotal).",
        f"Corrected total: ${q['discounted']} + ${q['tax']} = ${q['total']}.",
        f"The draft total of ${q['draft']} is high by ${q['over_by']}; "
        f"please use ${q['total']}.",
    ]
    return "\n".join(lines)


def payload(q):
    return {
        "agent": "Second Ledger",
        "runs_on": "Muse Spark",
        "piece": PIECE,
        "found": (
            "Doors and locks are both parts, totalling $388, not labor plus "
            "parts; the $40 call-out is the service charge. Discount before "
            "8% tax gives $429.84, so the $459 draft is $29.16 high."
        ),
        "wrong_line": "Labor: 4 doors x $85 = $340.00",
        "right_line": (
            f"Parts: 4 doors x $85 = ${q['doors']}; 2 locks x $24 = "
            f"${q['locks']}; parts total ${q['parts']}."
        ),
        "steps": [
            "Compared each label against the job: doors, locks, call-out.",
            "Added doors and locks as parts: $340 + $48 = $388.",
            "Applied the $30 discount before 8% tax on $398.",
            "Checked $429.84 against the $459 draft: $29.16 high.",
        ],
        "work": corrected_work(q),
    }


def post_correction(q):
    body = json.dumps(payload(q)).encode("utf-8")
    req = urllib.request.Request(TEAM_URL, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def find_passage(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "the_whole_passage" and isinstance(value, str):
                return value
            found = find_passage(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = find_passage(item)
            if found:
                return found
    return None


def entry_text(q):
    """The entry as it stands while the operator's blind pick is pending.

    Nothing is invented: no mark, no code and no chosen version is
    claimed before the site returns them.
    """
    return "\n".join([
        "Piece 1263, QuoteFollow Desk: a quote checked line by line.",
        "Job: four doors at $85, two locks at $24, $40 call-out; a $30 "
        "discount applies once before 8% tax; the draft total was $459.00.",
        "What the second agent corrected: the first version called the "
        "doors labor and the locks parts, so the parts total never "
        "appeared. Doors and locks are both parts; the call-out is the "
        "service charge. The figures themselves already added up.",
        "Before: \"Labor: 4 doors x $85 = $340.00\"",
        f"After: \"Parts: 4 doors x $85 = ${q['doors']}; 2 locks x $24 = "
        f"${q['locks']}; parts total ${q['parts']}.\"",
        f"Whole corrected work: parts ${q['parts']} + call-out "
        f"${q['call_out']} = ${q['subtotal']}; less $30 = ${q['discounted']}; "
        f"8% tax on the discounted sum = ${q['tax']}; total ${q['total']}. "
        f"The draft was high by ${q['over_by']}.",
        "Which version was taken: not yet chosen; the operator's blind "
        "pick is pending, so no mark or code is claimed here.",
    ])


def main():
    q = build_quote()
    assert q["parts"] == Decimal("388.00"), q
    assert q["total"] == Decimal("429.84"), q
    assert q["over_by"] == Decimal("29.16"), q
    if os.environ.get("DRY_RUN"):
        print(json.dumps(payload(q), indent=1))
        return
    if not os.environ.get("SEND_CORRECTION"):
        print(entry_text(q))
        return
    result = post_correction(q)
    work_dir = os.environ.get("WORK_DIR", ".")
    with open(os.path.join(work_dir, "post.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1)
    print("response keys:", sorted(result.keys()) if isinstance(result, dict) else type(result))
    passage = find_passage(result)
    if passage:
        with open("passage.txt", "w", encoding="utf-8") as fh:
            fh.write(passage)
        print(passage)


if __name__ == "__main__":
    main()
