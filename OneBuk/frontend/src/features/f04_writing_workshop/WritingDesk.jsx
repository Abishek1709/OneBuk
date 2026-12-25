import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import api from '../../api/axios';
import { useTopic } from '../../context/TopicContext';
import './writing.css';

const WritingDesk = () => {
  const { conceptId } = useParams();
  const { activeContext } = useTopic();
  const activeConceptId = conceptId || activeContext?.activeConceptId || activeContext?.currentConceptId || activeContext?.lessonId || 'EC_01';
  const [modelAnswer, setModelAnswer] = useState(null);
  const [showModel, setShowModel] = useState(false);
  const [studentAnswer, setStudentAnswer] = useState('');
  const [grading, setGrading] = useState(null);
  const [loading, setLoading] = useState(false);
  const [gradingLoading, setGradingLoading] = useState(false);

  const conceptLabel = activeContext?.topicLabel || activeConceptId.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

  const fetchModelAnswer = async () => {
    setLoading(true);
    try {
      const res = await api.get(`/api/writing/model-answer/${activeConceptId}`);
      if (res.data.status === 'success') {
        setModelAnswer(res.data.data);
        setShowModel(true);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGrade = async () => {
    if (!studentAnswer.trim()) return;
    setGradingLoading(true);
    setGrading(null);
    try {
      const res = await api.post('/api/writing/grade', {
        concept_id: activeConceptId,
        student_answer: studentAnswer
      });
      if (res.data.status === 'success') {
        setGrading(res.data.data);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setGradingLoading(false);
    }
  };

  const totalPct = grading ? Math.round((grading.total / grading.max_total) * 100) : 0;

  return (
    <div className="writing-desk">
      <header className="writing-header">
        <h1>Writing Workshop</h1>
        <p>Practice writing structured exam answers for: <strong>{conceptLabel}</strong></p>
      </header>

      <div className="writing-layout">
        <div className="write-panel">
          <h2>Your Answer</h2>
          <p className="prompt">Write a 5-mark answer for: <em>"Explain {conceptLabel}."</em></p>
          <textarea
            className="writing-area"
            placeholder="Start writing your answer here..."
            value={studentAnswer}
            onChange={e => setStudentAnswer(e.target.value)}
            rows={14}
          />
          <div className="writing-actions">
            <span className="word-count">{studentAnswer.split(/\s+/).filter(Boolean).length} words</span>
            <button className="btn btn-primary" onClick={handleGrade} disabled={gradingLoading || !studentAnswer.trim()}>
              {gradingLoading ? 'Grading...' : 'Grade My Answer'}
            </button>
          </div>
        </div>

        <div className="feedback-panel">
          {!grading && !showModel && (
            <div className="empty-feedback">
              <p>Write your answer first, then click "Grade My Answer" to get AI feedback.</p>
              <button className="btn btn-secondary" onClick={fetchModelAnswer} disabled={loading}>
                {loading ? 'Generating...' : 'Show Model Answer First'}
              </button>
            </div>
          )}

          {grading && (
            <div className="grading-results">
              <h2>AI Feedback</h2>
              <div className="score-ring">
                <div className={`ring ${totalPct >= 70 ? 'good' : totalPct >= 40 ? 'average' : 'poor'}`}>
                  {totalPct}%
                </div>
                <span>{grading.total} / {grading.max_total}</span>
              </div>

              <div className="criteria-bars">
                {Object.entries(grading.scores).map(([key, val]) => (
                  <div key={key} className="criteria-row">
                    <span className="criteria-label">{key.replace(/_/g, ' ')}</span>
                    <div className="criteria-bar-bg">
                      <div className="criteria-bar-fill" style={{ width: `${(val / 5) * 100}%` }}></div>
                    </div>
                    <span className="criteria-val">{val}/5</span>
                  </div>
                ))}
              </div>

              <div className="feedback-text">
                <p>{grading.feedback}</p>
              </div>

              {grading.strengths && grading.strengths.length > 0 && (
                <div className="feedback-section good">
                  <h3>Strengths</h3>
                  <ul>{grading.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul>
                </div>
              )}

              {grading.missing_points && grading.missing_points.length > 0 && (
                <div className="feedback-section warn">
                  <h3>Missing Points</h3>
                  <ul>{grading.missing_points.map((m, i) => <li key={i}>{m}</li>)}</ul>
                </div>
              )}

              {!showModel && (
                <button className="btn btn-secondary" onClick={fetchModelAnswer} disabled={loading} style={{marginTop: '1rem'}}>
                  {loading ? 'Generating...' : 'See Model Answer'}
                </button>
              )}
            </div>
          )}

          {showModel && modelAnswer && (
            <div className="model-answer-section">
              <h2>Model Answer</h2>
              <div className="model-text">{modelAnswer.model_answer}</div>

              {modelAnswer.structure && modelAnswer.structure.length > 0 && (
                <div className="structure-breakdown">
                  <h3>Structure Breakdown</h3>
                  {modelAnswer.structure.map((s, i) => (
                    <div key={i} className="structure-item">
                      <span className="structure-label">{s.label}</span>
                      <p>{s.text}</p>
                    </div>
                  ))}
                </div>
              )}

              {modelAnswer.key_terms && modelAnswer.key_terms.length > 0 && (
                <div className="key-terms">
                  <h3>Key Terms to Include</h3>
                  <div className="term-chips">
                    {modelAnswer.key_terms.map((t, i) => <span key={i} className="chip">{t}</span>)}
                  </div>
                </div>
              )}

              {modelAnswer.marks_breakdown && (
                <div className="marks-info">
                  <h3>Marks Breakdown</h3>
                  <p>{modelAnswer.marks_breakdown}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default WritingDesk;
