---
name: splitwise
description: Create and manage Splitwise expenses. Use this skill when the user wants to log an expense, split a bill (any ratio), or look up friends/groups by name.
homepage: https://github.com/mohammedfaizulislam/splitwise-skill
metadata:
  clawdbot:
    emoji: "💸"
    requires:
      env: ["SPLITWISE_API_KEY"]
    primaryEnv: "SPLITWISE_API_KEY"
    files: ["scripts/*"]
---

# Splitwise Skill

Full-featured Splitwise skill that supports flexible splits across any number of people, friend/group lookup by name, and configurable split ratios.

## Requirements

- `SPLITWISE_API_KEY`: Long-lived User Token from the [Splitwise Developer Console](https://secure.splitwise.com/apps).

## External Endpoints

| URL | Purpose | Data Sent |
|-----|---------|-----------|
| `https://secure.splitwise.com/api/v3.0/get_current_user` | Get authenticated user's ID and info | Auth header only |
| `https://secure.splitwise.com/api/v3.0/get_friends` | List/search friends | Auth header only |
| `https://secure.splitwise.com/api/v3.0/get_groups` | List/search groups | Auth header only |
| `https://secure.splitwise.com/api/v3.0/create_expense` | Create a new expense | Cost, description, user IDs, shares, group ID |

## Agent Workflow

### Step 1 — Resolve names to IDs (when needed)

If the user provides **friend names** instead of numeric IDs, call `get_friends.py` first.
If the user provides a **group name** instead of a numeric ID, call `get_groups.py` first.
If you need the **current user's ID** (e.g., for "I paid"), call `get_current_user.py`.

You may need to call multiple scripts before calling `add_expense.py`.

### Step 2 — Create the expense

Once all IDs are resolved, call `add_expense.py` with the full parameters.

---

## Tools

### 1. Get Current User

Returns the authenticated user's ID, name, and email.

```bash
python3 {baseDir}/scripts/get_current_user.py
```

**Output:** `{ "id", "first_name", "last_name", "email" }`

---

### 2. Search Friends

Returns friend IDs and names. Supports optional name filter.

```bash
python3 {baseDir}/scripts/get_friends.py [--name "partial name or email"]
```

**Parameters:**
- `--name` (optional): Case-insensitive partial match on full name or email.

**Output:** Array of `{ "id", "name", "email" }`

**Usage note:** If the user says "split with Nancy", call this with `--name "Nancy"`, then use the returned `id` as a participant.

---

### 3. Search Groups

Returns group IDs, names, and member lists. Supports optional name filter.

```bash
python3 {baseDir}/scripts/get_groups.py [--name "partial group name"]
```

**Parameters:**
- `--name` (optional): Case-insensitive partial match on group name.

**Output:** Array of `{ "id", "name", "members": [{ "id", "name", "email" }] }`

**Usage note:** If the user says "add to the House group", call this with `--name "House"`, then use the returned `id` as `--group_id`.

---

### 4. Add Expense

Creates an expense with fully configurable splits across any number of participants.

```bash
python3 {baseDir}/scripts/add_expense.py \
  --cost TOTAL \
  --desc "Description" \
  --payer_id PAYER_USER_ID \
  --split_with "ID1,ID2,ID3" \
  [--split_type equal|percentage|exact] \
  [--group_id GROUP_ID] \
  [--currency USD] \
  [--via "agent name"]
```

**Required parameters:**
| Parameter | Description |
|-----------|-------------|
| `--cost` | Total expense amount, e.g. `"45.00"` |
| `--desc` | Short description of the expense |
| `--payer_id` | User ID of the person who physically paid |
| `--split_with` | Comma-separated list of OTHER participant user IDs (see split formats below) |

**Optional parameters:**
| Parameter | Default | Description |
|-----------|---------|-------------|
| `--split_type` | `equal` | How to interpret `--split_with` values |
| `--group_id` | — | Splitwise group ID to attach the expense to |
| `--currency` | `USD` | ISO currency code (e.g. `EUR`, `GBP`, `INR`) |
| `--via` | — | Appends `(via <name>)` to the description |

---

### Split Formats

#### `equal` (default) — Split the total equally among payer + all listed participants

```bash
# $90 split equally 3 ways between payer (111) and friends 222, 333
# Each person owes $30
--split_with "222,333" --split_type equal
```

#### `percentage` — Each participant owes a percentage of the total

```bash
# Payer (111) owes 60%, friend 222 owes 40%
--split_with "222:40" --split_type percentage

# Payer (111) owes 50%, friend 222 owes 30%, friend 333 owes 20%
--split_with "222:30,333:20" --split_type percentage
```

> The payer's percentage is inferred: `payer% = 100 - sum(others%)`. Do NOT include the payer in `--split_with`.

#### `exact` — Each participant owes a specific dollar amount

```bash
# Total $100: payer owes $50, friend 222 owes $30, friend 333 owes $20
--split_with "222:30.00,333:20.00" --split_type exact
```

> The payer's owed share is inferred: `payer_owes = cost - sum(others)`. Do NOT include the payer in `--split_with`.

---

### Decision Guide for the Agent

| User says | Action |
|-----------|--------|
| "Split $60 with Nancy" | `get_current_user.py` → `get_friends.py --name Nancy` → `add_expense.py` (equal, 2 people) |
| "Log $120 dinner, I paid, split 60/40 with Bob" | `get_current_user.py` → `get_friends.py --name Bob` → `add_expense.py --split_type percentage --split_with "BOB_ID:40"` |
| "Add $90 grocery bill to the House group, split 3 ways with Alice and Tom" | `get_current_user.py` → `get_friends.py --name Alice`, `get_friends.py --name Tom` → `get_groups.py --name House` → `add_expense.py --split_with "ALICE_ID,TOM_ID" --group_id HOUSE_ID` |
| "Log $100, Alice paid, Bob owes $35, Carol owes $25" | `get_friends.py --name Alice`, `get_friends.py --name Bob`, `get_friends.py --name Carol` → `add_expense.py --payer_id ALICE_ID --split_with "BOB_ID:35.00,CAROL_ID:25.00" --split_type exact` |

---

## Setup

1. Go to `https://secure.splitwise.com/apps` and create an app.
2. Copy the **Long-lived User Token**.
3. Export it: `export SPLITWISE_API_KEY="your_token_here"`

## Security & Privacy

- **Credentials**: `SPLITWISE_API_KEY` is only sent to `secure.splitwise.com` via HTTPS.
- **Data Outbound**: Expense details (cost, description, user IDs) are sent to the Splitwise API.
- **No local storage**: Scripts do not write any files.
