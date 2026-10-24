import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowLeft, BookOpen, Sparkles, ChevronRight, Layers, GraduationCap, CheckCircle2, Loader2 } from 'lucide-react';
import { CURRICULUM_BOOKS } from '../data/curriculumData';
import { useTopic } from '../context/TopicContext';

export default function BookTopicListPage() {
  const { bookId } = useParams();
  const navigate = useNavigate();
  const { switchTopic, activeContext } = useTopic();

  const [dynamicBook, setDynamicBook] = useState(null);
  const [loading, setLoading] = useState(true);

  // Fetch book and topic hierarchy from authoritative backend API
  useEffect(() => {
    let isMounted = true;
    const fetchBookData = async () => {
      try {
        setLoading(true);
        const res = await axios.get(`/api/books/${bookId}/topics`);
        if (isMounted && res.data?.title) {
          const b = res.data;
          const mappedTopics = (b.topics || []).map((t, idx) => ({
            id: t.topic_id,
            num: idx + 1,
            title: t.topic_label,
            desc: (t.concepts && t.concepts.length > 0)
              ? `Concepts: ${t.concepts.map(c => c.label).join(' • ')}`
              : (t.chapter || 'Curricular Unit'),
            defaultConcept: (t.concepts && t.concepts[0]?.concept_id) || 'QUAD_01',
            concepts: t.concepts || []
          }));

          setDynamicBook({
            id: String(b.book_id),
            title: b.title,
            subject: b.subject,
            is_uploaded: b.is_uploaded,
            topics: mappedTopics,
            totalChapters: mappedTopics.length
          });
        }
      } catch (err) {
        console.warn(`Could not load /api/books/${bookId}/topics, falling back to static metadata:`, err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchBookData();
    return () => { isMounted = false; };
  }, [bookId]);

  // Static curriculum fallback if API fails
  const staticBook = CURRICULUM_BOOKS.find(b => 
    b.id.toLowerCase() === (bookId || '').toLowerCase() ||
    b.subject.toLowerCase() === (bookId || '').toLowerCase()
  ) || CURRICULUM_BOOKS[0];

  const currentBook = dynamicBook || staticBook;

  const getVisuals = (b) => {
    const subj = (b.subject || '').toLowerCase();
    const title = (b.title || '').toLowerCase();

    if (subj.includes('math') || title.includes('math') || title.includes('quadrilaterals')) {
      return {
        icon: '📐',
        coverColor: 'linear-gradient(135deg, #065f46 0%, #059669 100%)',
        grade: 'NCERT Class 10',
        description: 'Algebra, geometry proofs, theorems, coordinate geometry, and numerical problem solving.'
      };
    }
    if (subj.includes('hist') || subj.includes('social') || title.includes('revolution') || title.includes('history')) {
      return {
        icon: '🏛️',
        coverColor: 'linear-gradient(135deg, #7c2d12 0%, #ea580c 100%)',
        grade: 'NCERT Class 10',
        description: 'World & Indian History, revolutionary movements, democratic governance, and social developments.'
      };
    }
    if (subj.includes('eng') || title.includes('english')) {
      return {
        icon: '📖',
        coverColor: 'linear-gradient(135deg, #701a75 0%, #a855f7 100%)',
        grade: 'NCERT Class 10',
        description: 'Literature, critical reading, character motivation, and expressive writing.'
      };
    }
    if (b.is_uploaded) {
      return {
        icon: '📑',
        coverColor: 'linear-gradient(135deg, #312e81 0%, #4f46e5 100%)',
        grade: 'Uploaded Document',
        description: 'User-provided textbook or syllabus document ingested with automated concept extraction.'
      };
    }
    return {
      icon: b.icon || '🔬',
      coverColor: b.coverColor || 'linear-gradient(135deg, #1e3a8a 0%, #0284c7 100%)',
      grade: b.grade || 'NCERT Class 10',
      description: b.description || 'Natural sciences, foundational physical principles, and laboratory experiments.'
    };
  };

  const visuals = getVisuals(currentBook);

  const handleSelectTopic = (topic) => {
    switchTopic({
      bookId: currentBook.id,
      topicId: topic.id,
      topicLabel: topic.title,
      subject: currentBook.subject,
      defaultConcept: topic.defaultConcept
    });

    // Enter the Adaptive Learning World
    navigate(`/learn/${topic.defaultConcept}`);
  };

  return (
    <div style={{
      maxWidth: '1040px',
      margin: '0 auto',
      padding: '2.5rem 1.5rem 5rem 1.5rem',
      display: 'flex',
      flexDirection: 'column',
      gap: '2rem'
    }}>
      {/* Back Navigation Bar */}
      <div>
        <button
          onClick={() => navigate('/')}
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            background: 'none',
            border: 'none',
            color: 'var(--ob-text-secondary, #94a3b8)',
            cursor: 'pointer',
            fontSize: '0.9rem',
            fontWeight: 600,
            padding: 0,
            marginBottom: '1rem',
            transition: 'color 0.15s ease'
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#38bdf8'}
          onMouseLeave={(e) => e.currentTarget.style.color = 'var(--ob-text-secondary, #94a3b8)'}
        >
          <ArrowLeft size={18} />
          <span>Back to Book Library</span>
        </button>

        {/* Book Header Hero */}
        <div style={{
          background: visuals.coverColor,
          borderRadius: '20px',
          padding: '2rem 2.25rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '1.5rem',
          boxShadow: '0 12px 32px rgba(0,0,0,0.35)',
          color: '#ffffff'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '18px' }}>
            <div style={{
              width: '64px',
              height: '64px',
              borderRadius: '16px',
              background: 'rgba(255,255,255,0.18)',
              backdropFilter: 'blur(8px)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '2rem',
              flexShrink: 0
            }}>
              {visuals.icon}
            </div>
            <div>
              <span style={{
                display: 'inline-block',
                padding: '3px 10px',
                borderRadius: '12px',
                background: 'rgba(255,255,255,0.2)',
                fontSize: '0.75rem',
                fontWeight: 800,
                textTransform: 'uppercase',
                letterSpacing: '0.8px',
                marginBottom: '4px'
              }}>
                {visuals.grade}
              </span>
              <h1 style={{ fontSize: '1.85rem', fontWeight: 800, margin: 0 }}>
                {currentBook.title}
              </h1>
              <p style={{ fontSize: '0.92rem', color: 'rgba(255,255,255,0.85)', margin: '4px 0 0 0' }}>
                {visuals.description}
              </p>
            </div>
          </div>

          <div style={{
            background: 'rgba(0,0,0,0.25)',
            borderRadius: '14px',
            padding: '10px 18px',
            textAlign: 'center'
          }}>
            <div style={{ fontSize: '1.4rem', fontWeight: 800 }}>{currentBook.topics?.length || 0}</div>
            <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: 'rgba(255,255,255,0.7)', fontWeight: 700 }}>
              Curriculum Topics
            </div>
          </div>
        </div>
      </div>

      {/* Topic List */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: '#ffffff', margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Layers size={20} color="var(--ob-accent-primary, #4C7DFF)" />
            <span>Select a Topic to Enter the Learning World</span>
          </h2>
          <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
            Selecting establishes your single active learning context
          </span>
        </div>

        {loading ? (
          <div style={{
            padding: '3rem',
            textAlign: 'center',
            color: 'var(--ob-text-muted, #8B96AB)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '10px'
          }}>
            <Loader2 size={24} className="animate-spin" />
            <span>Loading chapters and concepts...</span>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {currentBook.topics?.map(topic => {
              const isActive = activeContext.topicId === topic.id;
              return (
                <div
                  key={topic.id}
                  onClick={() => handleSelectTopic(topic)}
                  style={{
                    background: isActive ? 'rgba(76, 125, 255, 0.12)' : 'var(--ob-bg-card, #131A28)',
                    border: isActive ? '1px solid rgba(76, 125, 255, 0.45)' : '1px solid var(--ob-border-subtle, rgba(255,255,255,0.08))',
                    borderRadius: '14px',
                    padding: '1.15rem 1.4rem',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    cursor: 'pointer',
                    transition: 'all 0.18s ease'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'rgba(76, 125, 255, 0.14)';
                    e.currentTarget.style.borderColor = 'rgba(76, 125, 255, 0.4)';
                    e.currentTarget.style.transform = 'translateX(4px)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = isActive ? 'rgba(76, 125, 255, 0.12)' : 'var(--ob-bg-card, #131A28)';
                    e.currentTarget.style.borderColor = isActive ? 'rgba(76, 125, 255, 0.45)' : 'var(--ob-border-subtle, rgba(255,255,255,0.08))';
                    e.currentTarget.style.transform = 'none';
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                    <div style={{
                      width: '38px',
                      height: '38px',
                      borderRadius: '10px',
                      background: 'rgba(255,255,255,0.05)',
                      border: '1px solid rgba(255,255,255,0.1)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: '0.85rem',
                      fontWeight: 800,
                      color: '#38bdf8'
                    }}>
                      {String(topic.num).padStart(2, '0')}
                    </div>
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontSize: '1.05rem', fontWeight: 700, color: '#ffffff' }}>
                          {topic.title}
                        </span>
                        {isActive && (
                          <span style={{
                            fontSize: '0.68rem',
                            background: '#10b981',
                            color: '#ffffff',
                            padding: '1px 7px',
                            borderRadius: '10px',
                            fontWeight: 700
                          }}>
                            ACTIVE
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: '0.84rem', color: '#94a3b8', marginTop: '2px' }}>
                        {topic.desc}
                      </div>
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <span style={{
                      fontSize: '0.78rem',
                      color: '#38bdf8',
                      fontWeight: 600,
                      display: 'flex',
                      alignItems: 'center',
                      gap: '4px'
                    }}>
                      Enter World <ChevronRight size={16} />
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}