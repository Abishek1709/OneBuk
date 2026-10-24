import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  Heart, Clock, Award, MessageCircle, Send, ArrowLeft,
  Coffee, Sparkles, CheckCircle2, Lock, ShieldCheck,
  UserCheck, KeyRound, LogOut, ChevronRight, BookOpen,
  BrainCircuit, AlertCircle, RefreshCw
} from 'lucide-react';

export default function ParentView() {
  const navigate = useNavigate();

  // Authentication & Pairing State
  const [token, setToken] = useState(localStorage.getItem('parent_session_token') || '');
  const [parentProfile, setParentProfile] = useState(null);
  const [authMode, setAuthMode] = useState('login'); // 'login' | 'register'
  const [authEmail, setAuthEmail] = useState('');
  const [authPassword, setAuthPassword] = useState('');
  const [authName, setAuthName] = useState('');
  const [authError, setAuthError] = useState('');
  const [authLoading, setAuthLoading] = useState(false);

  // Pairing State
  const [pairingCodeInput, setPairingCodeInput] = useState('');
  const [pairingNotice, setPairingNotice] = useState('');
  const [pairingError, setPairingError] = useState('');
  const [myStudents, setMyStudents] = useState([]);
  const [selectedStudentId, setSelectedStudentId] = useState(1);
  const [generatedDeviceCode, setGeneratedDeviceCode] = useState('');

  // Tab & View State
  const [activeTab, setActiveTab] = useState('report'); // 'report' | 'ai'
  const [report, setReport] = useState(null);
  const [loadingReport, setLoadingReport] = useState(false);

  // Cheers State
  const [cheerMsg, setCheerMsg] = useState('');
  const [parentName, setParentName] = useState('Mom & Dad');
  const [sentSuccess, setSentSuccess] = useState(false);

  // Parent AI Assistant State
  const [aiMessages, setAiMessages] = useState([]);
  const [aiInput, setAiInput] = useState('');
  const [aiLoading, setAiLoading] = useState(false);

  useEffect(() => {
    if (token) {
      fetchParentProfile();
      fetchMyStudents();
    } else {
      // Fallback preview mode for student 1
      fetchReportForStudent(selectedStudentId);
    }
  }, [token]);

  useEffect(() => {
    if (selectedStudentId) {
      fetchReportForStudent(selectedStudentId);
      if (token) {
        fetchAiConversation(selectedStudentId);
      }
    }
  }, [selectedStudentId]);

  const fetchParentProfile = async () => {
    try {
      const res = await axios.get('/api/parent/auth/me', {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.data?.status === 'success') {
        setParentProfile(res.data);
      }
    } catch (e) {
      console.warn('Session expired or invalid');
      setToken('');
      localStorage.removeItem('parent_session_token');
    }
  };

  const fetchMyStudents = async () => {
    try {
      const res = await axios.get('/api/parent/pairing/my-students', {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.data?.students?.length > 0) {
        setMyStudents(res.data.students);
        setSelectedStudentId(res.data.students[0].student_id);
      }
    } catch (e) {
      console.warn('Error fetching paired students:', e);
    }
  };

  const fetchReportForStudent = async (studentId) => {
    setLoadingReport(true);
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.get(`/api/parent/students/${studentId}/report?days=7`, { headers }).catch(async () => {
        // Fallback to legacy digest if not yet paired
        return axios.get(`/api/parent/${studentId}/digest`);
      });
      if (res.data) {
        setReport(res.data);
      }
    } catch (e) {
      console.warn('Report fetch error:', e);
    } finally {
      setLoadingReport(false);
    }
  };

  const fetchAiConversation = async (studentId) => {
    if (!token) return;
    try {
      const res = await axios.get(`/api/parent/students/${studentId}/conversations`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.data?.messages) {
        setAiMessages(res.data.messages);
      }
    } catch (e) {
      console.warn('AI conversation history error:', e);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError('');
    try {
      const res = await axios.post('/api/parent/auth/login', {
        email: authEmail,
        password: authPassword
      });
      if (res.data?.session_token) {
        const sToken = res.data.session_token;
        setToken(sToken);
        localStorage.setItem('parent_session_token', sToken);
        setParentProfile(res.data);
        setAuthEmail('');
        setAuthPassword('');
      }
    } catch (e) {
      setAuthError(e.response?.data?.detail || 'Login failed. Please check your credentials.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError('');
    try {
      const res = await axios.post('/api/parent/auth/register', {
        email: authEmail,
        password: authPassword,
        display_name: authName
      });
      if (res.data?.parent_id) {
        // Auto-login after registration
        const loginRes = await axios.post('/api/parent/auth/login', {
          email: authEmail,
          password: authPassword
        });
        const sToken = loginRes.data.session_token;
        setToken(sToken);
        localStorage.setItem('parent_session_token', sToken);
        setParentProfile(loginRes.data);
      }
    } catch (e) {
      setAuthError(e.response?.data?.detail || 'Registration failed.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      await axios.post('/api/parent/auth/logout', {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
    } catch (e) {
      // ignore
    }
    setToken('');
    localStorage.removeItem('parent_session_token');
    setParentProfile(null);
    setMyStudents([]);
  };

  const handleClaimToken = async (e) => {
    e.preventDefault();
    if (!pairingCodeInput.trim()) return;
    setPairingError('');
    setPairingNotice('');
    try {
      const res = await axios.post('/api/parent/pairing/claim-token', {
        token: pairingCodeInput.trim()
      }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.data?.success) {
        setPairingNotice(`Successfully linked to ${res.data.student_name}!`);
        setPairingCodeInput('');
        fetchMyStudents();
      }
    } catch (e) {
      setPairingError(e.response?.data?.detail || 'Failed to claim code.');
    }
  };

  const handleGenerateDeviceCode = async () => {
    try {
      const res = await axios.post('/api/parent/pairing/generate-token', {
        student_id: selectedStudentId
      });
      if (res.data?.pairing_token) {
        setGeneratedDeviceCode(res.data.pairing_token);
      }
    } catch (e) {
      console.warn('Generate token error:', e);
    }
  };

  const handleSendCheer = async (e) => {
    e.preventDefault();
    if (!cheerMsg.trim()) return;
    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.post(`/api/parent/students/${selectedStudentId}/cheer`, {
        parent_name: parentProfile?.display_name || parentName,
        message: cheerMsg.trim(),
        icon: '💖'
      }, { headers });

      if (res.data) {
        setCheerMsg('');
        setSentSuccess(true);
        setTimeout(() => setSentSuccess(false), 3000);
        fetchReportForStudent(selectedStudentId);
      }
    } catch (e) {
      console.error('Cheer error:', e);
    }
  };

  const handleAskAI = async (e) => {
    e.preventDefault();
    if (!aiInput.trim()) return;
    const userQ = aiInput.trim();
    setAiInput('');
    setAiLoading(true);

    // Optimistic user bubble
    const tempUserMsg = {
      message_id: 'temp_' + Date.now(),
      sender_role: 'parent',
      content: userQ,
      created_at: new Date().toISOString()
    };
    setAiMessages(prev => [...prev, tempUserMsg]);

    try {
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const res = await axios.post(`/api/parent/students/${selectedStudentId}/chat`, {
        query: userQ
      }, { headers });

      if (res.data?.response) {
        const aiMsg = {
          message_id: res.data.message_id,
          sender_role: 'assistant',
          content: res.data.response,
          created_at: res.data.created_at
        };
        setAiMessages(prev => [...prev, aiMsg]);
      }
    } catch (e) {
      const errMsg = {
        message_id: 'err_' + Date.now(),
        sender_role: 'assistant',
        content: 'I could not retrieve an answer right now. Please ensure you are connected to the home network and paired with your student.',
        created_at: new Date().toISOString()
      };
      setAiMessages(prev => [...prev, errMsg]);
    } finally {
      setAiLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 0%, #1e1b4b 0%, #090d16 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc'
    }}>
      <div style={{ maxWidth: '980px', margin: '0 auto' }}>
        {/* Top Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.8rem', flexWrap: 'wrap', gap: '1rem' }}>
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

          {/* User Session & Pairing Status */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            {token && parentProfile ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', background: 'rgba(56, 189, 248, 0.12)', border: '1px solid rgba(56, 189, 248, 0.25)', padding: '6px 14px', borderRadius: '14px', fontSize: '0.82rem' }}>
                <UserCheck size={16} color="#38bdf8" />
                <span>Parent: <strong>{parentProfile.display_name}</strong></span>
                <button
                  onClick={handleLogout}
                  title="Log out"
                  style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: '2px 4px', display: 'flex', alignItems: 'center' }}
                >
                  <LogOut size={14} />
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(244, 114, 182, 0.15)', color: '#f472b6', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
                <Heart size={15} />
                Parent Portal (Home LAN)
              </div>
            )}
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.2rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Parent Window & AI Guide 👨‍👩‍👧
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '640px', margin: '0 auto' }}>
            Evidence-grounded learning insights, genuine mastery reports, and a private on-device parent AI assistant running locally on your OneBuk.
          </p>
        </div>

        {/* AUTHENTICATION / PAIRING CARD (If not authenticated) */}
        {!token && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.9)',
            border: '1px solid rgba(255,255,255,0.12)',
            borderRadius: '24px',
            padding: '2rem',
            marginBottom: '2.5rem',
            boxShadow: '0 15px 35px rgba(0,0,0,0.4)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Lock size={20} color="#38bdf8" />
                <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: 0 }}>
                  {authMode === 'login' ? 'Parent Account Login' : 'Create Local Parent Account'}
                </h3>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button
                  onClick={() => setAuthMode('login')}
                  style={{
                    background: authMode === 'login' ? '#38bdf8' : 'transparent',
                    color: authMode === 'login' ? '#0f172a' : '#94a3b8',
                    border: 'none',
                    padding: '6px 14px',
                    borderRadius: '10px',
                    fontWeight: 600,
                    fontSize: '0.8rem',
                    cursor: 'pointer'
                  }}
                >
                  Log In
                </button>
                <button
                  onClick={() => setAuthMode('register')}
                  style={{
                    background: authMode === 'register' ? '#38bdf8' : 'transparent',
                    color: authMode === 'register' ? '#0f172a' : '#94a3b8',
                    border: 'none',
                    padding: '6px 14px',
                    borderRadius: '10px',
                    fontWeight: 600,
                    fontSize: '0.8rem',
                    cursor: 'pointer'
                  }}
                >
                  Register
                </button>
              </div>
            </div>

            {authError && (
              <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '10px', padding: '10px 14px', color: '#fca5a5', fontSize: '0.82rem', marginBottom: '1rem' }}>
                {authError}
              </div>
            )}

            <form onSubmit={authMode === 'login' ? handleLogin : handleRegister} style={{ display: 'grid', gridTemplateColumns: authMode === 'register' ? '1fr 1fr 1fr auto' : '1fr 1fr auto', gap: '12px', alignItems: 'center' }}>
              {authMode === 'register' && (
                <input
                  type="text"
                  placeholder="Your Name (e.g. Jane Doe)"
                  value={authName}
                  onChange={(e) => setAuthName(e.target.value)}
                  required
                  style={{ background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '12px', padding: '10px 14px', color: '#fff', fontSize: '0.85rem' }}
                />
              )}
              <input
                type="email"
                placeholder="Parent Email"
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
                required
                style={{ background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '12px', padding: '10px 14px', color: '#fff', fontSize: '0.85rem' }}
              />
              <input
                type="password"
                placeholder="Password (min 8 chars)"
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
                required
                style={{ background: 'rgba(0,0,0,0.4)', border: '1px solid rgba(255,255,255,0.15)', borderRadius: '12px', padding: '10px 14px', color: '#fff', fontSize: '0.85rem' }}
              />
              <button
                type="submit"
                disabled={authLoading}
                style={{
                  background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
                  border: 'none',
                  color: '#ffffff',
                  padding: '11px 20px',
                  borderRadius: '12px',
                  fontWeight: 700,
                  fontSize: '0.85rem',
                  cursor: authLoading ? 'wait' : 'pointer'
                }}
              >
                {authLoading ? 'Authenticating...' : authMode === 'login' ? 'Sign In' : 'Create Account'}
              </button>
            </form>

            <div style={{ marginTop: '12px', fontSize: '0.78rem', color: '#64748b' }}>
              🔒 Same-Home Wi-Fi LAN access only. Your credentials and family reports never leave your OneBuk device.
            </div>
          </div>
        )}

        {/* PAIRING CODE ENTRY & GENERATION (Visible when logged in) */}
        {token && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.75)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '20px',
            padding: '1.4rem 1.8rem',
            marginBottom: '2rem',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: '1rem'
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#38bdf8', fontWeight: 700, fontSize: '0.85rem', marginBottom: '4px' }}>
                <KeyRound size={16} />
                Link Student to Portal
              </div>
              <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                Enter the 15-minute pairing code shown on your child's OneBuk screen.
              </div>
            </div>

            <form onSubmit={handleClaimToken} style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <input
                type="text"
                placeholder="OBK-XXXX-XXXX"
                value={pairingCodeInput}
                onChange={(e) => setPairingCodeInput(e.target.value)}
                style={{
                  background: 'rgba(0,0,0,0.4)',
                  border: '1px solid rgba(255,255,255,0.15)',
                  borderRadius: '10px',
                  padding: '8px 12px',
                  color: '#fff',
                  fontSize: '0.85rem',
                  letterSpacing: '1px',
                  textTransform: 'uppercase',
                  width: '160px'
                }}
              />
              <button
                type="submit"
                style={{
                  background: '#38bdf8',
                  color: '#0f172a',
                  border: 'none',
                  padding: '8px 16px',
                  borderRadius: '10px',
                  fontWeight: 700,
                  fontSize: '0.82rem',
                  cursor: 'pointer'
                }}
              >
                Claim Code
              </button>
            </form>

            {pairingNotice && (
              <div style={{ width: '100%', color: '#34d399', fontSize: '0.8rem', fontWeight: 600 }}>
                ✓ {pairingNotice}
              </div>
            )}
            {pairingError && (
              <div style={{ width: '100%', color: '#f87171', fontSize: '0.8rem' }}>
                ⚠️ {pairingError}
              </div>
            )}
          </div>
        )}

        {/* DEVICE PAIRING CODE GENERATOR WIDGET (For student on kiosk) */}
        <div style={{
          background: 'rgba(30, 41, 59, 0.4)',
          border: '1px dashed rgba(255,255,255,0.15)',
          borderRadius: '16px',
          padding: '12px 18px',
          marginBottom: '2rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '8px'
        }}>
          <div style={{ fontSize: '0.82rem', color: '#94a3b8' }}>
            📱 Connecting a parent phone or iPad? Tap to display an authorized pairing code on this screen.
          </div>
          {generatedDeviceCode ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '1.1rem', fontWeight: 800, color: '#38bdf8', letterSpacing: '2px', background: 'rgba(56, 189, 248, 0.15)', padding: '4px 12px', borderRadius: '8px' }}>
                {generatedDeviceCode}
              </span>
              <span style={{ fontSize: '0.75rem', color: '#cbd5e1' }}>(Valid 15m)</span>
            </div>
          ) : (
            <button
              onClick={handleGenerateDeviceCode}
              style={{
                background: 'rgba(255,255,255,0.08)',
                border: '1px solid rgba(255,255,255,0.15)',
                color: '#cbd5e1',
                padding: '6px 14px',
                borderRadius: '10px',
                fontSize: '0.78rem',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              Generate Pairing Code
            </button>
          )}
        </div>

        {/* TAB CONTROLS */}
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          marginBottom: '2rem'
        }}>
          <div style={{
            display: 'flex',
            background: 'rgba(15, 23, 42, 0.8)',
            padding: '4px',
            borderRadius: '16px',
            border: '1px solid rgba(255,255,255,0.1)'
          }}>
            <button
              onClick={() => setActiveTab('report')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 20px',
                borderRadius: '12px',
                fontSize: '0.85rem',
                fontWeight: 600,
                border: 'none',
                cursor: 'pointer',
                background: activeTab === 'report' ? '#38bdf8' : 'transparent',
                color: activeTab === 'report' ? '#0f172a' : '#94a3b8'
              }}
            >
              <BookOpen size={16} />
              Learning Evidence & Progress
            </button>
            <button
              onClick={() => setActiveTab('ai')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 20px',
                borderRadius: '12px',
                fontSize: '0.85rem',
                fontWeight: 600,
                border: 'none',
                cursor: 'pointer',
                background: activeTab === 'ai' ? '#a855f7' : 'transparent',
                color: activeTab === 'ai' ? '#ffffff' : '#94a3b8'
              }}
            >
              <BrainCircuit size={16} />
              Parent AI Assistant (Local)
            </button>
          </div>
        </div>

        {/* ─── TAB 1: EVIDENCE & PROGRESS REPORT ─── */}
        {activeTab === 'report' && (
          <div>
            {loadingReport ? (
              <div style={{ textAlign: 'center', padding: '4rem', color: '#94a3b8' }}>
                <RefreshCw size={28} className="animate-spin" style={{ margin: '0 auto 12px auto' }} />
                Loading genuine learning records...
              </div>
            ) : report && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
                {/* Student Summary Card */}
                <div style={{
                  background: 'rgba(15, 23, 42, 0.85)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '24px',
                  padding: '2rem',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  flexWrap: 'wrap',
                  gap: '1.5rem',
                  boxShadow: '0 15px 35px rgba(0,0,0,0.4)'
                }}>
                  <div>
                    <span style={{ fontSize: '0.75rem', color: '#38bdf8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                      STUDENT LEARNING OVERVIEW
                    </span>
                    <h2 style={{ fontSize: '1.8rem', fontWeight: 800, margin: '4px 0', color: '#f8fafc' }}>
                      {report.student_name}
                    </h2>
                    <div style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
                      {report.grade_level} • Authoritative Edge Snapshot
                    </div>
                  </div>

                  {/* Metrics Badges */}
                  <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                    <div style={{ background: 'rgba(52, 211, 153, 0.1)', border: '1px solid rgba(52, 211, 153, 0.25)', borderRadius: '16px', padding: '10px 18px', textAlign: 'center' }}>
                      <div style={{ fontSize: '1.35rem', fontWeight: 800, color: '#34d399' }}>
                        {report.metrics?.concepts_mastered || 0}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Mastered</div>
                    </div>

                    <div style={{ background: 'rgba(251, 191, 36, 0.1)', border: '1px solid rgba(251, 191, 36, 0.25)', borderRadius: '16px', padding: '10px 18px', textAlign: 'center' }}>
                      <div style={{ fontSize: '1.35rem', fontWeight: 800, color: '#fbbf24' }}>
                        {report.metrics?.concepts_practicing || 0}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>In Practice</div>
                    </div>

                    <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.25)', borderRadius: '16px', padding: '10px 18px', textAlign: 'center' }}>
                      <div style={{ fontSize: '1.35rem', fontWeight: 800, color: '#38bdf8' }}>
                        {report.metrics?.average_stability ? `${(report.metrics.average_stability * 100).toFixed(0)}%` : '—'}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Stability Index</div>
                    </div>

                    <div style={{ background: 'rgba(168, 85, 247, 0.1)', border: '1px solid rgba(168, 85, 247, 0.25)', borderRadius: '16px', padding: '10px 18px', textAlign: 'center' }}>
                      <div style={{ fontSize: '1.35rem', fontWeight: 800, color: '#c084fc' }}>
                        {report.metrics?.evidence_signals_recorded || 0}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Signals</div>
                    </div>
                  </div>
                </div>

                {/* Conquered vs. Growing Topics Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                  {/* Conquered Concepts */}
                  <div style={{
                    background: 'rgba(15, 23, 42, 0.8)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    borderRadius: '20px',
                    padding: '1.6rem'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', marginBottom: '1rem' }}>
                      <CheckCircle2 size={20} />
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Conquered Concepts</h3>
                    </div>
                    {report.conquered_concepts?.length === 0 ? (
                      <div style={{ color: '#64748b', fontSize: '0.85rem' }}>No concepts verified as mastered yet. Currently exploring foundations.</div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {report.conquered_concepts.map((c, i) => (
                          <div key={i} style={{ background: 'rgba(52, 211, 153, 0.08)', border: '1px solid rgba(52, 211, 153, 0.2)', borderRadius: '12px', padding: '10px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{ fontWeight: 600, fontSize: '0.88rem', color: '#f8fafc' }}>{c.concept_id.replace(/_/g, ' ')}</span>
                            <span style={{ fontSize: '0.72rem', color: '#34d399', background: 'rgba(52, 211, 153, 0.2)', padding: '2px 8px', borderRadius: '6px', fontWeight: 700 }}>
                              Stability {(c.stability * 100).toFixed(0)}%
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Growing Concepts */}
                  <div style={{
                    background: 'rgba(15, 23, 42, 0.8)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    borderRadius: '20px',
                    padding: '1.6rem'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#fbbf24', marginBottom: '1rem' }}>
                      <Sparkles size={20} />
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Growing Concepts (In Practice)</h3>
                    </div>
                    {report.growing_concepts?.length === 0 ? (
                      <div style={{ color: '#64748b', fontSize: '0.85rem' }}>No active stumbling blocks! All tracked topics in stable state.</div>
                    ) : (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                        {report.growing_concepts.map((g, i) => (
                          <div key={i} style={{ background: 'rgba(251, 191, 36, 0.08)', border: '1px solid rgba(251, 191, 36, 0.2)', borderRadius: '12px', padding: '10px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{ fontWeight: 600, fontSize: '0.88rem', color: '#f8fafc' }}>{g.concept_id.replace(/_/g, ' ')}</span>
                            <span style={{ fontSize: '0.72rem', color: '#fbbf24', background: 'rgba(251, 191, 36, 0.2)', padding: '2px 8px', borderRadius: '6px', fontWeight: 700 }}>
                              Level {g.level} Practice
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                {/* Evidence Observations Stream */}
                {report.recent_evidence?.length > 0 && (
                  <div style={{
                    background: 'rgba(15, 23, 42, 0.75)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    borderRadius: '20px',
                    padding: '1.6rem'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#38bdf8', marginBottom: '1rem' }}>
                      <Clock size={18} />
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Recent Learning Evidence Signals</h3>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                      {report.recent_evidence.map((ev, idx) => (
                        <div key={idx} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '12px', padding: '10px 14px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}>
                          <div>
                            <span style={{ fontSize: '0.75rem', color: '#38bdf8', fontWeight: 700 }}>{ev.concept_id?.replace(/_/g, ' ')}: </span>
                            <span style={{ fontSize: '0.85rem', color: '#cbd5e1' }}>{ev.observation}</span>
                          </div>
                          <span style={{ fontSize: '0.7rem', color: '#64748b', whiteSpace: 'nowrap' }}>{ev.created_at?.slice(0, 10)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Dinner Table Conversation Starters */}
                {report.conversation_starters?.length > 0 && (
                  <div style={{
                    background: 'rgba(15, 23, 42, 0.85)',
                    border: '1px solid rgba(168, 85, 247, 0.25)',
                    borderRadius: '20px',
                    padding: '1.6rem'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#c084fc', marginBottom: '1rem' }}>
                      <Coffee size={20} />
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Dinner Table Conversation Starters</h3>
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px' }}>
                      {report.conversation_starters.map((starter, i) => (
                        <div key={i} style={{ background: 'rgba(168, 85, 247, 0.08)', border: '1px solid rgba(168, 85, 247, 0.2)', borderRadius: '14px', padding: '14px' }}>
                          <p style={{ margin: '0 0 6px 0', fontSize: '0.9rem', fontWeight: 700, color: '#f3e8ff', lineHeight: 1.4 }}>
                            {starter.question}
                          </p>
                          <span style={{ fontSize: '0.75rem', color: '#c084fc' }}>💡 {starter.context}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Send Cheer Note Section */}
                <div style={{
                  background: 'rgba(15, 23, 42, 0.8)',
                  border: '1px solid rgba(255,255,255,0.08)',
                  borderRadius: '20px',
                  padding: '1.6rem'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#f472b6', marginBottom: '1rem' }}>
                    <Heart size={20} />
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Send a Motivational Cheer to {report.student_name}</h3>
                  </div>

                  <form onSubmit={handleSendCheer} style={{ display: 'flex', gap: '10px' }}>
                    <input
                      type="text"
                      placeholder={`Send encouragement to ${report.student_name}... (e.g. Great job on the circuit lab!)`}
                      value={cheerMsg}
                      onChange={(e) => setCheerMsg(e.target.value)}
                      style={{
                        flex: 1,
                        background: 'rgba(0,0,0,0.3)',
                        border: '1px solid rgba(255,255,255,0.15)',
                        borderRadius: '12px',
                        padding: '10px 14px',
                        color: '#fff',
                        fontSize: '0.85rem'
                      }}
                    />
                    <button
                      type="submit"
                      style={{
                        background: 'linear-gradient(135deg, #ec4899 0%, #db2777 100%)',
                        border: 'none',
                        color: '#fff',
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
                      <Send size={15} />
                      Send Cheer
                    </button>
                  </form>

                  {sentSuccess && (
                    <div style={{ marginTop: '10px', color: '#f472b6', fontSize: '0.82rem', fontWeight: 600 }}>
                      💖 Cheer delivered to {report.student_name}'s OneBuk companion!
                    </div>
                  )}

                  {/* Previous Cheers */}
                  {report.recent_cheers?.length > 0 && (
                    <div style={{ marginTop: '1.2rem', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '1rem' }}>
                      <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginBottom: '8px' }}>Recent Cheers:</div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {report.recent_cheers.map((ch, idx) => (
                          <div key={idx} style={{ fontSize: '0.82rem', color: '#cbd5e1' }}>
                            {ch.icon || '💌'} <strong>{ch.parent_name}:</strong> "{ch.message}"
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ─── TAB 2: ON-DEVICE PARENT AI ASSISTANT ─── */}
        {activeTab === 'ai' && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.9)',
            border: '1px solid rgba(168, 85, 247, 0.3)',
            borderRadius: '24px',
            padding: '2rem',
            display: 'flex',
            flexDirection: 'column',
            minHeight: '520px'
          }}>
            {/* AI Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1.2rem', marginBottom: '1.2rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <BrainCircuit size={24} color="#c084fc" />
                <div>
                  <h3 style={{ fontSize: '1.2rem', fontWeight: 800, margin: 0, color: '#f8fafc' }}>
                    OneBuk Parent AI Guide
                  </h3>
                  <div style={{ fontSize: '0.78rem', color: '#a855f7' }}>
                    Powered by local Gemma 3 1B • Grounded in {report?.student_name}'s authentic evidence • Read-Only
                  </div>
                </div>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', background: 'rgba(52, 211, 153, 0.15)', color: '#34d399', padding: '4px 10px', borderRadius: '12px', fontSize: '0.72rem', fontWeight: 700 }}>
                <ShieldCheck size={14} />
                Private to Home LAN
              </div>
            </div>

            {/* Quick Suggestion Pills */}
            <div style={{ display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '8px', marginBottom: '1rem' }}>
              {[
                "How is my child doing overall?",
                "What topics are currently being practiced?",
                "How can I help with physics at home?",
                "Give me a fun dinner conversation question"
              ].map((suggestion, idx) => (
                <button
                  key={idx}
                  onClick={() => setAiInput(suggestion)}
                  style={{
                    background: 'rgba(255,255,255,0.06)',
                    border: '1px solid rgba(255,255,255,0.12)',
                    color: '#cbd5e1',
                    padding: '6px 12px',
                    borderRadius: '12px',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    whiteSpace: 'nowrap'
                  }}
                >
                  {suggestion}
                </button>
              ))}
            </div>

            {/* Chat Bubble Stream */}
            <div style={{
              flex: 1,
              overflowY: 'auto',
              maxHeight: '400px',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
              paddingRight: '6px',
              marginBottom: '1.2rem'
            }}>
              {aiMessages.length === 0 ? (
                <div style={{ textAlign: 'center', padding: '3rem 1rem', color: '#64748b' }}>
                  <MessageCircle size={36} style={{ margin: '0 auto 8px auto', opacity: 0.5 }} />
                  <div style={{ fontWeight: 600, fontSize: '0.95rem', color: '#cbd5e1' }}>Ask anything about your child's learning journey!</div>
                  <div style={{ fontSize: '0.8rem', marginTop: '4px' }}>
                    Answers are strictly derived from recent lesson sessions, simulation experiments, and mastery stability.
                  </div>
                </div>
              ) : (
                aiMessages.map((msg, i) => {
                  const isUser = msg.sender_role === 'parent';
                  return (
                    <div
                      key={i}
                      style={{
                        alignSelf: isUser ? 'flex-end' : 'flex-start',
                        maxWidth: '80%',
                        background: isUser ? 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)' : 'rgba(30, 41, 59, 0.85)',
                        border: isUser ? 'none' : '1px solid rgba(255,255,255,0.1)',
                        borderRadius: isUser ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
                        padding: '12px 16px',
                        color: '#f8fafc',
                        fontSize: '0.88rem',
                        lineHeight: 1.5,
                        boxShadow: '0 4px 12px rgba(0,0,0,0.2)'
                      }}
                    >
                      <div>{msg.content}</div>
                      <div style={{ fontSize: '0.68rem', color: isUser ? '#bae6fd' : '#94a3b8', marginTop: '4px', textAlign: 'right' }}>
                        {msg.created_at?.slice(11, 16) || 'Just now'}
                      </div>
                    </div>
                  );
                })
              )}
              {aiLoading && (
                <div style={{ alignSelf: 'flex-start', background: 'rgba(30, 41, 59, 0.85)', borderRadius: '16px', padding: '10px 16px', color: '#cbd5e1', fontSize: '0.82rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <RefreshCw size={14} className="animate-spin" color="#c084fc" />
                  Reasoning against verified evidence records...
                </div>
              )}
            </div>

            {/* Input Bar */}
            <form onSubmit={handleAskAI} style={{ display: 'flex', gap: '10px' }}>
              <input
                type="text"
                placeholder="Ask about progress, study tips, or homework..."
                value={aiInput}
                onChange={(e) => setAiInput(e.target.value)}
                style={{
                  flex: 1,
                  background: 'rgba(0,0,0,0.4)',
                  border: '1px solid rgba(255,255,255,0.15)',
                  borderRadius: '14px',
                  padding: '12px 16px',
                  color: '#fff',
                  fontSize: '0.88rem'
                }}
              />
              <button
                type="submit"
                disabled={aiLoading || !aiInput.trim()}
                style={{
                  background: 'linear-gradient(135deg, #a855f7 0%, #7e22ce 100%)',
                  border: 'none',
                  color: '#ffffff',
                  padding: '12px 22px',
                  borderRadius: '14px',
                  fontWeight: 700,
                  fontSize: '0.88rem',
                  cursor: aiLoading ? 'wait' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <Send size={16} />
                Ask Guide
              </button>
            </form>
          </div>
        )}

      </div>
    </div>
  );
}
