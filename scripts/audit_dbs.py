import sqlite3

conn = sqlite3.connect("DATABASE/onebuk.db")
conn.row_factory = sqlite3.Row
cur = conn.cursor()

print("--- BOOK SOURCES ---")
for r in cur.execute("SELECT * FROM book_sources").fetchall():
    print(dict(r))

print("\n--- ACTIVE LEARNING CONTEXTS ---")
for r in cur.execute("SELECT * FROM active_learning_contexts").fetchall():
    print(dict(r))

print("\n--- DYNAMIC NODES SAMPLE ---")
for r in cur.execute("SELECT * FROM dynamic_nodes LIMIT 5").fetchall():
    print(dict(r))

conn.close()
