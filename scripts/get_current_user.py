import sys
import os
import json
import urllib.request

# SECURITY MANIFEST:
#   Environment variables accessed: SPLITWISE_API_KEY (only)
#   External endpoints called: https://secure.splitwise.com/ (only)
#   Local files read: none
#   Local files written: none

def main():
    token = os.environ.get("SPLITWISE_API_KEY")
    if not token:
        print("ERROR: SPLITWISE_API_KEY environment variable not set.")
        sys.exit(1)

    url = "https://secure.splitwise.com/api/v3.0/get_current_user"
    req = urllib.request.Request(url)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "SplitwiseSkill/1.0")

    try:
        with urllib.request.urlopen(req) as res:
            data = json.load(res)
            user = data.get("user", {})
            print(json.dumps({
                "id": user.get("id"),
                "first_name": user.get("first_name"),
                "last_name": user.get("last_name"),
                "email": user.get("email"),
            }, indent=2))
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
