import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './spark.css';

const SparkCard = () => {
  const { activeContext } = useTopic();
  const [spark, setSpark] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedOption, setSelectedOption] = useState(null);
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState(false);

  useEffect(() => {
    const fetchSpark = async () => {
      try {
        const res = await api.get('/api/spark/today');
        if (res.data.status === 'success') {
          setSpark(res.data.spark);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchSpark();
  }, []);

  const handleOptionClick = (optId) => {
    if (submitted) return;
    setSelectedOption(optId);
  };

  const handleSubmit = () => {
    if (!selectedOption) return;
    setSubmitted(true);
    setCorrect(selectedOption === spark.correct_option);
  };

  if (loading) return <div className="loading">Igniting daily spark...</div>;
  if (!spark) return null;

  return (
    <div className="spark-card-container">
      <div className="spark-card">
        <header className="spark-card-header">
          <span className="spark-badge">Daily Spark 🌅</span>
          <h2>{spark.concept_label}</h2>
        </header>

        <div className="did-you-know-box">
          <h3>Did You Know?</h3>
          <p>{spark.did_you_know}</p>
        </div>

        <div className="spark-challenge">
          <h3>Daily Challenge</h3>
          <p className="spark-question">{spark.question}</p>
          
          <div className="options-list">
            {spark.options.map(opt => {
              let optClass = 'option-btn';
              if (submitted) {
                if (opt.id === spark.correct_option) optClass += ' correct';
                else if (opt.id === selectedOption) optClass += ' incorrect';
              } else if (opt.id === selectedOption) {
                optClass += ' selected';
              }
              
              return (
                <button 
                  key={opt.id}
                  className={optClass}
                  onClick={() => handleOptionClick(opt.id)}
                  disabled={submitted}
                >
                  <span className="opt-letter">{opt.id}</span>
                  <span className="opt-text">{opt.text}</span>
                </button>
              );
            })}
          </div>

          {!submitted ? (
            <button 
              className="btn btn-primary submit-spark" 
              onClick={handleSubmit}
              disabled={!selectedOption}
            >
              Submit Answer
            </button>
          ) : (
            <div className={`spark-feedback ${correct ? 'correct' : 'incorrect'}`}>
              <h4>{correct ? 'Correct! 🎉' : 'Incorrect ❌'}</h4>
              <p>{spark.explanation}</p>
              {spark.concept_id && (
                <Link to={`/learn/${spark.concept_id}`} className="btn btn-secondary">
                  Explore Concept
                </Link>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SparkCard;
