import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sqlite3
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

# 1. Test listing books
r_books = client.get('/api/ingest/books')
print('GET /api/ingest/books:', r_books.status_code)
books = r_books.json().get('books', [])
print('Books found:', len(books))
assert len(books) > 0

b_id = books[0]['id']

# 2. Test book details
r_details = client.get(f'/api/curriculum/book/{b_id}/details')
print('GET /api/curriculum/book/{b_id}/details:', r_details.status_code)
details = r_details.json()
print(f"Nodes: {len(details.get('nodes', []))}, Edges: {len(details.get('edges', []))}, Misconceptions: {len(details.get('misconceptions', []))}, Challenges: {len(details.get('challenges', []))}")

# 3. Test surgical insertion and deletion
conn = sqlite3.connect('OneBuk/backend/onebuk.db')
conn.execute("INSERT OR REPLACE INTO dynamic_nodes (book_id, concept_id, label, topic) VALUES (?, ?, ?, ?)", (b_id, 'TEST_SURGICAL', 'Test Surgical Concept', 'Optics'))
conn.execute("INSERT OR REPLACE INTO dynamic_edges (book_id, from_id, to_id) VALUES (?, ?, ?)", (b_id, 'TEST_SURGICAL', 'OPT_01'))
conn.execute("INSERT OR REPLACE INTO dynamic_misconceptions (book_id, misconception_id, statement) VALUES (?, ?, ?)", (b_id, 'MISC_SURGICAL', 'Test Misconception'))
conn.execute("INSERT OR REPLACE INTO dynamic_challenges (book_id, challenge_id, question) VALUES (?, ?, ?)", (b_id, 'CHAL_SURGICAL', 'Test Challenge'))
conn.commit()

# Delete node surgically
del_node = client.delete('/api/curriculum/node/TEST_SURGICAL')
print('DELETE /api/curriculum/node/TEST_SURGICAL:', del_node.status_code, del_node.json())
assert del_node.status_code == 200

# Verify node and attached edge are gone
n_cnt = conn.execute("SELECT COUNT(*) FROM dynamic_nodes WHERE concept_id = 'TEST_SURGICAL'").fetchone()[0]
e_cnt = conn.execute("SELECT COUNT(*) FROM dynamic_edges WHERE from_id = 'TEST_SURGICAL'").fetchone()[0]
print(f"Node remaining: {n_cnt}, Attached edge remaining: {e_cnt}")
assert n_cnt == 0 and e_cnt == 0

# Delete misconception surgically
del_misc = client.delete('/api/curriculum/misconception/MISC_SURGICAL')
print('DELETE misconception:', del_misc.status_code)
assert del_misc.status_code == 200

# Delete challenge surgically
del_chal = client.delete('/api/curriculum/challenge/CHAL_SURGICAL')
print('DELETE challenge:', del_chal.status_code)
assert del_chal.status_code == 200

# 4. Test in-place node update
client.put('/api/curriculum/node/OPT_01', json={'definition': 'Updated verified definition for reflection.'})
opt_def = conn.execute("SELECT definition FROM dynamic_nodes WHERE concept_id = 'OPT_01'").fetchone()[0]
print('Updated definition in DB:', opt_def)
assert opt_def == 'Updated verified definition for reflection.'

print('ALL SURGICAL CRUD TESTS PASSED CLEANLY!')
