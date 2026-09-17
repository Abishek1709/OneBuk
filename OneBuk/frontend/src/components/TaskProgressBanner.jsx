import React, { useState, useEffect } from 'react';
import axios from 'axios';

const STATUS_COLORS = {
  CREATED: { bg: 'rgba(59, 130, 246, 0.15)', text: '#60a5fa', border: 'rgba(59, 130, 246, 0.3)' },
  ACTIVE: { bg: 'rgba(59, 130, 246, 0.15)', text: '#60a5fa', border: 'rgba(59, 130, 246, 0.3)' },
  IN_PROGRESS: { bg: 'rgba(168, 85, 247, 0.15)', text: '#c084fc', border: 'rgba(168, 85, 247, 0.3)' },
  PAUSED: { bg: 'rgba(245, 158, 11, 0.15)', text: '#fbbf24', border: 'rgba(245, 158, 11, 0.3)' },
  COMPLETED: { bg: 'rgba(16, 185, 129, 0.15)', text: '#34d399', border: 'rgba(16, 185, 129, 0.3)' },
  ABANDONED: { bg: 'rgba(239, 68, 68, 0.15)', text: '#f87171', border: 'rgba(239, 68, 68, 0.3)' },
  BLOCKED: { bg: 'rgba(239, 68, 68, 0.15)', text: '#f87171', border: 'rgba(239, 68, 68, 0.3)' },
};

const TaskProgressBanner = ({ studentId = '1', conceptId = 'EC_01', onTaskUpdate }) => {
  const [task, setTask] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  const fetchTask = async () => {
    try {
      setLoading(true);
      const res = await axios.get(`/api/v1/tasks/${studentId}/current`);
      if (res.data && res.data.has_active_task && res.data.task) {
        setTask(res.data.task);
      } else {
        setTask(null);
      }
    } catch (err) {
      console.debug('Task fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTask();
  }, [studentId, conceptId]);

  const handleStartTask = async () => {
    try {
      setActionLoading(true);
      const taskId = `SIM_${conceptId}_01`;
      const res = await axios.post('/api/v1/tasks/start', {
        student_id: parseInt(studentId, 10) || 1,
        task_id: taskId,
        session_id: 'sess_default',
      });
      const taskInst = res.data?.task || res.data;
      if (taskInst && taskInst.instance_id) {
        setTask(taskInst);
        if (onTaskUpdate) onTaskUpdate(taskInst);
      }
    } catch (err) {
      console.error('Failed to start task:', err);
    } finally {
      setActionLoading(false);
    }
  };

  const handleTransition = async (actionStr, payload = {}) => {
    if (!task || !task.instance_id) return;
    try {
      setActionLoading(true);
      const res = await axios.post(`/api/v1/tasks/${task.instance_id}/transition`, {
        action: actionStr,
        payload,
      });
      const updatedTask = res.data?.task;
      if (updatedTask) {
        if (updatedTask.state === 'COMPLETED' || updatedTask.state === 'ABANDONED') {
          setTask(null);
        } else {
          setTask(updatedTask);
        }
        if (onTaskUpdate) onTaskUpdate(updatedTask);
      }
    } catch (err) {
      console.error('Task transition error:', err);
    } finally {
      setActionLoading(false);
    }
  };

  const currentState = task?.state || task?.status || 'ACTIVE';
  const isPaused = currentState === 'PAUSED';
  const statusTheme = STATUS_COLORS[currentState] || STATUS_COLORS.ACTIVE;
  const currentStep = task?.current_step ?? 1;
  const totalSteps = task?.total_steps ?? 4;
  const progressPct = task?.progress_pct ?? Math.round((currentStep / Math.max(totalSteps, 1)) * 100);

  if (!task) {
    return (
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: 'rgba(15, 23, 42, 0.4)',
          border: '1px dashed rgba(255, 255, 255, 0.1)',
          borderRadius: '16px',
          padding: '0.75rem 1.25rem',
          margin: '0.75rem 0',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontSize: '1.2rem' }}>🎯</span>
          <span style={{ fontSize: '0.85rem', color: '#94a3b8' }}>
            No active structured task. Ready to follow guided learning checkpoints?
          </span>
        </div>
        <button
          onClick={handleStartTask}
          disabled={actionLoading}
          style={{
            padding: '6px 14px',
            borderRadius: '10px',
            background: 'rgba(56, 189, 248, 0.12)',
            border: '1px solid rgba(56, 189, 248, 0.3)',
            color: '#38bdf8',
            fontSize: '0.8rem',
            fontWeight: 700,
            cursor: 'pointer',
            transition: 'all 0.2s',
          }}
        >
          {actionLoading ? 'Starting...' : '⚡ Start Guided Task'}
        </button>
      </div>
    );
  }

  return (
    <div
      style={{
        background: 'rgba(15, 23, 42, 0.75)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '16px',
        padding: '1rem 1.25rem',
        margin: '0.75rem 0',
        backdropFilter: 'blur(12px)',
        boxShadow: '0 4px 20px rgba(0, 0, 0, 0.3)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.6rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '1rem' }}>📋</span>
          <span style={{ fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '1px', color: '#94a3b8' }}>
            Active Task Engine
          </span>
          <span
            style={{
              fontSize: '0.68rem',
              fontWeight: 700,
              padding: '2px 8px',
              borderRadius: '8px',
              background: statusTheme.bg,
              color: statusTheme.text,
              border: `1px solid ${statusTheme.border}`,
              textTransform: 'uppercase',
            }}
          >
            {currentState}
          </span>
        </div>

        <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#f8fafc' }}>
          Step {currentStep} of {totalSteps} ({progressPct}%)
        </span>
      </div>

      <div style={{ fontSize: '0.9rem', color: '#f1f5f9', fontWeight: 600, marginBottom: '0.75rem' }}>
        {task.task_id}: Guided Circuit Verification Experiment
      </div>

      {/* Progress bar */}
      <div
        style={{
          height: '6px',
          background: 'rgba(255, 255, 255, 0.06)',
          borderRadius: '3px',
          overflow: 'hidden',
          marginBottom: '0.85rem',
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${progressPct}%`,
            background: 'linear-gradient(90deg, #38bdf8 0%, #a855f7 100%)',
            transition: 'width 0.4s ease',
          }}
        />
      </div>

      {/* Task Controls */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '8px' }}>
        <button
          onClick={() => handleTransition(isPaused ? 'RESUME' : 'PAUSE')}
          disabled={actionLoading}
          style={{
            padding: '5px 12px',
            borderRadius: '8px',
            background: 'rgba(255, 255, 255, 0.05)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            color: '#cbd5e1',
            fontSize: '0.75rem',
            fontWeight: 600,
            cursor: 'pointer',
          }}
        >
          {isPaused ? '▶ Resume' : '⏸ Pause'}
        </button>

        <button
          onClick={() => {
            if (currentStep >= totalSteps) {
              handleTransition('COMPLETE');
            } else {
              handleTransition('EXECUTE_STEP');
            }
          }}
          disabled={actionLoading || isPaused}
          style={{
            padding: '5px 14px',
            borderRadius: '8px',
            background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
            border: 'none',
            color: '#fff',
            fontSize: '0.75rem',
            fontWeight: 700,
            cursor: isPaused ? 'not-allowed' : 'pointer',
            opacity: isPaused ? 0.5 : 1,
            boxShadow: '0 2px 8px rgba(2, 132, 199, 0.3)',
          }}
        >
          {currentStep >= totalSteps ? '✓ Complete Task' : 'Advance Step →'}
        </button>

        <button
          onClick={() => handleTransition('ABANDON')}
          disabled={actionLoading}
          style={{
            padding: '5px 10px',
            borderRadius: '8px',
            background: 'transparent',
            border: '1px solid rgba(239, 68, 68, 0.2)',
            color: '#f87171',
            fontSize: '0.72rem',
            fontWeight: 600,
            cursor: 'pointer',
          }}
          title="Abandon Task"
        >
          Abandon
        </button>
      </div>
    </div>
  );
};

export default TaskProgressBanner;
