import React, { useState, useEffect } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Radio, Volume2, Play, Pause, ArrowLeft, Send, Sparkles, Mic, Bell, Disc } from 'lucide-react';

export default function ClassRadio() {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [stations, setStations] = useState([]);
  const [selectedStationIndex, setSelectedStationIndex] = useState(0);
  const [broadcasts, setBroadcasts] = useState([]);
  const [isPlaying, setIsPlaying] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newTranscript, setNewTranscript] = useState('');
  const [newPriority, setNewPriority] = useState('Class Announcement');
  const [showSendModal, setShowSendModal] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRadioData();
    return () => {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
    };
  }, []);

  const fetchRadioData = async () => {
    setLoading(true);
    try {
      const [stationsRes, bcRes] = await Promise.all([
        axios.get('/api/radio/stations').catch(() => ({ data: { stations: [] } })),
        axios.get('/api/radio/broadcasts').catch(() => ({ data: { broadcasts: [] } }))
      ]);
      if (stationsRes.data?.stations) setStations(stationsRes.data.stations);
      if (bcRes.data?.broadcasts) setBroadcasts(bcRes.data.broadcasts);
    } catch (e) {
      console.warn('Radio data fetch error:', e);
    } finally {
      setLoading(false);
    }
  };

  const activeStation = stations[selectedStationIndex] || {
    name: 'Morning Science Dispatch',
    frequency: '98.4 MHz',
    active_show: 'The Voltage Paradox',
    host: 'Dr. Aris Thorne'
  };

  const activeBroadcast = broadcasts.find(b => b.station_id === activeStation.id) || broadcasts[0];

  const handleTogglePlay = () => {
    if (!window.speechSynthesis) return;

    if (isPlaying) {
      window.speechSynthesis.cancel();
      setIsPlaying(false);
    } else {
      window.speechSynthesis.cancel();
      const text = activeBroadcast?.transcript || `Tuning into ${activeStation.name} on ${activeStation.frequency}.`;
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.95;
      utterance.pitch = selectedStationIndex === 2 ? 0.85 : 1.0; // Deeper tone for Lo-Fi host
      utterance.onend = () => setIsPlaying(false);
      utterance.onerror = () => setIsPlaying(false);

      window.speechSynthesis.speak(utterance);
      setIsPlaying(true);
    }
  };

  const handleSendBroadcast = async (e) => {
    e.preventDefault();
    if (!newTitle.trim() || !newTranscript.trim()) return;

    try {
      const res = await axios.post('/api/radio/broadcast', {
        station_id: activeStation.id,
        title: newTitle.trim(),
        transcript: newTranscript.trim(),
        priority: newPriority,
        author: localStorage.getItem('student_name') || 'Teacher Console'
      });
      if (res.data?.broadcast) {
        setBroadcasts(prev => [res.data.broadcast, ...prev]);
        setShowSendModal(false);
        setNewTitle('');
        setNewTranscript('');
      }
    } catch (e) {
      console.error('Broadcast error:', e);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 0%, #3b0764 0%, #090d16 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc'
    }}>
      <div style={{ maxWidth: '950px', margin: '0 auto' }}>
        {/* Top Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
          <button
            onClick={() => {
              if (window.speechSynthesis) window.speechSynthesis.cancel();
              navigate('/');
            }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid rgba(255,255,255,0.12)',
              color: '#cbd5e1',
              padding: '8px 16px',
              borderRadius: '12px',
              cursor: 'pointer',
              fontSize: '0.85rem'
            }}
          >
            <ArrowLeft size={16} />
            Back to OS
          </button>

          <button
            onClick={() => setShowSendModal(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'linear-gradient(135deg, #a855f7 0%, #7c3aed 100%)',
              border: 'none',
              color: '#ffffff',
              padding: '10px 18px',
              borderRadius: '14px',
              cursor: 'pointer',
              fontWeight: 700,
              fontSize: '0.85rem',
              boxShadow: '0 8px 20px rgba(168, 85, 247, 0.35)'
            }}
          >
            <Radio size={16} />
            Transmit Broadcast
          </button>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Class Radio 📻
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '580px', margin: '0 auto' }}>
            Local mesh audio broadcasts, daily curriculum dispatches, and ambient study frequencies transmitted across the student network.
          </p>
        </div>

        {/* Retro-Futuristic Radio Tuner Box */}
        <div style={{
          background: 'linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%)',
          border: '2px solid rgba(168, 85, 247, 0.35)',
          borderRadius: '28px',
          padding: '2.2rem',
          marginBottom: '2.5rem',
          boxShadow: '0 20px 50px rgba(0,0,0,0.6)',
          position: 'relative'
        }}>
          {/* Amber Dial Display */}
          <div style={{
            background: '#090d16',
            border: '1px solid rgba(245, 158, 11, 0.3)',
            borderRadius: '20px',
            padding: '1.5rem 2rem',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '1.5rem',
            boxShadow: 'inset 0 2px 10px rgba(0,0,0,0.8)'
          }}>
            <div>
              <div style={{ fontSize: '0.75rem', color: '#f59e0b', fontWeight: 700, letterSpacing: '1px', textTransform: 'uppercase' }}>
                TUNED FREQUENCY
              </div>
              <div style={{ fontSize: '2.4rem', fontWeight: 900, color: '#fbbf24', fontFamily: 'monospace', letterSpacing: '1px' }}>
                {activeStation.frequency}
              </div>
              <div style={{ fontSize: '0.9rem', color: '#e2e8f0', fontWeight: 700, marginTop: '2px' }}>
                {activeStation.name}
              </div>
            </div>

            {/* Glowing Vacuum Tube / Disc Animation */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <div style={{
                width: '64px',
                height: '64px',
                borderRadius: '50%',
                background: isPlaying ? 'radial-gradient(circle, #f59e0b 0%, #78350f 100%)' : '#1e293b',
                boxShadow: isPlaying ? '0 0 30px rgba(245, 158, 11, 0.7)' : 'none',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                animation: isPlaying ? 'spin 6s linear infinite' : 'none'
              }}>
                <Disc size={32} color={isPlaying ? '#ffffff' : '#64748b'} />
              </div>

              <button
                onClick={handleTogglePlay}
                style={{
                  width: '56px',
                  height: '56px',
                  borderRadius: '50%',
                  background: isPlaying ? '#ef4444' : '#10b981',
                  border: 'none',
                  color: '#ffffff',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'pointer',
                  boxShadow: '0 8px 20px rgba(0,0,0,0.4)'
                }}
              >
                {isPlaying ? <Pause size={24} /> : <Play size={24} />}
              </button>
            </div>
          </div>

          {/* Station Selector Bar */}
          <div style={{ display: 'flex', gap: '10px', overflowX: 'auto', paddingBottom: '6px' }}>
            {stations.map((s, idx) => (
              <button
                key={s.id}
                onClick={() => {
                  if (window.speechSynthesis) window.speechSynthesis.cancel();
                  setIsPlaying(false);
                  setSelectedStationIndex(idx);
                }}
                style={{
                  flex: 1,
                  minWidth: '200px',
                  background: selectedStationIndex === idx ? 'rgba(168, 85, 247, 0.25)' : 'rgba(255,255,255,0.04)',
                  border: selectedStationIndex === idx ? '1px solid #c084fc' : '1px solid rgba(255,255,255,0.08)',
                  borderRadius: '16px',
                  padding: '12px 14px',
                  color: '#f8fafc',
                  textAlign: 'left',
                  cursor: 'pointer',
                  transition: 'all 0.2s'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <span style={{ fontSize: '0.8rem', fontWeight: 800, color: '#fbbf24' }}>{s.frequency}</span>
                  <span style={{ fontSize: '1.2rem' }}>{s.icon}</span>
                </div>
                <div style={{ fontSize: '0.9rem', fontWeight: 700, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {s.name}
                </div>
                <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginTop: '2px' }}>
                  Host: {s.host}
                </div>
              </button>
            ))}
          </div>

          {/* Currently Playing Broadcast Banner */}
          {activeBroadcast && (
            <div style={{ marginTop: '1.5rem', background: 'rgba(0,0,0,0.3)', borderRadius: '16px', padding: '1.2rem', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#c084fc', textTransform: 'uppercase' }}>
                  ON AIR: {activeBroadcast.title}
                </span>
                <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                  Duration: {activeBroadcast.audio_duration}
                </span>
              </div>
              <p style={{ fontSize: '0.88rem', color: '#cbd5e1', lineHeight: '1.6', margin: 0 }}>
                "{activeBroadcast.transcript}"
              </p>
            </div>
          )}
        </div>

        {/* Broadcast Bulletin Board */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.8)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255,255,255,0.08)',
          borderRadius: '24px',
          padding: '1.8rem'
        }}>
          <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: '0 0 1rem 0', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Bell size={18} color="#fbbf24" />
            Class Broadcast Bulletin ({broadcasts.length})
          </h3>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {broadcasts.map(b => (
              <div
                key={b.id}
                style={{
                  background: 'rgba(255,255,255,0.03)',
                  padding: '14px 16px',
                  borderRadius: '16px',
                  border: '1px solid rgba(255,255,255,0.05)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '6px'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <strong style={{ fontSize: '0.95rem', color: '#f8fafc' }}>{b.title}</strong>
                  <span style={{
                    fontSize: '0.7rem',
                    fontWeight: 700,
                    color: b.priority === 'Curriculum Focus' ? '#38bdf8' : '#fbbf24',
                    background: 'rgba(255,255,255,0.06)',
                    padding: '3px 8px',
                    borderRadius: '8px'
                  }}>
                    {b.priority}
                  </span>
                </div>
                <p style={{ fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.5, margin: 0 }}>
                  {b.transcript}
                </p>
                <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                  Transmitted by {b.author} • {b.timestamp} • {b.frequency}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Transmit Modal */}
      {showSendModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0,0,0,0.7)',
          backdropFilter: 'blur(10px)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          zIndex: 1000,
          padding: '1rem'
        }}>
          <div style={{
            background: '#0f172a',
            border: '1px solid rgba(255,255,255,0.12)',
            borderRadius: '24px',
            padding: '2rem',
            maxWidth: '520px',
            width: '100%'
          }}>
            <h2 style={{ fontSize: '1.4rem', fontWeight: 800, margin: '0 0 1rem 0' }}>Transmit Class Broadcast</h2>
            <form onSubmit={handleSendBroadcast} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Broadcast Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Concept of the Day: Lenz's Law"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px',
                    color: '#ffffff',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Priority Tag</label>
                <select
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value)}
                  style={{
                    width: '100%',
                    background: '#1e293b',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px',
                    color: '#ffffff'
                  }}
                >
                  <option value="Curriculum Focus">Curriculum Focus</option>
                  <option value="Class Announcement">Class Announcement</option>
                  <option value="School Event">School Event</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '4px' }}>Spoken Transcript</label>
                <textarea
                  required
                  rows={4}
                  placeholder="Enter the speech text to be broadcast across the classroom stations..."
                  value={newTranscript}
                  onChange={(e) => setNewTranscript(e.target.value)}
                  style={{
                    width: '100%',
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '10px',
                    padding: '10px',
                    color: '#ffffff',
                    resize: 'none',
                    boxSizing: 'border-box'
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={() => setShowSendModal(false)}
                  style={{
                    background: 'transparent',
                    border: '1px solid rgba(255,255,255,0.15)',
                    color: '#cbd5e1',
                    padding: '8px 16px',
                    borderRadius: '10px',
                    cursor: 'pointer'
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{
                    background: 'linear-gradient(135deg, #a855f7 0%, #7c3aed 100%)',
                    border: 'none',
                    color: '#ffffff',
                    padding: '8px 20px',
                    borderRadius: '10px',
                    fontWeight: 700,
                    cursor: 'pointer'
                  }}
                >
                  Transmit Now
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
