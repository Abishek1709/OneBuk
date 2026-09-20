import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

const FALLBACK_CHALLENGES = [
  {
    id: 'ch_01',
    question: 'If voltage V = 12V and current I = 2A, what is the circuit resistance R?',
    options: ['6 Ω', '24 Ω', '10 Ω', '14 Ω'],
    correct_answer: '6 Ω',
    explanation: 'From Ohm’s Law: R = V / I = 12 / 2 = 6 Ω.'
  },
  {
    id: 'ch_02',
    question: 'What happens to total resistance when two identical 10 Ω resistors are wired in parallel?',
    options: ['Halves to 5 Ω', 'Doubles to 20 Ω', 'Stays 10 Ω', 'Becomes 0 Ω'],
    correct_answer: 'Halves to 5 Ω',
    explanation: 'Parallel equivalent resistance of two identical resistors is R / 2 = 10 / 2 = 5 Ω.'
  },
  {
    id: 'ch_03',
    question: 'In a series circuit, which quantity remains constant through all components?',
    options: ['Current', 'Voltage', 'Power', 'Magnetic flux'],
    correct_answer: 'Current',
    explanation: 'There is only a single loop for charges to travel, so current is identical everywhere in series.'
  }
];

const BattleView = () => {
  const { conceptId } = useParams();
  const navigate = useNavigate();
  
  const [matchData, setMatchData] = useState({
    opponent_name: 'Ghost of Maya R.',
    opponent_type: 'ghost',
    expected_score: 2,
    expected_time: 20
  });
  const [questions, setQuestions] = useState(FALLBACK_CHALLENGES);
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
        const matchRes = await axios.get(`/api/challenge/arena/matchmake/${conceptId || 'EC_05'}`);
        if (matchRes.data && matchRes.data.opponent_name) {
          setMatchData(matchRes.data);
        }
        
        // 2. Fetch/Generate Questions
        const qRes = await axios.get(`/api/challenge/concept/${conceptId || 'EC_05'}`);
        if (qRes.data && Array.isArray(qRes.data.challenges) && qRes.data.challenges.length > 0) {
          setQuestions(qRes.data.challenges.slice(0, 3));
        } else {
          setQuestions(FALLBACK_CHALLENGES);
        }
      } catch (err) {
        console.warn('Using fallback arena challenges:', err);
        setQuestions(FALLBACK_CHALLENGES);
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
      await axios.post('/api/challenge/evaluate', {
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
