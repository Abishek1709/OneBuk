import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Globe, Volume2, ArrowLeft, Languages, Book, Sparkles, Check, ArrowRight } from 'lucide-react';

export default function TranslatorApp() {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [languages, setLanguages] = useState([]);
  const [selectedLang, setSelectedLang] = useState('hi');
  const [glossary, setGlossary] = useState(null);
  const [inputPhrase, setInputPhrase] = useState('');
  const [translatedResult, setTranslatedResult] = useState('');
  const [loading, setLoading] = useState(true);
  const [translating, setTranslating] = useState(false);

  useEffect(() => {
    // Load supported languages and initial glossary
    axios.get('/api/translate/languages').then(res => {
      if (res.data?.languages) setLanguages(res.data.languages);
    }).catch(e => console.warn('Languages fetch error:', e));

    fetchGlossary(selectedLang);
  }, [selectedLang]);

  const fetchGlossary = async (langCode) => {
    setLoading(true);
    try {
      const targetCid = activeContext?.activeConceptId || activeContext?.lessonId || 'EC_01';
      const res = await axios.get(`/api/translate/glossary/${targetCid}?lang=${langCode}`);
      if (res.data?.status === 'success') {
        setGlossary(res.data);
      }
    } catch (e) {
      console.warn('Glossary fetch error:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleTranslateText = async () => {
    if (!inputPhrase.trim()) return;
    setTranslating(true);
    try {
      const res = await axios.post('/api/translate/text', {
        text: inputPhrase.trim(),
        target_lang: selectedLang
      });
      if (res.data?.translated) {
        setTranslatedResult(res.data.translated);
      }
    } catch (e) {
      console.error('Translate error:', e);
    } finally {
      setTranslating(false);
    }
  };

  const speakText = (text, lang) => {
    if (!window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang === 'hi' ? 'hi-IN' : lang === 'es' ? 'es-ES' : lang === 'fr' ? 'fr-FR' : 'en-US';
    window.speechSynthesis.speak(utterance);
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 0%, #0c4a6e 0%, #090d16 100%)',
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

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
            <Globe size={16} />
            IndicTrans2 & Multilingual Bridge
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Multilingual Translator 🌐
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '600px', margin: '0 auto' }}>
            Bridges the gap between textbook English and native languages. Understand complex circuit laws through culturally grounded analogies and phonetic pronunciation.
          </p>
        </div>

        {/* Language Switcher Bar */}
        <div style={{ display: 'flex', gap: '8px', justifyContent: 'center', flexWrap: 'wrap', marginBottom: '2.5rem' }}>
          {languages.map(l => (
            <button
              key={l.code}
              onClick={() => setSelectedLang(l.code)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 16px',
                borderRadius: '20px',
                border: selectedLang === l.code ? '1px solid #38bdf8' : '1px solid rgba(255,255,255,0.08)',
                background: selectedLang === l.code ? 'rgba(56, 189, 248, 0.2)' : 'rgba(255,255,255,0.03)',
                color: selectedLang === l.code ? '#38bdf8' : '#94a3b8',
                fontWeight: 700,
                fontSize: '0.85rem',
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              <span>{l.flag}</span>
              <span>{l.native}</span>
              <span style={{ fontSize: '0.75rem', opacity: 0.8 }}>({l.name})</span>
            </button>
          ))}
        </div>

        {/* Side-by-Side Bilingual Concept Card */}
        {glossary && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255,255,255,0.1)',
            borderRadius: '24px',
            padding: '2rem',
            marginBottom: '2rem',
            boxShadow: '0 15px 35px rgba(0,0,0,0.4)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', borderBottom: '1px solid rgba(255,255,255,0.08)', paddingBottom: '1rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Book size={20} color="#38bdf8" />
                <h3 style={{ fontSize: '1.25rem', fontWeight: 800, margin: 0, color: '#f8fafc' }}>
                  Bilingual Concept Dictionary: {glossary.concept_id}
                </h3>
              </div>
              <button
                onClick={() => speakText(glossary.translated_content?.term, selectedLang)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  background: 'rgba(56, 189, 248, 0.15)',
                  border: '1px solid rgba(56, 189, 248, 0.3)',
                  color: '#38bdf8',
                  padding: '6px 14px',
                  borderRadius: '12px',
                  cursor: 'pointer',
                  fontSize: '0.8rem',
                  fontWeight: 700
                }}
              >
                <Volume2 size={15} />
                Pronounce Native Term
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
              {/* English Side */}
              <div style={{ background: 'rgba(255,255,255,0.02)', padding: '1.4rem', borderRadius: '16px', border: '1px solid rgba(255,255,255,0.05)' }}>
                <span style={{ fontSize: '0.72rem', color: '#94a3b8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                  STANDARD ENGLISH SYLLABUS
                </span>
                <h4 style={{ fontSize: '1.2rem', fontWeight: 800, color: '#f8fafc', margin: '6px 0 10px 0' }}>
                  {glossary.english_term}
                </h4>
                <p style={{ fontSize: '0.9rem', lineHeight: '1.6', color: '#cbd5e1', margin: 0 }}>
                  {glossary.english_def}
                </p>
              </div>

              {/* Native Language Side */}
              <div style={{ background: 'rgba(56, 189, 248, 0.05)', padding: '1.4rem', borderRadius: '16px', border: '1px solid rgba(56, 189, 248, 0.2)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.72rem', color: '#38bdf8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                    LOCAL VERNACULAR EXPLANATION
                  </span>
                  <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                    Phonetic: <em>{glossary.translated_content?.phonetic}</em>
                  </span>
                </div>
                <h4 style={{ fontSize: '1.3rem', fontWeight: 800, color: '#38bdf8', margin: '6px 0 10px 0' }}>
                  {glossary.translated_content?.term}
                </h4>
                <p style={{ fontSize: '0.95rem', lineHeight: '1.6', color: '#e2e8f0', margin: '0 0 12px 0' }}>
                  {glossary.translated_content?.definition}
                </p>
                {glossary.translated_content?.analogy && (
                  <div style={{ background: 'rgba(0,0,0,0.3)', padding: '10px 12px', borderRadius: '10px', fontSize: '0.82rem', color: '#fbcfe8', borderLeft: '3px solid #ec4899' }}>
                    💡 <strong>Intuitive Analogy:</strong> {glossary.translated_content.analogy}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Live Translation Tool */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.8)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255,255,255,0.08)',
          borderRadius: '24px',
          padding: '1.8rem'
        }}>
          <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: '0 0 1rem 0', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Languages size={18} color="#38bdf8" />
            Instant Academic Translation Scratchpad
          </h3>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '1.2rem' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>English Physics Text</label>
              <textarea
                rows={3}
                placeholder="Enter any sentence from your physics textbook (e.g. Electric power is the rate of electrical energy transfer)..."
                value={inputPhrase}
                onChange={(e) => setInputPhrase(e.target.value)}
                style={{
                  width: '100%',
                  background: 'rgba(255,255,255,0.05)',
                  border: '1px solid rgba(255,255,255,0.12)',
                  borderRadius: '12px',
                  padding: '12px',
                  color: '#ffffff',
                  fontSize: '0.9rem',
                  outline: 'none',
                  resize: 'none',
                  boxSizing: 'border-box'
                }}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '6px' }}>Translated Output</label>
              <div style={{
                height: '92px',
                background: 'rgba(0,0,0,0.3)',
                border: '1px solid rgba(255,255,255,0.08)',
                borderRadius: '12px',
                padding: '12px',
                color: translatedResult ? '#f8fafc' : '#64748b',
                fontSize: '0.9rem',
                lineHeight: 1.5,
                overflowY: 'auto'
              }}>
                {translating ? 'Translating via offline engine...' : translatedResult || 'Translation will appear here.'}
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
            <button
              onClick={handleTranslateText}
              disabled={translating || !inputPhrase.trim()}
              style={{
                background: 'linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%)',
                border: 'none',
                color: '#ffffff',
                padding: '10px 22px',
                borderRadius: '12px',
                fontWeight: 700,
                fontSize: '0.85rem',
                cursor: translating || !inputPhrase.trim() ? 'not-allowed' : 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
            >
              Translate
              <ArrowRight size={16} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
