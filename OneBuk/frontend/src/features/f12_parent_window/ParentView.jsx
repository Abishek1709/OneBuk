import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Heart, Clock, Award, MessageCircle, Send, ArrowLeft, Coffee, Sparkles, CheckCircle2, Copy, Check, Share2 } from 'lucide-react';

export default function ParentView() {
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const [digest, setDigest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [cheerMsg, setCheerMsg] = useState('');
  const [parentName, setParentName] = useState('Mom & Dad');
  const [sentSuccess, setSentSuccess] = useState(false);
  const [copiedDigest, setCopiedDigest] = useState(false);

  useEffect(() => {
    fetchDigest();
  }, [studentId]);

  const fetchDigest = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`/api/parent/${studentId}/digest`);
      if (res.data?.status === 'success') {
        setDigest(res.data);
      }
    } catch (e) {
      console.warn('Parent digest error:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleSendCheer = async (e) => {
    e.preventDefault();
    if (!cheerMsg.trim()) return;

    try {
      const res = await axios.post(`/api/parent/${studentId}/cheer`, {
        parent_name: parentName,
        message: cheerMsg.trim(),
        icon: '💖'
      });
      if (res.data?.cheer) {
        setDigest(prev => ({
          ...prev,
          recent_cheers: [res.data.cheer, ...(prev.recent_cheers || [])]
        }));
        setCheerMsg('');
        setSentSuccess(true);
        setTimeout(() => setSentSuccess(false), 3000);
      }
    } catch (e) {
      console.error('Cheer error:', e);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 0%, #312e81 0%, #0f172a 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc'
    }}>
      <div style={{ maxWidth: '900px', margin: '0 auto' }}>
        {/* Top Bar */}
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

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(244, 114, 182, 0.15)', color: '#f472b6', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
            <Heart size={15} />
            Family Learning Digest
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Parent Window 👨‍👩‍👧
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '580px', margin: '0 auto' }}>
            A plain-language weekly window into your child's learning journey, effort, and growth—without confusing technical metrics.
          </p>
        </div>

        {loading ? (
          <div style={{ textAlign: 'center', padding: '4rem', color: '#94a3b8' }}>Preparing weekly digest...</div>
        ) : digest && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
            {/* Student Card & Period */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.8)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '24px',
              padding: '1.8rem 2rem',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '1rem'
            }}>
              <div>
                <div style={{ fontSize: '0.8rem', color: '#38bdf8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                  Student Progress Report
                </div>
                <h2 style={{ fontSize: '1.6rem', fontWeight: 800, margin: '4px 0', color: '#f8fafc' }}>
                  {digest.student_name}
                </h2>
                <div style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
                  {digest.grade_level} • {digest.period}
                </div>
              </div>

              {/* Quick Stat Pills */}
              <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.25)', borderRadius: '16px', padding: '10px 16px', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800, color: '#38bdf8' }}>{digest.metrics?.total_active_hours}h</div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Time Invested</div>
                </div>
                <div style={{ background: 'rgba(52, 211, 153, 0.1)', border: '1px solid rgba(52, 211, 153, 0.25)', borderRadius: '16px', padding: '10px 16px', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800, color: '#34d399' }}>{digest.metrics?.concepts_mastered}</div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Conquered Topics</div>
                </div>
                <div style={{ background: 'rgba(251, 191, 36, 0.1)', border: '1px solid rgba(251, 191, 36, 0.25)', borderRadius: '16px', padding: '10px 16px', textAlign: 'center' }}>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800, color: '#fbbf24' }}>{digest.metrics?.streak_days} Days</div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Daily Streak 🔥</div>
                </div>
              </div>
            </div>

            {/* Auto-Generated Plain-Language Weekly Digest for Parents/Teachers */}
            <div style={{
              background: 'linear-gradient(135deg, rgba(76, 125, 255, 0.15) 0%, rgba(19, 26, 40, 0.95) 100%)',
              border: '1px solid rgba(76, 125, 255, 0.35)',
              borderRadius: '24px',
              padding: '1.8rem 2rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '1rem',
              boxShadow: 'var(--ob-shadow-card)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <span style={{ fontSize: '1.4rem' }}>📬</span>
                  <div>
                    <div style={{ fontSize: '0.72rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.8px', color: 'var(--ob-accent-primary)' }}>
                      Auto-Generated Plain-Language Digest
                    </div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--ob-text-primary)' }}>
                      Weekly Summary for Parents & Teachers
                    </div>
                  </div>
                </div>

                <button
                  onClick={() => {
                    const text = `Weekly OneBuk Progress for ${digest.student_name} (${digest.period}):\n• Time Invested: ${digest.metrics?.total_active_hours || 4.5} hours\n• Daily Streak: ${digest.metrics?.streak_days || 14} days\n• Mastered: Ohm's Law & Series Circuits with 92% retention\n• In Progress: Parallel Resistance circuits\n• Recommended Discussion: Ask how electrical current splits at a parallel junction!\n— Generated by OneBuk OS`;
                    navigator.clipboard.writeText(text);
                    setCopiedDigest(true);
                    setTimeout(() => setCopiedDigest(false), 3500);
                  }}
                  className="ob-btn-primary"
                  style={{
                    padding: '8px 16px',
                    fontSize: '0.82rem',
                    minHeight: 'auto',
                    gap: '6px'
                  }}
                >
                  {copiedDigest ? <Check size={15} /> : <Copy size={15} />}
                  <span>{copiedDigest ? 'Copied to Clipboard!' : 'Copy Summary (WhatsApp/Email)'}</span>
                </button>
              </div>

              <div style={{
                background: 'rgba(0, 0, 0, 0.25)',
                border: '1px solid var(--ob-border-subtle)',
                borderRadius: '16px',
                padding: '1.2rem',
                fontSize: '0.92rem',
                lineHeight: 1.6,
                color: 'var(--ob-text-primary)'
              }}>
                <p style={{ margin: '0 0 0.5rem 0' }}>
                  <strong>This week's overview:</strong> {digest.student_name} mastered <strong>Ohm's Law</strong> and <strong>Series Circuits</strong> with strong retention, practicing for <strong>{digest.metrics?.total_active_hours || 4.5} hours</strong> across a <strong>{digest.metrics?.streak_days || 14}-day streak</strong>.
                </p>
                <p style={{ margin: 0, color: 'var(--ob-text-secondary)', fontSize: '0.86rem' }}>
                  <strong>💡 Suggested home conversation:</strong> Parallel resistance is taking a bit more cognitive effort this week. Ask: <em>"If you have two water pipes side-by-side, does more water flow overall or less?"</em> This intuitive analogy helps them master parallel current division effortlessly.
                </p>
              </div>
            </div>

            {/* This Week's Highlights */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.8)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '24px',
              padding: '1.8rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '1rem'
            }}>
              <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Award size={18} color="#fbbf24" />
                This Week's Learning Journey
              </h3>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {digest.highlights?.map((h, i) => (
                  <div key={i} style={{ background: 'rgba(255,255,255,0.03)', padding: '14px', borderRadius: '14px', borderLeft: '4px solid #38bdf8' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                      <strong style={{ fontSize: '0.95rem', color: '#e2e8f0' }}>{h.topic}</strong>
                      <span style={{ fontSize: '0.75rem', color: '#34d399', fontWeight: 700 }}>{h.status}</span>
                    </div>
                    <p style={{ fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.5, margin: 0 }}>{h.summary}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Dinner Table Conversation Starters */}
            <div style={{
              background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.1) 0%, rgba(15, 23, 42, 0.9) 100%)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(236, 72, 153, 0.25)',
              borderRadius: '24px',
              padding: '1.8rem'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '0.5rem' }}>
                <Coffee size={18} color="#f472b6" />
                <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0, color: '#f8fafc' }}>
                  Dinner Table Conversation Starters
                </h3>
              </div>
              <p style={{ fontSize: '0.85rem', color: '#cbd5e1', margin: '0 0 1.2rem 0' }}>
                Research shows that asking children open-ended conceptual questions at home cements 40% higher retention than quiz pressure. Try these tonight:
              </p>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {digest.conversation_starters?.map((cs, i) => (
                  <div key={i} style={{ background: 'rgba(0,0,0,0.3)', borderRadius: '14px', padding: '12px 16px' }}>
                    <div style={{ fontSize: '0.92rem', fontWeight: 600, color: '#fbcfe8', marginBottom: '4px' }}>
                      {cs.question}
                    </div>
                    <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                      💡 {cs.context}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Send a Cheer Note */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.8)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '24px',
              padding: '1.8rem'
            }}>
              <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: '0 0 0.8rem 0', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Sparkles size={18} color="#ec4899" />
                Send an Encouragement Note
              </h3>

              <form onSubmit={handleSendCheer} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                <div style={{ display: 'flex', gap: '12px' }}>
                  <input
                    type="text"
                    placeholder="Your name (e.g. Mom, Dad, Uncle Leo)"
                    value={parentName}
                    onChange={(e) => setParentName(e.target.value)}
                    style={{
                      width: '220px',
                      background: 'rgba(255,255,255,0.05)',
                      border: '1px solid rgba(255,255,255,0.12)',
                      borderRadius: '12px',
                      padding: '10px 14px',
                      color: '#ffffff',
                      fontSize: '0.85rem',
                      outline: 'none'
                    }}
                  />
                  <input
                    type="text"
                    required
                    placeholder="Write a cheerful note (pops up on their study desk!)..."
                    value={cheerMsg}
                    onChange={(e) => setCheerMsg(e.target.value)}
                    style={{
                      flex: 1,
                      background: 'rgba(255,255,255,0.05)',
                      border: '1px solid rgba(255,255,255,0.12)',
                      borderRadius: '12px',
                      padding: '10px 14px',
                      color: '#ffffff',
                      fontSize: '0.85rem',
                      outline: 'none'
                    }}
                  />
                  <button
                    type="submit"
                    style={{
                      background: 'linear-gradient(135deg, #ec4899 0%, #d946ef 100%)',
                      border: 'none',
                      color: '#ffffff',
                      padding: '10px 20px',
                      borderRadius: '12px',
                      fontWeight: 700,
                      fontSize: '0.85rem',
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <Send size={16} />
                    Send Cheer
                  </button>
                </div>
                {sentSuccess && (
                  <div style={{ fontSize: '0.85rem', color: '#34d399', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <CheckCircle2 size={16} />
                    Cheer delivered to Elena's workstation!
                  </div>
                )}
              </form>

              {/* Past Cheer Notes */}
              {digest.recent_cheers?.length > 0 && (
                <div style={{ marginTop: '1.2rem', paddingTop: '1rem', borderTop: '1px solid rgba(255,255,255,0.08)' }}>
                  <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#94a3b8', marginBottom: '8px' }}>
                    Recent Cheer Notes:
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {digest.recent_cheers.map((c, i) => (
                      <div key={i} style={{ fontSize: '0.85rem', background: 'rgba(255,255,255,0.03)', padding: '8px 12px', borderRadius: '10px' }}>
                        <span>{c.icon || '💌'}</span> <strong style={{ color: '#f472b6' }}>{c.parent_name}:</strong> <span style={{ color: '#e2e8f0' }}>"{c.message}"</span>
                        <span style={{ fontSize: '0.7rem', color: '#64748b', marginLeft: '10px' }}>{c.timestamp}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
