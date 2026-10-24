import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useParams, Link } from 'react-router-dom';
import api from '../../api/axios';
import './curiosity.css';

const DEFAULT_WONDERS = {
  wonders: [
    {
      title: "Why don't birds get electrocuted sitting on high-voltage power lines?",
      teaser: "They are touching thousands of volts, yet chirping peacefully!",
      explanation: "Electricity requires a potential difference (voltage drop) to flow. Because both feet of the bird rest on the exact same wire at the same voltage, no current flows through the bird's body!",
      fun_fact: "If a large bird touches two different wires simultaneously with its wings, it creates a dangerous short circuit path."
    },
    {
      title: "Can electricity flow in a vacuum without any wires?",
      teaser: "Outer space has no air or copper cords, but charges still fly!",
      explanation: "Yes! In vacuum tubes (and early television cathode ray tubes), thermionic emission boils electrons off a hot cathode, allowing an electron beam to fly across empty space to an anode.",
      fun_fact: "Solar winds are streams of charged particles flowing through the vacuum of our solar system."
    }
  ]
};

const CuriosityPanel = () => {
  const { activeContext } = useTopic();
  const { conceptId } = useParams();
  const activeConceptId = conceptId || (activeContext?.currentConceptId || 'EC_05');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedIndex, setExpandedIndex] = useState(null);

  const conceptLabel = activeConceptId.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());

  useEffect(() => {
    const fetchWonders = async () => {
      try {
        const res = await api.get(`/api/curiosity/wonders/${activeConceptId}`);
        if (res.data.status === 'success' && res.data.wonders) {
          setData(res.data.wonders);
        } else {
          setData(DEFAULT_WONDERS);
        }
      } catch (err) {
        console.warn('Curiosity fetch fallback:', err);
        setData(DEFAULT_WONDERS);
      } finally {
        setLoading(false);
      }
    };
    fetchWonders();
  }, [activeConceptId]);

  const toggleExpand = (idx) => {
    setExpandedIndex(expandedIndex === idx ? null : idx);
  };

  if (loading) return <div className="loading">Unearthing curiosities...</div>;
  if (!data || !data.wonders) return <div className="loading">Preparing wonders...</div>;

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
