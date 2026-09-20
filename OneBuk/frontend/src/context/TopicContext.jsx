import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { brambleAudio } from '../features/desktop_pet/BrambleAudio';

export const TopicContext = createContext(null);

export const TOPIC_PRESETS = [
  { id: 'Electric Circuits', label: '⚡ Electric Circuits', subject: 'Physics', icon: '⚡', color: '#4C7DFF', defaultConcept: 'EC_05' },
  { id: 'Optics', label: '🔭 Optics', subject: 'Physics', icon: '🔭', color: '#38BDF8', defaultConcept: 'OPT_01' },
  { id: 'Chemical Reactions & Equations', label: '🧪 Chemical Reactions', subject: 'Chemistry', icon: '🧪', color: '#34D399', defaultConcept: 'CHEM_01' },
  { id: 'Magnetic Effects of Electric Current', label: '🧲 Magnetism', subject: 'Physics', icon: '🧲', color: '#F59E0B', defaultConcept: 'MAG_01' },
  { id: 'Fundamental Physics', label: '⚛️ Fundamental Physics', subject: 'Physics', icon: '⚛️', color: '#A855F7', defaultConcept: 'PHYS_01' }
];

export function TopicProvider({ children }) {
  const [primedTopic, setPrimedTopic] = useState(() => {
    return localStorage.getItem('onebuk_primed_topic') || 'Electric Circuits';
  });

  const [activeConceptId, setActiveConceptId] = useState(() => {
    return localStorage.getItem('onebuk_primed_concept') || 'EC_05';
  });

  const [availableTopics, setAvailableTopics] = useState(TOPIC_PRESETS);
  const [topicMetadata, setTopicMetadata] = useState(null);
  const [isPriming, setIsPriming] = useState(false);

  // Fetch all dynamically built chapters from backend
  const refreshTopics = useCallback(async () => {
    try {
      const res = await axios.get('/api/brain_map_data?topic=all');
      if (res.data?.available_chapters) {
        const mapped = res.data.available_chapters.map(ch => {
          const matchedPreset = TOPIC_PRESETS.find(p => p.id.toLowerCase() === ch.toLowerCase());
          if (matchedPreset) return matchedPreset;
          return {
            id: ch,
            label: `📚 ${ch}`,
            subject: 'Curriculum',
            icon: '📚',
            color: '#6366F1',
            defaultConcept: 'EC_05'
          };
        });
        setAvailableTopics(mapped);
      }
    } catch (e) {
      console.warn('Could not refresh available chapters:', e);
    }
  }, []);

  // Synchronize primed topic and learner progress from persistent backend database on mount
  useEffect(() => {
    refreshTopics();

    const syncBackendState = async () => {
      try {
        const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
        const res = await axios.get(`/api/topic/current?student_id=${studentId}`);
        if (res.data?.primed_topic) {
          const backendTopic = res.data.primed_topic;
          setPrimedTopic(backendTopic);
          localStorage.setItem('onebuk_primed_topic', backendTopic);

          const stateRes = await axios.get(`/api/learner/state/${studentId}/${encodeURIComponent(backendTopic)}`).catch(() => null);
          if (stateRes?.data?.last_active_concept) {
            setActiveConceptId(stateRes.data.last_active_concept);
            localStorage.setItem('onebuk_primed_concept', stateRes.data.last_active_concept);
          }
        }
      } catch (err) {
        console.warn('Backend state restore warning:', err);
      }
    };

    syncBackendState();
  }, [refreshTopics]);

  // Persist learner mastery increments and study time to backend
  const recordProgress = useCallback(async ({ conceptId, masteryDelta = 0.05, timeSpentDelta = 30 } = {}) => {
    try {
      const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
      await axios.post('/api/learner/progress', {
        student_id: studentId,
        topic_id: primedTopic,
        concept_id: conceptId || activeConceptId,
        mastery_delta: masteryDelta,
        time_spent_delta: timeSpentDelta
      });
    } catch (e) {
      console.warn('Could not persist learner progress:', e);
    }
  }, [primedTopic, activeConceptId]);

  // Prime a new topic and broadcast to the entire OS
  const primeTopic = useCallback(async (topicId, conceptIdOverride = null) => {
    setIsPriming(true);
    const targetPreset = availableTopics.find(t => t.id.toLowerCase() === topicId.toLowerCase()) || {
      id: topicId,
      label: `⚡ ${topicId}`,
      defaultConcept: conceptIdOverride || 'EC_05'
    };

    const conceptId = conceptIdOverride || targetPreset.defaultConcept || 'EC_05';

    setPrimedTopic(targetPreset.id);
    setActiveConceptId(conceptId);
    localStorage.setItem('onebuk_primed_topic', targetPreset.id);
    localStorage.setItem('onebuk_primed_concept', conceptId);

    // Play fanfare audio celebration
    try {
      if (brambleAudio && typeof brambleAudio.celebrateFanfare === 'function') {
        brambleAudio.celebrateFanfare();
      }
    } catch (_) {}

    // Dispatch global CustomEvent for desktop pet and 3D overlays
    window.dispatchEvent(new CustomEvent('onebuk:topic:primed', {
      detail: {
        topic: targetPreset.id,
        conceptId: conceptId
      }
    }));

    // Notify FastAPI backend
    try {
      const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
      const res = await axios.post('/api/topic/prime', {
        topic: targetPreset.id,
        student_id: studentId
      });
      if (res.data) {
        setTopicMetadata(res.data);
      }
    } catch (e) {
      console.warn('Backend topic/prime sync warning:', e);
    } finally {
      setIsPriming(false);
    }
  }, [availableTopics]);

  return (
    <TopicContext.Provider value={{
      primedTopic,
      activeConceptId,
      availableTopics,
      topicMetadata,
      isPriming,
      primeTopic,
      refreshTopics,
      recordProgress
    }}>
      {children}
    </TopicContext.Provider>
  );
}

export function useTopic() {
  const context = useContext(TopicContext);
  if (!context) {
    return {
      primedTopic: 'Electric Circuits',
      activeConceptId: 'EC_05',
      availableTopics: TOPIC_PRESETS,
      topicMetadata: null,
      isPriming: false,
      primeTopic: () => {},
      refreshTopics: () => {},
      recordProgress: () => {}
    };
  }
  return context;
}
