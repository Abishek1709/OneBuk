import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { Link } from 'react-router-dom';
import api from '../../api/axios';
import './timemachine.css';

const TimelineView = () => {
  const { activeContext } = useTopic();
  const [forecast, setForecast] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchForecast = async () => {
      try {
        const res = await api.get('/api/timemachine/forecast');
        if (res.data.status === 'success') {
          setForecast(res.data.forecast);
        }
      } catch (err) {
        console.error(err);
        setError("Failed to load timeline forecast.");
      } finally {
        setLoading(false);
      }
    };
    fetchForecast();
  }, []);

  if (loading) return <div className="loading">Consulting Time Machine...</div>;
  if (error) return <div className="error">{error}</div>;

  return (
    <div className="timemachine-container">
      <header className="timemachine-header">
        <h1>Decay Timeline</h1>
        <p>See when your concepts will fade from memory. Rescue them before they collapse.</p>
        <div className="header-actions">
          <Link to="/timemachine/rescue" className="btn btn-primary">Go to Rescue List</Link>
        </div>
      </header>

      <div className="timeline-grid">
        {forecast.map(item => {
          const urgencyClass = item.days_until_rescue === 0 ? 'critical' : item.days_until_rescue <= 2 ? 'warning' : 'safe';
          
          return (
            <div key={item.concept_id} className={`timeline-card ${urgencyClass}`}>
              <div className="card-header">
                <h3>{item.label}</h3>
                <span className="topic-badge">{item.topic || 'General'}</span>
              </div>
              
              <div className="mastery-status">
                <div className="metric">
                  <span className="label">Current Mastery</span>
                  <span className="value">{Math.round(item.current_level * 100)}%</span>
                </div>
                <div className="metric">
                  <span className="label">Days until decay</span>
                  <span className="value highlight">
                    {item.days_until_rescue > 14 ? '14+' : item.days_until_rescue === 0 ? 'Today!' : `${item.days_until_rescue}d`}
                  </span>
                </div>
              </div>

              <div className="decay-graph">
                <span className="graph-label">14-Day Prediction:</span>
                <div className="bars-container">
                  {item.decay_curve.map((curve, idx) => {
                    const barHeight = Math.round(curve.level * 100);
                    const color = curve.level >= 0.7 ? '#4ade80' : curve.level >= 0.5 ? '#facc15' : '#f87171';
                    return (
                      <div key={idx} className="graph-bar-wrapper" title={`Day ${curve.day}: ${barHeight}%`}>
                        <div className="graph-bar" style={{ height: `${barHeight}%`, backgroundColor: color }}></div>
                        {curve.day % 2 === 0 && <span className="bar-day">{curve.day}</span>}
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="card-footer">
                <Link to={`/learn/${item.concept_id}`} className="btn btn-secondary btn-sm">Start Rescue Session</Link>
              </div>
            </div>
          );
        })}

        {forecast.length === 0 && (
          <div className="empty-timeline">
            <p>You haven't mastered any concepts yet. Learn a concept to track it in the Time Machine!</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default TimelineView;
