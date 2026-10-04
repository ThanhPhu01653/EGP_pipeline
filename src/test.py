from datetime import date

start_date = "2026-09-17"
end_date = "2026-09-17"

total_day = (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days
print("Total days: ", total_day)