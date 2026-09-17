import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

const SuggestionPills = ({ studentId = '1', currentConceptId, onAction }) => {
  const navigate = useNavigate();
  const [suggestion, setSuggestion] = useState(null);
  const [dismissed, setDismissed] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let isMounted = true;

    const fetchSuggestions = async () => {
      if (dismissed) return;
      try {
        setLoading(true);
        const res = await axios.get(`/api/v1/suggestions/${studentId}`);
        if (!isMounted) return;

        const isSuppressed = res.data?.is_suppressed ?? res.data?.suppressed ?? false;
        const suggestions = res.data?.suggestions || [];

        if (!isSuppressed && suggestions.length > 0) {
          setSuggestion(suggestions[0]);
        } else {
          setSuggestion(null);
        }
      } catch (err) {
        console.debug('Suggestion fetch skipped:', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    };

    fetchSuggestions();
    const interval = setInterval(fetchSuggestions, 30000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [studentId, dismissed, currentConceptId]);

  if (dismissed || !suggestion) return null;

  const targetConcept = suggestion.target_concept_id || suggestion.target_concept || currentConceptId || 'EC_01';
  const sugType = suggestion.suggestion_type || suggestion.action_type || '';
  const sugText = suggestion.description || suggestion.text || suggestion.title;
  const sugTitle = suggestion.title || 'Governor Suggestion';

  const handleAction = () => {
    if (onAction) onAction(suggestion);

    if (sugType === 'EXPLORE_LAB' || sugType === 'CIRCUIT_LAB') {
      navigate(`/simulate/${targetConcept}`);
    } else if (sugType === 'DUE_REVIEW' || sugType === 'REVIEW_PREREQUISITE') {
      navigate(`/learn/${targetConcept}`);
    } else {
      navigate(`/learn/${targetConcept}`);
    }
  };

  const getActionLabel = () => {
    if (sugType === 'EXPLORE_LAB' || sugType === 'CIRCUIT_LAB') return '⚡ Launch Circuit Lab';
    if (sugType === 'DUE_REVIEW') return '⏰ Spaced Warmup';
    if (sugType === 'REVIEW_PREREQUISITE') return '📖 Review Prerequisite';
    if (sugType === 'UNLOCK_CONCEPT') return '🚀 Explore Concept';
    return 'Explore Suggestion';
  };

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        background: 'linear-gradient(135deg, rgba(147, 51, 234, 0.12) 0%, rgba(59, 130, 246, 0.12) 100%)',
        border: '1px solid rgba(168, 85, 247, 0.3)',
        borderRadius: '16px',
        padding: '0.85rem 1.25rem',
        margin: '0.75rem 0',
        backdropFilter: 'blur(12px)',
        boxShadow: '0 4px 20px rgba(147, 51, 234, 0.15)',
        animation: 'fadeIn 0.3s ease-out',
        position: 'relative',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem', flex: 1, minWidth: 0 }}>
        <div
          style={{
            width: '32px',
            height: '32px',
            borderRadius: '10px',
            background: 'rgba(168, 85, 247, 0.2)',
            border: '1px solid rgba(168, 85, 247, 0.4)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '1rem',
            flexShrink: 0,
          }}
        >
          💡
        </div>
        <div style={{ minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span
              style={{
                fontSize: '0.68rem',
                fontWeight: 800,
                textTransform: 'uppercase',
                letterSpacing: '1px',
                color: '#c084fc',
              }}
            >
              {sugTitle}
            </span>
            {targetConcept && (
              <span
                style={{
                  fontSize: '0.68rem',
                  padding: '2px 8px',
                  borderRadius: '10px',
                  background: 'rgba(255, 255, 255, 0.08)',
                  color: '#94a3b8',
                  fontWeight: 600,
                }}
              >
                {targetConcept}
              </span>
            )}
          </div>
          <div
            style={{
              fontSize: '0.85rem',
              color: '#e2e8f0',
              fontWeight: 500,
              marginTop: '2px',
              lineHeight: 1.4,
            }}
          >
            {sugText}
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginLeft: '1rem', flexShrink: 0 }}>
        <button
          onClick={handleAction}
          style={{
            padding: '6px 14px',
            borderRadius: '10px',
            background: 'linear-gradient(135deg, #9333ea 0%, #3b82f6 100%)',
            border: 'none',
            color: '#fff',
            fontSize: '0.8rem',
            fontWeight: 700,
            cursor: 'pointer',
            transition: 'all 0.2s ease',
            boxShadow: '0 2px 8px rgba(147, 51, 234, 0.3)',
          }}
          onMouseEnter={(e) => (e.currentTarget.style.transform = 'scale(1.03)')}
          onMouseLeave={(e) => (e.currentTarget.style.transform = 'scale(1)')}
        >
          {getActionLabel()}
        </button>

        <button
          onClick={() => setDismissed(true)}
          style={{
            background: 'transparent',
            border: 'none',
            color: '#64748b',
            cursor: 'pointer',
            padding: '4px 8px',
            fontSize: '0.85rem',
            borderRadius: '6px',
            transition: 'color 0.2s ease',
          }}
          title="Dismiss suggestion"
          onMouseEnter={(e) => (e.currentTarget.style.color = '#94a3b8')}
          onMouseLeave={(e) => (e.currentTarget.style.color = '#64748b')}
        >
          ✕
        </button>
      </div>
    </div>
  );
};

export default SuggestionPills;
