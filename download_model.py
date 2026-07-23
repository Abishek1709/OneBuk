from sentence_transformers import SentenceTransformer

print("Downloading model... (only once)")

model = SentenceTransformer("all-MiniLM-L6-v2")

model.save("./local_model")

print("✅ Model saved to ./local_model")