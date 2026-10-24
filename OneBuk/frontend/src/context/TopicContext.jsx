import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { brambleAudio } from '../features/desktop_pet/BrambleAudio';
import { CURRICULUM_BOOKS } from '../data/curriculumData';

export const TopicContext = createContext(null);

export function TopicProvider({ children }) {
  // 1. Initial State from localStorage
  const [activeContext, setActiveContext] = useState(() => {
    try {
      const saved = localStorage.getItem('onebuk_active_learning_context');
      if (saved) return JSON.parse(saved);
    } catch (_) {}
    return {
      studentId: 1,
      bookId: 'science',
      topicId: 'ncert_physics_class10_electricity',
      topicLabel: 'Electric Circuits',
      subject: 'Physics',
      lessonId: 'EC_05',
      activeConceptId: 'EC_05',
      conversationId: `sess_electricity_${Date.now()}`,
      currentTaskId: null,
      currentActivityId: null
    };
  });

  const [isPriming, setIsPriming] = useState(false);
  const [topicNeeds, setTopicNeeds] = useState(null);

  // Synchronize with backend on initial load
  useEffect(() => {
    const syncBackendContext = async () => {
      try {
        const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
        const res = await axios.get(`/api/topic/active?student_id=${studentId}`);
        if (res.data?.topic_id) {
          const b = res.data;
          const updated = {
            studentId: b.student_id,
            bookId: b.book_id,
            topicId: b.topic_id,
            topicLabel: b.topic_label,
            subject: b.subject,
            lessonId: b.lesson_id,
            activeConceptId: b.current_concept_id,
            conversationId: b.conversation_id,
            currentTaskId: b.current_task_id,
            currentActivityId: b.current_activity_id
          };
          setActiveContext(updated);
          localStorage.setItem('onebuk_active_learning_context', JSON.stringify(updated));
          localStorage.setItem('onebuk_primed_topic', b.topic_label);
          localStorage.setItem('onebuk_primed_concept', b.current_concept_id);
        }
      } catch (err) {
        console.warn('Active context backend restore warning:', err);
      }
    };

    syncBackendContext();
  }, []);

  // Atomic Context Switcher
  const switchTopic = useCallback(async ({
    bookId = 'science',
    topicId,
    topicLabel,
    subject = 'Physics',
    defaultConcept = 'EC_05',
    knowledgePackId = null
  }) => {
    setIsPriming(true);
    const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
    const conversationId = `sess_${topicId}_${Date.now()}`;

    const newContext = {
      studentId,
      bookId,
      topicId,
      topicLabel: topicLabel || topicId,
      subject,
      lessonId: defaultConcept,
      activeConceptId: defaultConcept,
      conversationId,
      currentTaskId: null,
      currentActivityId: null
    };

    // 1. Update State & localStorage
    setActiveContext(newContext);
    localStorage.setItem('onebuk_active_learning_context', JSON.stringify(newContext));
    localStorage.setItem('onebuk_primed_topic', newContext.topicLabel);
    localStorage.setItem('onebuk_primed_concept', defaultConcept);

    // 2. Play Audio Fanfare
    try {
      if (brambleAudio && typeof brambleAudio.play === 'function') {
        brambleAudio.play('celebrate');
      }
    } catch (_) {}

    // 3. Dispatch Global Custom Events
    window.dispatchEvent(new CustomEvent('onebuk:context:changed', { detail: newContext }));
    window.dispatchEvent(new CustomEvent('onebuk:topic:primed', {
      detail: { topic: newContext.topicLabel, conceptId: defaultConcept }
    }));

    // 4. Notify Backend
    try {
      await axios.post('/api/topic/active', {
        student_id: studentId,
        book_id: bookId,
        topic_id: topicId,
        topic_label: newContext.topicLabel,
        subject,
        default_concept: defaultConcept,
        knowledge_pack_id: knowledgePackId
      });

      // Refresh topic needs
      const needsRes = await axios.get(`/api/village/topic_needs?topic_id=${encodeURIComponent(topicId)}`);
      setTopicNeeds(needsRes.data);
    } catch (e) {
      console.warn('Error syncing topic switch to backend:', e);
    } finally {
      setIsPriming(false);
    }
  }, []);

  // Legacy backwards-compatible primeTopic
  const primeTopic = useCallback((topicIdentifier, conceptOverride = null) => {
    // Find matching topic in CURRICULUM_BOOKS
    let foundBook = CURRICULUM_BOOKS[0];
    let foundTopic = null;

    for (const book of CURRICULUM_BOOKS) {
      const match = book.topics?.find(t => 
        t.id.toLowerCase() === topicIdentifier.toLowerCase() ||
        t.title.toLowerCase().includes(topicIdentifier.toLowerCase())
      );
      if (match) {
        foundBook = book;
        foundTopic = match;
        break;
      }
    }

    if (foundTopic) {
      switchTopic({
        bookId: foundBook.id,
        topicId: foundTopic.id,
        topicLabel: foundTopic.title,
        subject: foundBook.subject,
        defaultConcept: conceptOverride || foundTopic.defaultConcept
      });
    } else {
      switchTopic({
        bookId: 'science',
        topicId: topicIdentifier,
        topicLabel: topicIdentifier,
        subject: 'Science',
        defaultConcept: conceptOverride || 'EC_05'
      });
    }
  }, [switchTopic]);

  // Record student progress
  const recordProgress = useCallback(async ({ conceptId, masteryDelta = 0.05, timeSpentDelta = 30 } = {}) => {
    try {
      const studentId = parseInt(localStorage.getItem('student_id') || '1', 10);
      await axios.post('/api/learner/progress', {
        student_id: studentId,
        topic_id: activeContext.topicId,
        concept_id: conceptId || activeContext.activeConceptId,
        mastery_delta: masteryDelta,
        time_spent_delta: timeSpentDelta
      });
    } catch (e) {
      console.warn('Could not persist learner progress:', e);
    }
  }, [activeContext]);

  return (
    <TopicContext.Provider value={{
      activeContext,
      primedTopic: activeContext.topicLabel,
      activeTopicId: activeContext.topicId,
      activeConceptId: activeContext.activeConceptId,
      bookId: activeContext.bookId,
      subject: activeContext.subject,
      lessonId: activeContext.lessonId,
      isPriming,
      topicNeeds,
      switchTopic,
      primeTopic,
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
      activeContext: {
        studentId: 1,
        bookId: 'science',
        topicId: 'ncert_physics_class10_electricity',
        topicLabel: 'Electric Circuits',
        subject: 'Physics',
        lessonId: 'EC_05',
        activeConceptId: 'EC_05'
      },
      primedTopic: 'Electric Circuits',
      activeTopicId: 'ncert_physics_class10_electricity',
      activeConceptId: 'EC_05',
      bookId: 'science',
      subject: 'Physics',
      lessonId: 'EC_05',
      isPriming: false,
      topicNeeds: null,
      switchTopic: () => {},
      primeTopic: () => {},
      recordProgress: () => {}
    };
  }
  return context;
}