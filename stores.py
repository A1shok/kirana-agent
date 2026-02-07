from utils import sheet

def get_store_by_phone(phone):
    ws = sheet.worksheet("stores")
    rows = ws.get_all_records()

    for r in rows:
        if r["phone"] == phone and r["active"] == "YES":
            return r
    return None
