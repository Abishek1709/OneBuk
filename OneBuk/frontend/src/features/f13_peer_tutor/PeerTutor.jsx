import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Users, BookOpen, ArrowLeft, Calendar, Sparkles, CheckCircle2, ChevronRight, HelpCircle } from 'lucide-react';

export default function PeerTutor() {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const [matches, setMatches] = useState([]);
  const [activeGuide, setActiveGuide] = useState(null);
  const [selectedConcept, setSelectedConcept] = useState((activeContext?.currentConceptId || 'EC_05'));
  const [loading, setLoading] = useState(true);
  const [sessionSuccess, setSessionSuccess] = useState(null);

  useEffect(() => {
    fetchData();
  }, [studentId, selectedConcept]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [matchesRes, guideRes] = await Promise.all([
        axios.get(`/api/peer-tutor/matches/${studentId}`).catch(() => ({ data: { matches: [] } })),
        axios.get(`/api/peer-tutor/guide/${selectedConcept}`).catch(() => ({ data: { guide: null } }))
      ]);

      if (matchesRes.data?.matches) setMatches(matchesRes.data.matches);
      if (guideRes.data?.guide) setActiveGuide(guideRes.data.guide);
    } catch (e) {
      console.warn('Peer tutor fetch error:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleRequestSession = async (peer) => {
    try {
      const res = await axios.post('/api/peer-tutor/session', {
        peer_id: peer.id,
        concept_id: selectedConcept,
        proposed_time: 'Today, 4:30 PM',
        topic: `Joint Study on ${peer.they_teach_you}`
      });

      if (res.data?.message) {
        setSessionSuccess(res.data.message);
        setTimeout(() => setSessionSuccess(null), 4000);
      }
    } catch (e) {
      console.error('Session request error:', e);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 10%, #064e3b 0%, #090d16 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc'
    }}>
      <div style={{ maxWidth: '950px', margin: '0 auto' }}>
        {/* Top Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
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

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(52, 211, 153, 0.15)', color: '#34d399', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
            <Users size={16} />
            Cognitive Matchmaking Active
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Peer Tutor 🤝
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '600px', margin: '0 auto' }}>
            The AI analyzes your knowledge graph to pair you with classmates for reciprocal peer tutoring. "To teach is to learn twice."
          </p>
        </div>

        {sessionSuccess && (
          <div style={{ background: 'rgba(52, 211, 153, 0.2)', border: '1px solid #34d399', borderRadius: '16px', padding: '12px 18px', color: '#34d399', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1.5rem' }}>
            <CheckCircle2 size={20} />
            {sessionSuccess}
          </div>
        )}

        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '2rem', alignItems: 'flex-start' }}>
          {/* Matched Study Partners */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem' }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Sparkles size={18} color="#34d399" />
              Your Matched Study Partners
            </h3>

            {loading ? (
              <div style={{ color: '#94a3b8', padding: '2rem' }}>Searching knowledge graph for peer synergies...</div>
            ) : matches.map(m => (
              <div
                key={m.id}
                style={{
                  background: 'rgba(15, 23, 42, 0.8)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255,255,255,0.08)',
                  borderRadius: '20px',
                  padding: '1.4rem',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '12px'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <div style={{ fontSize: '2rem' }}>{m.avatar}</div>
                    <div>
                      <h4 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: '#f8fafc' }}>{m.peer_name}</h4>
                      <span style={{ fontSize: '0.75rem', color: '#34d399', fontWeight: 600 }}>● {m.status}</span>
                    </div>
                  </div>

                  <div style={{ textAlign: 'right' }}>
                    <span style={{ fontSize: '1.2rem', fontWeight: 800, color: '#34d399' }}>{m.synergy_score}%</span>
                    <div style={{ fontSize: '0.68rem', color: '#94a3b8' }}>Synergy Match</div>
                  </div>
                </div>

                <div style={{ fontSize: '0.85rem', color: '#cbd5e1', lineHeight: 1.5 }}>
                  {m.bio}
                </div>

                {/* Reciprocal Benefit Cards */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', background: 'rgba(0,0,0,0.25)', borderRadius: '12px', padding: '10px' }}>
                  <div>
                    <span style={{ fontSize: '0.7rem', color: '#38bdf8', fontWeight: 700 }}>THEY TEACH YOU:</span>
                    <div style={{ fontSize: '0.8rem', color: '#e2e8f0', fontWeight: 600 }}>{m.they_teach_you}</div>
                  </div>
                  <div>
                    <span style={{ fontSize: '0.7rem', color: '#f472b6', fontWeight: 700 }}>YOU TEACH THEM:</span>
                    <div style={{ fontSize: '0.8rem', color: '#e2e8f0', fontWeight: 600 }}>{m.you_teach_them}</div>
                  </div>
                </div>

                <button
                  onClick={() => handleRequestSession(m)}
                  style={{
                    background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                    border: 'none',
                    color: '#ffffff',
                    padding: '10px',
                    borderRadius: '12px',
                    fontWeight: 700,
                    fontSize: '0.85rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '6px'
                  }}
                >
                  <Calendar size={16} />
                  Request Study Session
                </button>
              </div>
            ))}
          </div>

          {/* Socratic Peer Teaching Guide */}
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(52, 211, 153, 0.25)',
            borderRadius: '24px',
            padding: '1.8rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '1.2rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <BookOpen size={20} color="#34d399" />
              <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
                Peer Teaching Desk
              </h3>
            </div>

            {activeGuide && (
              <>
                <div>
                  <h4 style={{ fontSize: '1rem', fontWeight: 700, color: '#34d399', margin: '0 0 6px 0' }}>
                    {activeGuide.title}
                  </h4>
                  <div style={{ background: 'rgba(52, 211, 153, 0.1)', borderRadius: '12px', padding: '10px 12px', fontSize: '0.85rem', color: '#e2e8f0' }}>
                    <strong>Warmup Question:</strong> {activeGuide.warmup_question}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', marginBottom: '8px' }}>
                    Step-by-Step Socratic Dialogue Steps:
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {activeGuide.socratic_steps?.map((step, idx) => (
                      <div key={idx} style={{ background: 'rgba(255,255,255,0.03)', padding: '8px 12px', borderRadius: '10px', fontSize: '0.82rem', color: '#cbd5e1' }}>
                        {step}
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#f87171', textTransform: 'uppercase', marginBottom: '8px' }}>
                    ⚠️ Common Traps to Watch Out For:
                  </div>
                  <ul style={{ margin: 0, paddingLeft: '18px', fontSize: '0.82rem', color: '#94a3b8', lineHeight: 1.5 }}>
                    {activeGuide.common_pitfalls_to_check?.map((pit, idx) => (
                      <li key={idx} style={{ marginBottom: '4px' }}>{pit}</li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
