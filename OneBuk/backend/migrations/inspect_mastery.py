import sqlite3
db_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\backend\onebuk.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()
cursor.execute("PRAGMA table_info(mastery)")
print("Schema for mastery:", cursor.fetchall())
conn.close()
