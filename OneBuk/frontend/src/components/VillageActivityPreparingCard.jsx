import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Sparkles, Cpu, Clock, CheckCircle2, AlertCircle, ArrowRight, MessageSquare } from 'lucide-react';

export default function VillageActivityPreparingCard({
  activityType = 'simulation', // simulation, quiz, game, challenge
  topicLabel = 'Active Topic',
  topicId,
  conceptId = 'CONCEPT_01',
  bookId = 'science',
  onReady
}) {
  const navigate = useNavigate();
  const [jobStatus, setJobStatus] = useState('GENERATING');
  const [jobStep, setJobStep] = useState(1); // 1: Planning, 2: Gemma 3 1B Synthesis, 3: Physical Validation, 4: Ready
  const [error, setError] = useState(null);

  const typeConfig = {
    simulation: { icon: '🧪', title: 'Interactive Simulation is Being Prepared', desc: 'Village is constructing a real-time interactive physics model tailored to this concept.' },
    quiz: { icon: '🎯', title: 'Dynamic Adaptive Quiz is Being Prepared', desc: 'Village is generating non-repeating diagnostic questions and misconception probes.' },
    game: { icon: '🎮', title: 'Subject Mini-Game is Being Prepared', desc: 'Village is compiling concept matching mechanics and arcade memory drills.' },
    challenge: { icon: '⚡', title: 'Peer Challenge Arena is Being Prepared', desc: 'Village is configuring peer ghost records and difficulty ladders.' }
  };

  const currentType = typeConfig[activityType.toLowerCase()] || typeConfig.simulation;

  useEffect(() => {
    let interval = null;

    const requestAndPoll = async () => {
      try {
        // Trigger Village generation request
        const res = await axios.post('/api/village/request', {
          book_id: bookId,
          topic_id: topicId,
          concept_id: conceptId,
          activity_type: activityType.toUpperCase(),
          priority: 1
        });

        const jobId = res.data.job_id;

        // Poll job status every 1.5 seconds
        interval = setInterval(async () => {
          try {
            const checkRes = await axios.get(`/api/village/jobs/${jobId}`);
            const status = checkRes.data.status;
            setJobStatus(status);

            if (status === 'PLANNING') setJobStep(1);
            else if (status === 'GENERATING') setJobStep(2);
            else if (status === 'VALIDATING') setJobStep(3);
            else if (status === 'COMPLETED') {
              setJobStep(4);
              clearInterval(interval);
              if (onReady) onReady();
            } else if (status === 'FAILED') {
              setError(checkRes.data.error || 'Activity generation failed');
              clearInterval(interval);
            }
          } catch (_) {}
        }, 1500);

      } catch (err) {
        console.warn('Village activity request error:', err);
        // Show honest error state instead of faking progress
        setError('Village production engine is currently unavailable. Please try again later.');
        setJobStatus('FAILED');
      }
    };

    requestAndPoll();

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [activityType, topicId, conceptId, bookId, onReady]);

  return (
    <div style={{
      maxWidth: '680px',
      margin: '3rem auto',
      padding: '2.5rem',
      background: 'var(--ob-bg-card, #131A28)',
      border: '1px solid rgba(76, 125, 255, 0.35)',
      borderRadius: '20px',
      boxShadow: '0 16px 40px rgba(0,0,0,0.45)',
      display: 'flex',
      flexDirection: 'column',
      gap: '1.75rem',
      textAlign: 'center',
      position: 'relative',
      overflow: 'hidden'
    }}>
      {/* Background Glow */}
      <div style={{
        position: 'absolute',
        top: '-40%',
        left: '50%',
        transform: 'translateX(-50%)',
        width: '320px',
        height: '220px',
        background: 'radial-gradient(circle, rgba(76, 125, 255, 0.22) 0%, transparent 70%)',
        pointerEvents: 'none'
      }} />

      {/* Header Icon */}
      <div style={{
        width: '68px',
        height: '68px',
        borderRadius: '50%',
        background: 'rgba(76, 125, 255, 0.12)',
        border: '1px solid rgba(76, 125, 255, 0.3)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: '2rem',
        margin: '0 auto'
      }}>
        {currentType.icon}
      </div>

      <div>
        <span style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: '6px',
          padding: '3px 10px',
          borderRadius: '12px',
          background: 'rgba(56, 189, 248, 0.12)',
          border: '1px solid rgba(56, 189, 248, 0.3)',
          color: '#38bdf8',
          fontSize: '0.74rem',
          fontWeight: 800,
          textTransform: 'uppercase',
          letterSpacing: '0.8px',
          marginBottom: '0.75rem'
        }}>
          <Cpu size={12} /> Village Production Engine • Priority Queue
        </span>
        <h2 style={{ fontSize: '1.45rem', fontWeight: 800, color: '#ffffff', margin: '0 0 0.5rem 0' }}>
          {currentType.title}
        </h2>
        <p style={{ fontSize: '0.92rem', color: '#94a3b8', margin: 0, lineHeight: 1.5 }}>
          {currentType.desc}
        </p>
        <div style={{ fontSize: '0.82rem', color: '#38bdf8', marginTop: '6px', fontWeight: 600 }}>
          Topic: <strong>{topicLabel}</strong> • Concept: <code>{conceptId}</code>
        </div>
      </div>

      {/* 4-Step Pipeline Visualizer */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gap: '8px',
        background: 'rgba(0,0,0,0.25)',
        padding: '12px 14px',
        borderRadius: '12px',
        border: '1px solid rgba(255,255,255,0.06)'
      }}>
        {[
          { num: 1, label: 'Planning' },
          { num: 2, label: 'Gemma 3 1B' },
          { num: 3, label: 'Physics Gate' },
          { num: 4, label: 'Ready' }
        ].map(step => {
          const isDone = jobStep > step.num || jobStatus === 'COMPLETED';
          const isCurrent = jobStep === step.num && jobStatus !== 'COMPLETED';
          return (
            <div key={step.num} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' }}>
              <div style={{
                width: '26px',
                height: '26px',
                borderRadius: '50%',
                background: isDone ? '#10b981' : isCurrent ? '#38bdf8' : 'rgba(255,255,255,0.08)',
                color: '#ffffff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '0.72rem',
                fontWeight: 800,
                boxShadow: isCurrent ? '0 0 10px rgba(56, 189, 248, 0.6)' : 'none',
                transition: 'all 0.2s ease'
              }}>
                {isDone ? '✓' : step.num}
              </div>
              <span style={{ fontSize: '0.68rem', color: isDone ? '#10b981' : isCurrent ? '#ffffff' : '#64748b', fontWeight: 600 }}>
                {step.label}
              </span>
            </div>
          );
        })}
      </div>

      {/* Action / Alternative Path */}
      <div style={{ display: 'flex', justifyContent: 'center', gap: '1rem', flexWrap: 'wrap' }}>
        {jobStatus === 'COMPLETED' ? (
          <button
            onClick={() => window.location.reload()}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: '#10b981',
              color: '#ffffff',
              border: 'none',
              borderRadius: '10px',
              padding: '10px 22px',
              fontSize: '0.9rem',
              fontWeight: 700,
              cursor: 'pointer'
            }}
          >
            <span>Launch Activity Now</span>
            <ArrowRight size={16} />
          </button>
        ) : (
          <button
            onClick={() => navigate(`/learn/${conceptId}`)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(76, 125, 255, 0.15)',
              border: '1px solid rgba(76, 125, 255, 0.35)',
              color: '#38bdf8',
              borderRadius: '10px',
              padding: '10px 20px',
              fontSize: '0.88rem',
              fontWeight: 600,
              cursor: 'pointer',
              transition: 'background 0.15s ease'
            }}
          >
            <MessageSquare size={16} />
            <span>Discuss Concept with Coach in Learn While Preparing</span>
            <ArrowRight size={15} />
          </button>
        )}
      </div>
    </div>
  );
}