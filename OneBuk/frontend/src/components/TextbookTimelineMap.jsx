import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { 
  ArrowLeft, 
  BookOpen, 
  Sparkles, 
  CheckCircle2, 
  Circle, 
  Lock, 
  Clock, 
  Compass, 
  Edit3, 
  Award, 
  AlertTriangle, 
  Zap, 
  Play, 
  Layers, 
  ChevronRight, 
  HelpCircle, 
  FlaskConical, 
  X,
  Loader2,
  Check,
  ShieldCheck,
  TrendingUp
} from 'lucide-react';
import { useTopic } from '../context/TopicContext';

export default function TextbookTimelineMap({ bookId, onBack }) {
  const navigate = useNavigate();
  const { switchTopic, activeContext } = useTopic();

  const [bookData, setBookData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedConcept, setSelectedConcept] = useState(null);
  const [selectedTopic, setSelectedTopic] = useState(null);

  // Metadata Edit Modal State
  const [showEditModal, setShowEditModal] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editSubject, setEditSubject] = useState('');
  const [editAuthor, setEditAuthor] = useState('');
  const [savingMeta, setSavingMeta] = useState(false);

  // Diagnostic Modal State
  const [showDiagnosticModal, setShowDiagnosticModal] = useState(false);
  const [diagnosticQuestions, setDiagnosticQuestions] = useState([]);
  const [diagnosticAnswers, setDiagnosticAnswers] = useState({});
  const [diagnosticSubmitting, setDiagnosticSubmitting] = useState(false);
  const [diagnosticResult, setDiagnosticResult] = useState(null);

  const fetchTimeline = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`/api/books/${bookId}/timeline`);
      if (res.data && res.data.topics) {
        setBookData(res.data);
        setEditTitle(res.data.title || '');
        setEditSubject(res.data.subject || '');
        setEditAuthor(res.data.author || '');

        // Select first topic & concept by default if none selected
        if (!selectedConcept && res.data.topics.length > 0) {
          const firstTopic = res.data.topics[0];
          setSelectedTopic(firstTopic);
          if (firstTopic.concepts && firstTopic.concepts.length > 0) {
            setSelectedConcept(firstTopic.concepts[0]);
          }
        } else if (selectedConcept && res.data.topics) {
          // Refresh selected concept data
          for (const t of res.data.topics) {
            const found = (t.concepts || []).find(c => c.concept_id === selectedConcept.concept_id);
            if (found) {
              setSelectedConcept(found);
              setSelectedTopic(t);
              break;
            }
          }
        }
      }
    } catch (err) {
      console.error('Failed to load textbook timeline:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (bookId) {
      fetchTimeline();
    }
  }, [bookId]);

  const handleSaveMetadata = async (e) => {
    e.preventDefault();
    try {
      setSavingMeta(true);
      await axios.put(`/api/books/${bookId}/metadata`, {
        title: editTitle,
        subject: editSubject,
        author: editAuthor
      });
      setShowEditModal(false);
      await fetchTimeline();
    } catch (err) {
      console.error('Failed to update metadata:', err);
      alert('Could not update metadata: ' + (err.response?.data?.detail || err.message));
    } finally {
      setSavingMeta(false);
    }
  };

  const openDiagnostic = (concept) => {
    // Generate 3 diagnostic questions for boundary testing
    const questions = [
      {
        id: 'q1',
        prompt: `Which statement precisely describes the core principle of ${concept.label}?`,
        options: [
          { text: concept.definition || `${concept.label} is governed by direct proportionality and conservation laws.`, is_correct: true },
          { text: `It operates independently of physical boundary conditions or charges.`, is_correct: false },
          { text: `It is an inverted phenomenon observed only in theoretical models.`, is_correct: false }
        ]
      },
      {
        id: 'q2',
        prompt: concept.key_formula 
          ? `In the governing formula (${concept.key_formula}), what happens if the independent variable is doubled?`
          : `When applying ${concept.label} to standard circuit and laboratory conditions, how does it behave?`,
        options: [
          { text: `The dependent quantity scales consistently with the direct mathematical relationship.`, is_correct: true },
          { text: `The quantity drops immediately to zero due to negative resistance.`, is_correct: false },
          { text: `No measurable change occurs regardless of external parameters.`, is_correct: false }
        ]
      },
      {
        id: 'q3',
        prompt: `How does ${concept.label} transfer to novel, real-world system applications?`,
        options: [
          { text: `It acts as the primary foundation for predictive modelling and hardware implementations.`, is_correct: true },
          { text: `It is completely overridden by external ambient temperature fluctuations.`, is_correct: false },
          { text: `It cannot be applied outside of closed-book textbook exercises.`, is_correct: false }
        ]
      }
    ];

    setDiagnosticQuestions(questions);
    setDiagnosticAnswers({});
    setDiagnosticResult(null);
    setShowDiagnosticModal(true);
  };

  const handleSelectAnswer = (qId, optionIdx) => {
    setDiagnosticAnswers(prev => ({ ...prev, [qId]: optionIdx }));
  };

  const handleSubmitDiagnostic = async () => {
    if (!selectedConcept) return;
    try {
      setDiagnosticSubmitting(true);
      const answersPayload = diagnosticQuestions.map((q, idx) => {
        const chosen = diagnosticAnswers[q.id];
        const isCorrect = chosen !== undefined && q.options[chosen]?.is_correct === true;
        return { question_id: q.id, is_correct: isCorrect };
      });

      const res = await axios.post('/api/v1/cognitive/diagnostic', {
        concept_id: selectedConcept.concept_id,
        answers: answersPayload
      });

      setDiagnosticResult(res.data);
      // Refresh the timeline data to reflect mastery state
      await fetchTimeline();
    } catch (err) {
      console.error('Failed to submit diagnostic:', err);
      alert('Diagnostic submission error: ' + (err.response?.data?.detail || err.message));
    } finally {
      setDiagnosticSubmitting(false);
    }
  };

  const handleStartLesson = (concept) => {
    if (!concept) return;
    switchTopic({
      bookId: String(bookData.book_id),
      topicId: selectedTopic ? selectedTopic.topic_id : 'default_topic',
      topicLabel: selectedTopic ? selectedTopic.topic_label : bookData.title,
      subject: bookData.subject,
      defaultConcept: concept.concept_id
    });
    navigate(`/learn/${concept.concept_id}`);
  };

  const handleLaunchLab = (concept) => {
    if (!concept) return;
    switchTopic({
      bookId: String(bookData.book_id),
      topicId: selectedTopic ? selectedTopic.topic_id : 'default_topic',
      topicLabel: selectedTopic ? selectedTopic.topic_label : bookData.title,
      subject: bookData.subject,
      defaultConcept: concept.concept_id
    });
    navigate(`/simulate/${concept.concept_id}`);
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'MASTERED':
        return '#10b981'; // Emerald
      case 'CONTENT_COVERED':
        return '#a855f7'; // Purple
      case 'IN_PROGRESS':
        return '#38bdf8'; // Sky blue
      case 'NEEDS_REVIEW':
        return '#f59e0b'; // Amber
      default:
        return '#64748b'; // Slate gray
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'MASTERED':
        return { label: 'Textbook Mastered', bg: 'rgba(16, 185, 129, 0.15)', border: '#10b981', color: '#34d399' };
      case 'CONTENT_COVERED':
        return { label: 'Content Covered', bg: 'rgba(168, 85, 247, 0.15)', border: '#a855f7', color: '#c084fc' };
      case 'IN_PROGRESS':
        return { label: 'In Progress', bg: 'rgba(56, 189, 248, 0.15)', border: '#38bdf8', color: '#38bdf8' };
      case 'NEEDS_REVIEW':
        return { label: 'Needs Review', bg: 'rgba(245, 158, 11, 0.15)', border: '#f59e0b', color: '#fbbf24' };
      default:
        return { label: 'Not Started', bg: 'rgba(100, 116, 139, 0.15)', border: '#64748b', color: '#94a3b8' };
    }
  };

  if (loading) {
    return (
      <div style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '5rem 2rem',
        color: '#94a3b8',
        gap: '12px'
      }}>
        <Loader2 size={36} className="animate-spin" color="#38bdf8" />
        <span style={{ fontSize: '1rem', fontWeight: 600 }}>Loading textbook mastery timeline...</span>
      </div>
    );
  }

  if (!bookData) {
    return (
      <div style={{ padding: '3rem', textAlign: 'center', color: '#ef4444' }}>
        <h2>Textbook not found</h2>
        <button 
          onClick={onBack || (() => navigate('/'))}
          style={{
            marginTop: '1rem',
            padding: '8px 16px',
            borderRadius: '8px',
            background: '#1e293b',
            color: '#ffffff',
            border: 'none',
            cursor: 'pointer'
          }}
        >
          Return to Library
        </button>
      </div>
    );
  }

  const statusBadge = getStatusBadge(bookData.completion_status);

  return (
    <div style={{
      maxWidth: '1200px',
      margin: '0 auto',
      padding: '1.5rem 1rem 5rem 1rem',
      display: 'flex',
      flexDirection: 'column',
      gap: '1.5rem',
      fontFamily: 'inherit'
    }}>
      {/* ── TOP NAVIGATION ── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <button
          onClick={onBack || (() => navigate('/'))}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            background: 'none',
            border: 'none',
            color: '#94a3b8',
            cursor: 'pointer',
            fontSize: '0.92rem',
            fontWeight: 600,
            padding: '6px 0',
            transition: 'color 0.15s'
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#38bdf8'}
          onMouseLeave={(e) => e.currentTarget.style.color = '#94a3b8'}
        >
          <ArrowLeft size={18} />
          <span>Back to Library</span>
        </button>

        <button
          onClick={() => setShowEditModal(true)}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '6px',
            background: 'rgba(255, 255, 255, 0.06)',
            border: '1px solid rgba(255, 255, 255, 0.12)',
            borderRadius: '8px',
            color: '#cbd5e1',
            padding: '6px 12px',
            fontSize: '0.84rem',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.15s ease'
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.background = 'rgba(56, 189, 248, 0.15)';
            e.currentTarget.style.borderColor = '#38bdf8';
            e.currentTarget.style.color = '#38bdf8';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.background = 'rgba(255, 255, 255, 0.06)';
            e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.12)';
            e.currentTarget.style.color = '#cbd5e1';
          }}
          title="Correct book title, subject, or author"
        >
          <Edit3 size={15} />
          <span>Edit Book Info</span>
        </button>
      </div>

      {/* ── TEXTBOOK MASTER CARD ── */}
      <div style={{
        background: 'linear-gradient(135deg, #111827 0%, #1e293b 100%)',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        borderRadius: '20px',
        padding: '1.75rem 2rem',
        boxShadow: '0 10px 30px rgba(0, 0, 0, 0.4)',
        display: 'flex',
        flexDirection: 'column',
        gap: '1.25rem'
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', gap: '18px', alignItems: 'flex-start' }}>
            <div style={{
              width: '56px',
              height: '56px',
              borderRadius: '14px',
              background: 'linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '1.8rem',
              flexShrink: 0,
              boxShadow: '0 4px 16px rgba(59, 130, 246, 0.35)'
            }}>
              📖
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                <span style={{
                  fontSize: '0.72rem',
                  fontWeight: 800,
                  textTransform: 'uppercase',
                  letterSpacing: '1px',
                  background: 'rgba(56, 189, 248, 0.15)',
                  color: '#38bdf8',
                  padding: '3px 8px',
                  borderRadius: '6px',
                  border: '1px solid rgba(56, 189, 248, 0.3)'
                }}>
                  {bookData.subject || 'Curriculum'}
                </span>
                <span style={{ fontSize: '0.82rem', color: '#94a3b8' }}>
                  {bookData.author || 'Authoritative Syllabus'} • {bookData.total_pages ? `${bookData.total_pages} Pages` : 'Indexed'}
                </span>
              </div>
              <h1 style={{
                fontSize: '1.65rem',
                fontWeight: 800,
                color: '#ffffff',
                margin: '6px 0 2px 0',
                letterSpacing: '-0.02em'
              }}>
                {bookData.title}
              </h1>
              <p style={{ fontSize: '0.88rem', color: '#94a3b8', margin: 0 }}>
                Textbook-driven mastery timeline with 5-stage cognitive progression & verified evidence bounds.
              </p>
            </div>
          </div>

          {/* Completion Status Badge */}
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: statusBadge.bg,
            border: `1px solid ${statusBadge.border}`,
            padding: '8px 16px',
            borderRadius: '12px'
          }}>
            <ShieldCheck size={18} color={statusBadge.color} />
            <div style={{ display: 'flex', flexDirection: 'column' }}>
              <span style={{ fontSize: '0.68rem', textTransform: 'uppercase', color: '#94a3b8', fontWeight: 700 }}>
                Completion Status
              </span>
              <span style={{ fontSize: '0.95rem', fontWeight: 800, color: statusBadge.color }}>
                {statusBadge.label}
              </span>
            </div>
          </div>
        </div>

        {/* ── 3 DISTINCTIVE ASSESSMENT METRICS ── */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '1rem',
          paddingTop: '1rem',
          borderTop: '1px solid rgba(255, 255, 255, 0.08)'
        }}>
          {/* 1. Content Coverage */}
          <div style={{
            background: 'rgba(255, 255, 255, 0.03)',
            borderRadius: '12px',
            padding: '12px 16px',
            border: '1px solid rgba(255, 255, 255, 0.06)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
              <span style={{ fontSize: '0.8rem', color: '#94a3b8', fontWeight: 600 }}>Content Coverage</span>
              <span style={{ fontSize: '1.1rem', fontWeight: 800, color: '#38bdf8' }}>
                {bookData.content_coverage_pct}%
              </span>
            </div>
            <div style={{
              width: '100%',
              height: '6px',
              background: 'rgba(255, 255, 255, 0.08)',
              borderRadius: '999px',
              overflow: 'hidden'
            }}>
              <div style={{
                width: `${Math.min(100, bookData.content_coverage_pct)}%`,
                height: '100%',
                background: '#38bdf8',
                borderRadius: '999px',
                transition: 'width 0.4s ease'
              }} />
            </div>
            <span style={{ fontSize: '0.72rem', color: '#64748b', marginTop: '4px', display: 'block' }}>
              Concepts encountered & introduced
            </span>
          </div>

          {/* 2. Demonstrated Mastery */}
          <div style={{
            background: 'rgba(255, 255, 255, 0.03)',
            borderRadius: '12px',
            padding: '12px 16px',
            border: '1px solid rgba(255, 255, 255, 0.06)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
              <span style={{ fontSize: '0.8rem', color: '#94a3b8', fontWeight: 600 }}>Demonstrated Mastery</span>
              <span style={{ fontSize: '1.1rem', fontWeight: 800, color: '#10b981' }}>
                {bookData.demonstrated_mastery_pct}%
              </span>
            </div>
            <div style={{
              width: '100%',
              height: '6px',
              background: 'rgba(255, 255, 255, 0.08)',
              borderRadius: '999px',
              overflow: 'hidden'
            }}>
              <div style={{
                width: `${Math.min(100, bookData.demonstrated_mastery_pct)}%`,
                height: '100%',
                background: '#10b981',
                borderRadius: '999px',
                transition: 'width 0.4s ease'
              }} />
            </div>
            <span style={{ fontSize: '0.72rem', color: '#64748b', marginTop: '4px', display: 'block' }}>
              Calculated from multi-dimensional cognitive evidence
            </span>
          </div>

          {/* 3. Scope / Structure */}
          <div style={{
            background: 'rgba(255, 255, 255, 0.03)',
            borderRadius: '12px',
            padding: '12px 16px',
            border: '1px solid rgba(255, 255, 255, 0.06)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
              <span style={{ fontSize: '0.8rem', color: '#94a3b8', fontWeight: 600 }}>Syllabus Scope</span>
              <span style={{ fontSize: '1.1rem', fontWeight: 800, color: '#e2e8f0' }}>
                {bookData.topics?.length || 0} Units
              </span>
            </div>
            <span style={{ fontSize: '0.82rem', color: '#cbd5e1', fontWeight: 600 }}>
              {bookData.total_concepts || 0} Dynamic Concepts
            </span>
            <span style={{ fontSize: '0.72rem', color: '#64748b', marginTop: '2px', display: 'block' }}>
              Organized sequentially by prerequisite DAG
            </span>
          </div>
        </div>
      </div>

      {/* ── MAIN TIMELINE & COGNITIVE INSPECTOR DUAL-PANE ── */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'minmax(320px, 1.3fr) minmax(320px, 1fr)',
        gap: '1.5rem',
        alignItems: 'start'
      }}>
        {/* ── LEFT PANE: CONNECTED SEQUENTIAL TOPIC TIMELINE ── */}
        <div style={{
          background: 'var(--ob-bg-card, #131A28)',
          border: '1px solid var(--ob-border-subtle, rgba(255, 255, 255, 0.08))',
          borderRadius: '18px',
          padding: '1.5rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '1.25rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Compass size={20} color="#38bdf8" />
            <h2 style={{ fontSize: '1.15rem', fontWeight: 800, color: '#ffffff', margin: 0 }}>
              Topic Learning Journey
            </h2>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', position: 'relative', gap: '1.25rem' }}>
            {bookData.topics?.map((topic, tIdx) => {
              const isTopicSelected = selectedTopic?.topic_id === topic.topic_id;
              const hasConcepts = topic.concepts && topic.concepts.length > 0;

              return (
                <div key={topic.topic_id || tIdx} style={{ position: 'relative' }}>
                  {/* Vertical Connection Line to next topic */}
                  {tIdx < (bookData.topics.length - 1) && (
                    <div style={{
                      position: 'absolute',
                      left: '20px',
                      top: '44px',
                      bottom: '-20px',
                      width: '2px',
                      background: 'rgba(255, 255, 255, 0.12)',
                      zIndex: 1
                    }} />
                  )}

                  {/* Topic Node Card */}
                  <div
                    onClick={() => {
                      setSelectedTopic(topic);
                      if (hasConcepts) setSelectedConcept(topic.concepts[0]);
                    }}
                    style={{
                      position: 'relative',
                      zIndex: 2,
                      background: isTopicSelected ? 'rgba(56, 189, 248, 0.1)' : 'rgba(255, 255, 255, 0.02)',
                      border: isTopicSelected ? '1px solid #38bdf8' : '1px solid rgba(255, 255, 255, 0.08)',
                      borderRadius: '14px',
                      padding: '1rem 1.25rem',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease',
                      minHeight: '44px' // Touch target standard
                    }}
                    onMouseEnter={(e) => {
                      if (!isTopicSelected) {
                        e.currentTarget.style.borderColor = 'rgba(56, 189, 248, 0.5)';
                        e.currentTarget.style.background = 'rgba(255, 255, 255, 0.04)';
                      }
                    }}
                    onMouseLeave={(e) => {
                      if (!isTopicSelected) {
                        e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.08)';
                        e.currentTarget.style.background = 'rgba(255, 255, 255, 0.02)';
                      }
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      {/* Step Number Circle */}
                      <div style={{
                        width: '38px',
                        height: '38px',
                        borderRadius: '50%',
                        background: isTopicSelected 
                          ? '#38bdf8' 
                          : (topic.status === 'MASTERED' ? '#10b981' : 'rgba(255, 255, 255, 0.08)'),
                        color: isTopicSelected ? '#0f172a' : '#ffffff',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '0.85rem',
                        fontWeight: 800,
                        flexShrink: 0
                      }}>
                        {String(topic.step_number || tIdx + 1).padStart(2, '0')}
                      </div>

                      <div style={{ flexGrow: 1 }}>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <span style={{ fontSize: '1rem', fontWeight: 700, color: '#ffffff' }}>
                            {topic.topic_label || topic.chapter}
                          </span>
                          <span style={{
                            fontSize: '0.7rem',
                            fontWeight: 700,
                            padding: '2px 8px',
                            borderRadius: '10px',
                            background: topic.status === 'MASTERED' 
                              ? 'rgba(16, 185, 129, 0.2)' 
                              : (topic.status === 'IN_PROGRESS' ? 'rgba(56, 189, 248, 0.2)' : 'rgba(255, 255, 255, 0.08)'),
                            color: topic.status === 'MASTERED' 
                              ? '#34d399' 
                              : (topic.status === 'IN_PROGRESS' ? '#38bdf8' : '#94a3b8')
                          }}>
                            {topic.status || 'READY'}
                          </span>
                        </div>
                        <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '2px' }}>
                          {topic.concepts?.length || 0} Concepts • {topic.desc || 'Sequential Curricular Milestone'}
                        </div>
                      </div>
                    </div>

                    {/* Concepts Pills inside this Topic */}
                    {hasConcepts && (
                      <div style={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        gap: '6px',
                        marginTop: '12px',
                        paddingTop: '10px',
                        borderTop: '1px solid rgba(255, 255, 255, 0.06)'
                      }}>
                        {topic.concepts.map(concept => {
                          const isCSelected = selectedConcept?.concept_id === concept.concept_id;
                          const isMastered = concept.status === 'MASTERED' || (concept.mastery_score >= 75);

                          return (
                            <button
                              key={concept.concept_id}
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedTopic(topic);
                                setSelectedConcept(concept);
                              }}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '5px',
                                background: isCSelected 
                                  ? '#38bdf8' 
                                  : (isMastered ? 'rgba(16, 185, 129, 0.15)' : 'rgba(255, 255, 255, 0.05)'),
                                border: isCSelected 
                                  ? '1px solid #38bdf8' 
                                  : (isMastered ? '1px solid rgba(16, 185, 129, 0.4)' : '1px solid rgba(255, 255, 255, 0.1)'),
                                color: isCSelected ? '#0f172a' : (isMastered ? '#34d399' : '#cbd5e1'),
                                padding: '4px 10px',
                                borderRadius: '8px',
                                fontSize: '0.76rem',
                                fontWeight: 700,
                                cursor: 'pointer',
                                transition: 'all 0.15s ease',
                                minHeight: '32px'
                              }}
                            >
                              {isMastered ? <Check size={12} strokeWidth={3} /> : <Circle size={10} />}
                              <span>{concept.label}</span>
                              {concept.mastery_score > 0 && (
                                <span style={{
                                  fontSize: '0.68rem',
                                  opacity: 0.85,
                                  marginLeft: '2px'
                                }}>
                                  ({concept.mastery_score}%)
                                </span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* ── RIGHT PANE: COGNITIVE PROGRESSION & ASSESSMENT DRAWER ── */}
        <div style={{
          background: 'var(--ob-bg-card, #131A28)',
          border: '1px solid var(--ob-border-subtle, rgba(255, 255, 255, 0.08))',
          borderRadius: '18px',
          padding: '1.5rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '1.25rem',
          position: 'sticky',
          top: '1.5rem'
        }}>
          {selectedConcept ? (
            <>
              {/* Concept Header */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <span style={{
                    fontSize: '0.72rem',
                    fontWeight: 800,
                    textTransform: 'uppercase',
                    color: '#38bdf8',
                    letterSpacing: '0.8px'
                  }}>
                    {selectedConcept.concept_id}
                  </span>
                  <span style={{
                    fontSize: '0.75rem',
                    padding: '2px 8px',
                    borderRadius: '8px',
                    fontWeight: 700,
                    background: selectedConcept.status === 'MASTERED' || selectedConcept.mastery_score >= 75
                      ? 'rgba(16, 185, 129, 0.2)'
                      : 'rgba(56, 189, 248, 0.15)',
                    color: selectedConcept.status === 'MASTERED' || selectedConcept.mastery_score >= 75
                      ? '#34d399'
                      : '#38bdf8'
                  }}>
                    {selectedConcept.status || 'UNSEEN'} • {selectedConcept.mastery_score || 0}%
                  </span>
                </div>
                <h3 style={{ fontSize: '1.35rem', fontWeight: 800, color: '#ffffff', margin: '4px 0 6px 0' }}>
                  {selectedConcept.label}
                </h3>
                {selectedConcept.definition && (
                  <p style={{ fontSize: '0.86rem', color: '#cbd5e1', lineHeight: 1.45, margin: 0 }}>
                    {selectedConcept.definition}
                  </p>
                )}
                {selectedConcept.key_formula && (
                  <div style={{
                    marginTop: '8px',
                    background: 'rgba(0, 0, 0, 0.35)',
                    borderRadius: '8px',
                    padding: '6px 10px',
                    fontSize: '0.82rem',
                    fontFamily: 'monospace',
                    color: '#38bdf8',
                    border: '1px solid rgba(56, 189, 248, 0.2)'
                  }}>
                    Formula: {selectedConcept.key_formula}
                  </div>
                )}
              </div>

              {/* Truth-Grounded Evidence Summary */}
              <div style={{
                background: 'rgba(255, 255, 255, 0.03)',
                border: '1px solid rgba(255, 255, 255, 0.08)',
                borderRadius: '12px',
                padding: '12px 14px'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '4px' }}>
                  <TrendingUp size={15} color="#38bdf8" />
                  <span style={{ fontSize: '0.78rem', textTransform: 'uppercase', color: '#94a3b8', fontWeight: 700 }}>
                    Evidence-Backed Rationale
                  </span>
                </div>
                <p style={{ fontSize: '0.82rem', color: '#cbd5e1', margin: 0, lineHeight: 1.4 }}>
                  {selectedConcept.evidence_summary || 'Prerequisite bounds satisfied. Continuous assessment active.'}
                </p>
              </div>

              {/* ── 5-LEVEL COGNITIVE PROGRESSION ── */}
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '10px' }}>
                  <Layers size={16} color="#818cf8" />
                  <h4 style={{ fontSize: '0.9rem', fontWeight: 800, color: '#ffffff', margin: 0 }}>
                    5-Stage Cognitive Progression
                  </h4>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {selectedConcept.cognitive_milestones?.map((milestone) => (
                    <div
                      key={milestone.id}
                      style={{
                        background: milestone.passed ? 'rgba(16, 185, 129, 0.08)' : 'rgba(255, 255, 255, 0.02)',
                        border: milestone.passed ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(255, 255, 255, 0.06)',
                        borderRadius: '10px',
                        padding: '8px 12px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'space-between'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                        <div style={{
                          width: '22px',
                          height: '22px',
                          borderRadius: '50%',
                          background: milestone.passed ? '#10b981' : 'rgba(255, 255, 255, 0.1)',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          color: '#ffffff',
                          flexShrink: 0
                        }}>
                          {milestone.passed ? <Check size={13} strokeWidth={3} /> : <span style={{ fontSize: '0.65rem' }}>{milestone.level}</span>}
                        </div>
                        <div>
                          <div style={{ fontSize: '0.82rem', fontWeight: 700, color: '#ffffff' }}>
                            {milestone.title}
                          </div>
                          <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>
                            {milestone.focus}
                          </div>
                        </div>
                      </div>

                      <div style={{ textAlign: 'right' }}>
                        <span style={{
                          fontSize: '0.84rem',
                          fontWeight: 800,
                          color: milestone.passed ? '#34d399' : '#94a3b8'
                        }}>
                          {milestone.score}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Action Buttons */}
              <div style={{
                display: 'flex',
                flexDirection: 'column',
                gap: '8px',
                marginTop: '6px',
                paddingTop: '12px',
                borderTop: '1px solid rgba(255, 255, 255, 0.08)'
              }}>
                <button
                  onClick={() => handleStartLesson(selectedConcept)}
                  style={{
                    background: 'linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)',
                    border: 'none',
                    borderRadius: '12px',
                    color: '#ffffff',
                    padding: '12px 18px',
                    fontSize: '0.95rem',
                    fontWeight: 700,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px',
                    cursor: 'pointer',
                    boxShadow: '0 4px 14px rgba(37, 99, 235, 0.35)',
                    transition: 'all 0.15s ease',
                    minHeight: '44px'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-2px)'}
                  onMouseLeave={(e) => e.currentTarget.style.transform = 'none'}
                >
                  <Play size={18} fill="#ffffff" />
                  <span>Start Lesson with Socratic Tutor</span>
                </button>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                  <button
                    onClick={() => openDiagnostic(selectedConcept)}
                    style={{
                      background: 'rgba(168, 85, 247, 0.15)',
                      border: '1px solid rgba(168, 85, 247, 0.4)',
                      borderRadius: '10px',
                      color: '#c084fc',
                      padding: '10px 14px',
                      fontSize: '0.82rem',
                      fontWeight: 700,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      minHeight: '44px'
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(168, 85, 247, 0.25)'}
                    onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(168, 85, 247, 0.15)'}
                    title="Exempt yourself from beginner repetition by demonstrating boundary mastery"
                  >
                    <Award size={16} />
                    <span>Test Out / Diagnostic</span>
                  </button>

                  <button
                    onClick={() => handleLaunchLab(selectedConcept)}
                    style={{
                      background: 'rgba(56, 189, 248, 0.15)',
                      border: '1px solid rgba(56, 189, 248, 0.35)',
                      borderRadius: '10px',
                      color: '#38bdf8',
                      padding: '10px 14px',
                      fontSize: '0.82rem',
                      fontWeight: 700,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '6px',
                      cursor: 'pointer',
                      transition: 'all 0.15s ease',
                      minHeight: '44px'
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(56, 189, 248, 0.25)'}
                    onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(56, 189, 248, 0.15)'}
                  >
                    <FlaskConical size={16} />
                    <span>Launch Lab</span>
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div style={{ textAlign: 'center', padding: '3rem 1rem', color: '#94a3b8' }}>
              <Layers size={36} color="#64748b" style={{ margin: '0 auto 12px auto' }} />
              <p>Select any topic milestone or concept to inspect 5-stage cognitive progression & verified evidence.</p>
            </div>
          )}
        </div>
      </div>

      {/* ── EDIT BOOK METADATA MODAL ── */}
      {showEditModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          backdropFilter: 'blur(6px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          padding: '1rem'
        }}>
          <div style={{
            background: '#1e293b',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            borderRadius: '16px',
            width: '100%',
            maxWidth: '480px',
            padding: '1.75rem',
            boxShadow: '0 20px 40px rgba(0, 0, 0, 0.6)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Edit3 size={20} color="#38bdf8" />
                <h3 style={{ fontSize: '1.2rem', fontWeight: 800, color: '#ffffff', margin: 0 }}>
                  Edit Book Metadata
                </h3>
              </div>
              <button
                onClick={() => setShowEditModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: 4 }}
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSaveMetadata} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ fontSize: '0.82rem', fontWeight: 700, color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                  Book Title
                </label>
                <input
                  type="text"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  required
                  style={{
                    width: '100%',
                    background: '#0f172a',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '8px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: '0.82rem', fontWeight: 700, color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                  Subject
                </label>
                <input
                  type="text"
                  value={editSubject}
                  onChange={(e) => setEditSubject(e.target.value)}
                  required
                  style={{
                    width: '100%',
                    background: '#0f172a',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '8px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ fontSize: '0.82rem', fontWeight: 700, color: '#cbd5e1', display: 'block', marginBottom: '6px' }}>
                  Author / Directorate
                </label>
                <input
                  type="text"
                  value={editAuthor}
                  onChange={(e) => setEditAuthor(e.target.value)}
                  style={{
                    width: '100%',
                    background: '#0f172a',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '8px',
                    padding: '10px 12px',
                    color: '#ffffff',
                    fontSize: '0.9rem',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '8px' }}>
                <button
                  type="button"
                  onClick={() => setShowEditModal(false)}
                  style={{
                    background: 'none',
                    border: '1px solid rgba(255, 255, 255, 0.2)',
                    borderRadius: '8px',
                    color: '#cbd5e1',
                    padding: '8px 16px',
                    cursor: 'pointer',
                    fontWeight: 600
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingMeta}
                  style={{
                    background: '#38bdf8',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#0f172a',
                    padding: '8px 18px',
                    cursor: 'pointer',
                    fontWeight: 700,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  {savingMeta ? <Loader2 size={16} className="animate-spin" /> : <Check size={16} />}
                  <span>Save Changes</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ── DIAGNOSTIC BOUNDARY-LEVEL ASSESSMENT MODAL ── */}
      {showDiagnosticModal && selectedConcept && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0, 0, 0, 0.8)',
          backdropFilter: 'blur(8px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          padding: '1rem'
        }}>
          <div style={{
            background: '#1e293b',
            border: '1px solid rgba(168, 85, 247, 0.4)',
            borderRadius: '18px',
            width: '100%',
            maxWidth: '560px',
            maxHeight: '90vh',
            overflowY: 'auto',
            padding: '1.75rem',
            boxShadow: '0 24px 48px rgba(0, 0, 0, 0.7)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Award size={20} color="#c084fc" />
                  <h3 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#ffffff', margin: 0 }}>
                    Boundary-Level Diagnostic
                  </h3>
                </div>
                <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                  Testing: {selectedConcept.label} ({selectedConcept.concept_id})
                </span>
              </div>
              <button
                onClick={() => setShowDiagnosticModal(false)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: 4 }}
              >
                <X size={20} />
              </button>
            </div>

            {diagnosticResult ? (
              <div style={{
                textAlign: 'center',
                padding: '1.5rem 0',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                gap: '12px'
              }}>
                <div style={{
                  width: '64px',
                  height: '64px',
                  borderRadius: '50%',
                  background: diagnosticResult.passed ? 'rgba(16, 185, 129, 0.2)' : 'rgba(239, 68, 68, 0.2)',
                  border: `2px solid ${diagnosticResult.passed ? '#10b981' : '#ef4444'}`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '2rem'
                }}>
                  {diagnosticResult.passed ? '🎉' : '📖'}
                </div>
                <h4 style={{ fontSize: '1.3rem', fontWeight: 800, color: '#ffffff', margin: 0 }}>
                  {diagnosticResult.passed ? 'Exemption Granted!' : 'Diagnostic Completed'}
                </h4>
                <p style={{ fontSize: '0.92rem', color: '#cbd5e1', margin: 0, maxWidth: '420px', lineHeight: 1.5 }}>
                  {diagnosticResult.message}
                </p>
                <div style={{
                  background: 'rgba(0, 0, 0, 0.3)',
                  padding: '8px 16px',
                  borderRadius: '10px',
                  fontSize: '0.9rem',
                  fontWeight: 700,
                  color: diagnosticResult.passed ? '#34d399' : '#f87171'
                }}>
                  Score: {diagnosticResult.score_pct}% • New Status: {diagnosticResult.new_status}
                </div>
                <button
                  onClick={() => setShowDiagnosticModal(false)}
                  style={{
                    marginTop: '12px',
                    background: '#38bdf8',
                    border: 'none',
                    borderRadius: '8px',
                    color: '#0f172a',
                    padding: '10px 24px',
                    fontSize: '0.9rem',
                    fontWeight: 700,
                    cursor: 'pointer'
                  }}
                >
                  Return to Timeline
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                <p style={{ fontSize: '0.86rem', color: '#cbd5e1', margin: 0 }}>
                  Demonstrate qualitative & analytical mastery to bypass beginner repetition for this concept:
                </p>

                {diagnosticQuestions.map((q, idx) => (
                  <div key={q.id} style={{
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid rgba(255, 255, 255, 0.08)',
                    borderRadius: '12px',
                    padding: '1rem'
                  }}>
                    <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#38bdf8' }}>
                      Question {idx + 1} of {diagnosticQuestions.length}
                    </span>
                    <h5 style={{ fontSize: '0.92rem', fontWeight: 700, color: '#ffffff', margin: '4px 0 10px 0' }}>
                      {q.prompt}
                    </h5>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {q.options.map((opt, oIdx) => {
                        const isChosen = diagnosticAnswers[q.id] === oIdx;
                        return (
                          <div
                            key={oIdx}
                            onClick={() => handleSelectAnswer(q.id, oIdx)}
                            style={{
                              background: isChosen ? 'rgba(56, 189, 248, 0.15)' : 'rgba(255, 255, 255, 0.02)',
                              border: isChosen ? '1px solid #38bdf8' : '1px solid rgba(255, 255, 255, 0.06)',
                              borderRadius: '8px',
                              padding: '8px 12px',
                              cursor: 'pointer',
                              fontSize: '0.84rem',
                              color: isChosen ? '#ffffff' : '#cbd5e1',
                              transition: 'all 0.15s ease'
                            }}
                          >
                            {opt.text}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}

                <button
                  onClick={handleSubmitDiagnostic}
                  disabled={diagnosticSubmitting || Object.keys(diagnosticAnswers).length < diagnosticQuestions.length}
                  style={{
                    background: Object.keys(diagnosticAnswers).length === diagnosticQuestions.length
                      ? 'linear-gradient(135deg, #a855f7 0%, #9333ea 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: 'none',
                    borderRadius: '10px',
                    color: '#ffffff',
                    padding: '12px',
                    fontSize: '0.95rem',
                    fontWeight: 700,
                    cursor: Object.keys(diagnosticAnswers).length === diagnosticQuestions.length ? 'pointer' : 'not-allowed',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: '8px'
                  }}
                >
                  {diagnosticSubmitting ? <Loader2 size={18} className="animate-spin" /> : <ShieldCheck size={18} />}
                  <span>Submit Diagnostic Assessment</span>
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
