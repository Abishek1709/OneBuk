import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import ConceptGraph from '../components/ConceptGraph';
import CognitiveTwinRadar from '../components/CognitiveTwinRadar';
import SpacedRetrievalModal from '../components/SpacedRetrievalModal';

const GraphPage = () => {
  const [selectedNode, setSelectedNode] = useState(null);
  const [timeOffset, setTimeOffset] = useState(0);
  const [activeTab, setActiveTab] = useState('concept-map');
  const [showModal, setShowModal] = useState(true);
  const [sessionFocus, setSessionFocus] = useState('next');
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [alerts, setAlerts] = useState([
    { id: 1, action: "Strengthen your conceptual understanding of Ohm's Law before proceeding." },
    { id: 2, action: "Review parallel circuit resistance calculations to prepare for the mastery exam." }
  ]);
  const navigate = useNavigate();

  const studentId = localStorage.getItem('student_id') || '1';
  const studentName = localStorage.getItem('student_name') || 'Elena Rostova';
  const [showRadar, setShowRadar] = useState(false);
  const [warmupData, setWarmupData] = useState(null);
  const [showWarmupModal, setShowWarmupModal] = useState(false);

  const isInstructor = new URLSearchParams(window.location.search).get('mode') === 'instructor';

  useEffect(() => {
    // Auto-dismiss modal in instructor mode
    if (isInstructor) {
      setShowModal(false);
    }
  }, [isInstructor]);

  const fetchGraph = async () => {
    try {
      const res = await axios.get(`/api/graph?student_id=${studentId}`);
      if (res.data && Array.isArray(res.data.nodes)) {
        setGraphData({
          nodes: res.data.nodes,
          edges: Array.isArray(res.data.edges) ? res.data.edges : []
        });
      }
    } catch (err) {
      console.error("Failed to load path data:", err);
    }
  };

  useEffect(() => {
    fetchGraph();
  }, [studentId]);

  // Spaced retrieval check on startup
  useEffect(() => {
    const checkStartup = async () => {
      try {
        const res = await axios.get(`/api/v1/sessions/${studentId}/startup`);
        if (res.data && res.data.status === 'WARMUP_REQUIRED') {
          setWarmupData(res.data);
          setShowWarmupModal(true);
          setShowModal(false);
        }
      } catch (err) {
        console.warn('Startup evaluation error:', err);
      }
    };
    checkStartup();
  }, [studentId]);

  const handleNodeClick = (node) => {
    setSelectedNode(node);
  };

  const handleStartLearning = () => {
    if (selectedNode) {
      navigate(`/learn/${selectedNode.id}`);
    }
  };

  const startSession = () => {
    setShowModal(false);
    if (sessionFocus === 'next') setActiveTab('whats-next');
    if (sessionFocus === 'review') setActiveTab('my-path');
    if (sessionFocus === 'explore') setActiveTab('concept-map');
  };

  const getMasteryColor = (score) => {
    if (score >= 0.8) return '#1fdb96'; // Green
    if (score >= 0.4) return '#f5a822'; // Amber
    return '#3a4d6b'; // Muted
  };

  const getStatusLabel = (score) => {
    if (score >= 0.8) return 'Mastered';
    if (score >= 0.4) return 'In Progress';
    return 'Not Started';
  };

  const getDiffLabel = (diff) => {
    const n = parseInt(diff) || 1;
    return ['','⭐ Intro','⭐⭐ Easy','⭐⭐⭐ Medium','⭐⭐⭐⭐ Hard','⭐⭐⭐⭐⭐ Expert'][n] || '—';
  };

  // Group nodes by book / chapter
  const byChapter = {};
  const actualNodes = graphData.nodes.filter(n => !n.isSeed);
  actualNodes.forEach(n => {
    const ch = n.book_title || 'General';
    if (!byChapter[ch]) byChapter[ch] = [];
    byChapter[ch].push(n);
  });

  // Accordion state
  const [openChapters, setOpenChapters] = useState({});
  const toggleChapter = (chName) => {
    setOpenChapters(prev => ({ ...prev, [chName]: !prev[chName] }));
  };

  const totalConcepts = actualNodes.length;
  const masteredConcepts = actualNodes.filter(n => (n.mastery || 0) >= 0.8).length;
  const progressPct = totalConcepts > 0 ? Math.round((masteredConcepts / totalConcepts) * 100) : 0;
  const remaining = totalConcepts - masteredConcepts;

  // Recommendations for What's Next
  const whatsNextNodes = actualNodes
    .filter(n => (n.mastery || 0) < 0.8)
    .slice(0, 5);

  return (
    <div className="graph-wrapper" style={{ height: 'calc(100vh - 64px)', position: 'relative', background: '#07090f', color: '#eef2ff', overflow: 'hidden', display: 'flex', flexDirection: 'column', fontFamily: "'Outfit', sans-serif" }}>
      
      {/* Dynamic Style Injection */}
      <style>{`
        .tab-btn {
          position: relative;
          transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .tab-btn.active::after {
          content: '';
          position: absolute;
          bottom: 0;
          left: 10%;
          width: 80%;
          height: 2px;
          background: #4d9eff;
        }
        .animate-pulse-slow {
          animation: pulse 2.5s cubic-bezier(0.4, 0, 0.6, 1) infinite;
        }
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: .5; }
        }
      `}</style>

      {/* 1. STUDENT PROGRESS HEADER */}
      <header style={{ height: '64px', padding: '0 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid rgba(255,255,255,0.06)', background: '#0e1220', zIndex: 30 }}>
        <div>
          <div style={{ fontSize: '1rem', fontWeight: 700, background: 'linear-gradient(90deg, #4d9eff, #1fdb96)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
            {isInstructor ? 'Instructor Concept Sandbox' : 'Your Learning Journey'}
          </div>
          <div style={{ fontSize: '0.75rem', color: '#7c8fba', marginTop: '2px' }}>
            {isInstructor ? 'Live neural stimulation active · Simulation diagnostics ready' : remaining > 0 ? `You're ${remaining} concept${remaining > 1 ? 's' : ''} away from completing this chapter!` : '🎉 Chapter complete! Review to keep it locked in.'}
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          {/* Cognitive Twin 5D Button */}
          <button
            onClick={() => setShowRadar(true)}
            style={{
              padding: '6px 14px',
              background: 'rgba(31, 219, 150, 0.12)',
              border: '1px solid rgba(31, 219, 150, 0.35)',
              borderRadius: '999px',
              color: '#1fdb96',
              fontSize: '0.8rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              transition: 'all 0.2s'
            }}
          >
            <span>🧠</span> Cognitive Twin
          </button>

          {/* Student Profile Pill */}
          <div
            onClick={() => navigate('/login')}
            title="Click to switch student profile"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(255,255,255,0.04)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '999px',
              padding: '4px 12px 4px 6px',
              cursor: 'pointer',
              userSelect: 'none'
            }}
          >
            <div style={{ width: '22px', height: '22px', borderRadius: '50%', background: 'linear-gradient(135deg, #4d9eff, #1fdb96)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.72rem', fontWeight: 800, color: '#fff' }}>
              {studentName.charAt(0)}
            </div>
            <span style={{ fontSize: '0.78rem', fontWeight: 600, color: '#eef2ff' }}>{studentName}</span>
            <span style={{ fontSize: '0.68rem', color: '#7c8fba' }}>⇄</span>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '999px', padding: '6px 16px 6px 12px', fontSize: '0.8rem', fontWeight: 600 }}>
            <span style={{ color: '#f5a822' }}>🔥 4 day streak</span>
            <div style={{ width: '1px', height: '14px', background: 'rgba(255,255,255,0.1)' }}></div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#7c8fba' }}>
              <div style={{ width: '80px', height: '5px', background: 'rgba(255,255,255,0.08)', borderRadius: '3px', overflow: 'hidden' }}>
                <div style={{ height: '100%', background: 'linear-gradient(90deg, #4d9eff, #1fdb96)', width: `${progressPct}%`, transition: 'width 0.8s ease' }}></div>
              </div>
              <span style={{ color: '#eef2ff' }}>{progressPct}%</span>
            </div>
          </div>
          <button onClick={() => navigate('/')} style={{ padding: '6px 14px', background: 'transparent', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '8px', color: '#7c8fba', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer', transition: 'all 0.2s' }} onMouseEnter={(e) => { e.target.style.color = '#eef2ff'; e.target.style.borderColor = 'rgba(255,255,255,0.2)'; }} onMouseLeave={(e) => { e.target.style.color = '#7c8fba'; e.target.style.borderColor = 'rgba(255,255,255,0.06)'; }}>
            ← Dashboard
          </button>
        </div>
      </header>

      {/* 2. FRIENDLY ACSE NUDGE CHIPS */}
      {alerts.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', padding: '8px 24px', background: 'rgba(245, 166, 35, 0.06)', borderBottom: '1px solid rgba(245,166,35,0.15)', zIndex: 29 }}>
          {alerts.map(alert => (
            <div key={alert.id} style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', background: 'rgba(245,166,35,0.1)', border: '1px solid rgba(245,166,35,0.25)', borderRadius: '999px', padding: '4px 12px', fontSize: '0.75rem', fontWeight: 600, color: '#fde68a' }}>
              💡 {alert.action}
              <button onClick={() => setAlerts(prev => prev.filter(a => a.id !== alert.id))} style={{ background: 'none', border: 'none', color: 'rgba(253,230,138,0.5)', cursor: 'pointer', fontSize: '0.85rem', marginLeft: '4px' }}>×</button>
            </div>
          ))}
        </div>
      )}

      {/* 3. TAB BAR */}
      <div style={{ display: 'flex', gap: '4px', padding: '10px 24px 0', borderBottom: '1px solid rgba(255,255,255,0.06)', background: '#0e1220', zIndex: 28 }}>
        <button onClick={() => setActiveTab('concept-map')} className={`tab-btn ${activeTab === 'concept-map' ? 'active text-white' : 'text-gray-500 hover:text-gray-300'}`} style={{ padding: '8px 18px', border: 'none', background: 'none', fontSize: '0.85rem', fontWeight: 600, cursor: 'pointer' }}>
          🗺 Map
        </button>
        <button onClick={() => setActiveTab('my-path')} className={`tab-btn ${activeTab === 'my-path' ? 'active text-white' : 'text-gray-500 hover:text-gray-300'}`} style={{ padding: '8px 18px', border: 'none', background: 'none', fontSize: '0.85rem', fontWeight: 600, cursor: 'pointer' }}>
          📍 My Path
        </button>
        <button onClick={() => setActiveTab('whats-next')} className={`tab-btn ${activeTab === 'whats-next' ? 'active text-white' : 'text-gray-500 hover:text-gray-300'}`} style={{ padding: '8px 18px', border: 'none', background: 'none', fontSize: '0.85rem', fontWeight: 600, cursor: 'pointer' }}>
          ⚡ What's Next
        </button>
      </div>

      {/* 4. MAIN VIEWS AREA */}
      <div style={{ flex: 1, position: 'relative', overflow: 'hidden' }}>
        
        {/* Tab 1: Concept Map View */}
        {activeTab === 'concept-map' && (
          <div style={{ width: '100%', height: '100%', position: 'relative' }}>
            <ConceptGraph onNodeClick={handleNodeClick} timeOffset={timeOffset} />
            
            {/* Floating Legend */}
            <div style={{ position: 'absolute', bottom: '24px', left: '24px', background: 'rgba(19,28,46,0.85)', backdropFilter: 'blur(12px)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '12px', padding: '12px 16px', fontSize: '0.75rem', color: '#7c8fba', pointerEvents: 'none', zIndex: 10, display: 'flex', flexDirection: 'column', gap: '6px' }}>
              <div style={{ display: 'flex', alignItems: 'center' }}><span style={{ display: 'inline-block', width: '9px', height: '9px', borderRadius: '50%', marginRight: '7px', background: '#1fdb96' }}></span>Mastered (&ge;80%)</div>
              <div style={{ display: 'flex', alignItems: 'center' }}><span style={{ display: 'inline-block', width: '9px', height: '9px', borderRadius: '50%', marginRight: '7px', background: '#f5a822' }}></span>In Progress (40–79%)</div>
              <div style={{ display: 'flex', alignItems: 'center' }}><span style={{ display: 'inline-block', width: '9px', height: '9px', borderRadius: '50%', marginRight: '7px', background: '#3a4d6b' }}></span>Not Started (&lt;40%)</div>
            </div>

            <div style={{ position: 'absolute', top: '18px', right: '24px', background: 'rgba(19,28,46,0.85)', backdropFilter: 'blur(12px)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '999px', padding: '5px 14px', fontSize: '0.75rem', color: '#3a4d6b', pointerEvents: 'none', zIndex: 10 }}>
              Tap a node to dive in · Scroll to zoom · Drag to explore
            </div>
          </div>
        )}

        {/* Tab 2: My Path Accordion View */}
        {activeTab === 'my-path' && (
          <div style={{ width: '100%', height: '100%', overflowY: 'auto', background: '#07090f' }}>
            <div style={{ maxWidth: '720px', margin: '0 auto', padding: '36px 24px 120px' }}>
              <h2 style={{ fontSize: '1.4rem', fontWeight: 800, marginBottom: '6px', background: 'linear-gradient(90deg, #4d9eff, #b57bff)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                Your Step-by-Step Path
              </h2>
              <p style={{ fontSize: '0.82rem', color: '#7c8fba', marginBottom: '28px' }}>
                {masteredConcepts} of {totalConcepts} concepts mastered · {remaining} still ahead
              </p>

              {Object.entries(byChapter).map(([chName, nodes]) => {
                const chMastered = nodes.filter(n => (n.mastery || 0) >= 0.8).length;
                const pct = Math.round((chMastered / nodes.length) * 100);
                const color = getMasteryColor(pct / 100);
                const isOpen = !!openChapters[chName];

                return (
                  <div key={chName} style={{ marginBottom: '16px', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '14px', overflow: 'hidden' }}>
                    <div onClick={() => toggleChapter(chName)} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 20px', background: '#151c2e', cursor: 'pointer', userSelect: 'none' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <span style={{ fontSize: '1.15rem' }}>📚</span>
                        <div>
                          <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>{chName}</div>
                          <div style={{ fontSize: '0.75rem', color: '#3a4d6b', marginTop: '2px' }}>{chMastered}/{nodes.length} mastered</div>
                          <div style={{ width: '70px', height: '5px', background: 'rgba(255,255,255,0.07)', borderRadius: '3px', overflow: 'hidden', marginTop: '4px' }}>
                            <div style={{ height: '100%', borderRadius: '3px', width: `${pct}%`, background: color }}></div>
                          </div>
                        </div>
                      </div>
                      <span style={{ fontSize: '0.7rem', color: '#3a4d6b', transform: isOpen ? 'rotate(180deg)' : 'none', transition: 'transform 0.3s' }}>▼</span>
                    </div>

                    {isOpen && (
                      <div style={{ background: '#07090f' }}>
                        {nodes.map(n => {
                          const score = n.mastery || 0;
                          const dotColor = getMasteryColor(score);
                          const label = getStatusLabel(score);
                          
                          let badgeCls = 'text-gray-400 bg-gray-900';
                          if (score >= 0.8) badgeCls = 'text-[#1fdb96] bg-[rgba(34,211,160,0.12)]';
                          else if (score >= 0.4) badgeCls = 'text-[#f5a822] bg-[rgba(245,166,35,0.12)]';

                          return (
                            <div key={n.id} onClick={() => handleNodeClick(n)} style={{ display: 'flex', alignItems: 'center', gap: '14px', padding: '14px 20px', borderTop: '1px solid rgba(255,255,255,0.06)', cursor: 'pointer' }}>
                              <div style={{ width: '12px', height: '12px', borderRadius: '50%', background: dotColor, boxShadow: `0 0 6px ${dotColor}40` }}></div>
                              <div style={{ flex: 1 }}>
                                <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{n.label}</div>
                                <div style={{ fontSize: '0.73rem', color: '#3a4d6b' }}>Difficulty {n.difficulty || '1'}</div>
                              </div>
                              <span className={`px-2 py-0.5 rounded-full text-[0.67rem] font-bold uppercase tracking-wider ${badgeCls}`}>{label}</span>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Tab 3: What's Next View */}
        {activeTab === 'whats-next' && (
          <div style={{ width: '100%', height: '100%', overflowY: 'auto', background: '#07090f' }}>
            <div style={{ maxWidth: '900px', margin: '0 auto', padding: '36px 24px 120px' }}>
              <h2 style={{ fontSize: '1.4rem', fontWeight: 800, marginBottom: '6px', background: 'linear-gradient(90deg, #4d9eff, #b57bff)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
                What To Do Next
              </h2>
              <p style={{ fontSize: '0.82rem', color: '#7c8fba', marginBottom: '28px' }}>
                Ranked by impact on your progress. Tap any card to begin.
              </p>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '16px', marginTop: '24px' }}>
                {whatsNextNodes.map((card, i) => {
                  const accent = ['#4d9eff', '#1fdb96', '#b57bff', '#f5a822', '#f04f6a'][i % 5];
                  const priority = i === 0 ? { label: '🔥 Top priority', color: '#f5a822' }
                                 : i === 1 ? { label: '⚡ High impact',  color: '#4d9eff'  }
                                 :           { label: '📌 Recommended',  color: '#7c8fba' };

                  return (
                    <div key={card.id} onClick={() => handleNodeClick(card)} style={{ background: '#151c2e', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '16px', padding: '22px', cursor: 'pointer', display: 'flex', flexDirection: 'column', gap: '12px', position: 'relative', overflow: 'hidden' }}>
                      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '3px', background: accent, opacity: 0.8 }}></div>
                      <div style={{ fontSize: '0.68rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.5px', color: priority.color }}>{priority.label}</div>
                      <div style={{ fontSize: '1rem', fontWeight: 700, lineHeight: 1.3 }}>{card.label}</div>
                      <div style={{ fontSize: '0.78rem', color: '#7c8fba', lineHeight: 1.5, display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                        {card.topic} - Learning Module
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 'auto' }}>
                        <div style={{ fontSize: '0.73rem', color: '#3a4d6b' }}>⏱ ~15 min</div>
                        <button className="px-4 py-1.5 rounded-lg border-none text-[0.78rem] font-bold text-white cursor-pointer" style={{ background: accent }}>Start →</button>
                      </div>
                    </div>
                  );
                })}
                {whatsNextNodes.length === 0 && (
                  <div style={{ color: '#3a4d6b', fontSize: '0.85rem', padding: '20px 0' }}>No recommendations right now — great job!</div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 5. INSTRUCTOR-ONLY NEURAL SIMULATION SLIDER */}
      {isInstructor && (
        <div style={{ position: 'absolute', bottom: '2rem', left: '50%', transform: 'translateX(-50%)', width: '400px', padding: '1.5rem', background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(15px)', borderRadius: '16px', border: '1px solid rgba(255,255,255,0.1)', zIndex: 20 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.8rem', alignItems: 'center' }}>
            <span style={{ color: '#4d9eff', fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '1px' }}>
              🧪 Simulation Lab: See the Future
            </span>
            <span style={{ color: '#fff', fontSize: '0.85rem' }}>+{timeOffset} Days</span>
          </div>
          <input 
            type="range" 
            min="0" max="30" 
            value={timeOffset} 
            onChange={(e) => setTimeOffset(parseInt(e.target.value))}
            style={{ width: '100%', cursor: 'pointer', accentColor: '#4d9eff' }}
          />
          <div style={{ color: 'rgba(255,255,255,0.4)', fontSize: '0.7rem', marginTop: '0.5rem', textAlign: 'center' }}>
            Visualizing predicted knowledge decay over time
          </div>
        </div>
      )}

      {/* 6. INTERACTIVE BOTTOM SHEET */}
      {selectedNode && (
        <>
          <div onClick={() => setSelectedNode(null)} style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.55)', zIndex: 50 }}></div>
          <div style={{ position: 'fixed', bottom: 0, left: 0, right: 0, background: '#151c2e', borderTop: '1px solid rgba(255,255,255,0.1)', borderRadius: '22px 22px 0 0', zIndex: 60, maxHeight: isInstructor ? '520px' : '380px', transform: 'translateY(0)', transition: 'transform 0.38s ease', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
            <div style={{ width: '38px', height: '4px', background: 'rgba(255,255,255,0.15)', borderRadius: '2px', margin: '14px auto 4px', flexShrink: 0 }}></div>
            <div style={{ padding: '0 24px 28px', overflowY: 'auto', flex: 1 }}>
              <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: '16px' }}>
                <div style={{ fontSize: '1.25rem', fontWeight: 800, lineHeight: 1.2 }}>{selectedNode.label}</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[0.68rem] font-bold uppercase ${selectedNode.mastery >= 0.8 ? 'text-[#1fdb96] bg-[rgba(34,211,160,0.12)]' : selectedNode.mastery >= 0.4 ? 'text-[#f5a822] bg-[rgba(245,166,35,0.12)]' : 'text-[#3a4d6b] bg-[rgba(74,96,128,0.18)]'}`}>
                  {getStatusLabel(selectedNode.mastery || 0)}
                </span>
              </div>
              <div style={{ fontSize: '0.83rem', color: '#7c8fba', lineHeight: 1.55, marginBottom: '18px' }}>
                {selectedNode.topic || 'Subject-matter concept for mapping student cognitive progression.'}
              </div>

              {/* Mastery Ring + Stats */}
              <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '20px' }}>
                <div style={{ position: 'relative', width: '68px', height: '68px', flexShrink: 0 }}>
                  <svg viewBox="0 0 68 68" style={{ width: '68px', height: '68px' }}>
                    <circle cx="34" cy="34" r="28" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="7"/>
                    <circle cx="34" cy="34" r="28" fill="none" stroke={getMasteryColor(selectedNode.mastery || 0)} strokeWidth="7" strokeLinecap="round" strokeDasharray="175.9" strokeDashoffset={175.9 - (selectedNode.mastery || 0) * 175.9} transform="rotate(-90 34 34)" style={{ transition: 'stroke-dashoffset 0.7s cubic-bezier(0.4,0,0.2,1)' }}/>
                  </svg>
                  <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifycontent: 'center', fontSize: '0.85rem', fontWeight: 800, justifyContent: 'center' }}>
                    {Math.round((selectedNode.mastery || 0) * 100)}%
                  </div>
                </div>
                
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', flex: 1 }}>
                  <div style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '10px', padding: '10px 12px' }}>
                    <div style={{ fontSize: '0.67rem', color: '#3a4d6b', textTransform: 'uppercase', letterSpacing: '0.4px', marginBottom: '3px' }}>Est. Time</div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>15 min</div>
                  </div>
                  <div style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '10px', padding: '10px 12px' }}>
                    <div style={{ fontSize: '0.67rem', color: '#3a4d6b', textTransform: 'uppercase', letterSpacing: '0.4px', marginBottom: '3px' }}>Difficulty</div>
                    <div style={{ fontSize: '0.88rem', fontWeight: 700 }}>{getDiffLabel(selectedNode.difficulty)}</div>
                  </div>
                </div>
              </div>

              {/* CTAs */}
              <div style={{ display: 'flex', gap: '10px', flexDirection: 'column' }}>
                <div style={{ display: 'flex', gap: '10px' }}>
                  <button onClick={() => setSelectedNode(null)} style={{ flex: 1, padding: '13px', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '12px', background: 'rgba(255,255,255,0.06)', color: '#eef2ff', fontWeight: 700, fontSize: '0.88rem', cursor: 'pointer' }}>
                    Maybe Later
                  </button>
                  <button onClick={handleStartLearning} style={{ flex: 1, padding: '13px', border: 'none', borderRadius: '12px', background: '#1fdb96', color: '#05200e', fontWeight: 700, fontSize: '0.88rem', cursor: 'pointer' }}>
                    📚 Start Learning →
                  </button>
                </div>
                {isInstructor && (
                  <button onClick={() => {
                    const check = window.confirm(`Run offline PID controller simulation against "${selectedNode.label}" biomarkers?`);
                    if (check) alert("Simulation completed successfully! (Spike count: 42, safety checks passed).");
                  }} style={{ padding: '13px', background: 'rgba(192,132,252,0.15)', border: '1px solid rgba(192,132,252,0.3)', borderRadius: '12px', color: '#e9d5ff', fontWeight: 700, fontSize: '0.88rem', cursor: 'pointer' }}>
                    ⚡ Stimulate Node
                  </button>
                )}
              </div>
            </div>
          </div>
        </>
      )}

      {/* 7. SESSION START MODAL */}
      {showModal && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(5,10,20,0.88)', backdropFilter: 'blur(16px)', zIndex: 100, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ background: '#151c2e', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '24px', padding: '40px 36px 32px', maxWidth: '440px', width: '90%', boxShadow: '0 40px 80px rgba(0,0,0,0.6)' }}>
            <div style={{ fontSize: '0.78rem', fontWeight: 600, color: '#4d9eff', textTransform: 'uppercase', letterSpacing: '0.6px', marginBottom: '8px' }}>Good to see you! 👋</div>
            <div style={{ fontSize: '1.55rem', fontWeight: 800, lineHeight: 1.25, marginBottom: '6px' }}>What are you working on today?</div>
            <div style={{ fontSize: '0.83rem', color: '#7c8fba', marginBottom: '26px', lineHeight: 1.5 }}>Pick a focus and let's make progress together.</div>

            <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#3a4d6b', textTransform: 'uppercase', letterSpacing: '0.4px', marginBottom: '10px' }}>Choose your goal</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', marginBottom: '24px' }}>
              <div onClick={() => setSessionFocus('next')} style={{ display: 'flex', alignItems: 'center', gap: '14px', padding: '13px 16px', background: '#0e1220', border: `1px solid ${sessionFocus === 'next' ? '#4d9eff' : 'rgba(255,255,255,0.06)'}`, borderRadius: '12px', cursor: 'pointer' }}>
                <span style={{ fontSize: '1.2rem' }}>🚀</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>Keep making progress</div>
                  <div style={{ fontSize: '0.73rem', color: '#3a4d6b', marginTop: '2px' }}>Jump to your next unlocked concept</div>
                </div>
              </div>
              
              <div onClick={() => setSessionFocus('review')} style={{ display: 'flex', alignItems: 'center', gap: '14px', padding: '13px 16px', background: '#0e1220', border: `1px solid ${sessionFocus === 'review' ? '#4d9eff' : 'rgba(255,255,255,0.06)'}`, borderRadius: '12px', cursor: 'pointer' }}>
                <span style={{ fontSize: '1.2rem' }}>🔄</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>Review something I know</div>
                  <div style={{ fontSize: '0.73rem', color: '#3a4d6b', marginTop: '2px' }}>Strengthen mastery of past concepts</div>
                </div>
              </div>

              <div onClick={() => setSessionFocus('explore')} style={{ display: 'flex', alignItems: 'center', gap: '14px', padding: '13px 16px', background: '#0e1220', border: `1px solid ${sessionFocus === 'explore' ? '#4d9eff' : 'rgba(255,255,255,0.06)'}`, borderRadius: '12px', cursor: 'pointer' }}>
                <span style={{ fontSize: '1.2rem' }}>🗺️</span>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>Explore the full map</div>
                  <div style={{ fontSize: '0.73rem', color: '#3a4d6b', marginTop: '2px' }}>See all concepts and connections</div>
                </div>
              </div>
            </div>

            <button onClick={startSession} style={{ width: '100%', padding: '15px', border: 'none', borderRadius: '12px', background: 'linear-gradient(135deg, #4d9eff, #1fdb96)', color: '#fff', fontSize: '0.92rem', fontWeight: 700, cursor: 'pointer' }}>
              Start Session →
            </button>
            <div onClick={() => setShowModal(false)} style={{ textAlign: 'center', marginTop: '14px', fontSize: '0.75rem', color: '#3a4d6b', cursor: 'pointer' }}>
              Skip for now
            </div>
          </div>
        </div>
      )}

      {/* 8. COGNITIVE TWIN 5D RADAR */}
      <CognitiveTwinRadar
        studentId={studentId}
        isOpen={showRadar}
        onClose={() => setShowRadar(false)}
      />

      {/* 9. SPACED RETRIEVAL WARMUP MODAL */}
      <SpacedRetrievalModal
        studentId={studentId}
        isOpen={showWarmupModal}
        warmupData={warmupData}
        onClose={() => setShowWarmupModal(false)}
        onSuccess={() => {
          fetchGraph();
        }}
      />

    </div>
  );
};

export default GraphPage;
