import React, { useState, useEffect, useRef } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Heart, Play, Pause, RotateCcw, ArrowLeft, Sparkles, CheckCircle2, Eye, Wind } from 'lucide-react';
import { brambleWellness } from '../desktop_pet/BrambleWellnessService';
import { brambleAudio } from '../desktop_pet/BrambleAudio';

export default function MindfulPause() {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [exercises, setExercises] = useState([]);
  const [activeExerciseIndex, setActiveExerciseIndex] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [currentPhaseIndex, setCurrentPhaseIndex] = useState(0);
  const [phaseSecondsLeft, setPhaseSecondsLeft] = useState(4);
  const [cycleCount, setCycleCount] = useState(0);
  const [completedNotice, setCompletedNotice] = useState(null);

  const timerRef = useRef(null);

  useEffect(() => {
    axios.get('/api/pause/exercises').then(res => {
      if (res.data?.exercises) setExercises(res.data.exercises);
    }).catch(e => console.warn('Exercises fetch error:', e));

    return () => clearInterval(timerRef.current);
  }, []);

  const activeExercise = exercises[activeExerciseIndex] || {
    title: 'Box Breathing (4-4-4-4)',
    phases: [
      { action: 'Inhale', seconds: 4, instruction: 'Breathe in slowly through your nose...' },
      { action: 'Hold', seconds: 4, instruction: 'Gently hold your breath...' },
      { action: 'Exhale', seconds: 4, instruction: 'Slowly exhale through parted lips...' },
      { action: 'Hold', seconds: 4, instruction: 'Rest calm and empty...' }
    ]
  };

  useEffect(() => {
    if (isRunning) {
      timerRef.current = setInterval(() => {
        setPhaseSecondsLeft(prev => {
          if (prev <= 1) {
            // Next phase
            setCurrentPhaseIndex(pIdx => {
              const nextPhase = (pIdx + 1) % activeExercise.phases.length;
              if (nextPhase === 0) {
                setCycleCount(c => c + 1);
                brambleAudio.play('chime');
              }
              return nextPhase;
            });
            return activeExercise.phases[(currentPhaseIndex + 1) % activeExercise.phases.length]?.seconds || 4;
          }
          return prev - 1;
        });
      }, 1000);
    } else {
      clearInterval(timerRef.current);
    }
    return () => clearInterval(timerRef.current);
  }, [isRunning, activeExercise, currentPhaseIndex]);

  const currentPhase = activeExercise.phases[currentPhaseIndex] || activeExercise.phases[0];

  const handleToggleTimer = () => {
    if (!isRunning) {
      brambleAudio.play('chime');
      setPhaseSecondsLeft(currentPhase.seconds);
    }
    setIsRunning(!isRunning);
  };

  const handleReset = () => {
    setIsRunning(false);
    setCurrentPhaseIndex(0);
    setPhaseSecondsLeft(activeExercise.phases[0]?.seconds || 4);
    setCycleCount(0);
  };

  const handleCompleteSession = async () => {
    setIsRunning(false);
    brambleWellness.logEyeStretch();
    brambleAudio.play('chime');

    try {
      const res = await axios.post('/api/pause/complete', {
        exercise_id: activeExercise.id || 'box-breathing',
        duration_seconds: cycleCount * 16,
        reflection: 'Completed refreshing breathing session with Bramble!'
      });
      if (res.data) {
        setCompletedNotice(res.data);
        setTimeout(() => setCompletedNotice(null), 5000);
      }
    } catch (e) {
      console.error('Pause complete error:', e);
    }
  };

  // Breathing orb scale calculation based on phase action
  const isExpanding = currentPhase.action === 'Inhale';
  const isContracting = currentPhase.action === 'Exhale';

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 30%, #064e3b 0%, #090d16 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center'
    }}>
      <div style={{ maxWidth: '800px', width: '100%' }}>
        {/* Top Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
          <button
            onClick={() => navigate('/')}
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

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(52, 211, 153, 0.15)', color: '#34d399', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
            <span>🧘 Ergonomic Reset</span>
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Mindful Pause 🌿
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '540px', margin: '0 auto' }}>
            When problem sets feel intense, reset your cognitive state. Science shows 2 minutes of rhythmic diaphragmatic breathing restores working memory.
          </p>
        </div>

        {/* Protocol Selector Tabs */}
        <div style={{ display: 'flex', gap: '8px', justifyContent: 'center', flexWrap: 'wrap', marginBottom: '2.5rem' }}>
          {exercises.map((ex, i) => (
            <button
              key={ex.id}
              onClick={() => {
                setActiveExerciseIndex(i);
                handleReset();
              }}
              style={{
                padding: '8px 18px',
                borderRadius: '20px',
                border: activeExerciseIndex === i ? '1px solid #34d399' : '1px solid rgba(255,255,255,0.08)',
                background: activeExerciseIndex === i ? 'rgba(52, 211, 153, 0.2)' : 'rgba(255,255,255,0.03)',
                color: activeExerciseIndex === i ? '#34d399' : '#94a3b8',
                fontWeight: 700,
                fontSize: '0.85rem',
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              {ex.title}
            </button>
          ))}
        </div>

        {completedNotice && (
          <div style={{ background: 'rgba(52, 211, 153, 0.2)', border: '1px solid #34d399', borderRadius: '16px', padding: '14px 20px', color: '#34d399', fontWeight: 700, textAlign: 'center', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}>
            <CheckCircle2 size={20} />
            {completedNotice.dragon_mood_boost} • +{completedNotice.wellness_points} Wellness Points earned!
          </div>
        )}

        {/* Central Breathing Orb Stage */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.85)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(52, 211, 153, 0.25)',
          borderRadius: '32px',
          padding: '3rem 2rem',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: '0 20px 50px rgba(0,0,0,0.5)',
          position: 'relative'
        }}>
          {/* Pulsing Breathing Ring */}
          <div style={{
            position: 'relative',
            width: '240px',
            height: '240px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            marginBottom: '2rem'
          }}>
            {/* Outer Radiant Glow */}
            <div style={{
              position: 'absolute',
              width: '100%',
              height: '100%',
              borderRadius: '50%',
              background: 'radial-gradient(circle, rgba(52, 211, 153, 0.2) 0%, transparent 70%)',
              transform: isExpanding ? 'scale(1.3)' : isContracting ? 'scale(0.85)' : 'scale(1.05)',
              transition: `transform ${currentPhase.seconds}s ease-in-out`
            }} />

            {/* Inner Animated Sphere */}
            <div style={{
              width: '180px',
              height: '180px',
              borderRadius: '50%',
              background: isExpanding
                ? 'radial-gradient(circle at 30% 30%, #34d399 0%, #059669 100%)'
                : isContracting
                ? 'radial-gradient(circle at 30% 30%, #38bdf8 0%, #0284c7 100%)'
                : 'radial-gradient(circle at 30% 30%, #10b981 0%, #047857 100%)',
              boxShadow: '0 0 40px rgba(52, 211, 153, 0.5), inset 0 2px 10px rgba(255,255,255,0.4)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              transform: isExpanding ? 'scale(1.22)' : isContracting ? 'scale(0.78)' : 'scale(1.0)',
              transition: `transform ${currentPhase.seconds}s ease-in-out`,
              color: '#ffffff'
            }}>
              <div style={{ fontSize: '1.4rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px' }}>
                {isRunning ? currentPhase.action : 'Ready'}
              </div>
              <div style={{ fontSize: '2.2rem', fontWeight: 900, marginTop: '2px' }}>
                {isRunning ? `${phaseSecondsLeft}s` : 'Start'}
              </div>
            </div>
          </div>

          {/* Phase Instruction */}
          <div style={{ textAlign: 'center', maxWidth: '420px', marginBottom: '1.8rem' }}>
            <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#f8fafc', marginBottom: '6px' }}>
              {isRunning ? currentPhase.instruction : 'Click Start to begin your guided reset cycle.'}
            </div>
            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
              Completed Cycles: <strong style={{ color: '#34d399' }}>{cycleCount}</strong> • Bramble is breathing with you
            </div>
          </div>

          {/* Control Buttons */}
          <div style={{ display: 'flex', gap: '14px', alignItems: 'center' }}>
            <button
              onClick={handleToggleTimer}
              style={{
                background: isRunning
                  ? 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)'
                  : 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                border: 'none',
                color: '#ffffff',
                padding: '12px 28px',
                borderRadius: '16px',
                fontWeight: 800,
                fontSize: '1rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: '0 10px 25px rgba(16, 185, 129, 0.35)'
              }}
            >
              {isRunning ? <Pause size={18} /> : <Play size={18} />}
              {isRunning ? 'Pause' : 'Start Session'}
            </button>

            <button
              onClick={handleReset}
              style={{
                background: 'rgba(255,255,255,0.06)',
                border: '1px solid rgba(255,255,255,0.12)',
                color: '#cbd5e1',
                padding: '12px 18px',
                borderRadius: '16px',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '0.9rem',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}
            >
              <RotateCcw size={16} />
              Reset
            </button>

            {cycleCount > 0 && (
              <button
                onClick={handleCompleteSession}
                style={{
                  background: 'linear-gradient(135deg, #ec4899 0%, #d946ef 100%)',
                  border: 'none',
                  color: '#ffffff',
                  padding: '12px 22px',
                  borderRadius: '16px',
                  cursor: 'pointer',
                  fontWeight: 700,
                  fontSize: '0.9rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px'
                }}
              >
                <CheckCircle2 size={18} />
                Finish & Log
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
