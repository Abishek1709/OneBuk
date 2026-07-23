import sqlite3
try:
    conn = sqlite3.connect('onebuk.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM students;")
    rows = cursor.fetchall()
    print("Students in DB:")
    for row in rows:
        print(row)
    conn.close()
except Exception as e:
    print(f"Error: {e}")
