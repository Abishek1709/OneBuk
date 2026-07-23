import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './game.css';

const SortGame = () => {
  const [game, setGame] = useState(null);
  const [loading, setLoading] = useState(true);
  const [items, setItems] = useState([]);
  const [submitted, setSubmitted] = useState(false);
  const [isCorrect, setIsCorrect] = useState(false);

  const fetchGame = async () => {
    setLoading(true);
    setSubmitted(false);
    setIsCorrect(false);
    try {
      const res = await api.get('/api/games/sort');
      if (res.data.status === 'success') {
        setGame(res.data.game);
        setItems(res.data.game.items);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGame();
  }, []);

  const moveItem = (index, direction) => {
    if (submitted) return;
    const newIndex = index + direction;
    if (newIndex < 0 || newIndex >= items.length) return;
    
    const updated = [...items];
    const temp = updated[index];
    updated[index] = updated[newIndex];
    updated[newIndex] = temp;
    setItems(updated);
  };

  const checkOrder = () => {
    setSubmitted(true);
    const userSequence = items.map(item => item.id);
    const correctSequence = game.correct_sequence;
    
    const matched = userSequence.every((val, index) => val === correctSequence[index]);
    setIsCorrect(matched);
  };

  if (loading) return <div className="loading">Calibrating difficulty parameters...</div>;
  if (!game) return <div className="error">Failed to load sort game.</div>;

  return (
    <div className="game-play-container">
      <header className="game-play-header">
        <h1>Concept Sorter 🔢</h1>
        <Link to="/games" className="btn btn-secondary">Back to Arcade</Link>
      </header>

      <div className="sort-board">
        <p className="instruction">{game.instruction}</p>
        
        <div className="sortable-list">
          {items.map((item, idx) => (
            <div key={item.id} className="sortable-row">
              <span className="index-label">{idx + 1}</span>
              <div className="sortable-item">
                <div className="item-label">{item.label}</div>
              </div>
              <div className="nav-controls">
                <button 
                  className="control-btn"
                  onClick={() => moveItem(idx, -1)}
                  disabled={idx === 0 || submitted}
                >
                  ▲
                </button>
                <button 
                  className="control-btn"
                  onClick={() => moveItem(idx, 1)}
                  disabled={idx === items.length - 1 || submitted}
                >
                  ▼
                </button>
              </div>
            </div>
          ))}
        </div>

        {!submitted ? (
          <button className="btn btn-primary check-seq" onClick={checkOrder}>
            Verify Sequence Order
          </button>
        ) : (
          <div className={`sort-feedback ${isCorrect ? 'correct' : 'incorrect'}`}>
            <h3>{isCorrect ? 'Correct Sequence! 🎉' : 'Sequence Mismatch ❌'}</h3>
            <p>
              {isCorrect 
                ? 'Superb understanding of concepts difficulty progression.' 
                : 'Double-check which concepts are prerequisites or harder, then try again.'}
            </p>
            <div className="actions">
              <button className="btn btn-primary" onClick={fetchGame}>Next Challenge</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default SortGame;
