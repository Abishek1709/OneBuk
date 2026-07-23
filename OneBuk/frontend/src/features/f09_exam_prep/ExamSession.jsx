import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../../api/axios';
import './exam.css';

const ExamSession = () => {
  const { paperId } = useParams();
  const navigate = useNavigate();
  
  const [paper, setPaper] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentQIndex, setCurrentQIndex] = useState(0);
  const [answers, setAnswers] = useState({}); // key: question id, value: answer text
  const [timeLeft, setTimeLeft] = useState(0);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    const fetchPaper = async () => {
      try {
        const res = await api.get(`/api/exam/paper/${paperId}`);
        if (res.data.status === 'success') {
          const p = res.data.paper;
          setPaper(p);
          setTimeLeft(p.time_limit_min * 60);
          
          // Initialize answers
          const initialAnswers = {};
          p.questions.forEach(q => {
            initialAnswers[q.id] = "";
          });
          setAnswers(initialAnswers);
        }
      } catch (err) {
        console.error(err);
        setError("Failed to load exam paper.");
      } finally {
        setLoading(false);
      }
    };
    fetchPaper();
  }, [paperId]);

  useEffect(() => {
    if (timeLeft <= 0 || !paper || isSubmitting) return;

    const timer = setInterval(() => {
      setTimeLeft(prev => {
        if (prev <= 1) {
          clearInterval(timer);
          handleSubmit(); // Auto-submit when time's up
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [timeLeft, paper, isSubmitting]);

  const handleAnswerChange = (e) => {
    if (!paper) return;
    const qId = paper.questions[currentQIndex].id;
    setAnswers(prev => ({
      ...prev,
      [qId]: e.target.value
    }));
  };

  const handleSubmit = async () => {
    if (!paper) return;
    setIsSubmitting(true);
    
    // Format payload
    const payloadAnswers = paper.questions.map(q => ({
      id: q.id,
      challenge_id: q.challenge_id,
      concept_id: q.concept_id,
      answer: answers[q.id] || "",
      time_spent_sec: 0 // Simplification for now
    }));

    try {
      const res = await api.post('/api/exam/submit', {
        paper_id: paper.id,
        time_taken_sec: (paper.time_limit_min * 60) - timeLeft,
        answers: payloadAnswers
      });
      
      if (res.data.status === 'success') {
        navigate(`/exam/results/${res.data.result.attempt_id}`);
      }
    } catch (err) {
      console.error(err);
      alert("Failed to submit exam. Please try again.");
      setIsSubmitting(false);
    }
  };

  if (loading) return <div className="loading">Loading exam...</div>;
  if (error) return <div className="error">{error}</div>;
  if (!paper) return null;

  const currentQ = paper.questions[currentQIndex];

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  return (
    <div className="exam-session-container">
      <div className="exam-sidebar">
        <h3>Questions</h3>
        <div className="question-grid">
          {paper.questions.map((q, idx) => (
            <button 
              key={q.id}
              className={`q-nav-btn ${idx === currentQIndex ? 'active' : ''} ${answers[q.id] ? 'answered' : ''}`}
              onClick={() => setCurrentQIndex(idx)}
            >
              {idx + 1}
            </button>
          ))}
        </div>
      </div>
      
      <div className="exam-main">
        <header className="exam-main-header">
          <div className="exam-info">
            <h2>Question {currentQIndex + 1} of {paper.questions.length}</h2>
            <span className="marks-badge">{currentQ.marks} Marks</span>
          </div>
          <div className={`timer ${timeLeft < 300 ? 'danger' : ''}`}>
            {formatTime(timeLeft)}
          </div>
        </header>
        
        <div className="question-content">
          <p className="q-text">{currentQ.question}</p>
          
          <div className="answer-section">
            <textarea
              className="answer-input"
              placeholder="Type your answer here..."
              value={answers[currentQ.id]}
              onChange={handleAnswerChange}
              rows={8}
            />
          </div>
        </div>
        
        <footer className="exam-main-footer">
          <button 
            className="btn btn-secondary" 
            onClick={() => setCurrentQIndex(prev => Math.max(0, prev - 1))}
            disabled={currentQIndex === 0}
          >
            Previous
          </button>
          
          {currentQIndex < paper.questions.length - 1 ? (
            <button 
              className="btn btn-primary"
              onClick={() => setCurrentQIndex(prev => prev + 1)}
            >
              Next
            </button>
          ) : (
            <button 
              className="btn btn-danger submit-btn"
              onClick={handleSubmit}
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Submitting...' : 'Submit Exam'}
            </button>
          )}
        </footer>
      </div>
    </div>
  );
};

export default ExamSession;
