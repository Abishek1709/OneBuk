import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './game.css';

const MatchGame = () => {
  const [game, setGame] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedTerm, setSelectedTerm] = useState(null);
  const [selectedDef, setSelectedDef] = useState(null);
  const [matches, setMatches] = useState({}); // Stores correct matches: {termId: true}
  const [wrongMatch, setWrongMatch] = useState(null); // Stores temporary incorrect pair: {termId, defId}
  const [finished, setFinished] = useState(false);

  const fetchGame = async () => {
    setLoading(true);
    setSelectedTerm(null);
    setSelectedDef(null);
    setMatches({});
    setWrongMatch(null);
    setFinished(false);
    try {
      const res = await api.get('/api/games/match');
      if (res.data.status === 'success') {
        setGame(res.data.game);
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

  const handleSelectTerm = (id) => {
    if (matches[id]) return;
    setSelectedTerm(id);
  };

  const handleSelectDef = (id) => {
    if (Object.values(matches).some(v => v === id)) return;
    setSelectedDef(id);
  };

  // Evaluation Effect
  useEffect(() => {
    if (selectedTerm && selectedDef) {
      if (selectedTerm === selectedDef) {
        // Correct match
        setMatches(prev => {
          const updated = { ...prev, [selectedTerm]: selectedDef };
          // Check if all matched
          if (Object.keys(updated).length === game.terms.length) {
            setFinished(true);
          }
          return updated;
        });
        setSelectedTerm(null);
        setSelectedDef(null);
      } else {
        // Incorrect match
        setWrongMatch({ term: selectedTerm, def: selectedDef });
        setSelectedTerm(null);
        setSelectedDef(null);
        
        // Reset wrong highlight after 1s
        setTimeout(() => {
          setWrongMatch(null);
        }, 1000);
      }
    }
  }, [selectedTerm, selectedDef, game]);

  if (loading) return <div className="loading">Shuffling vocabulary...</div>;
  if (!game) return <div className="error">Failed to start game.</div>;

  return (
    <div className="game-play-container">
      <header className="game-play-header">
        <h1>Match Pairs 🧩</h1>
        <Link to="/games" className="btn btn-secondary">Back to Arcade</Link>
      </header>

      <div className="match-board">
        <div className="terms-column">
          <h3>Terms</h3>
          {game.terms.map(t => {
            const isMatched = !!matches[t.id];
            const isSelected = selectedTerm === t.id;
            const isWrong = wrongMatch?.term === t.id;
            
            let cardClass = "match-card term";
            if (isMatched) cardClass += " matched";
            else if (isSelected) cardClass += " selected";
            else if (isWrong) cardClass += " wrong";
            
            return (
              <button 
                key={t.id} 
                className={cardClass}
                onClick={() => handleSelectTerm(t.id)}
                disabled={isMatched}
              >
                {t.text}
              </button>
            );
          })}
        </div>

        <div className="definitions-column">
          <h3>Definitions</h3>
          {game.definitions.map(d => {
            const isMatched = Object.values(matches).includes(d.id);
            const isSelected = selectedDef === d.id;
            const isWrong = wrongMatch?.def === d.id;

            let cardClass = "match-card definition";
            if (isMatched) cardClass += " matched";
            else if (isSelected) cardClass += " selected";
            else if (isWrong) cardClass += " wrong";

            return (
              <button 
                key={d.id} 
                className={cardClass}
                onClick={() => handleSelectDef(d.id)}
                disabled={isMatched}
              >
                {d.text}
              </button>
            );
          })}
        </div>
      </div>

      {finished && (
        <div className="victory-modal">
          <h2>Perfect Match! 🎉</h2>
          <p>You matched all terminology and definition keys successfully.</p>
          <div className="actions">
            <button className="btn btn-primary" onClick={fetchGame}>Play Again</button>
            <Link to="/games" className="btn btn-secondary">Back to Arcade</Link>
          </div>
        </div>
      )}
    </div>
  );
};

export default MatchGame;
