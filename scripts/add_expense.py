import sys
import os
import json
import argparse
import urllib.request
import urllib.parse

# SECURITY MANIFEST:
#   Environment variables accessed: SPLITWISE_API_KEY (only)
#   External endpoints called: https://secure.splitwise.com/ (only)
#   Local files read: none
#   Local files written: none

# ---------------------------------------------------------------------------
# Split logic
# ---------------------------------------------------------------------------
# --split_with accepts a comma-separated list of participant entries.
# Each entry is either:
#   <user_id>                   (for equal splits)
#   <user_id>:<value>           (for percentage or exact splits)
#
# The payer (--payer_id) is ALWAYS included.  You do NOT need to repeat the
# payer in --split_with unless you want to specify their share explicitly.
#
# --split_type:
#   equal      (default) — total cost is divided equally among payer + all
#                          participants listed in --split_with.
#   percentage — values in --split_with are percentages that must sum to 100.
#                The payer's percentage = 100 - sum(others).
#                Example: --payer_id 1 --split_with "2:40,3:10" means
#                         payer owes 50%, person 2 owes 40%, person 3 owes 10%.
#   exact      — values in --split_with are exact owed amounts.
#                The payer's owed share = total - sum(others).
#                Example: --payer_id 1 --split_with "2:30.00,3:20.00" and
#                         --cost 100 means payer owes $50, 2 owes $30, 3 owes $20.
# ---------------------------------------------------------------------------


def parse_participants(split_with_str):
    """
    Returns list of (user_id, value_or_None) tuples.
    value_or_None is None when no value was provided (equal split).
    """
    participants = []
    for entry in split_with_str.split(","):
        entry = entry.strip()
        if not entry:
            continue
        if ":" in entry:
            uid, val = entry.split(":", 1)
            participants.append((uid.strip(), float(val.strip())))
        else:
            participants.append((entry.strip(), None))
    return participants


def build_user_shares(payer_id, participants, cost_float, split_type):
    """
    Returns a list of dicts: {user_id, paid_share, owed_share}
    Index 0 is always the payer.
    """
    # Collect all participant user_ids (excluding payer; will be prepended)
    others = [(uid, val) for uid, val in participants if uid != payer_id]

    if split_type == "equal":
        n = 1 + len(others)  # payer + others
        share = round(cost_float / n, 2)
        # Adjust last share for rounding
        remainder = round(cost_float - share * n, 2)
        shares = []
        shares.append({
            "user_id": payer_id,
            "paid_share": cost_float,
            "owed_share": share,
        })
        for i, (uid, _) in enumerate(others):
            s = share if i < len(others) - 1 else share + remainder
            shares.append({
                "user_id": uid,
                "paid_share": 0.0,
                "owed_share": s,
            })
        return shares

    elif split_type == "percentage":
        other_pct = sum(val for _, val in others)
        if other_pct >= 100:
            print("ERROR: Sum of other participants' percentages must be less than 100.")
            sys.exit(1)
        payer_pct = 100.0 - other_pct
        shares = []
        shares.append({
            "user_id": payer_id,
            "paid_share": cost_float,
            "owed_share": round(cost_float * payer_pct / 100, 2),
        })
        for uid, pct in others:
            shares.append({
                "user_id": uid,
                "paid_share": 0.0,
                "owed_share": round(cost_float * pct / 100, 2),
            })
        # Fix rounding so owed shares sum exactly to cost
        total_owed = sum(s["owed_share"] for s in shares)
        diff = round(cost_float - total_owed, 2)
        shares[0]["owed_share"] = round(shares[0]["owed_share"] + diff, 2)
        return shares

    elif split_type == "exact":
        other_total = sum(val for _, val in others)
        if other_total > cost_float:
            print("ERROR: Sum of other participants' exact shares exceeds total cost.")
            sys.exit(1)
        payer_owed = round(cost_float - other_total, 2)
        shares = []
        shares.append({
            "user_id": payer_id,
            "paid_share": cost_float,
            "owed_share": payer_owed,
        })
        for uid, amt in others:
            shares.append({
                "user_id": uid,
                "paid_share": 0.0,
                "owed_share": round(amt, 2),
            })
        return shares

    else:
        print(f"ERROR: Unknown split_type '{split_type}'. Use equal, percentage, or exact.")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Add a configurable expense to Splitwise",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Equal 3-way split
  python3 add_expense.py --cost 90.00 --desc "Dinner" \\
      --payer_id 111 --split_with "222,333"

  # 60/40 split between payer and one friend
  python3 add_expense.py --cost 100.00 --desc "Rent" \\
      --payer_id 111 --split_with "222:40" --split_type percentage

  # Exact amounts for 3 people
  python3 add_expense.py --cost 100.00 --desc "Groceries" \\
      --payer_id 111 --split_with "222:30.00,333:20.00" --split_type exact
        """,
    )
    parser.add_argument("--cost", required=True, help="Total cost (e.g. '45.00')")
    parser.add_argument("--desc", required=True, help="Expense description")
    parser.add_argument("--payer_id", required=True, help="User ID of the person who paid")
    parser.add_argument(
        "--split_with",
        required=True,
        help=(
            "Comma-separated participant user IDs. "
            "For percentage/exact splits append :<value> to each ID, e.g. '222:40,333:30'. "
            "The payer's share is inferred automatically."
        ),
    )
    parser.add_argument(
        "--split_type",
        default="equal",
        choices=["equal", "percentage", "exact"],
        help="How to split: equal (default), percentage, or exact amounts",
    )
    parser.add_argument("--group_id", help="Optional Splitwise group ID")
    parser.add_argument("--currency", default="USD", help="Currency code (default: USD)")
    parser.add_argument("--via", help="Appends '(via <name>)' to the description")

    args = parser.parse_args()

    token = os.environ.get("SPLITWISE_API_KEY")
    if not token:
        print("ERROR: SPLITWISE_API_KEY environment variable not set.")
        sys.exit(1)

    cost_float = float(args.cost)
    participants = parse_participants(args.split_with)
    shares = build_user_shares(args.payer_id, participants, cost_float, args.split_type)

    description = args.desc
    if args.via:
        description = f"{description} (via {args.via})"

    data = {
        "cost": f"{cost_float:.2f}",
        "description": description,
        "currency_code": args.currency,
    }

    if args.group_id:
        data["group_id"] = args.group_id

    for i, s in enumerate(shares):
        data[f"users__{i}__user_id"] = s["user_id"]
        data[f"users__{i}__paid_share"] = f"{s['paid_share']:.2f}"
        data[f"users__{i}__owed_share"] = f"{s['owed_share']:.2f}"

    encoded_data = urllib.parse.urlencode(data).encode("utf-8")
    url = "https://secure.splitwise.com/api/v3.0/create_expense"
    req = urllib.request.Request(url, data=encoded_data, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "SplitwiseSkill/1.0")

    try:
        with urllib.request.urlopen(req) as res:
            response_data = json.load(res)
            expense = (response_data.get("expenses") or [{}])[0]
            print(json.dumps({
                "id": expense.get("id"),
                "description": expense.get("description"),
                "cost": expense.get("cost"),
                "currency_code": expense.get("currency_code"),
                "created_at": expense.get("created_at"),
                "users": [
                    {
                        "user_id": u.get("user_id"),
                        "paid_share": u.get("paid_share"),
                        "owed_share": u.get("owed_share"),
                    }
                    for u in expense.get("users", [])
                ],
            }, indent=2))
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"ERROR {e.code}: {body}")
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
