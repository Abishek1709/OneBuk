import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './story.css';

const StoryLibrary = () => {
  const { activeContext } = useTopic();
  const [library, setLibrary] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchLibrary = async () => {
      try {
        const res = await api.get('/api/story/library');
        if (res.data.status === 'success') {
          setLibrary(res.data.library);
        }
      } catch (err) {
        console.error(err);
        setError("Failed to load story library.");
      } finally {
        setLoading(false);
      }
    };
    fetchLibrary();
  }, []);

  if (loading) return <div className="loading">Entering the Library...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="story-library-container">
      <header className="story-header">
        <h1>Story Mode</h1>
        <p>Choose a concept to experience it as an interactive sci-fi or adventure story.</p>
      </header>

      <div className="story-grid">
        {library.map(item => (
          <div key={item.concept_id} className="story-card">
            <h3>{item.label}</h3>
            <span className="topic-badge">{item.topic || 'General'}</span>
            <div className="card-actions">
              <Link to={`/story/read/${item.concept_id}`} className="btn btn-primary">
                Play Story
              </Link>
            </div>
          </div>
        ))}

        {library.length === 0 && (
          <div className="empty-library">
            <p>No concepts found. Upload a book source to load the library!</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default StoryLibrary;
