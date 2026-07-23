import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../../api/axios';
import './curiosity.css';

const CuriosityPanel = () => {
  const { conceptId } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedIndex, setExpandedIndex] = useState(null);

  const conceptLabel = conceptId.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

  useEffect(() => {
    const fetchWonders = async () => {
      try {
        const res = await api.get(`/api/curiosity/wonders/${conceptId}`);
        if (res.data.status === 'success') {
          setData(res.data.wonders);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchWonders();
  }, [conceptId]);

  const toggleExpand = (idx) => {
    setExpandedIndex(expandedIndex === idx ? null : idx);
  };

  if (loading) return <div className="loading">Unearthing curiosities...</div>;
  if (!data || !data.wonders) return <div className="error">Failed to load wonders.</div>;

  return (
    <div className="curiosity-container">
      <header className="curiosity-header">
        <h1>Curiosity Corner 🤔</h1>
        <p>Mind-bending questions about <strong>{conceptLabel}</strong></p>
      </header>

      <div className="wonders-list">
        {data.wonders.map((w, idx) => {
          const isExpanded = expandedIndex === idx;
          return (
            <div key={idx} className={`wonder-card ${isExpanded ? 'expanded' : ''}`}>
              <button className="wonder-question-trigger" onClick={() => toggleExpand(idx)}>
                <span className="wonder-icon">❓</span>
                <span className="question-text">{w.question}</span>
                <span className="toggle-arrow">{isExpanded ? '▲' : '▼'}</span>
              </button>
              
              {isExpanded && (
                <div className="wonder-answer-panel">
                  <p>{w.answer}</p>
                </div>
              )}
            </div>
          );
        })}
      </div>

      <footer className="curiosity-footer">
        <Link to="/learn" className="btn btn-secondary">Back to Concept Graph</Link>
      </footer>
    </div>
  );
};

export default CuriosityPanel;
