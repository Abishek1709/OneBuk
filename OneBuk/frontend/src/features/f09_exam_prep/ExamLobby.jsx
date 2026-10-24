import React, { useState } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import api from '../../api/axios';
import './exam.css';

const ExamLobby = () => {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const startExam = async (paperType) => {
    setLoading(true);
    setError(null);
    try {
      // Hardcoding book_id 1 for now, as OneBuk usually operates on a single loaded book context
      const res = await api.post('/api/exam/generate', {
        book_id: 1,
        paper_type: paperType,
        concept_ids: [] // Empty means across the whole book
      });
      
      if (res.data.status === 'success') {
        const paperId = res.data.paper.paper_id;
        navigate(`/exam/session/${paperId}`);
      }
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Failed to generate exam paper.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="exam-lobby-container">
      <header className="exam-header">
        <h1>Exam Preparation</h1>
        <p>Test your knowledge under timed conditions. Identify your weak spots before the real thing.</p>
      </header>
      
      {error && <div className="error-message">{error}</div>}
      
      <div className="exam-modes">
        <div className="exam-card">
          <h2>Quick 10</h2>
          <p>10 random questions. 15 minutes.</p>
          <button 
            className="btn btn-primary" 
            onClick={() => startExam('quick_10')}
            disabled={loading}
          >
            Start Quick Test
          </button>
        </div>

        <div className="exam-card">
          <h2>Chapter Test</h2>
          <p>20 questions focused on a specific chapter. 45 minutes.</p>
          <button 
            className="btn btn-secondary" 
            onClick={() => startExam('chapter_test')}
            disabled={loading}
          >
            Start Chapter Test
          </button>
        </div>

        <div className="exam-card">
          <h2>Full Mock Exam</h2>
          <p>50 questions covering the entire syllabus. 2 hours.</p>
          <button 
            className="btn btn-danger" 
            onClick={() => startExam('full_mock')}
            disabled={loading}
          >
            Start Full Mock
          </button>
        </div>
      </div>
      
      {loading && (
        <div className="loading-overlay">
          <div className="spinner"></div>
          <p>Generating your customized paper...</p>
        </div>
      )}
    </div>
  );
};

export default ExamLobby;
