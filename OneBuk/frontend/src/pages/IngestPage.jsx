import React, { useState, useEffect } from 'react';
import axios from 'axios';

const IngestPage = () => {
  const [file, setFile] = useState(null);
  const [books, setBooks] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  const fetchBooks = async () => {
    try {
      const res = await axios.get('http://localhost:8001/api/ingest/books');
      setBooks(res.data.books || []);
    } catch (e) {
      console.error("Failed to load books:", e);
    }
  };

  useEffect(() => {
    fetchBooks();
    const interval = setInterval(fetchBooks, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setUploading(true);
    try {
      await axios.post('http://localhost:8001/api/ingest/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setFile(null);
      fetchBooks();
    } catch (err) {
      alert("Upload failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this book and all its extracted concepts?")) return;
    try {
      await axios.delete(`http://localhost:8001/api/ingest/book/${id}`);
      fetchBooks();
    } catch (e) {
      alert("Delete failed: " + (e.response?.data?.detail || e.message));
    }
  };

  const getStatusColor = (status) => {
    switch(status) {
      case 'complete': return 'var(--success)';
      case 'failed': return 'var(--error)';
      case 'processing': return 'var(--accent-neon)';
      default: return '#666';
    }
  };

  return (
    <div style={{ padding: '3rem', maxWidth: '1200px', margin: '0 auto' }}>
      <h1 style={{ fontSize: '2.5rem', marginBottom: '0.5rem' }}>Knowledge Ingestion</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '3rem' }}>Upload PDF textbooks to expand your physics knowledge graph</p>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '3rem' }}>
        {/* Upload Form */}
        <div>
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <h3 style={{ marginBottom: '1.5rem', fontSize: '1.2rem' }}>Upload New PDF</h3>
            <form onSubmit={handleUpload}>
              <div 
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                onDrop={(e) => { e.preventDefault(); setDragOver(false); setFile(e.dataTransfer.files[0]); }}
                style={{ 
                  border: `2px dashed ${dragOver ? 'var(--accent-neon)' : 'var(--glass-border)'}`, 
                  padding: '2.5rem 1.5rem', 
                  borderRadius: '12px', 
                  textAlign: 'center',
                  marginBottom: '1.5rem',
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  background: dragOver ? 'var(--accent-glow)' : 'transparent'
                }}
                onClick={() => document.getElementById('pdf-upload').click()}
              >
                <input 
                  type="file" 
                  accept=".pdf" 
                  onChange={(e) => setFile(e.target.files[0])}
                  style={{ display: 'none' }} 
                  id="pdf-upload"
                />
                <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>📄</div>
                <p style={{ color: file ? 'var(--accent-neon)' : 'var(--text-secondary)', fontWeight: file ? 600 : 400 }}>
                  {file ? file.name : "Drop a PDF here or click to browse"}
                </p>
                {file && <p style={{ color: '#666', fontSize: '0.85rem', marginTop: '0.3rem' }}>{(file.size / 1024 / 1024).toFixed(1)} MB</p>}
              </div>
              <button 
                type="submit" 
                className="btn-primary" 
                style={{ width: '100%' }}
                disabled={!file || uploading}
              >
                {uploading ? "Processing..." : "Start Smart Graph Pipeline"}
              </button>
            </form>
            <p style={{ marginTop: '1.5rem', fontSize: '0.85rem', color: '#555', lineHeight: 1.6 }}>
              Pipeline: Subject Detection → Candidate Extraction → 5-Signal Scoring → Graph Merge
            </p>
          </div>
        </div>

        {/* Book Library */}
        <div className="glass-panel" style={{ padding: '2rem' }}>
          <h3 style={{ marginBottom: '1.5rem', fontSize: '1.2rem' }}>Your Library</h3>
          {books.length === 0 ? (
            <div style={{ padding: '4rem 2rem', textAlign: 'center', color: '#555' }}>
              <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>📚</div>
              <p style={{ fontSize: '1.1rem', marginBottom: '0.5rem' }}>No books ingested yet</p>
              <p style={{ fontSize: '0.9rem' }}>Upload a physics PDF to populate your knowledge graph</p>
            </div>
          ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {books.map((book) => (
              <div 
                key={book.id} 
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  background: 'rgba(255, 255, 255, 0.02)',
                  border: '1px solid rgba(255, 255, 255, 0.06)',
                  borderRadius: '12px',
                  padding: '1.2rem 1.5rem',
                  gap: '1.5rem',
                  transition: 'all 0.25s ease',
                  position: 'relative',
                  overflow: 'hidden'
                }}
              >
                <div style={{
                  position: 'absolute',
                  top: 0, left: 0, bottom: 0,
                  width: '4px',
                  background: getStatusColor(book.status)
                }} />

                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: '2rem', flexShrink: 0 }}>📖</div>
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <h4 style={{ fontSize: '1rem', fontWeight: 600, margin: 0, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', color: '#eef2ff' }}>{book.filename}</h4>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginTop: '0.4rem', fontSize: '0.8rem', color: '#7c8fba' }}>
                      <span>🧬 <strong>{book.total_concepts || 0}</strong> concepts</span>
                      <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                        <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: getStatusColor(book.status) }} />
                        {book.status}
                      </span>
                    </div>
                    
                    {book.status === 'pending' && book.progress_pct != null && (
                      <div style={{ marginTop: '0.8rem', width: '100%', maxWidth: '280px' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.72rem', color: '#7c8fba', marginBottom: '0.3rem' }}>
                          <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '180px' }}>{book.current_step || 'Processing...'}</span>
                          <span style={{ fontWeight: 600, color: 'var(--accent-neon)' }}>{Math.round(book.progress_pct)}%</span>
                        </div>
                        <div style={{ height: '5px', background: 'rgba(255,255,255,0.06)', borderRadius: '3px', overflow: 'hidden' }}>
                          <div style={{ 
                            height: '100%', 
                            width: `${book.progress_pct}%`, 
                            background: 'linear-gradient(90deg, var(--accent-neon), #3b82f6)',
                            transition: 'width 0.5s ease-out'
                          }} />
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                <div>
                  <button 
                    onClick={() => handleDelete(book.id)}
                    style={{ 
                      background: 'rgba(255, 68, 68, 0.1)', 
                      border: '1px solid rgba(255, 68, 68, 0.25)', 
                      color: '#ff4444', 
                      cursor: 'pointer', 
                      fontSize: '0.78rem', 
                      fontWeight: 600,
                      padding: '0.5rem 1rem', 
                      borderRadius: '8px', 
                      transition: 'all 0.2s',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '4px'
                    }}
                  >
                    🗑️ Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default IngestPage;
