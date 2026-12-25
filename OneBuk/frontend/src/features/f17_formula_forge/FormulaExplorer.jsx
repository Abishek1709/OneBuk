import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './formula.css';

const FormulaExplorer = () => {
  const { activeContext } = useTopic();
  const [formulas, setFormulas] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedFormula, setSelectedFormula] = useState(null);
  const [context, setContext] = useState(null);
  const [contextLoading, setContextLoading] = useState(false);

  useEffect(() => {
    const DEFAULT_FORMULAS = [
      { concept_id: (activeContext?.currentConceptId || 'EC_05'), label: "Ohm's Law", key_formula: "V = I * R", topic: (activeContext?.topicLabel || 'Electricity'), description: "Relationship between voltage, current, and resistance" },
      { concept_id: 'EC_08', label: "Joule's Law of Heating", key_formula: "H = I^2 * R * t", topic: (activeContext?.topicLabel || 'Electricity'), description: "Heat energy dissipated in an electric conductor" },
      { concept_id: 'EC_06', label: "Series Equivalent Resistance", key_formula: "R_eq = R1 + R2 + R3", topic: "Circuits", description: "Total combined resistance of series chain" },
      { concept_id: 'EC_07', label: "Parallel Resistance Law", key_formula: "1/R_eq = 1/R1 + 1/R2", topic: "Circuits", description: "Combined resistance of parallel branch network" },
      { concept_id: 'EC_09', label: "Electric Power Equation", key_formula: "P = V * I = I^2 * R", topic: (activeContext?.topicLabel || 'Electricity'), description: "Rate of electric energy consumption" }
    ];

    const fetchFormulas = async () => {
      try {
        const currentBookId = activeContext?.bookId || 1;
        const res = await api.get(`/api/formulas/book/${currentBookId}`);
        if (res.data.status === 'success' && res.data.formulas?.length > 0) {
          setFormulas(res.data.formulas);
        } else {
          setFormulas(DEFAULT_FORMULAS);
        }
      } catch (err) {
        console.warn('Formulas fetch fallback:', err);
        setFormulas(DEFAULT_FORMULAS);
      } finally {
        setLoading(false);
      }
    };
    fetchFormulas();
  }, []);

  const handleSelect = async (f) => {
    setSelectedFormula(f);
    setContext(null);
    setContextLoading(true);
    try {
      const res = await api.post('/api/formulas/context', {
        concept_id: f.concept_id,
        formula: f.key_formula
      });
      if (res.data.status === 'success') {
        setContext(res.data.context);
      }
    } catch (err) {
      console.error(err);
      setContext({
        when_to_use: "Could not load context right now. Please try again.",
        common_mistake: "N/A"
      });
    } finally {
      setContextLoading(false);
    }
  };

  if (loading) return <div className="loading">Loading formula library...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="formula-explorer">
      <header className="formula-header">
        <h1>Formula Forge</h1>
        <p>Master the math behind the physics. Stop memorizing, start understanding.</p>
        <Link to="/formulas/drill" className="btn btn-primary">Take a Drill</Link>
      </header>

      <div className="formula-layout">
        <aside className="formula-list">
          <h2>Library</h2>
          {formulas.map(f => (
            <div 
              key={f.concept_id}
              className={`formula-item ${selectedFormula?.concept_id === f.concept_id ? 'active' : ''}`}
              onClick={() => handleSelect(f)}
            >
              <div className="formula-label">{f.label}</div>
              <code className="formula-code">{f.key_formula}</code>
            </div>
          ))}
          {formulas.length === 0 && <p>No formulas found for this book.</p>}
        </aside>

        <main className="formula-details">
          {!selectedFormula ? (
            <div className="empty-state">Select a formula to see when and how to use it.</div>
          ) : (
            <div className="context-card">
              <h2>{selectedFormula.label}</h2>
              <div className="hero-formula">{selectedFormula.key_formula}</div>
              <p className="definition">{selectedFormula.definition}</p>
              
              {contextLoading ? (
                <div className="loading-context">Generating context with AI...</div>
              ) : context ? (
                <div className="ai-context">
                  <div className="context-section">
                    <h3>When to Use This</h3>
                    <p>{context.when_to_use}</p>
                  </div>
                  
                  {context.variables && context.variables.length > 0 && (
                    <div className="context-section">
                      <h3>Variables</h3>
                      <table className="variables-table">
                        <thead>
                          <tr>
                            <th>Symbol</th>
                            <th>Meaning</th>
                            <th>Unit</th>
                          </tr>
                        </thead>
                        <tbody>
                          {context.variables.map((v, idx) => (
                            <tr key={idx}>
                              <td><strong>{v.symbol}</strong></td>
                              <td>{v.meaning}</td>
                              <td>{v.unit}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}

                  {context.common_mistake && (
                    <div className="context-section warning">
                      <h3>Common Mistake</h3>
                      <p>{context.common_mistake}</p>
                    </div>
                  )}
                </div>
              ) : null}
            </div>
          )}
        </main>
      </div>
    </div>
  );
};

export default FormulaExplorer;
