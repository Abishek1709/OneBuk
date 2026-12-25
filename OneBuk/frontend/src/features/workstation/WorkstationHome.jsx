import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { 
  ArrowRight, 
  BookOpen, 
  Sparkles, 
  Layers, 
  Flame, 
  GraduationCap, 
  ChevronRight, 
  Upload, 
  Plus, 
  FileText, 
  CheckCircle2, 
  AlertCircle, 
  Loader2,
  Play,
  Zap,
  Swords,
  Trophy
} from 'lucide-react';
import { CURRICULUM_BOOKS } from '../../data/curriculumData';
import { useTopic } from '../../context/TopicContext';

export default function WorkstationHome() {
  const navigate = useNavigate();
  const studentName = localStorage.getItem('student_name') || 'Elena Rostova';
  const { activeContext } = useTopic();
  const fileInputRef = useRef(null);

  const [books, setBooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null); // { type: 'success' | 'error', message: string }
  const [villageState, setVillageState] = useState({
    resources: null,
    readyActivities: [],
    activeJobs: []
  });

  const todayStr = new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'short',
    day: 'numeric'
  });

  const getGreeting = () => {
    const hour = new Date().getHours();
    if (hour < 12) return 'Good morning';
    if (hour < 18) return 'Good afternoon';
    return 'Good evening';
  };

  const fetchBooks = async () => {
    try {
      const res = await axios.get('/api/books');
      if (res.data?.books && res.data.books.length > 0) {
        setBooks(res.data.books);
      } else {
        // Fallback to static curriculum books mapped to database IDs
        setBooks(CURRICULUM_BOOKS);
      }
    } catch (err) {
      console.warn('Could not load books from API, using fallback:', err);
      setBooks(CURRICULUM_BOOKS);
    } finally {
      setLoading(false);
    }
  };

  const fetchVillageData = async () => {
    try {
      const [stateRes, compRes, jobsRes] = await Promise.all([
        axios.get('/api/village/game/state').catch(() => ({ data: {} })),
        axios.get('/api/village/completed').catch(() => ({ data: {} })),
        axios.get('/api/village/active-jobs').catch(() => ({ data: {} }))
      ]);
      setVillageState({
        resources: stateRes.data?.resources || null,
        readyActivities: compRes.data?.ready_activities || [],
        activeJobs: jobsRes.data?.active_jobs || []
      });
    } catch (e) {
      console.warn('Could not fetch village data:', e);
    }
  };

  useEffect(() => {
    fetchBooks();
    fetchVillageData();
  }, []);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    setUploadStatus(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', file.name.replace(/\.[^/.]+$/, '').replace(/_/g, ' '));
    formData.append('subject', 'Uploaded Learning Material');

    try {
      const res = await axios.post('/api/ingest/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      if (res.data?.book_id) {
        setUploadStatus({
          type: 'success',
          message: `Successfully ingested "${file.name}"! Indexed ${res.data.chunks_count || 0} chunks and ${res.data.concepts_count || 0} concepts.`
        });
        await fetchBooks();
        // Clear input
        if (fileInputRef.current) fileInputRef.current.value = '';
        // Navigate to the uploaded book
        setTimeout(() => {
          navigate(`/book/${res.data.book_id}`);
        }, 1200);
      }
    } catch (err) {
      console.error('Book ingestion error:', err);
      setUploadStatus({
        type: 'error',
        message: err.response?.data?.detail || 'Failed to extract and index document. Please check file format.'
      });
    } finally {
      setIsUploading(false);
    }
  };

  const getBookVisuals = (book) => {
    const subj = (book.subject || '').toLowerCase();
    const title = (book.title || '').toLowerCase();

    if (subj.includes('math') || title.includes('math') || title.includes('quadrilaterals')) {
      return {
        icon: '📐',
        coverColor: 'linear-gradient(135deg, #065f46 0%, #059669 100%)',
        grade: book.grade || 'NCERT Class 10',
        tag: 'Mathematics'
      };
    }
    if (subj.includes('hist') || subj.includes('social') || title.includes('revolution') || title.includes('history')) {
      return {
        icon: '🏛️',
        coverColor: 'linear-gradient(135deg, #7c2d12 0%, #ea580c 100%)',
        grade: book.grade || 'NCERT Class 10',
        tag: 'Social Science'
      };
    }
    if (subj.includes('eng') || title.includes('english')) {
      return {
        icon: '📖',
        coverColor: 'linear-gradient(135deg, #701a75 0%, #a855f7 100%)',
        grade: book.grade || 'NCERT Class 10',
        tag: 'English'
      };
    }
    if (book.is_uploaded) {
      return {
        icon: '📑',
        coverColor: 'linear-gradient(135deg, #312e81 0%, #4f46e5 100%)',
        grade: 'Uploaded Document',
        tag: book.subject || 'Custom Material'
      };
    }
    return {
      icon: '🔬',
      coverColor: 'linear-gradient(135deg, #1e3a8a 0%, #0284c7 100%)',
      grade: book.grade || 'NCERT Class 10',
      tag: book.subject || 'Science'
    };
  };

  const uploadedBooks = books.filter(b => b.is_uploaded);
  const curriculumBooks = books.filter(b => !b.is_uploaded);

  return (
    <div style={{
      maxWidth: '1040px',
      margin: '0 auto',
      padding: '2.5rem 1.5rem 5rem 1.5rem',
      display: 'flex',
      flexDirection: 'column',
      gap: '2.5rem'
    }}>
      {/* ── 1. Welcoming Header ── */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'flex-start',
        flexWrap: 'wrap',
        gap: '1rem'
      }}>
        <div>
          <div style={{
            fontSize: '0.82rem',
            fontWeight: 700,
            color: 'var(--ob-text-muted, #8B96AB)',
            textTransform: 'uppercase',
            letterSpacing: '1.2px',
            marginBottom: '4px'
          }}>
            {todayStr} • Class 10 Learning OS
          </div>
          <h1 style={{
            fontSize: '2.2rem',
            fontWeight: 800,
            color: 'var(--ob-text-primary, #ffffff)',
            margin: 0,
            letterSpacing: '-0.5px'
          }}>
            {getGreeting()}, <span style={{ color: 'var(--ob-accent-primary, #4C7DFF)' }}>{studentName}</span>
          </h1>
          <p style={{
            fontSize: '1.05rem',
            color: 'var(--ob-text-secondary, #94a3b8)',
            marginTop: '6px',
            marginBottom: 0
          }}>
            Which book do you want to learn today?
          </p>
        </div>

        {/* Action Controls: Active Topic Badge & Upload Trigger */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept=".pdf,.txt,.md"
            style={{ display: 'none' }}
          />

          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '10px 18px',
              background: 'linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)',
              border: '1px solid rgba(255, 255, 255, 0.15)',
              borderRadius: 'var(--ob-radius-full, 9999px)',
              color: '#ffffff',
              cursor: isUploading ? 'not-allowed' : 'pointer',
              fontSize: '0.85rem',
              fontWeight: 700,
              boxShadow: '0 4px 14px rgba(37, 99, 235, 0.35)',
              transition: 'all 0.18s ease'
            }}
          >
            {isUploading ? <Loader2 size={16} className="animate-spin" /> : <Upload size={16} />}
            <span>{isUploading ? 'Ingesting Book...' : 'Upload Book / PDF'}</span>
          </button>

          {activeContext?.topicLabel && (
            <button
              onClick={() => navigate(`/learn/${activeContext.activeConceptId || 'EC_05'}`)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                padding: '10px 18px',
                background: 'rgba(76, 125, 255, 0.12)',
                border: '1px solid rgba(76, 125, 255, 0.35)',
                borderRadius: 'var(--ob-radius-full, 9999px)',
                color: '#38bdf8',
                cursor: 'pointer',
                fontSize: '0.85rem',
                fontWeight: 700,
                transition: 'all 0.18s ease'
              }}
              onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(76, 125, 255, 0.22)'}
              onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(76, 125, 255, 0.12)'}
            >
              <Sparkles size={15} />
              <span>Resume: {activeContext.topicLabel}</span>
              <ArrowRight size={15} />
            </button>
          )}
        </div>
      </div>

      {/* Upload Notification Alert */}
      {uploadStatus && (
        <div style={{
          padding: '1rem 1.25rem',
          borderRadius: '12px',
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          background: uploadStatus.type === 'success' ? 'rgba(16, 185, 129, 0.12)' : 'rgba(239, 68, 68, 0.12)',
          border: `1px solid ${uploadStatus.type === 'success' ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
          color: uploadStatus.type === 'success' ? '#34d399' : '#f87171',
          fontSize: '0.9rem',
          fontWeight: 600
        }}>
          {uploadStatus.type === 'success' ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
          <span>{uploadStatus.message}</span>
        </div>
      )}

      {/* ── 2. Village OS Initiatives & Ready Learning Experiences ── */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(20, 26, 40, 0.95) 0%, rgba(13, 19, 32, 0.95) 100%)',
        border: '1px solid rgba(76, 125, 255, 0.25)',
        borderRadius: '20px',
        padding: '1.5rem',
        boxShadow: '0 8px 32px rgba(0,0,0,0.3)',
        display: 'flex',
        flexDirection: 'column',
        gap: '1.25rem'
      }}>
        {/* Header with Village Level, Resources, and Navigate to Village */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{
              width: '42px',
              height: '42px',
              borderRadius: '12px',
              background: 'linear-gradient(135deg, #4C7DFF 0%, #2563EB 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '1.4rem',
              boxShadow: '0 4px 12px rgba(76, 125, 255, 0.35)'
            }}>
              🏛️
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <h2 style={{ fontSize: '1.15rem', fontWeight: 800, margin: 0, color: '#ffffff' }}>
                  Village OS Learning Initiatives
                </h2>
                <span style={{
                  background: 'rgba(76, 125, 255, 0.15)',
                  border: '1px solid rgba(76, 125, 255, 0.3)',
                  color: '#38bdf8',
                  padding: '2px 8px',
                  borderRadius: '12px',
                  fontSize: '0.72rem',
                  fontWeight: 800
                }}>
                  Level {villageState.resources?.level || 21} Town Hall
                </span>
              </div>
              <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '2px' }}>
                Autonomous multi-agent production engine synthesizing zero-latency learning experiences.
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              background: 'rgba(0,0,0,0.3)',
              padding: '6px 14px',
              borderRadius: '12px',
              border: '1px solid rgba(255,255,255,0.08)',
              fontSize: '0.8rem',
              fontWeight: 700
            }}>
              <span style={{ color: '#fbbf24' }}>💰 {(villageState.resources?.gold || 171260).toLocaleString()} Gold</span>
              <span style={{ color: '#38bdf8' }}>✨ {(villageState.resources?.mastery_spark || 98901).toLocaleString()} Sparks</span>
              <span style={{ color: '#a78bfa' }}>💎 {villageState.resources?.gems || 188} Gems</span>
            </div>
            <button
              onClick={() => navigate('/village')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 14px',
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #4C7DFF 0%, #2563EB 100%)',
                color: '#fff',
                border: 'none',
                fontSize: '0.8rem',
                fontWeight: 700,
                cursor: 'pointer',
                boxShadow: '0 4px 12px rgba(76, 125, 255, 0.3)'
              }}
            >
              <Layers size={14} />
              <span>Enter Village OS</span>
              <ArrowRight size={14} />
            </button>
          </div>
        </div>

        {/* Ready Learning Experiences Gallery */}
        <div>
          <div style={{ fontSize: '0.78rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.8px', color: '#8B96AB', marginBottom: '8px' }}>
            Ready Village Learning Experiences ({villageState.readyActivities.length} Published Across Curriculum)
          </div>
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))',
            gap: '12px'
          }}>
            {villageState.readyActivities.slice(0, 4).map((act) => {
              const cid = act.concept_ids?.[0] || 'EC_05';
              const route = act.activity_type === 'SIMULATION'
                ? (cid.startsWith('MATT') ? `/lab/${cid}?facility=particle_kinetics` : cid.startsWith('OPT') ? `/lab/${cid}?facility=ray_optics` : cid.startsWith('MAG') ? `/lab/${cid}?facility=lorentz_field` : `/lab/${cid}?facility=circuit_lab`)
                : act.activity_type === 'QUIZ'
                ? `/learn/${cid}`
                : act.activity_type === 'GAME'
                ? `/games/match`
                : `/arena`;
              return (
                <div
                  key={act.activity_id}
                  onClick={() => navigate(route)}
                  style={{
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    borderRadius: '12px',
                    padding: '12px',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    minHeight: '100px',
                    transition: 'all 0.18s ease'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.borderColor = '#4C7DFF';
                    e.currentTarget.style.background = 'rgba(76, 125, 255, 0.08)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)';
                    e.currentTarget.style.background = 'rgba(255,255,255,0.03)';
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <span style={{
                        fontSize: '0.65rem',
                        fontWeight: 800,
                        textTransform: 'uppercase',
                        padding: '2px 6px',
                        borderRadius: '6px',
                        background: act.activity_type === 'SIMULATION' ? 'rgba(56, 189, 248, 0.15)' : act.activity_type === 'GAME' ? 'rgba(234, 179, 8, 0.15)' : 'rgba(168, 85, 247, 0.15)',
                        color: act.activity_type === 'SIMULATION' ? '#38bdf8' : act.activity_type === 'GAME' ? '#facc15' : '#c084fc'
                      }}>
                        {act.activity_type}
                      </span>
                      <span style={{ fontSize: '0.68rem', color: '#8B96AB' }}>
                        {act.concept_ids?.[0] || ''}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#f8fafc', lineHeight: 1.3 }}>
                      {act.title}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.72rem', color: '#4C7DFF', fontWeight: 700, marginTop: '8px' }}>
                    <Play size={12} fill="#4C7DFF" />
                    <span>Launch Experience →</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* ── 2. User Uploaded Books Section ── */}
      {uploadedBooks.length > 0 && (
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1.25rem' }}>
            <FileText size={20} color="#38bdf8" />
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, margin: 0, color: '#ffffff' }}>
              My Uploaded Books & Learning Documents
            </h2>
            <span style={{
              background: 'rgba(56, 189, 248, 0.15)',
              color: '#38bdf8',
              padding: '2px 8px',
              borderRadius: '12px',
              fontSize: '0.75rem',
              fontWeight: 800
            }}>
              {uploadedBooks.length}
            </span>
          </div>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
            gap: '1.5rem'
          }}>
            {uploadedBooks.map(book => {
              const visuals = getBookVisuals(book);
              return (
                <div
                  key={book.id}
                  onClick={() => navigate(`/book/${book.id}`)}
                  style={{
                    background: 'var(--ob-bg-card, #131A28)',
                    border: '1px solid rgba(56, 189, 248, 0.3)',
                    borderRadius: '20px',
                    overflow: 'hidden',
                    display: 'flex',
                    flexDirection: 'column',
                    cursor: 'pointer',
                    transition: 'all 0.22s ease',
                    boxShadow: '0 8px 24px rgba(0,0,0,0.25)',
                    position: 'relative'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.transform = 'translateY(-6px)';
                    e.currentTarget.style.borderColor = '#38bdf8';
                    e.currentTarget.style.boxShadow = '0 16px 36px rgba(56, 189, 248, 0.2)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.transform = 'translateY(0)';
                    e.currentTarget.style.borderColor = 'rgba(56, 189, 248, 0.3)';
                    e.currentTarget.style.boxShadow = '0 8px 24px rgba(0,0,0,0.25)';
                  }}
                >
                  <div style={{
                    background: visuals.coverColor,
                    padding: '2rem 1.75rem 1.5rem 1.75rem',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    minHeight: '140px',
                    position: 'relative',
                    color: '#ffffff'
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 800,
                        textTransform: 'uppercase',
                        letterSpacing: '1px',
                        background: 'rgba(0,0,0,0.3)',
                        padding: '3px 9px',
                        borderRadius: '8px',
                        backdropFilter: 'blur(4px)'
                      }}>
                        Uploaded Document
                      </span>
                      <span style={{ fontSize: '2.2rem' }}>{visuals.icon}</span>
                    </div>

                    <div>
                      <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', opacity: 0.85, fontWeight: 700 }}>
                        {book.total_pages ? `${book.total_pages} Pages` : 'Document Source'}
                      </div>
                      <h2 style={{ fontSize: '1.25rem', fontWeight: 800, margin: '2px 0 0 0', lineHeight: 1.25 }}>
                        {book.title}
                      </h2>
                    </div>
                  </div>

                  <div style={{
                    padding: '1.25rem 1.5rem',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '0.75rem',
                    flexGrow: 1,
                    justifyContent: 'space-between'
                  }}>
                    <div>
                      <h3 style={{ fontSize: '1rem', fontWeight: 700, color: '#ffffff', margin: 0 }}>
                        {book.title}
                      </h3>
                      <p style={{ fontSize: '0.84rem', color: '#94a3b8', margin: '4px 0 0 0', lineHeight: 1.45 }}>
                        Authoritative document ingested with {book.total_concepts || 0} extracted concepts and navigable topics.
                      </p>

                      <div style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        marginTop: '8px',
                        flexWrap: 'wrap'
                      }}>
                        <span style={{
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          background: 'rgba(56, 189, 248, 0.12)',
                          color: '#38bdf8',
                          padding: '2px 7px',
                          borderRadius: '6px'
                        }}>
                          Cov: {book.content_coverage_pct ?? 0}%
                        </span>
                        <span style={{
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          background: 'rgba(16, 185, 129, 0.12)',
                          color: '#34d399',
                          padding: '2px 7px',
                          borderRadius: '6px'
                        }}>
                          Mst: {book.demonstrated_mastery_pct ?? 0}%
                        </span>
                        <span style={{
                          fontSize: '0.68rem',
                          fontWeight: 800,
                          textTransform: 'uppercase',
                          padding: '2px 7px',
                          borderRadius: '6px',
                          background: book.completion_status === 'MASTERED' ? 'rgba(16, 185, 129, 0.2)' :
                            book.completion_status === 'CONTENT_COVERED' ? 'rgba(168, 85, 247, 0.2)' :
                            book.completion_status === 'IN_PROGRESS' ? 'rgba(56, 189, 248, 0.2)' :
                            book.completion_status === 'NEEDS_REVIEW' ? 'rgba(245, 158, 11, 0.2)' : 'rgba(100, 116, 139, 0.2)',
                          color: book.completion_status === 'MASTERED' ? '#34d399' :
                            book.completion_status === 'CONTENT_COVERED' ? '#c084fc' :
                            book.completion_status === 'IN_PROGRESS' ? '#38bdf8' :
                            book.completion_status === 'NEEDS_REVIEW' ? '#fbbf24' : '#94a3b8'
                        }}>
                          {book.completion_status ? book.completion_status.replace('_', ' ') : 'IN PROGRESS'}
                        </span>
                      </div>
                    </div>

                    <div style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      paddingTop: '0.75rem',
                      borderTop: '1px solid rgba(255,255,255,0.06)'
                    }}>
                      <span style={{ fontSize: '0.8rem', color: '#38bdf8', fontWeight: 700 }}>
                        Explore Uploaded Topics →
                      </span>
                      <div style={{
                        width: '32px',
                        height: '32px',
                        borderRadius: '50%',
                        background: 'rgba(56, 189, 248, 0.15)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: '#38bdf8'
                      }}>
                        <ChevronRight size={16} />
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* ── 3. Standard Curriculum Library Grid ── */}
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1.25rem' }}>
          <BookOpen size={20} color="#818cf8" />
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, margin: 0, color: '#ffffff' }}>
            Class 10 Curriculum Library
          </h2>
        </div>

        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
          gap: '1.5rem'
        }}>
          {curriculumBooks.map(book => {
            const visuals = getBookVisuals(book);
            return (
              <div
                key={book.id}
                onClick={() => navigate(`/book/${book.id}`)}
                style={{
                  background: 'var(--ob-bg-card, #131A28)',
                  border: '1px solid var(--ob-border-subtle, rgba(255,255,255,0.08))',
                  borderRadius: '20px',
                  overflow: 'hidden',
                  display: 'flex',
                  flexDirection: 'column',
                  cursor: 'pointer',
                  transition: 'all 0.22s ease',
                  boxShadow: '0 8px 24px rgba(0,0,0,0.25)',
                  position: 'relative'
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.transform = 'translateY(-6px)';
                  e.currentTarget.style.borderColor = 'rgba(76, 125, 255, 0.45)';
                  e.currentTarget.style.boxShadow = '0 16px 36px rgba(0,0,0,0.4)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.borderColor = 'var(--ob-border-subtle, rgba(255,255,255,0.08))';
                  e.currentTarget.style.boxShadow = '0 8px 24px rgba(0,0,0,0.25)';
                }}
              >
                {/* Graphic Book Cover Spine & Banner */}
                <div style={{
                  background: visuals.coverColor,
                  padding: '2.5rem 1.75rem 2rem 1.75rem',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  height: '160px',
                  position: 'relative',
                  color: '#ffffff'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <span style={{
                      fontSize: '0.72rem',
                      fontWeight: 800,
                      textTransform: 'uppercase',
                      letterSpacing: '1px',
                      background: 'rgba(0,0,0,0.3)',
                      padding: '3px 9px',
                      borderRadius: '8px',
                      backdropFilter: 'blur(4px)'
                    }}>
                      {book.grade || visuals.grade}
                    </span>
                    <span style={{ fontSize: '2.4rem' }}>{visuals.icon}</span>
                  </div>

                  <div>
                    <div style={{ fontSize: '0.75rem', textTransform: 'uppercase', opacity: 0.85, fontWeight: 700 }}>
                      {book.total_pages ? `${book.total_pages} Pages` : book.chapterNum || `${book.topics_count || 1} Topics`}
                    </div>
                    <h2 style={{ fontSize: '1.35rem', fontWeight: 800, margin: '2px 0 0 0', lineHeight: 1.25 }}>
                      {book.subject || visuals.tag}
                    </h2>
                  </div>
                </div>

                {/* Book Details Footer */}
                <div style={{
                  padding: '1.25rem 1.5rem',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.75rem',
                  flexGrow: 1,
                  justifyContent: 'space-between'
                }}>
                  <div>
                    <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#ffffff', margin: 0 }}>
                      {book.title}
                    </h3>
                    <p style={{ fontSize: '0.84rem', color: '#94a3b8', margin: '4px 0 0 0', lineHeight: 1.45 }}>
                      {book.description || `Authoritative NCERT textbook for ${book.subject}. Ingested and structured into learning concepts.`}
                    </p>

                    <div style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      marginTop: '8px',
                      flexWrap: 'wrap'
                    }}>
                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        background: 'rgba(56, 189, 248, 0.12)',
                        color: '#38bdf8',
                        padding: '2px 7px',
                        borderRadius: '6px'
                      }}>
                        Cov: {book.content_coverage_pct ?? 0}%
                      </span>
                      <span style={{
                        fontSize: '0.72rem',
                        fontWeight: 700,
                        background: 'rgba(16, 185, 129, 0.12)',
                        color: '#34d399',
                        padding: '2px 7px',
                        borderRadius: '6px'
                      }}>
                        Mst: {book.demonstrated_mastery_pct ?? 0}%
                      </span>
                      <span style={{
                        fontSize: '0.68rem',
                        fontWeight: 800,
                        textTransform: 'uppercase',
                        padding: '2px 7px',
                        borderRadius: '6px',
                        background: book.completion_status === 'MASTERED' ? 'rgba(16, 185, 129, 0.2)' :
                          book.completion_status === 'CONTENT_COVERED' ? 'rgba(168, 85, 247, 0.2)' :
                          book.completion_status === 'IN_PROGRESS' ? 'rgba(56, 189, 248, 0.2)' :
                          book.completion_status === 'NEEDS_REVIEW' ? 'rgba(245, 158, 11, 0.2)' : 'rgba(100, 116, 139, 0.2)',
                        color: book.completion_status === 'MASTERED' ? '#34d399' :
                          book.completion_status === 'CONTENT_COVERED' ? '#c084fc' :
                          book.completion_status === 'IN_PROGRESS' ? '#38bdf8' :
                          book.completion_status === 'NEEDS_REVIEW' ? '#fbbf24' : '#94a3b8'
                      }}>
                        {book.completion_status ? book.completion_status.replace('_', ' ') : 'IN PROGRESS'}
                      </span>
                    </div>
                  </div>

                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    paddingTop: '0.75rem',
                    borderTop: '1px solid rgba(255,255,255,0.06)'
                  }}>
                    <span style={{ fontSize: '0.8rem', color: '#38bdf8', fontWeight: 700 }}>
                      Explore Topics →
                    </span>
                    <div style={{
                      width: '32px',
                      height: '32px',
                      borderRadius: '50%',
                      background: 'rgba(76, 125, 255, 0.1)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#38bdf8'
                    }}>
                      <ChevronRight size={16} />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}