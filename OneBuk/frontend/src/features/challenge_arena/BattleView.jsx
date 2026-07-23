import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

const BattleView = () => {
  const { conceptId } = useParams();
  const navigate = useNavigate();
  
  const [matchData, setMatchData] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  
  // Progress bars
  const [playerScore, setPlayerScore] = useState(0);
  const [ghostScore, setGhostScore] = useState(0);
  
  // Status
  const [loading, setLoading] = useState(true);
  const [gameOver, setGameOver] = useState(false);
  const [feedback, setFeedback] = useState(null); // specific question feedback

  useEffect(() => {
    const initMatch = async () => {
      try {
        setLoading(true);
        // 1. Find Match (Ghost)
        const matchRes = await axios.get(`http://localhost:8001/api/challenge/arena/matchmake/${conceptId}`);
        setMatchData(matchRes.data);
        
        // 2. Fetch/Generate Questions
        const qRes = await axios.get(`http://localhost:8001/api/challenge/concept/${conceptId}`);
        // Limit to 3 for a quick battle
        setQuestions(qRes.data.challenges.slice(0, 3));
        
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    
    initMatch();
  }, [conceptId]);

  // Simulate ghost progress
  useEffect(() => {
    if (!matchData || gameOver || questions.length === 0) return;
    
    const ghostTargetScore = matchData.expected_score;
    const ghostTime = matchData.expected_time || 30; // seconds
    const intervalMs = (ghostTime * 1000) / ghostTargetScore;
    
    if (ghostTargetScore > 0) {
      const timer = setInterval(() => {
        setGhostScore(prev => {
          if (prev < ghostTargetScore) return prev + 1;
          clearInterval(timer);
          return prev;
        });
      }, intervalMs);
      return () => clearInterval(timer);
    }
  }, [matchData, gameOver, questions.length]);

  const handleAnswer = async (answer) => {
    const currentQ = questions[currentIndex];
    const isCorrect = currentQ.correct_answer ? (answer === currentQ.correct_answer) : (answer === currentQ.answer);
    
    if (isCorrect) setPlayerScore(prev => prev + 1);
    
    setFeedback({
      isCorrect,
      correct: currentQ.correct_answer || currentQ.answer,
      explanation: currentQ.explanation || (isCorrect ? 'Great job!' : 'Not quite right.')
    });
    
    // Submit to backend
    try {
      await axios.post('http://localhost:8001/api/challenge/evaluate', {
        challenge_id: currentQ.id || currentQ.challenge_id,
        answer: answer
      });
    } catch (e) {
      console.error(e);
    }

    // Move to next after delay
    setTimeout(() => {
      setFeedback(null);
      if (currentIndex + 1 < questions.length) {
        setCurrentIndex(prev => prev + 1);
      } else {
        setGameOver(true);
      }
    }, 2500);
  };

  if (loading) {
    return <div style={{ textAlign: 'center', marginTop: '100px', fontSize: '2rem' }}>Matchmaking... 🔍</div>;
  }

  if (gameOver) {
    const win = playerScore > ghostScore;
    const tie = playerScore === ghostScore;
    return (
      <div style={{ textAlign: 'center', marginTop: '100px' }}>
        <h1 style={{ fontSize: '4rem', marginBottom: '10px' }}>
          {win ? 'VICTORY 🏆' : tie ? 'DRAW 🤝' : 'DEFEAT 💀'}
        </h1>
        <h2>You scored: {playerScore} / {questions.length}</h2>
        <p style={{ color: '#aaa' }}>{matchData.opponent_name} scored: {ghostScore}</p>
        <button onClick={() => navigate('/arena')} className="btn-primary" style={{ marginTop: '30px' }}>
          Back to Arena
        </button>
      </div>
    );
  }

  const currentQ = questions[currentIndex];
  if (!currentQ) return null;

  return (
    <div style={{ maxWidth: '800px', margin: '0 auto', padding: '2rem' }}>
      {/* VS Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '3rem', background: 'rgba(0,0,0,0.3)', padding: '1.5rem', borderRadius: '16px' }}>
        <div style={{ textAlign: 'center', flex: 1 }}>
          <h3 style={{ margin: 0, color: '#fff' }}>You</h3>
          <div style={{ width: '100%', height: '10px', background: '#333', borderRadius: '5px', marginTop: '10px', overflow: 'hidden' }}>
            <div style={{ width: `${(playerScore / questions.length) * 100}%`, height: '100%', background: 'var(--accent-neon)', transition: 'width 0.3s' }}></div>
          </div>
        </div>
        
        <div style={{ margin: '0 2rem', fontSize: '2rem', fontWeight: 'bold', color: '#ff3b30' }}>VS</div>
        
        <div style={{ textAlign: 'center', flex: 1 }}>
          <h3 style={{ margin: 0, color: '#aaa' }}>{matchData.opponent_name} {matchData.opponent_type === 'ai' ? '🤖' : '👻'}</h3>
          <div style={{ width: '100%', height: '10px', background: '#333', borderRadius: '5px', marginTop: '10px', overflow: 'hidden' }}>
            <div style={{ width: `${(ghostScore / questions.length) * 100}%`, height: '100%', background: '#ff3b30', transition: 'width 0.3s linear' }}></div>
          </div>
        </div>
      </div>

      {/* Question Area */}
      <div className="glass-panel" style={{ padding: '3rem', borderRadius: '24px', textAlign: 'center' }}>
        <div style={{ color: '#888', marginBottom: '1rem', textTransform: 'uppercase', letterSpacing: '2px' }}>
          Question {currentIndex + 1} of {questions.length}
        </div>
        <h2 style={{ fontSize: '1.8rem', lineHeight: 1.4, marginBottom: '2rem' }}>{currentQ.question}</h2>

        {feedback ? (
          <div style={{ 
            padding: '2rem', 
            borderRadius: '12px', 
            background: feedback.isCorrect ? 'rgba(0, 255, 136, 0.1)' : 'rgba(255, 59, 48, 0.1)',
            border: `1px solid ${feedback.isCorrect ? '#00ff88' : '#ff3b30'}`
          }}>
            <h3 style={{ color: feedback.isCorrect ? '#00ff88' : '#ff3b30', margin: '0 0 10px 0' }}>
              {feedback.isCorrect ? 'Correct!' : 'Incorrect'}
            </h3>
            <p style={{ color: '#ddd', margin: 0 }}>{feedback.explanation}</p>
          </div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
            {(currentQ.options || []).map(opt => (
              <button 
                key={opt}
                onClick={() => handleAnswer(opt)}
                style={{
                  padding: '1.2rem',
                  fontSize: '1.1rem',
                  background: 'rgba(255,255,255,0.05)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '12px',
                  color: '#fff',
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
                onMouseOver={(e) => e.target.style.background = 'rgba(255,255,255,0.1)'}
                onMouseOut={(e) => e.target.style.background = 'rgba(255,255,255,0.05)'}
              >
                {opt}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default BattleView;
