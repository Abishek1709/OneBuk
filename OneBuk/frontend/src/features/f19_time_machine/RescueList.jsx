import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './timemachine.css';

const RescueList = () => {
  const [rescueList, setRescueList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchRescueList = async () => {
      try {
        const res = await api.get('/api/timemachine/today');
        if (res.data.status === 'success') {
          setRescueList(res.data.rescue_list);
        }
      } catch (err) {
        console.error(err);
        setError("Failed to load today's rescue list.");
      } finally {
        setLoading(false);
      }
    };
    fetchRescueList();
  }, []);

  if (loading) return <div className="loading">Gathering concepts needing rescue...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="timemachine-container">
      <header className="timemachine-header">
        <h1>Rescue List</h1>
        <p>These concepts are fading or have already dropped below critical thresholds. Prevent decay now!</p>
        <div className="header-actions">
          <Link to="/timemachine" className="btn btn-secondary">Back to Timeline</Link>
        </div>
      </header>

      <div className="rescue-list">
        {rescueList.map(item => (
          <div key={item.concept_id} className="rescue-row">
            <div className="concept-info">
              <h3>{item.label}</h3>
              <span className="topic-badge">{item.topic || 'General'}</span>
            </div>
            
            <div className="mastery-info">
              <span className="label">Current Mastery</span>
              <span className="value critical">{Math.round(item.current_level * 100)}%</span>
            </div>

            <div className="action-info">
              <Link to={`/learn/${item.concept_id}`} className="btn btn-primary">Rescue Now</Link>
            </div>
          </div>
        ))}

        {rescueList.length === 0 && (
          <div className="success-box">
            <h2>All quiet! 🎉</h2>
            <p>None of your concepts are in critical danger today. Good job maintaining your cognitive state!</p>
            <Link to="/timemachine" className="btn btn-primary" style={{ marginTop: '1rem', display: 'inline-block' }}>View Forecast</Link>
          </div>
        )}
      </div>
    </div>
  );
};

export default RescueList;
