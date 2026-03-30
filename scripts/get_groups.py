import sys
import os
import json
import argparse
import urllib.request

# SECURITY MANIFEST:
#   Environment variables accessed: SPLITWISE_API_KEY (only)
#   External endpoints called: https://secure.splitwise.com/ (only)
#   Local files read: none
#   Local files written: none

def main():
    parser = argparse.ArgumentParser(description="List Splitwise groups, optionally filtering by name")
    parser.add_argument("--name", help="Filter groups by name (case-insensitive partial match)")
    args = parser.parse_args()

    token = os.environ.get("SPLITWISE_API_KEY")
    if not token:
        print("ERROR: SPLITWISE_API_KEY environment variable not set.")
        sys.exit(1)

    url = "https://secure.splitwise.com/api/v3.0/get_groups"
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "SplitwiseSkill/1.0")

    try:
        with urllib.request.urlopen(req) as res:
            data = json.load(res)
            groups = data.get("groups", [])

            results = []
            for g in groups:
                members = [
                    {
                        "id": m.get("id"),
                        "name": f"{m.get('first_name', '')} {m.get('last_name', '')}".strip(),
                        "email": m.get("email"),
                    }
                    for m in g.get("members", [])
                ]
                entry = {
                    "id": g.get("id"),
                    "name": g.get("name"),
                    "members": members,
                }
                if args.name:
                    if args.name.lower() in (g.get("name") or "").lower():
                        results.append(entry)
                else:
                    results.append(entry)

            print(json.dumps(results, indent=2))
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
