import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useParams, Link } from 'react-router-dom';
import api from '../../api/axios';
import './debate.css';

const DebateArena = () => {
  const { activeContext } = useTopic();
  const { conceptId } = useParams();
  const activeConceptId = conceptId || (activeContext?.currentConceptId || 'EC_05');
  const [debate, setDebate] = useState(null);
  const [loading, setLoading] = useState(true);
  const [studentArgument, setStudentArgument] = useState('');
  const [evaluation, setEvaluation] = useState(null);
  const [evalLoading, setEvalLoading] = useState(false);

  const conceptLabel = activeConceptId.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

  const fetchDebate = async () => {
    setLoading(true);
    setStudentArgument('');
    setEvaluation(null);
    try {
      const res = await api.post('/api/debate/start', { concept_id: activeConceptId });
      if (res.data.status === 'success') {
        setDebate(res.data.debate);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDebate();
  }, [activeConceptId]);

  const handleSubmitRebuttal = async () => {
    if (!studentArgument.trim()) return;
    setEvalLoading(true);
    try {
      const res = await api.post('/api/debate/respond', {
        ai_argument: debate.ai_argument,
        win_criteria: debate.win_criteria,
        student_argument: studentArgument
      });
      if (res.data.status === 'success') {
        setEvaluation(res.data.evaluation);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setEvalLoading(false);
    }
  };

  if (loading) return <div className="loading">Preparing contrarian arguments...</div>;
  if (!debate) return <div className="error">Failed to start debate.</div>;

  return (
    <div className="debate-container">
      <header className="debate-header">
        <h1>Debate Club 🗣️</h1>
        <p>Scientific Reasoning Duel: <strong>{conceptLabel}</strong></p>
      </header>

      <div className="debate-layout">
        <div className="opponent-panel">
          <div className="opponent-avatar">🤖 AI Opponent</div>
          <div className="argument-bubble">
            <p>{debate.ai_argument}</p>
          </div>
          
          {evaluation && (
            <div className="referee-box">
              <h3>Referee Decision</h3>
              <div className="score-badge">{evaluation.score} / 10</div>
              
              <div className={`win-status ${evaluation.win ? 'victory' : 'defeat'}`}>
                {evaluation.win ? '🏆 VICTORY' : '❌ DEFEAT'}
              </div>
              
              <p className="referee-feedback">{evaluation.feedback}</p>
              
              {evaluation.points_covered.length > 0 && (
                <div className="criteria-list covered">
                  <h4>Points Covered:</h4>
                  <ul>{evaluation.points_covered.map((p, i) => <li key={i}>✅ {p}</li>)}</ul>
                </div>
              )}
              
              {evaluation.points_missed.length > 0 && (
                <div className="criteria-list missed">
                  <h4>Points Missed:</h4>
                  <ul>{evaluation.points_missed.map((p, i) => <li key={i}>❌ {p}</li>)}</ul>
                </div>
              )}

              {!evaluation.win && (
                <button className="btn btn-secondary retry-btn" onClick={fetchDebate}>
                  Re-attempt Debate
                </button>
              )}
            </div>
          )}
        </div>

        <div className="student-rebuttal-panel">
          <h2>Your Rebuttal</h2>
          <p className="instruction">Point out the scientific errors in the opponent's claim. Support your explanation with formulas or laws.</p>
          
          <textarea
            className="rebuttal-textarea"
            placeholder="Write your counter-argument here..."
            value={studentArgument}
            onChange={(e) => setStudentArgument(e.target.value)}
            disabled={evalLoading || !!evaluation}
            rows={12}
          />

          {!evaluation && (
            <button 
              className="btn btn-primary submit-rebuttal"
              onClick={handleSubmitRebuttal}
              disabled={evalLoading || !studentArgument.trim()}
            >
              {evalLoading ? 'Referee Evaluating...' : 'Submit Rebuttal'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default DebateArena;
