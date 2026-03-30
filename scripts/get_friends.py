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
    parser = argparse.ArgumentParser(description="List Splitwise friends, optionally filtering by name")
    parser.add_argument("--name", help="Filter friends by name (case-insensitive partial match)")
    args = parser.parse_args()

    token = os.environ.get("SPLITWISE_API_KEY")
    if not token:
        print("ERROR: SPLITWISE_API_KEY environment variable not set.")
        sys.exit(1)

    url = "https://secure.splitwise.com/api/v3.0/get_friends"
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "SplitwiseSkill/1.0")

    try:
        with urllib.request.urlopen(req) as res:
            data = json.load(res)
            friends = data.get("friends", [])

            results = []
            for f in friends:
                full_name = f"{f.get('first_name', '')} {f.get('last_name', '')}".strip()
                entry = {
                    "id": f.get("id"),
                    "name": full_name,
                    "email": f.get("email"),
                }
                if args.name:
                    if args.name.lower() in full_name.lower() or args.name.lower() in (f.get("email") or "").lower():
                        results.append(entry)
                else:
                    results.append(entry)

            print(json.dumps(results, indent=2))
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
