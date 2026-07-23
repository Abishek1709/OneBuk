import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../../api/axios';
import './exam.css';

const ExamResults = () => {
  const { attemptId } = useParams();
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchResults = async () => {
      try {
        const res = await api.get(`/api/exam/results/${attemptId}`);
        if (res.data.status === 'success') {
          setResults(res.data.results);
        }
      } catch (err) {
        console.error(err);
        setError("Failed to load exam results.");
      } finally {
        setLoading(false);
      }
    };
    fetchResults();
  }, [attemptId]);

  if (loading) return <div className="loading">Loading results...</div>;
  if (error) return <div className="error">{error}</div>;
  if (!results) return null;

  const percentage = Math.round((results.score / results.max_score) * 100) || 0;
  
  let gradeClass = 'grade-average';
  if (percentage >= 80) gradeClass = 'grade-good';
  if (percentage < 50) gradeClass = 'grade-poor';

  // Format analysis for display
  const analysisCards = Object.entries(results.analysis).map(([conceptId, data]) => {
    const conceptName = conceptId.replace(/_/g, ' ').toUpperCase();
    const pct = Math.round((data.earned / data.total) * 100) || 0;
    return (
      <div key={conceptId} className="topic-card">
        <div className="topic-header">
          <span>{conceptName}</span>
          <span>{data.earned} / {data.total}</span>
        </div>
        <div className="progress-bar-bg">
          <div className="progress-bar-fill" style={{ width: `${pct}%`, backgroundColor: pct >= 70 ? '#4ade80' : pct >= 40 ? '#facc15' : '#f87171' }}></div>
        </div>
      </div>
    );
  });

  return (
    <div className="exam-results-container">
      <header className="results-header">
        <h1>Exam Results</h1>
        <Link to="/exam" className="btn btn-secondary">Back to Lobby</Link>
      </header>

      <div className="score-overview">
        <div className={`score-circle ${gradeClass}`}>
          <div className="score-value">{percentage}%</div>
          <div className="score-raw">{results.score} / {results.max_score}</div>
        </div>
        <div className="score-details">
          <p><strong>Time Taken:</strong> {Math.floor(results.time_taken_sec / 60)}m {results.time_taken_sec % 60}s</p>
          <p><strong>Status:</strong> Evaluated by AI</p>
        </div>
      </div>

      <div className="analysis-section">
        <h2>Topic Breakdown</h2>
        <div className="topic-grid">
          {analysisCards}
        </div>
      </div>

      <div className="detailed-feedback">
        <h2>Detailed Review</h2>
        {results.answers.map((ans, idx) => (
          <div key={idx} className={`review-card ${ans.marks_awarded === ans.max_marks ? 'correct' : ans.marks_awarded > 0 ? 'partial' : 'incorrect'}`}>
            <div className="review-header">
              <h3>Question {idx + 1}</h3>
              <span className="marks">{ans.marks_awarded} / {ans.max_marks}</span>
            </div>
            <div className="student-answer">
              <strong>Your Answer:</strong>
              <p>{ans.student_answer || <em>No answer provided</em>}</p>
            </div>
            <div className="ai-feedback">
              <strong>Feedback:</strong>
              <p>{ans.feedback}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ExamResults;
