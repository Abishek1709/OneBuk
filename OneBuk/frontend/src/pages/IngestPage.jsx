import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { 
  Zap, BookOpen, Compass, Layers, ArrowRight, CheckCircle2, 
  Sparkles, RefreshCw, Trash2, FileText, Play, ShieldAlert, Cpu,
  ChevronDown, ChevronUp, Sliders, X, Link2, AlertTriangle, Check,
  Edit3, ExternalLink
} from 'lucide-react';

const CURATED_TOPICS = [
  {
    id: 'optics',
    title: 'Optics: Reflection, Refraction & Lenses',
    subject: 'Physics',
    icon: '🔭',
    grade: 'Class 10 CBSE / NCERT',
    description: 'Laws of reflection, spherical mirror equations, Snell\'s law, thin lenses, and glass prism dispersion.',
    conceptsCount: 5,
    sampleFormula: '1/f = 1/v + 1/u  |  n₁·sin(θ₁) = n₂·sin(θ₂)'
  },
  {
    id: 'chemistry',
    title: 'Chemical Reactions & Equations',
    subject: 'Chemistry',
    icon: '🧪',
    grade: 'Class 10 CBSE / NCERT',
    description: 'Stoichiometric balancing, combination & decomposition, enthalpy, and redox electron transfers.',
    conceptsCount: 4,
    sampleFormula: 'Σ m(reactants) = Σ m(products)  |  OIL RIG'
  },
  {
    id: 'magnetism',
    title: 'Magnetic Effects of Electric Current',
    subject: 'Physics',
    icon: '🧲',
    grade: 'Class 10 CBSE / NCERT',
    description: 'Magnetic field loops, right-hand thumb rule, solenoid flux density, and Lorentz motor forces.',
    conceptsCount: 3,
    sampleFormula: 'B = μ₀·n·I  |  F = B·I·L·sin(θ)'
  },
  {
    id: 'thermodynamics',
    title: 'Thermodynamics & Heat Engines',
    subject: 'Physics',
    icon: '🔥',
    grade: 'Class 11 CBSE / NCERT',
    description: 'Thermal equilibrium, first law energy conservation, entropy, and Carnot engine efficiency limits.',
    conceptsCount: 3,
    sampleFormula: 'ΔU = Q - W  |  η_max = 1 - T_C / T_H'
  }
];

const DEFAULT_BOOKS = [
  {
    id: 1,
    title: 'Class 10 Physics: Electric Current & Circuits',
    filename: 'NCERT_Physics_Class_10_Electricity.pdf',
    author: 'NCERT Curriculum Directorate',
    total_pages: 48,
    total_concepts: 10,
    status: 'complete',
    uploaded_at: 'Active Core Graph',
    progress_pct: 100,
    current_step: '10 Core concepts active in Knowledge Graph'
  }
];

export default function IngestPage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('builder'); // 'builder' | 'upload' | 'library'
  const [selectedCurated, setSelectedCurated] = useState(CURATED_TOPICS[0]);
  const [customTopic, setCustomTopic] = useState('');
  const [customSubject, setCustomSubject] = useState('Physics');
  
  // Building Pipeline State
  const [isBuilding, setIsBuilding] = useState(false);
  const [buildStage, setBuildStage] = useState(0);
  const [buildResult, setBuildResult] = useState(null);

  // PDF Upload State
  const [file, setFile] = useState(null);
  const [books, setBooks] = useState(DEFAULT_BOOKS);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  const STAGES = [
    { title: 'Concept Ontology Extraction', desc: 'Parsing definitions, formulas & difficulty taxonomy...' },
    { title: 'Neural Skill Tree Synthesis', desc: 'Synthesizing prerequisite DAG edges & unlock sequences...' },
    { title: 'Interactive Simulation Lab Schemas', desc: 'Generating physics parameters & variable sliders...' },
    { title: 'Misconception Diagnostics & Questions', desc: 'Authoring Socratic probes & 1v1 Arena challenges...' },
    { title: 'Brain Map D3 Registration', desc: 'Wiring into real-time offline cognitive graph...' }
  ];

  const fetchBooks = async () => {
    try {
      const res = await axios.get('/api/ingest/books');
      if (res.data && Array.isArray(res.data.books) && res.data.books.length > 0) {
        setBooks(res.data.books);
      }
    } catch (e) {
      console.warn("Using active books:", e);
    }
  };

  useEffect(() => {
    fetchBooks();
    const interval = setInterval(fetchBooks, 6000);
    return () => clearInterval(interval);
  }, []);

  const handleBuildTopicFlow = async () => {
    const topicToBuild = customTopic.trim() || (selectedCurated ? selectedCurated.title : 'Optics');
    const subjectToUse = customTopic.trim() ? customSubject : (selectedCurated ? selectedCurated.subject : 'Physics');

    setIsBuilding(true);
    setBuildStage(0);
    setBuildResult(null);

    // Animated progression sequence for user feedback
    const stageTimer = setInterval(() => {
      setBuildStage(prev => {
        if (prev < STAGES.length - 1) return prev + 1;
        return prev;
      });
    }, 600);

    try {
      const res = await axios.post('/api/ingest/build-topic-flow', {
        topic_name: topicToBuild,
        subject: subjectToUse
      });

      clearInterval(stageTimer);
      setBuildStage(STAGES.length);
      setBuildResult(res.data);
      fetchBooks();
    } catch (err) {
      clearInterval(stageTimer);
      alert('Topic build failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setIsBuilding(false);
    }
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setUploading(true);
    try {
      await axios.post('/api/ingest/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setFile(null);
      fetchBooks();
      setActiveTab('library');
    } catch (err) {
      alert("Upload failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this book and all its extracted concepts?")) return;
    try {
      await axios.delete(`/api/ingest/book/${id}`);
      if (expandedBookId === id) {
        setExpandedBookId(null);
        setBookDetails(null);
      }
      fetchBooks();
      showToast("Book and all associated artifacts successfully purged.");
    } catch (e) {
      alert("Delete failed: " + (e.response?.data?.detail || e.message));
    }
  };

  // Granular Curation State
  const [expandedBookId, setExpandedBookId] = useState(null);
  const [bookDetails, setBookDetails] = useState(null);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [curateTab, setCurateTab] = useState('nodes'); // 'nodes' | 'edges' | 'misconceptions' | 'challenges'
  const [deletingItemId, setDeletingItemId] = useState(null);
  const [statusMessage, setStatusMessage] = useState(null);
  const [editingNode, setEditingNode] = useState(null);
  const [savingEdit, setSavingEdit] = useState(false);

  const showToast = (msg) => {
    setStatusMessage(msg);
    setTimeout(() => {
      setStatusMessage(prev => (prev === msg ? null : prev));
    }, 4000);
  };

  const toggleInspectBook = async (bookId) => {
    if (expandedBookId === bookId) {
      setExpandedBookId(null);
      setBookDetails(null);
      setEditingNode(null);
      return;
    }
    setExpandedBookId(bookId);
    setLoadingDetails(true);
    setBookDetails(null);
    setEditingNode(null);
    try {
      const res = await axios.get(`/api/curriculum/book/${bookId}/details`);
      setBookDetails(res.data);
    } catch (err) {
      alert("Failed to load curriculum details: " + (err.response?.data?.detail || err.message));
      setExpandedBookId(null);
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleDeleteNode = async (conceptId) => {
    if (!window.confirm(`Surgically delete concept "${conceptId}"? Attached prerequisite edges will also be removed.`)) return;
    setDeletingItemId(conceptId);
    try {
      await axios.delete(`/api/curriculum/node/${conceptId}`);
      setBookDetails(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          nodes: (prev.nodes || []).filter(n => n.concept_id !== conceptId),
          edges: (prev.edges || []).filter(e => e.from_id !== conceptId && e.to_id !== conceptId),
          challenges: (prev.challenges || []).filter(c => c.concept_id !== conceptId)
        };
      });
      setBooks(prev => prev.map(b => b.id === expandedBookId ? { ...b, total_concepts: Math.max(0, (b.total_concepts || 1) - 1) } : b));
      showToast(`Concept ${conceptId} and prerequisite edges surgically removed.`);
    } catch (err) {
      alert("Failed to delete concept: " + (err.response?.data?.detail || err.message));
    } finally {
      setDeletingItemId(null);
    }
  };

  const handleDeleteEdge = async (fromId, toId) => {
    if (!window.confirm(`Unlink prerequisite edge "${fromId} → ${toId}"?`)) return;
    const edgeKey = `${fromId}-${toId}`;
    setDeletingItemId(edgeKey);
    try {
      await axios.delete(`/api/curriculum/edge/${fromId}/${toId}`);
      setBookDetails(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          edges: (prev.edges || []).filter(e => !(e.from_id === fromId && e.to_id === toId))
        };
      });
      showToast(`Prerequisite link ${fromId} → ${toId} removed.`);
    } catch (err) {
      alert("Failed to unlink prerequisite: " + (err.response?.data?.detail || err.message));
    } finally {
      setDeletingItemId(null);
    }
  };

  const handleDeleteMisconception = async (misconceptionId) => {
    if (!window.confirm(`Delete misconception diagnostic model "${misconceptionId}"?`)) return;
    setDeletingItemId(misconceptionId);
    try {
      await axios.delete(`/api/curriculum/misconception/${misconceptionId}`);
      setBookDetails(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          misconceptions: (prev.misconceptions || []).filter(m => m.misconception_id !== misconceptionId)
        };
      });
      showToast(`Misconception ${misconceptionId} removed.`);
    } catch (err) {
      alert("Failed to delete misconception: " + (err.response?.data?.detail || err.message));
    } finally {
      setDeletingItemId(null);
    }
  };

  const handleDeleteChallenge = async (challengeId) => {
    if (!window.confirm(`Remove Arena challenge question "${challengeId}"?`)) return;
    setDeletingItemId(challengeId);
    try {
      await axios.delete(`/api/curriculum/challenge/${challengeId}`);
      setBookDetails(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          challenges: (prev.challenges || []).filter(c => c.challenge_id !== challengeId)
        };
      });
      showToast(`Arena challenge ${challengeId} removed.`);
    } catch (err) {
      alert("Failed to delete challenge: " + (err.response?.data?.detail || err.message));
    } finally {
      setDeletingItemId(null);
    }
  };

  const handleSaveNodeEdit = async () => {
    if (!editingNode) return;
    setSavingEdit(true);
    try {
      await axios.put(`/api/curriculum/node/${editingNode.concept_id}`, {
        label: editingNode.label,
        definition: editingNode.definition,
        key_formula: editingNode.key_formula,
        difficulty: parseInt(editingNode.difficulty, 10) || 1
      });
      setBookDetails(prev => {
        if (!prev) return prev;
        return {
          ...prev,
          nodes: (prev.nodes || []).map(n => n.concept_id === editingNode.concept_id ? { ...n, ...editingNode } : n)
        };
      });
      showToast(`Concept ${editingNode.concept_id} updated successfully.`);
      setEditingNode(null);
    } catch (err) {
      alert("Failed to update concept: " + (err.response?.data?.detail || err.message));
    } finally {
      setSavingEdit(false);
    }
  };

  return (
    <div style={{ padding: '2rem 3rem', maxWidth: '1280px', margin: '0 auto' }}>
      {/* Header Banner */}
      <div style={{ marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '0.4rem' }}>
            <div style={{ 
              background: 'rgba(76, 125, 255, 0.15)', 
              color: 'var(--ob-accent-primary)', 
              borderRadius: '8px', 
              padding: '6px 10px', 
              fontSize: '0.82rem', 
              fontWeight: 700, 
              display: 'inline-flex', 
              alignItems: 'center', 
              gap: '6px' 
            }}>
              <Zap size={14} /> Automated Topic Flow Builder
            </div>
            <span style={{ fontSize: '0.8rem', color: 'var(--ob-text-secondary)' }}>NCERT & Custom Textbook Pipeline</span>
          </div>
          <h1 style={{ fontSize: '2.2rem', fontWeight: 800, margin: '0 0 0.5rem 0', color: 'var(--ob-text-primary)' }}>
            Knowledge Architect & Flow Builder
          </h1>
          <p style={{ color: 'var(--ob-text-secondary)', fontSize: '0.95rem', margin: 0, maxWidth: '750px' }}>
            Ingest any subject or chapter. OneBuk automatically synthesizes the complete learning ecosystem: 
            Brain Map nodes, skill tree prerequisites, interactive simulation schemas, and 1v1 battle quizzes.
          </p>
        </div>

        {/* Tab Navigation */}
        <div style={{ 
          display: 'flex', 
          background: 'var(--ob-bg-card)', 
          padding: '4px', 
          borderRadius: '12px', 
          border: '1px solid var(--ob-border-subtle)' 
        }}>
          <button
            onClick={() => setActiveTab('builder')}
            style={{
              padding: '8px 16px',
              borderRadius: '8px',
              border: 'none',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: activeTab === 'builder' ? 'var(--ob-accent-primary)' : 'transparent',
              color: activeTab === 'builder' ? '#fff' : 'var(--ob-text-secondary)',
              transition: 'all 0.2s'
            }}
          >
            <Zap size={14} /> ⚡ Topic Flow Builder
          </button>
          <button
            onClick={() => setActiveTab('upload')}
            style={{
              padding: '8px 16px',
              borderRadius: '8px',
              border: 'none',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: activeTab === 'upload' ? 'var(--ob-accent-primary)' : 'transparent',
              color: activeTab === 'upload' ? '#fff' : 'var(--ob-text-secondary)',
              transition: 'all 0.2s'
            }}
          >
            <FileText size={14} /> Upload PDF
          </button>
          <button
            onClick={() => setActiveTab('library')}
            style={{
              padding: '8px 16px',
              borderRadius: '8px',
              border: 'none',
              cursor: 'pointer',
              fontWeight: 600,
              fontSize: '0.85rem',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: activeTab === 'library' ? 'var(--ob-accent-primary)' : 'transparent',
              color: activeTab === 'library' ? '#fff' : 'var(--ob-text-secondary)',
              transition: 'all 0.2s'
            }}
          >
            <BookOpen size={14} /> Library ({books.length})
          </button>
        </div>
      </div>

      {/* TAB 1: TOPIC FLOW BUILDER */}
      {activeTab === 'builder' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '2rem' }}>
          {/* Left Column: Selection and Custom Builder */}
          <div>
            <div style={{ 
              background: 'var(--ob-bg-card)', 
              border: '1px solid var(--ob-border-subtle)', 
              borderRadius: '16px', 
              padding: '1.75rem',
              marginBottom: '1.5rem'
            }}>
              <h3 style={{ margin: '0 0 0.5rem 0', fontSize: '1.15rem', display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--ob-text-primary)' }}>
                <Sparkles size={18} style={{ color: 'var(--ob-accent-amber)' }} /> Select Curated NCERT Topic
              </h3>
              <p style={{ color: 'var(--ob-text-secondary)', fontSize: '0.85rem', margin: '0 0 1.25rem 0' }}>
                Instant full-stack synthesis with formulas, simulation sliders, and battle challenges:
              </p>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
                {CURATED_TOPICS.map((topic) => {
                  const isSelected = selectedCurated?.id === topic.id && !customTopic.trim();
                  return (
                    <div
                      key={topic.id}
                      onClick={() => {
                        setSelectedCurated(topic);
                        setCustomTopic('');
                      }}
                      style={{
                        padding: '1rem',
                        borderRadius: '12px',
                        cursor: 'pointer',
                        background: isSelected ? 'rgba(76, 125, 255, 0.12)' : 'rgba(255, 255, 255, 0.02)',
                        border: `1.5px solid ${isSelected ? 'var(--ob-accent-primary)' : 'var(--ob-border-subtle)'}`,
                        transition: 'all 0.2s',
                        position: 'relative'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                        <span style={{ fontSize: '1.6rem' }}>{topic.icon}</span>
                        <span style={{ 
                          fontSize: '0.7rem', 
                          fontWeight: 700, 
                          color: isSelected ? 'var(--ob-accent-primary)' : 'var(--ob-text-secondary)',
                          background: 'rgba(255, 255, 255, 0.05)',
                          padding: '2px 6px',
                          borderRadius: '6px'
                        }}>
                          {topic.conceptsCount} Concepts
                        </span>
                      </div>
                      <h4 style={{ margin: '0 0 4px 0', fontSize: '0.92rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                        {topic.title}
                      </h4>
                      <p style={{ margin: 0, fontSize: '0.75rem', color: 'var(--ob-text-secondary)', lineHeight: 1.4 }}>
                        {topic.description}
                      </p>
                    </div>
                  );
                })}
              </div>

              {/* Or Custom Subject Topic */}
              <div style={{ borderTop: '1px solid var(--ob-border-subtle)', paddingTop: '1.25rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: 'var(--ob-text-primary)', marginBottom: '8px' }}>
                  Or Synthesize Any Custom Topic / Subject:
                </label>
                <div style={{ display: 'flex', gap: '10px' }}>
                  <input
                    type="text"
                    placeholder="e.g. Quantum Mechanics, Cell Mitosis, Newtonian Gravity..."
                    value={customTopic}
                    onChange={(e) => setCustomTopic(e.target.value)}
                    style={{
                      flex: 1,
                      padding: '10px 14px',
                      background: 'var(--ob-bg-canvas)',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '8px',
                      color: 'var(--ob-text-primary)',
                      fontSize: '0.85rem'
                    }}
                  />
                  <select
                    value={customSubject}
                    onChange={(e) => setCustomSubject(e.target.value)}
                    style={{
                      padding: '10px 14px',
                      background: 'var(--ob-bg-canvas)',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '8px',
                      color: 'var(--ob-text-primary)',
                      fontSize: '0.85rem'
                    }}
                  >
                    <option value="Physics">Physics</option>
                    <option value="Chemistry">Chemistry</option>
                    <option value="Biology">Biology</option>
                    <option value="Science">General Science</option>
                  </select>
                </div>
              </div>

              {/* Action Button */}
              <button
                onClick={handleBuildTopicFlow}
                disabled={isBuilding}
                style={{
                  marginTop: '1.5rem',
                  width: '100%',
                  padding: '14px',
                  borderRadius: '10px',
                  border: 'none',
                  background: isBuilding 
                    ? 'rgba(76, 125, 255, 0.4)' 
                    : 'linear-gradient(135deg, var(--ob-accent-primary), #38BDF8)',
                  color: '#fff',
                  fontWeight: 700,
                  fontSize: '1rem',
                  cursor: isBuilding ? 'not-allowed' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '8px',
                  boxShadow: '0 4px 14px rgba(76, 125, 255, 0.35)',
                  transition: 'all 0.2s'
                }}
              >
                {isBuilding ? (
                  <>
                    <RefreshCw size={18} className="animate-spin" /> Building Complete Flow...
                  </>
                ) : (
                  <>
                    <Zap size={18} /> ⚡ Build Complete Topic Flow
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Right Column: Build Progress or Live Launchpad */}
          <div>
            {isBuilding ? (
              <div style={{ 
                background: 'var(--ob-bg-card)', 
                border: '1px solid var(--ob-border-subtle)', 
                borderRadius: '16px', 
                padding: '2rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '1.25rem'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{ 
                    width: '36px', height: '36px', borderRadius: '50%', 
                    background: 'rgba(76, 125, 255, 0.15)', 
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    color: 'var(--ob-accent-primary)'
                  }}>
                    <RefreshCw size={20} className="animate-spin" />
                  </div>
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.1rem', color: 'var(--ob-text-primary)' }}>
                      Synthesizing Topic Flow...
                    </h3>
                    <span style={{ fontSize: '0.8rem', color: 'var(--ob-text-secondary)' }}>
                      Autonomous offline curriculum builder active
                    </span>
                  </div>
                </div>

                {/* Stepper */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: '0.5rem' }}>
                  {STAGES.map((s, idx) => {
                    const isPassed = buildStage > idx;
                    const isCurrent = buildStage === idx;
                    return (
                      <div key={idx} style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
                        <div style={{ 
                          width: '24px', height: '24px', borderRadius: '50%', 
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                          fontSize: '0.75rem', fontWeight: 700, flexShrink: 0,
                          background: isPassed ? 'var(--ob-status-success)' : isCurrent ? 'var(--ob-accent-primary)' : 'rgba(255,255,255,0.1)',
                          color: '#fff'
                        }}>
                          {isPassed ? '✓' : idx + 1}
                        </div>
                        <div>
                          <div style={{ 
                            fontSize: '0.88rem', 
                            fontWeight: isCurrent ? 700 : 500, 
                            color: isCurrent ? 'var(--ob-accent-primary)' : isPassed ? 'var(--ob-text-primary)' : 'var(--ob-text-secondary)' 
                          }}>
                            {s.title}
                          </div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--ob-text-secondary)', marginTop: '2px' }}>
                            {s.desc}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : buildResult ? (
              /* Success Launchpad */
              <div style={{ 
                background: 'var(--ob-bg-card)', 
                border: '1px solid rgba(46, 204, 113, 0.4)', 
                borderRadius: '16px', 
                padding: '1.75rem',
                boxShadow: '0 8px 30px rgba(46, 204, 113, 0.1)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '1rem' }}>
                  <CheckCircle2 size={24} style={{ color: 'var(--ob-status-success)' }} />
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--ob-text-primary)' }}>
                      Topic Flow Built Successfully!
                    </h3>
                    <span style={{ fontSize: '0.8rem', color: 'var(--ob-status-success)' }}>
                      {buildResult.title} is fully generated and wired
                    </span>
                  </div>
                </div>

                {/* Metrics Badges */}
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '1.5rem' }}>
                  <span style={{ background: 'rgba(76, 125, 255, 0.15)', color: 'var(--ob-accent-primary)', padding: '4px 10px', borderRadius: '6px', fontSize: '0.78rem', fontWeight: 600 }}>
                    🧬 {buildResult.concepts_count} Concepts
                  </span>
                  <span style={{ background: 'rgba(46, 204, 113, 0.15)', color: 'var(--ob-status-success)', padding: '4px 10px', borderRadius: '6px', fontSize: '0.78rem', fontWeight: 600 }}>
                    ⚡ {buildResult.edges_count} Skill Tree Edges
                  </span>
                  <span style={{ background: 'rgba(255, 176, 32, 0.15)', color: 'var(--ob-accent-amber)', padding: '4px 10px', borderRadius: '6px', fontSize: '0.78rem', fontWeight: 600 }}>
                    ⚔️ {buildResult.challenges_count} Arena Battles
                  </span>
                  <span style={{ background: 'rgba(192, 132, 252, 0.15)', color: '#C084FC', padding: '4px 10px', borderRadius: '6px', fontSize: '0.78rem', fontWeight: 600 }}>
                    🛡️ {buildResult.misconceptions_count} Diagnostics
                  </span>
                </div>

                {/* Instant Launchpad Direct Action Tiles */}
                <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: 'var(--ob-text-primary)' }}>
                  Launch Ecosystem Apps:
                </h4>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '1.5rem' }}>
                  <button
                    onClick={() => navigate(buildResult.launchpad.brain_map)}
                    style={{
                      padding: '12px',
                      borderRadius: '10px',
                      background: 'rgba(76, 125, 255, 0.1)',
                      border: '1px solid rgba(76, 125, 255, 0.3)',
                      color: 'var(--ob-text-primary)',
                      fontWeight: 600,
                      fontSize: '0.82rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      textAlign: 'left'
                    }}
                  >
                    <span style={{ fontSize: '1.2rem' }}>🧠</span>
                    <div>
                      <div>Brain Map</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--ob-text-secondary)' }}>View Skill Constellation</div>
                    </div>
                  </button>

                  <button
                    onClick={() => navigate(buildResult.launchpad.simulation_lab)}
                    style={{
                      padding: '12px',
                      borderRadius: '10px',
                      background: 'rgba(56, 189, 248, 0.1)',
                      border: '1px solid rgba(56, 189, 248, 0.3)',
                      color: 'var(--ob-text-primary)',
                      fontWeight: 600,
                      fontSize: '0.82rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      textAlign: 'left'
                    }}
                  >
                    <span style={{ fontSize: '1.2rem' }}>🔬</span>
                    <div>
                      <div>Simulation Lab</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--ob-text-secondary)' }}>Sliders & Variables</div>
                    </div>
                  </button>

                  <button
                    onClick={() => navigate(buildResult.launchpad.socratic_learn)}
                    style={{
                      padding: '12px',
                      borderRadius: '10px',
                      background: 'rgba(46, 204, 113, 0.1)',
                      border: '1px solid rgba(46, 204, 113, 0.3)',
                      color: 'var(--ob-text-primary)',
                      fontWeight: 600,
                      fontSize: '0.82rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      textAlign: 'left'
                    }}
                  >
                    <span style={{ fontSize: '1.2rem' }}>📚</span>
                    <div>
                      <div>Socratic Lesson</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--ob-text-secondary)' }}>Dialogue & Protégé</div>
                    </div>
                  </button>

                  <button
                    onClick={() => navigate(buildResult.launchpad.challenge_arena)}
                    style={{
                      padding: '12px',
                      borderRadius: '10px',
                      background: 'rgba(255, 176, 32, 0.1)',
                      border: '1px solid rgba(255, 176, 32, 0.3)',
                      color: 'var(--ob-text-primary)',
                      fontWeight: 600,
                      fontSize: '0.82rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      textAlign: 'left'
                    }}
                  >
                    <span style={{ fontSize: '1.2rem' }}>⚔️</span>
                    <div>
                      <div>1v1 Arena</div>
                      <div style={{ fontSize: '0.7rem', color: 'var(--ob-text-secondary)' }}>Battle Ghost Records</div>
                    </div>
                  </button>
                </div>

                {/* Concept Nodes List */}
                <div style={{ borderTop: '1px solid var(--ob-border-subtle)', paddingTop: '1rem' }}>
                  <div style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--ob-text-secondary)', marginBottom: '8px' }}>
                    Synthesized Concepts Ready:
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                    {buildResult.concepts.map(c => (
                      <div 
                        key={c.id} 
                        onClick={() => navigate(`/learn/${c.id}`)}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          padding: '6px 10px',
                          background: 'rgba(255, 255, 255, 0.02)',
                          borderRadius: '6px',
                          cursor: 'pointer',
                          fontSize: '0.8rem'
                        }}
                      >
                        <span style={{ color: 'var(--ob-text-primary)', fontWeight: 600 }}>
                          {c.id} · {c.label}
                        </span>
                        <span style={{ color: 'var(--ob-accent-primary)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                          Learn <ArrowRight size={12} />
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              /* Idle Explanation Card */
              <div style={{ 
                background: 'var(--ob-bg-card)', 
                border: '1px solid var(--ob-border-subtle)', 
                borderRadius: '16px', 
                padding: '2rem',
                display: 'flex',
                flexDirection: 'column',
                gap: '1rem',
                height: '100%',
                justifyContent: 'center'
              }}>
                <div style={{ fontSize: '2.5rem' }}>⚡</div>
                <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--ob-text-primary)' }}>
                  How Topic Flow Building Works
                </h3>
                <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--ob-text-secondary)', lineHeight: 1.6 }}>
                  Select a topic or chapter on the left and click <strong>"Build Complete Topic Flow"</strong>.
                  OneBuk's autonomous cognitive synthesizer instantly maps out prerequisites, creates interactive physics sliders, registers D3 Brain Map dependencies, and configures Socratic misconception models.
                </p>
                <div style={{ 
                  background: 'rgba(76, 125, 255, 0.08)', 
                  border: '1px solid rgba(76, 125, 255, 0.2)', 
                  borderRadius: '10px', 
                  padding: '12px',
                  fontSize: '0.8rem',
                  color: 'var(--ob-text-primary)'
                }}>
                  💡 <strong>Tip:</strong> You can choose <strong>Optics</strong> to instantly build concave mirror ray-tracing labs, Snell's law refraction tanks, and prism dispersion simulations!
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: UPLOAD CUSTOM PDF */}
      {activeTab === 'upload' && (
        <div style={{ maxWidth: '650px', margin: '0 auto' }}>
          <div style={{ 
            background: 'var(--ob-bg-card)', 
            border: '1px solid var(--ob-border-subtle)', 
            borderRadius: '16px', 
            padding: '2.5rem' 
          }}>
            <h3 style={{ marginBottom: '1.5rem', fontSize: '1.25rem', color: 'var(--ob-text-primary)' }}>
              Upload Any Subject PDF Textbook
            </h3>
            <form onSubmit={handleUpload}>
              <div 
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                onDrop={(e) => { e.preventDefault(); setDragOver(false); setFile(e.dataTransfer.files[0]); }}
                style={{ 
                  border: `2px dashed ${dragOver ? 'var(--ob-accent-primary)' : 'var(--ob-border-subtle)'}`, 
                  padding: '3rem 2rem', 
                  borderRadius: '14px', 
                  textAlign: 'center',
                  marginBottom: '1.5rem',
                  cursor: 'pointer',
                  transition: 'all 0.2s',
                  background: dragOver ? 'rgba(76, 125, 255, 0.08)' : 'transparent'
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
                <div style={{ fontSize: '2.5rem', marginBottom: '0.75rem' }}>📄</div>
                <p style={{ color: file ? 'var(--ob-accent-primary)' : 'var(--ob-text-primary)', fontWeight: file ? 700 : 500, margin: 0 }}>
                  {file ? file.name : "Drop any PDF textbook here or click to browse"}
                </p>
                {file && (
                  <p style={{ color: 'var(--ob-text-secondary)', fontSize: '0.85rem', marginTop: '0.4rem' }}>
                    {(file.size / 1024 / 1024).toFixed(1)} MB
                  </p>
                )}
              </div>
              <button 
                type="submit" 
                style={{
                  width: '100%',
                  padding: '12px',
                  borderRadius: '8px',
                  border: 'none',
                  background: 'var(--ob-accent-primary)',
                  color: '#fff',
                  fontWeight: 700,
                  cursor: (!file || uploading) ? 'not-allowed' : 'pointer',
                  opacity: (!file || uploading) ? 0.6 : 1
                }}
                disabled={!file || uploading}
              >
                {uploading ? "Ingesting & Analyzing..." : "Start PDF Smart Graph Pipeline"}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* TAB 3: BOOK LIBRARY */}
      {activeTab === 'library' && (
        <div style={{ 
          background: 'var(--ob-bg-card)', 
          border: '1px solid var(--ob-border-subtle)', 
          borderRadius: '16px', 
          padding: '2rem' 
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
            <div>
              <h3 style={{ margin: 0, fontSize: '1.25rem', color: 'var(--ob-text-primary)' }}>
                Active Knowledge Library ({books.length})
              </h3>
              <p style={{ margin: '4px 0 0 0', fontSize: '0.85rem', color: 'var(--ob-text-secondary)' }}>
                Persistent textbook artifacts & cognitive graphs. Inspect, edit formulas, or surgically delete individual concepts and questions.
              </p>
            </div>
            <button
              onClick={fetchBooks}
              style={{
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--ob-border-subtle)',
                color: 'var(--ob-text-secondary)',
                borderRadius: '8px',
                padding: '6px 12px',
                fontSize: '0.8rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}
            >
              <RefreshCw size={12} /> Refresh
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
            {books.map((book) => {
              const isExpanded = expandedBookId === book.id;
              return (
                <div 
                  key={book.id} 
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    background: isExpanded ? 'rgba(76, 125, 255, 0.03)' : 'rgba(255, 255, 255, 0.02)',
                    border: isExpanded ? '1px solid var(--ob-accent-primary)' : '1px solid var(--ob-border-subtle)',
                    borderRadius: '14px',
                    overflow: 'hidden',
                    transition: 'border 0.2s, background 0.2s'
                  }}
                >
                  {/* Book Card Header */}
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '1.2rem 1.5rem',
                    gap: '1.5rem',
                    flexWrap: 'wrap'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flex: 1, minWidth: '280px' }}>
                      <div style={{ 
                        fontSize: '2rem', 
                        width: '48px', 
                        height: '48px', 
                        display: 'flex', 
                        alignItems: 'center', 
                        justifyContent: 'center', 
                        background: 'rgba(76, 125, 255, 0.1)', 
                        borderRadius: '12px' 
                      }}>
                        {book.subject === 'Chemistry' ? '🧪' : book.subject === 'Biology' ? '🧬' : '📖'}
                      </div>
                      <div>
                        <h4 style={{ fontSize: '1.05rem', fontWeight: 700, margin: '0 0 4px 0', color: 'var(--ob-text-primary)' }}>
                          {book.title || book.filename}
                        </h4>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '1.2rem', fontSize: '0.8rem', color: 'var(--ob-text-secondary)', flexWrap: 'wrap' }}>
                          <span>🧬 <strong>{book.total_concepts || 0}</strong> concepts</span>
                          <span>⚔️ <strong>{book.total_challenges || 0}</strong> challenges</span>
                          <span>⚠️ <strong>{book.total_misconceptions || 0}</strong> misconceptions</span>
                          <span style={{ color: 'var(--ob-status-success)', fontWeight: 600 }}>✓ {book.status || 'Active'}</span>
                          {book.subject && (
                            <span style={{ background: 'rgba(255, 255, 255, 0.06)', padding: '2px 8px', borderRadius: '4px' }}>
                              {book.subject}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <button
                        onClick={() => toggleInspectBook(book.id)}
                        style={{
                          padding: '8px 14px',
                          background: isExpanded ? 'var(--ob-accent-primary)' : 'rgba(76, 125, 255, 0.12)',
                          border: isExpanded ? '1px solid var(--ob-accent-primary)' : '1px solid rgba(76, 125, 255, 0.3)',
                          color: isExpanded ? '#fff' : 'var(--ob-accent-primary)',
                          borderRadius: '8px',
                          fontSize: '0.82rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px',
                          transition: 'all 0.2s'
                        }}
                      >
                        <Sliders size={14} />
                        <span>{isExpanded ? 'Collapse' : 'Inspect & Curate'}</span>
                        {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                      </button>

                      <button
                        onClick={() => navigate('/brainmap')}
                        style={{
                          padding: '8px 14px',
                          background: 'rgba(255, 255, 255, 0.05)',
                          border: '1px solid var(--ob-border-subtle)',
                          color: 'var(--ob-text-primary)',
                          borderRadius: '8px',
                          fontSize: '0.82rem',
                          fontWeight: 600,
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px'
                        }}
                      >
                        <span>Brain Map</span>
                        <ArrowRight size={13} />
                      </button>

                      {book.id !== 1 && (
                        <button 
                          onClick={() => handleDelete(book.id)}
                          title="Purge book and all dynamic artifacts"
                          style={{ 
                            background: 'rgba(255, 92, 92, 0.1)', 
                            border: '1px solid rgba(255, 92, 92, 0.3)', 
                            color: '#ff5c5c', 
                            cursor: 'pointer', 
                            fontSize: '0.8rem', 
                            fontWeight: 600,
                            padding: '8px 12px', 
                            borderRadius: '8px',
                            display: 'flex',
                            alignItems: 'center'
                          }}
                        >
                          <Trash2 size={14} />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Expandable Granular Curation Drawer */}
                  {isExpanded && (
                    <div style={{
                      background: '#131A28',
                      borderTop: '1px solid rgba(76, 125, 255, 0.2)',
                      padding: '1.5rem',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '1.2rem'
                    }}>
                      {/* Drawer Sub-nav */}
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
                        <div style={{ display: 'flex', gap: '6px', background: 'rgba(0, 0, 0, 0.25)', padding: '4px', borderRadius: '10px' }}>
                          {[
                            { id: 'nodes', label: 'Concepts', count: bookDetails?.nodes?.length || 0, icon: '🧬' },
                            { id: 'edges', label: 'Prerequisites', count: bookDetails?.edges?.length || 0, icon: '🔗' },
                            { id: 'misconceptions', label: 'Misconceptions', count: bookDetails?.misconceptions?.length || 0, icon: '⚠️' },
                            { id: 'challenges', label: 'Arena Challenges', count: bookDetails?.challenges?.length || 0, icon: '⚔️' }
                          ].map(t => (
                            <button
                              key={t.id}
                              onClick={() => setCurateTab(t.id)}
                              style={{
                                padding: '6px 12px',
                                borderRadius: '8px',
                                border: 'none',
                                cursor: 'pointer',
                                fontSize: '0.8rem',
                                fontWeight: 600,
                                display: 'flex',
                                alignItems: 'center',
                                gap: '6px',
                                background: curateTab === t.id ? 'var(--ob-accent-primary)' : 'transparent',
                                color: curateTab === t.id ? '#fff' : 'var(--ob-text-secondary)',
                                transition: 'all 0.15s'
                              }}
                            >
                              <span>{t.icon}</span>
                              <span>{t.label}</span>
                              <span style={{
                                background: curateTab === t.id ? 'rgba(255, 255, 255, 0.25)' : 'rgba(255, 255, 255, 0.08)',
                                padding: '1px 6px',
                                borderRadius: '10px',
                                fontSize: '0.72rem'
                              }}>
                                {t.count}
                              </span>
                            </button>
                          ))}
                        </div>

                        <div style={{ fontSize: '0.78rem', color: 'var(--ob-text-secondary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span>🎯 Surgical mode: Items removed here instantly invalidate cache without re-extracting.</span>
                        </div>
                      </div>

                      {/* Loading State */}
                      {loadingDetails && (
                        <div style={{ padding: '2.5rem', textAlign: 'center', color: 'var(--ob-text-secondary)' }}>
                          <RefreshCw size={24} style={{ animation: 'spin 1s linear infinite', marginBottom: '8px' }} />
                          <div>Loading curriculum architecture...</div>
                        </div>
                      )}

                      {/* SUB-TAB 1: CONCEPTS / NODES */}
                      {!loadingDetails && curateTab === 'nodes' && (
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: '1rem' }}>
                          {(!bookDetails?.nodes || bookDetails.nodes.length === 0) ? (
                            <div style={{ color: 'var(--ob-text-secondary)', padding: '1.5rem', gridColumn: '1 / -1', textAlign: 'center' }}>
                              No concepts remaining in this curriculum module.
                            </div>
                          ) : (
                            bookDetails.nodes.map((node) => (
                              <div
                                key={node.concept_id}
                                style={{
                                  background: '#1B2333',
                                  border: '1px solid var(--ob-border-subtle)',
                                  borderRadius: '10px',
                                  padding: '1.2rem',
                                  display: 'flex',
                                  flexDirection: 'column',
                                  gap: '0.75rem',
                                  position: 'relative'
                                }}
                              >
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
                                  <div>
                                    <div style={{ display: 'flex', gap: '6px', alignItems: 'center', marginBottom: '4px' }}>
                                      <span style={{
                                        background: 'rgba(76, 125, 255, 0.15)',
                                        color: 'var(--ob-accent-primary)',
                                        fontSize: '0.72rem',
                                        fontWeight: 700,
                                        padding: '2px 6px',
                                        borderRadius: '4px',
                                        fontFamily: 'monospace'
                                      }}>
                                        {node.concept_id}
                                      </span>
                                      <span style={{
                                        background: 'rgba(255, 255, 255, 0.05)',
                                        color: 'var(--ob-text-secondary)',
                                        fontSize: '0.72rem',
                                        padding: '2px 6px',
                                        borderRadius: '4px'
                                      }}>
                                        Level {node.difficulty || 1}/5
                                      </span>
                                    </div>
                                    <h5 style={{ margin: 0, fontSize: '0.95rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>
                                      {node.label}
                                    </h5>
                                  </div>

                                  <div style={{ display: 'flex', gap: '4px' }}>
                                    <button
                                      onClick={() => setEditingNode({ ...node })}
                                      title="Edit concept details"
                                      style={{
                                        background: 'rgba(255, 255, 255, 0.05)',
                                        border: '1px solid var(--ob-border-subtle)',
                                        color: 'var(--ob-text-secondary)',
                                        borderRadius: '6px',
                                        padding: '4px 8px',
                                        cursor: 'pointer',
                                        fontSize: '0.75rem'
                                      }}
                                    >
                                      <Edit3 size={13} />
                                    </button>
                                    <button
                                      onClick={() => handleDeleteNode(node.concept_id)}
                                      disabled={deletingItemId === node.concept_id}
                                      title="Surgically delete concept node & edges"
                                      style={{
                                        background: 'rgba(255, 92, 92, 0.1)',
                                        border: '1px solid rgba(255, 92, 92, 0.25)',
                                        color: '#ff5c5c',
                                        borderRadius: '6px',
                                        padding: '4px 8px',
                                        cursor: 'pointer',
                                        fontSize: '0.75rem',
                                        opacity: deletingItemId === node.concept_id ? 0.5 : 1
                                      }}
                                    >
                                      <Trash2 size={13} />
                                    </button>
                                  </div>
                                </div>

                                {node.key_formula && (
                                  <div style={{
                                    background: '#0A0E17',
                                    border: '1px solid rgba(76, 125, 255, 0.2)',
                                    borderRadius: '6px',
                                    padding: '6px 10px',
                                    fontSize: '0.78rem',
                                    fontFamily: 'monospace',
                                    color: 'var(--ob-accent-primary)'
                                  }}>
                                    📐 {node.key_formula}
                                  </div>
                                )}

                                <p style={{
                                  margin: 0,
                                  fontSize: '0.82rem',
                                  color: 'var(--ob-text-secondary)',
                                  lineHeight: 1.5,
                                  display: '-webkit-box',
                                  WebkitLineClamp: 3,
                                  WebkitBoxOrient: 'vertical',
                                  overflow: 'hidden'
                                }}>
                                  {node.definition || 'No definition text.'}
                                </p>
                              </div>
                            ))
                          )}
                        </div>
                      )}

                      {/* SUB-TAB 2: PREREQUISITES / EDGES */}
                      {!loadingDetails && curateTab === 'edges' && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                          {(!bookDetails?.edges || bookDetails.edges.length === 0) ? (
                            <div style={{ color: 'var(--ob-text-secondary)', padding: '1.5rem', textAlign: 'center' }}>
                              No prerequisite edges recorded. All concepts can be explored independently.
                            </div>
                          ) : (
                            bookDetails.edges.map((edge, idx) => {
                              const edgeKey = `${edge.from_id}-${edge.to_id}`;
                              return (
                                <div
                                  key={idx}
                                  style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'space-between',
                                    background: '#1B2333',
                                    border: '1px solid var(--ob-border-subtle)',
                                    borderRadius: '8px',
                                    padding: '10px 16px',
                                    gap: '12px'
                                  }}
                                >
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '0.85rem' }}>
                                    <span style={{
                                      fontFamily: 'monospace',
                                      fontWeight: 700,
                                      color: 'var(--ob-accent-primary)',
                                      background: 'rgba(76, 125, 255, 0.1)',
                                      padding: '3px 8px',
                                      borderRadius: '4px'
                                    }}>
                                      {edge.from_id}
                                    </span>
                                    <span style={{ color: 'var(--ob-text-secondary)', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '4px' }}>
                                      ── prerequisite for ──►
                                    </span>
                                    <span style={{
                                      fontFamily: 'monospace',
                                      fontWeight: 700,
                                      color: 'var(--ob-status-success)',
                                      background: 'rgba(46, 204, 113, 0.1)',
                                      padding: '3px 8px',
                                      borderRadius: '4px'
                                    }}>
                                      {edge.to_id}
                                    </span>
                                  </div>

                                  <button
                                    onClick={() => handleDeleteEdge(edge.from_id, edge.to_id)}
                                    disabled={deletingItemId === edgeKey}
                                    style={{
                                      background: 'rgba(255, 92, 92, 0.1)',
                                      border: '1px solid rgba(255, 92, 92, 0.25)',
                                      color: '#ff5c5c',
                                      borderRadius: '6px',
                                      padding: '4px 10px',
                                      cursor: 'pointer',
                                      fontSize: '0.75rem',
                                      display: 'flex',
                                      alignItems: 'center',
                                      gap: '4px'
                                    }}
                                  >
                                    <Trash2 size={12} />
                                    <span>Unlink</span>
                                  </button>
                                </div>
                              );
                            })
                          )}
                        </div>
                      )}

                      {/* SUB-TAB 3: MISCONCEPTIONS */}
                      {!loadingDetails && curateTab === 'misconceptions' && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                          {(!bookDetails?.misconceptions || bookDetails.misconceptions.length === 0) ? (
                            <div style={{ color: 'var(--ob-text-secondary)', padding: '1.5rem', textAlign: 'center' }}>
                              No student misconception traps recorded.
                            </div>
                          ) : (
                            bookDetails.misconceptions.map((m) => (
                              <div
                                key={m.misconception_id}
                                style={{
                                  background: '#1B2333',
                                  border: '1px solid var(--ob-border-subtle)',
                                  borderRadius: '10px',
                                  padding: '1.2rem',
                                  display: 'flex',
                                  justifyContent: 'space-between',
                                  alignItems: 'flex-start',
                                  gap: '1rem'
                                }}
                              >
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', flex: 1 }}>
                                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                                    <span style={{
                                      background: 'rgba(255, 176, 32, 0.15)',
                                      color: 'var(--ob-accent-warm)',
                                      fontFamily: 'monospace',
                                      fontSize: '0.75rem',
                                      fontWeight: 700,
                                      padding: '2px 6px',
                                      borderRadius: '4px'
                                    }}>
                                      {m.misconception_id}
                                    </span>
                                    {m.topic && (
                                      <span style={{ color: 'var(--ob-text-secondary)', fontSize: '0.75rem' }}>
                                        {m.topic}
                                      </span>
                                    )}
                                  </div>
                                  <div style={{ fontSize: '0.85rem', color: '#ff7b7b' }}>
                                    <strong>❌ Student Trap:</strong> {m.statement}
                                  </div>
                                  <div style={{ fontSize: '0.85rem', color: 'var(--ob-status-success)' }}>
                                    <strong>✅ Scientific Correction:</strong> {m.correct_model}
                                  </div>
                                </div>

                                <button
                                  onClick={() => handleDeleteMisconception(m.misconception_id)}
                                  disabled={deletingItemId === m.misconception_id}
                                  style={{
                                    background: 'rgba(255, 92, 92, 0.1)',
                                    border: '1px solid rgba(255, 92, 92, 0.25)',
                                    color: '#ff5c5c',
                                    borderRadius: '6px',
                                    padding: '6px 10px',
                                    cursor: 'pointer',
                                    fontSize: '0.75rem',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '4px'
                                  }}
                                >
                                  <Trash2 size={13} />
                                  <span>Delete</span>
                                </button>
                              </div>
                            ))
                          )}
                        </div>
                      )}

                      {/* SUB-TAB 4: ARENA CHALLENGES */}
                      {!loadingDetails && curateTab === 'challenges' && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                          {(!bookDetails?.challenges || bookDetails.challenges.length === 0) ? (
                            <div style={{ color: 'var(--ob-text-secondary)', padding: '1.5rem', textAlign: 'center' }}>
                              No Arena challenges generated for this chapter yet.
                            </div>
                          ) : (
                            bookDetails.challenges.map((c) => (
                              <div
                                key={c.challenge_id}
                                style={{
                                  background: '#1B2333',
                                  border: '1px solid var(--ob-border-subtle)',
                                  borderRadius: '10px',
                                  padding: '1.2rem',
                                  display: 'flex',
                                  justifyContent: 'space-between',
                                  alignItems: 'flex-start',
                                  gap: '1rem'
                                }}
                              >
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', flex: 1 }}>
                                  <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                                    <span style={{
                                      background: 'rgba(76, 125, 255, 0.15)',
                                      color: 'var(--ob-accent-primary)',
                                      fontFamily: 'monospace',
                                      fontSize: '0.75rem',
                                      fontWeight: 700,
                                      padding: '2px 6px',
                                      borderRadius: '4px'
                                    }}>
                                      {c.challenge_id}
                                    </span>
                                    {c.concept_id && (
                                      <span style={{
                                        background: 'rgba(255, 255, 255, 0.05)',
                                        color: 'var(--ob-text-secondary)',
                                        fontSize: '0.72rem',
                                        padding: '2px 6px',
                                        borderRadius: '4px'
                                      }}>
                                        Concept: {c.concept_id}
                                      </span>
                                    )}
                                    <span style={{
                                      background: 'rgba(255, 176, 32, 0.1)',
                                      color: 'var(--ob-accent-warm)',
                                      fontSize: '0.72rem',
                                      padding: '2px 6px',
                                      borderRadius: '4px'
                                    }}>
                                      Diff: {c.difficulty || 1}/5
                                    </span>
                                  </div>

                                  <div style={{ fontSize: '0.9rem', color: 'var(--ob-text-primary)', fontWeight: 600 }}>
                                    {c.question}
                                  </div>

                                  <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', fontSize: '0.82rem', marginTop: '2px' }}>
                                    <span style={{
                                      background: 'rgba(46, 204, 113, 0.15)',
                                      color: 'var(--ob-status-success)',
                                      fontWeight: 600,
                                      padding: '2px 8px',
                                      borderRadius: '4px'
                                    }}>
                                      Expected: {c.answer} {c.answer_unit || ''}
                                    </span>
                                    {c.explanation && (
                                      <span style={{ color: 'var(--ob-text-secondary)', fontStyle: 'italic' }}>
                                        {c.explanation}
                                      </span>
                                    )}
                                  </div>
                                </div>

                                <button
                                  onClick={() => handleDeleteChallenge(c.challenge_id)}
                                  disabled={deletingItemId === c.challenge_id}
                                  style={{
                                    background: 'rgba(255, 92, 92, 0.1)',
                                    border: '1px solid rgba(255, 92, 92, 0.25)',
                                    color: '#ff5c5c',
                                    borderRadius: '6px',
                                    padding: '6px 10px',
                                    cursor: 'pointer',
                                    fontSize: '0.75rem',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '4px'
                                  }}
                                >
                                  <Trash2 size={13} />
                                  <span>Delete</span>
                                </button>
                              </div>
                            ))
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* IN-PLACE CONCEPT EDIT MODAL */}
      {editingNode && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          backdropFilter: 'blur(4px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
          padding: '1rem'
        }}>
          <div style={{
            background: '#131A28',
            border: '1px solid var(--ob-accent-primary)',
            borderRadius: '16px',
            maxWidth: '560px',
            width: '100%',
            padding: '2rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.2rem',
            boxShadow: '0 16px 36px rgba(0, 0, 0, 0.6)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Edit3 size={18} color="var(--ob-accent-primary)" />
                <h3 style={{ margin: 0, fontSize: '1.15rem', color: 'var(--ob-text-primary)' }}>
                  Edit Concept: <span style={{ fontFamily: 'monospace', color: 'var(--ob-accent-primary)' }}>{editingNode.concept_id}</span>
                </h3>
              </div>
              <button
                onClick={() => setEditingNode(null)}
                style={{ background: 'transparent', border: 'none', color: 'var(--ob-text-secondary)', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                  Concept Label / Title
                </label>
                <input
                  type="text"
                  value={editingNode.label || ''}
                  onChange={(e) => setEditingNode({ ...editingNode, label: e.target.value })}
                  style={{
                    width: '100%',
                    background: '#0A0E17',
                    border: '1px solid var(--ob-border-subtle)',
                    borderRadius: '8px',
                    padding: '8px 12px',
                    color: 'var(--ob-text-primary)',
                    fontSize: '0.9rem'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                  Key Formula (LaTeX / Math notation)
                </label>
                <input
                  type="text"
                  value={editingNode.key_formula || ''}
                  onChange={(e) => setEditingNode({ ...editingNode, key_formula: e.target.value })}
                  style={{
                    width: '100%',
                    background: '#0A0E17',
                    border: '1px solid var(--ob-border-subtle)',
                    borderRadius: '8px',
                    padding: '8px 12px',
                    color: 'var(--ob-text-primary)',
                    fontSize: '0.9rem',
                    fontFamily: 'monospace'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                  Pedagogical Difficulty (1 = Foundational, 5 = Master)
                </label>
                <select
                  value={editingNode.difficulty || 1}
                  onChange={(e) => setEditingNode({ ...editingNode, difficulty: parseInt(e.target.value, 10) })}
                  style={{
                    width: '100%',
                    background: '#0A0E17',
                    border: '1px solid var(--ob-border-subtle)',
                    borderRadius: '8px',
                    padding: '8px 12px',
                    color: 'var(--ob-text-primary)',
                    fontSize: '0.9rem'
                  }}
                >
                  <option value={1}>Level 1 - Foundational Axiom</option>
                  <option value={2}>Level 2 - Core Principle</option>
                  <option value={3}>Level 3 - Intermediate Derivation</option>
                  <option value={4}>Level 4 - Advanced Application</option>
                  <option value={5}>Level 5 - Complex Synthesis</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                  Scientific Definition & Core Explanation
                </label>
                <textarea
                  rows={4}
                  value={editingNode.definition || ''}
                  onChange={(e) => setEditingNode({ ...editingNode, definition: e.target.value })}
                  style={{
                    width: '100%',
                    background: '#0A0E17',
                    border: '1px solid var(--ob-border-subtle)',
                    borderRadius: '8px',
                    padding: '8px 12px',
                    color: 'var(--ob-text-primary)',
                    fontSize: '0.88rem',
                    lineHeight: 1.5,
                    resize: 'vertical'
                  }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '0.5rem' }}>
              <button
                onClick={() => setEditingNode(null)}
                style={{
                  padding: '8px 16px',
                  background: 'transparent',
                  border: '1px solid var(--ob-border-subtle)',
                  color: 'var(--ob-text-secondary)',
                  borderRadius: '8px',
                  fontSize: '0.85rem',
                  cursor: 'pointer'
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleSaveNodeEdit}
                disabled={savingEdit}
                style={{
                  padding: '8px 18px',
                  background: 'var(--ob-accent-primary)',
                  border: 'none',
                  color: '#fff',
                  borderRadius: '8px',
                  fontSize: '0.85rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                {savingEdit ? <RefreshCw size={14} style={{ animation: 'spin 1s linear infinite' }} /> : <Check size={14} />}
                <span>Save Concept</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* FLOATING STATUS TOAST */}
      {statusMessage && (
        <div style={{
          position: 'fixed',
          bottom: '24px',
          right: '24px',
          background: '#1B2333',
          border: '1px solid var(--ob-accent-primary)',
          color: '#F2F5FA',
          padding: '12px 20px',
          borderRadius: '10px',
          boxShadow: '0 8px 24px rgba(0,0,0,0.5)',
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          zIndex: 9999
        }}>
          <CheckCircle2 size={18} color="#2ECC71" />
          <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>{statusMessage}</span>
        </div>
      )}
    </div>
  );
}
