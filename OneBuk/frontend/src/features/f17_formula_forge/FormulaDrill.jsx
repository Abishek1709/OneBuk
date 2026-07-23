import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './formula.css';

const FormulaDrill = () => {
  const [drill, setDrill] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedOption, setSelectedOption] = useState(null);
  const [result, setResult] = useState(null);

  const fetchDrill = async () => {
    setLoading(true);
    setError(null);
    setSelectedOption(null);
    setResult(null);
    
    try {
      const res = await api.post('/api/formulas/drill', { book_id: 1 });
      if (res.data.status === 'success') {
        setDrill(res.data.drill);
      }
    } catch (err) {
      console.error(err);
      setError("Failed to generate drill. Maybe there aren't enough formulas yet.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDrill();
  }, []);

  const handleSelect = (opt) => {
    if (result) return; // Prevent changing answer
    setSelectedOption(opt.id);
    if (opt.id === drill.correct_id) {
      setResult('correct');
    } else {
      setResult('incorrect');
    }
  };

  if (loading) return <div className="loading">Generating scenario...</div>;
  if (error) return <div className="error">{error}</div>;
  if (!drill) return null;

  return (
    <div className="formula-drill">
      <header className="drill-header">
        <h1>Formula Drill</h1>
        <Link to="/formulas" className="btn btn-secondary">Back to Library</Link>
      </header>

      <div className="drill-card">
        <div className="scenario-box">
          <h3>Scenario</h3>
          <p>{drill.scenario}</p>
        </div>
        
        <h3 className="question-text">{drill.question}</h3>
        
        <div className="options-grid">
          {drill.options.map(opt => {
            let btnClass = 'drill-option';
            if (result) {
              if (opt.id === drill.correct_id) btnClass += ' correct';
              else if (opt.id === selectedOption) btnClass += ' incorrect';
            } else if (opt.id === selectedOption) {
              btnClass += ' selected';
            }
            
            return (
              <button 
                key={opt.id} 
                className={btnClass}
                onClick={() => handleSelect(opt)}
                disabled={!!result}
              >
                <div className="opt-formula">{opt.formula}</div>
                <div className="opt-label">{opt.label}</div>
              </button>
            );
          })}
        </div>
        
        {result && (
          <div className={`result-box ${result}`}>
            {result === 'correct' ? (
              <p>Correct! That's exactly the right formula.</p>
            ) : (
              <p>Not quite. The correct formula was for {drill.options.find(o => o.id === drill.correct_id)?.label}.</p>
            )}
            <button className="btn btn-primary" onClick={fetchDrill}>Next Drill</button>
          </div>
        )}
      </div>
    </div>
  );
};

export default FormulaDrill;
