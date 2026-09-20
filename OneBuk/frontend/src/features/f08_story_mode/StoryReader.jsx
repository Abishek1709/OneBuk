import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../../api/axios';
import './story.css';

const StoryReader = () => {
  const { conceptId } = useParams();
  const activeConceptId = conceptId || 'EC_05';
  const [story, setStory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedChoice, setSelectedChoice] = useState(null);
  const [submitted, setSubmitted] = useState(false);
  const [isCorrect, setIsCorrect] = useState(false);

  useEffect(() => {
    const fetchStory = async () => {
      try {
        const res = await api.get(`/api/story/generate/${activeConceptId}`);
        if (res.data.status === 'success') {
          setStory(res.data.story);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchStory();
  }, [activeConceptId]);

  const handleChoiceClick = (choiceId) => {
    if (submitted) return;
    setSelectedChoice(choiceId);
  };

  const handleSubmit = () => {
    if (!selectedChoice) return;
    setSubmitted(true);
    setIsCorrect(selectedChoice === story.correct_choice);
  };

  if (loading) return <div className="loading">Drafting your adventure story...</div>;
  if (!story) return <div className="error">Failed to generate story.</div>;

  return (
    <div className="story-reader-container">
      <header className="story-header">
        <h1>{story.title}</h1>
        <Link to="/story" className="btn btn-secondary">Back to Library</Link>
      </header>

      <div className="story-book">
        <div className="story-intro">
          <p>{story.introduction}</p>
        </div>

        <div className="story-prompt">
          <h3>{story.question}</h3>
          
          <div className="choices-grid">
            {story.choices.map(c => {
              let choiceClass = 'choice-card';
              if (submitted) {
                if (c.id === story.correct_choice) choiceClass += ' correct';
                else if (c.id === selectedChoice) choiceClass += ' incorrect';
              } else if (c.id === selectedChoice) {
                choiceClass += ' selected';
              }

              return (
                <button
                  key={c.id}
                  className={choiceClass}
                  onClick={() => handleChoiceClick(c.id)}
                  disabled={submitted}
                >
                  <span className="choice-id">{c.id}</span>
                  <p className="choice-text">{c.text}</p>
                </button>
              );
            })}
          </div>

          {!submitted ? (
            <button
              className="btn btn-primary submit-choice"
              onClick={handleSubmit}
              disabled={!selectedChoice}
            >
              Make Your Decision
            </button>
          ) : (
            <div className={`choice-feedback-box ${isCorrect ? 'correct' : 'incorrect'}`}>
              <h3>{isCorrect ? 'Success! 🎉' : 'Failure... 💥'}</h3>
              <p className="feedback-explanation">
                <strong>Why:</strong> {story.explanations[selectedChoice]}
              </p>
              {isCorrect ? (
                <div className="success-footer">
                  <p>Excellent physics reasoning! You navigated the scenario perfectly.</p>
                  <Link to="/story" className="btn btn-primary">Return to Library</Link>
                </div>
              ) : (
                <div className="failure-footer">
                  <button className="btn btn-secondary" onClick={() => {
                    setSelectedChoice(null);
                    setSubmitted(false);
                    setIsCorrect(false);
                  }}>
                    Try Again
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default StoryReader;
