import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Award, ThumbsUp, MessageSquare, Plus, ArrowLeft, Sparkles, Filter, CheckCircle2 } from 'lucide-react';

export default function TalentStage() {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [showPublishModal, setShowPublishModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newCategory, setNewCategory] = useState('Circuit Inventions');
  const [newBadge, setNewBadge] = useState('⚡ Circuit Masterpiece');
  const [commentInput, setCommentInput] = useState({});
  const [applauseEffects, setApplauseEffects] = useState({});

  const categories = ['All', 'Circuit Inventions', 'Physics Explanations', 'Creative Science Essays'];

  useEffect(() => {
    fetchProjects();
  }, [selectedCategory]);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const url = selectedCategory === 'All' ? '/api/stage/projects' : `/api/stage/projects?category=${encodeURIComponent(selectedCategory)}`;
      const res = await axios.get(url);
      if (res.data?.projects) {
        setProjects(res.data.projects);
      }
    } catch (e) {
      console.warn('Error fetching stage projects:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleApplause = async (projId) => {
    try {
      setApplauseEffects(prev => ({ ...prev, [projId]: true }));
      setTimeout(() => {
        setApplauseEffects(prev => ({ ...prev, [projId]: false }));
      }, 700);

      const res = await axios.post(`/api/stage/projects/${projId}/applause`);
      if (res.data?.likes) {
        setProjects(prev => prev.map(p => p.id === projId ? { ...p, likes: res.data.likes } : p));
      }
    } catch (e) {
      console.error('Applause error:', e);
    }
  };

  const handleAddComment = async (projId) => {
    const text = commentInput[projId];
    if (!text || !text.trim()) return;

    try {
      const res = await axios.post(`/api/stage/projects/${projId}/comments`, {
        author: localStorage.getItem('student_name') || 'Elena Rostova',
        text: text.trim()
      });
      if (res.data?.comment) {
        setProjects(prev => prev.map(p => p.id === projId ? { ...p, comments: [...p.comments, res.data.comment] } : p));
        setCommentInput(prev => ({ ...prev, [projId]: '' }));
      }
    } catch (e) {
      console.error('Comment error:', e);
    }
  };

  const handlePublish = async (e) => {
    e.preventDefault();
    if (!newTitle.trim() || !newDesc.trim()) return;

    try {
      const res = await axios.post('/api/stage/projects', {
        title: newTitle.trim(),
        author: localStorage.getItem('student_name') || 'Elena Rostova',
        category: newCategory,
        description: newDesc.trim(),
        badge: newBadge,
        concept_id: (activeContext?.currentConceptId || 'EC_05')
      });
      if (res.data?.project) {
        setProjects(prev => [res.data.project, ...prev]);
        setShowPublishModal(false);
        setNewTitle('');
        setNewDesc('');
      }
    } catch (e) {
      console.error('Publish error:', e);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 0%, #1e1b4b 0%, #090d16 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc'
    }}>
      {/* Header */}
      <div style={{ maxWidth: '1000px', margin: '0 auto', marginBottom: '2.5rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.5rem' }}>
          <button
            onClick={() => navigate('/')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid rgba(255,255,255,0.12)',
              color: '#cbd5e1',
              padding: '8px 16px',
              borderRadius: '12px',
              cursor: 'pointer',
              fontSize: '0.85rem'
            }}
          >
            <ArrowLeft size={16} />
            Back to OS
          </button>

          <button
            onClick={() => setShowPublishModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'linear-gradient(135deg, #ec4899 0%, #8b5cf6 100%)',
              border: 'none',
              color: '#ffffff',
              padding: '10px 20px',
              borderRadius: '14px',
              cursor: 'pointer',
              fontWeight: 700,
              fontSize: '0.9rem',
              boxShadow: '0 8px 20px rgba(236, 72, 153, 0.35)'
            }}
          >
            <Plus size={18} />
            Publish Your Project
          </button>
        </div>

        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'rgba(236, 72, 153, 0.15)', color: '#f472b6', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700, marginBottom: '0.8rem' }}>
            <Award size={16} />
            OneBuk Student Showcase
          </div>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Talent Stage 🌟
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '600px', margin: '0 auto' }}>
            A collaborative gallery where students present innovative circuit builds, creative physics explanations, and scholarly essays to peers across the mesh network.
          </p>
        </div>

        {/* Category Filter Pills */}
        <div style={{ display: 'flex', gap: '8px', justifyContent: 'center', flexWrap: 'wrap' }}>
          {categories.map(cat => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              style={{
                padding: '8px 16px',
                borderRadius: '20px',
                border: selectedCategory === cat ? '1px solid #f472b6' : '1px solid rgba(255,255,255,0.08)',
                background: selectedCategory === cat ? 'rgba(236, 72, 153, 0.2)' : 'rgba(255,255,255,0.03)',
                color: selectedCategory === cat ? '#f472b6' : '#94a3b8',
                fontWeight: 600,
                fontSize: '0.85rem',
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Projects Grid */}
      <div style={{ maxWidth: '1000px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: '4rem', color: '#94a3b8' }}>Loading student showcases...</div>
        ) : projects.map(proj => (
          <div
            key={proj.id}
            style={{
              background: 'rgba(15, 23, 42, 0.8)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '24px',
              padding: '1.8rem',
              boxShadow: '0 10px 30px rgba(0,0,0,0.3)',
              display: 'flex',
              flexDirection: 'column',
              gap: '1.2rem'
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.8rem' }}>
              <div>
                <span style={{
                  display: 'inline-block',
                  background: 'rgba(139, 92, 246, 0.15)',
                  color: '#c084fc',
                  padding: '3px 10px',
                  borderRadius: '10px',
                  fontSize: '0.75rem',
                  fontWeight: 700,
                  marginBottom: '6px'
                }}>
                  {proj.badge}
                </span>
                <h3 style={{ fontSize: '1.3rem', fontWeight: 700, margin: '0 0 4px 0', color: '#f8fafc' }}>
                  {proj.title}
                </h3>
                <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                  By <strong style={{ color: '#e2e8f0' }}>{proj.author}</strong> • {proj.created_at} • Concept: <span style={{ color: '#38bdf8' }}>{proj.concept_id}</span>
                </div>
              </div>

              {/* Applause Button */}
              <button
                onClick={() => handleApplause(proj.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  background: applauseEffects[proj.id] ? 'rgba(236, 72, 153, 0.35)' : 'rgba(255,255,255,0.06)',
                  border: '1px solid rgba(236, 72, 153, 0.3)',
                  color: '#f472b6',
                  padding: '8px 16px',
                  borderRadius: '14px',
                  cursor: 'pointer',
                  fontWeight: 700,
                  fontSize: '0.9rem',
                  transform: applauseEffects[proj.id] ? 'scale(1.15)' : 'scale(1)',
                  transition: 'all 0.2s cubic-bezier(0.175, 0.885, 0.32, 1.275)'
                }}
              >
                <span>👏</span>
                <span>{proj.likes} Claps</span>
              </button>
            </div>

            <p style={{ fontSize: '0.95rem', lineHeight: '1.6', color: '#cbd5e1', margin: 0 }}>
              {proj.description}
            </p>

            {/* Comments Thread */}
            <div style={{ background: 'rgba(0,0,0,0.25)', borderRadius: '16px', padding: '1rem', marginTop: '0.5rem' }}>
              <div style={{ fontSize: '0.8rem', fontWeight: 700, color: '#94a3b8', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <MessageSquare size={14} />
                Peer Dialogue & Critique ({proj.comments?.length || 0})
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '10px' }}>
                {proj.comments?.map(c => (
                  <div key={c.id} style={{ fontSize: '0.85rem', background: 'rgba(255,255,255,0.03)', padding: '6px 10px', borderRadius: '8px' }}>
                    <strong style={{ color: '#38bdf8' }}>{c.author}:</strong> <span style={{ color: '#e2e8f0' }}>{c.text}</span>
                    <span style={{ fontSize: '0.7rem', color: '#64748b', marginLeft: '8px' }}>{c.timestamp}</span>
                  </div>
                ))}
              </div>

              {/* Add Comment Input */}
              <div style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  placeholder="Leave constructive peer feedback..."
                  value={commentInput[proj.id] || ''}
                  onChange={(e) => setCommentInput({ ...commentInput, [proj.id]: e.target.value })}
                  onKeyDown={(e) => e.key === 'Enter' && handleAddComment(proj.id)}
                  style={{
                    flex: 1,
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '10px',
                    padding: '8px 12px',
                    color: '#ffffff',
                    fontSize: '0.85rem',
                    outline: 'none'
                  }}
                />
                <button
                  onClick={() => handleAddComment(proj.id)}
                  style={{
                    background: '#38bdf8',
                    border: 'none',
                    color: '#090d16',
                    padding: '8px 14px',
                    borderRadius: '10px',
                    fontWeight: 700,
                    fontSize: '0.8rem',
                    cursor: 'pointer'
                  }}
                >
                  Send
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Publish Modal */}
      {showPublishModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0,0,0,0.7)',
          backdropFilter: 'blur(10px)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1000,
          padding: '1rem'
        }}>
          <div style={{
            background: '#0f172a',
            border: '1px solid rgba(255,255,255,0.12)',
            borderRadius: '24px',
            padding: '2rem',
            maxWidth: '550px',
            width: '100%',
            boxShadow: '0 25px 50px rgba(0,0,0,0.5)'
          }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 800, margin: '0 0 1rem 0' }}>Publish to Talent Stage</h2>
            <form onSubmit={handlePublish} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Project Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Quad-Branch Voltage Divider Network"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    outline: 'none',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Category</label>
                <select
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                  style={{
                    width: '100%',
                    background: '#1e293b',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    outline: 'none'
                  }}
                >
                  <option value="Circuit Inventions">Circuit Inventions</option>
                  <option value="Physics Explanations">Physics Explanations</option>
                  <option value="Creative Science Essays">Creative Science Essays</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Badge Icon</label>
                <input
                  type="text"
                  value={newBadge}
                  onChange={(e) => setNewBadge(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    outline: 'none',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Description & Key Learnings</label>
                <textarea
                  required
                  rows={4}
                  placeholder="Explain your discovery, schematic setup, or core hypothesis..."
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    outline: 'none',
                    resize: 'none',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '0.5rem' }}>
                <button
                  type="button"
                  onClick={() => setShowPublishModal(false)}
                  style={{
                    background: 'transparent',
                    border: '1px solid rgba(255,255,255,0.15)',
                    color: '#cbd5e1',
                    padding: '8px 16px',
                    borderRadius: '10px',
                    cursor: 'pointer'
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{
                    background: 'linear-gradient(135deg, #ec4899 0%, #8b5cf6 100%)',
                    border: 'none',
                    color: '#ffffff',
                    padding: '8px 20px',
                    borderRadius: '10px',
                    fontWeight: 700,
                    cursor: 'pointer'
                  }}
                >
                  Publish Now
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
