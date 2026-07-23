import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { features } from '../config/features';

const FeatureSplashPage = () => {
  const { appId } = useParams();
  const navigate = useNavigate();
  
  const feature = features.find(f => f.id === appId);

  if (!feature) {
    return <div style={{ color: 'white', textAlign: 'center', marginTop: '100px' }}>App not found.</div>;
  }

  return (
    <div style={{ 
      minHeight: 'calc(100vh - 64px)', 
      background: 'radial-gradient(circle at 50% 0%, #2a2a35, #111116)',
      padding: '4rem 2rem',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center'
    }}>
      <button 
        onClick={() => navigate('/')} 
        style={{ 
          position: 'absolute', 
          top: '90px', 
          left: '40px', 
          background: 'rgba(255,255,255,0.1)', 
          border: '1px solid rgba(255,255,255,0.2)', 
          color: '#fff', 
          padding: '8px 16px', 
          borderRadius: '20px', 
          cursor: 'pointer',
          backdropFilter: 'blur(10px)'
        }}
      >
        ← Back to OS
      </button>

      <div style={{
        maxWidth: '800px',
        width: '100%',
        background: 'rgba(255,255,255,0.03)',
        backdropFilter: 'blur(30px)',
        WebkitBackdropFilter: 'blur(30px)',
        borderRadius: '32px',
        border: '1px solid rgba(255,255,255,0.08)',
        boxShadow: '0 30px 60px rgba(0,0,0,0.4)',
        overflow: 'hidden',
        display: 'flex',
        flexDirection: 'column'
      }}>
        
        {/* Header Hero Area */}
        <div style={{
          height: '250px',
          background: feature.color,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          position: 'relative'
        }}>
          <div style={{
            fontSize: '5rem',
            filter: 'drop-shadow(0 10px 20px rgba(0,0,0,0.3))',
            transform: 'scale(1.2)'
          }}>
            {feature.icon}
          </div>
        </div>

        {/* Content Area */}
        <div style={{ padding: '3rem 4rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '2rem' }}>
            <div>
              <h1 style={{ fontSize: '3rem', margin: '0 0 0.5rem 0', fontWeight: 800 }}>{feature.name}</h1>
              <span style={{ 
                background: 'rgba(255,255,255,0.1)', 
                padding: '4px 12px', 
                borderRadius: '12px', 
                fontSize: '0.85rem', 
                color: '#ddd',
                textTransform: 'uppercase',
                letterSpacing: '1px'
              }}>
                {feature.category}
              </span>
            </div>

            <button 
              onClick={() => navigate(feature.appRoute)}
              disabled={!feature.ready}
              style={{
                padding: '1rem 2.5rem',
                fontSize: '1.2rem',
                fontWeight: 'bold',
                borderRadius: '20px',
                border: 'none',
                cursor: feature.ready ? 'pointer' : 'not-allowed',
                background: feature.ready ? '#fff' : 'rgba(255,255,255,0.1)',
                color: feature.ready ? '#000' : '#666',
                boxShadow: feature.ready ? '0 10px 20px rgba(255,255,255,0.2)' : 'none',
                transition: 'all 0.2s'
              }}
            >
              {feature.ready ? 'Launch App' : 'Coming Soon'}
            </button>
          </div>

          <p style={{ fontSize: '1.2rem', lineHeight: '1.7', color: '#ccc', marginBottom: '3rem' }}>
            {feature.longDescription}
          </p>

          <h3 style={{ fontSize: '1.3rem', marginBottom: '1.5rem', color: '#fff' }}>Key Capabilities</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {feature.benefits.map((benefit, idx) => (
              <div key={idx} style={{ 
                display: 'flex', 
                alignItems: 'center', 
                gap: '15px',
                background: 'rgba(0,0,0,0.2)',
                padding: '15px 20px',
                borderRadius: '16px'
              }}>
                <span style={{ color: 'var(--accent-neon)', fontSize: '1.2rem' }}>✦</span>
                <span style={{ fontSize: '1.1rem', color: '#eee' }}>{benefit}</span>
              </div>
            ))}
          </div>

        </div>
      </div>
    </div>
  );
};

export default FeatureSplashPage;
