import React from 'react';
import { useTopic } from '../../context/TopicContext';
import { Link } from 'react-router-dom';
import './game.css';

const GamePicker = () => {
  const { activeContext } = useTopic();
  return (
    <div className="game-picker-container">
      <header className="game-header">
        <h1>Arcade & Mini-Games 🎮</h1>
        <p>Break the monotony. Solidify your memory with rapid learning mini-games.</p>
      </header>

      <div className="game-modes-grid">
        <div className="game-card">
          <div className="game-icon">🧩</div>
          <h2>Match Pairs</h2>
          <p>Link vocabulary and key concepts directly to their definitions. Fast-paced matching challenge.</p>
          <Link to="/games/match" className="btn btn-primary">Play Match</Link>
        </div>

        <div className="game-card">
          <div className="game-icon">🔢</div>
          <h2>Concept Sorter</h2>
          <p>Drag and arrange concepts or formulas according to their difficulty levels.</p>
          <Link to="/games/sort" className="btn btn-primary">Play Sorter</Link>
        </div>
      </div>
    </div>
  );
};

export default GamePicker;
