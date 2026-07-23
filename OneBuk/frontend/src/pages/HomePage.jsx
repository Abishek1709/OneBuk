import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { features } from '../config/features';

const AppIcon = ({ feature }) => {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <Link
      to={`/app/${feature.id}`}
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        textDecoration: 'none',
        opacity: feature.ready ? 1 : 0.4,
        cursor: feature.ready ? 'pointer' : 'default',
        width: '80px',
      }}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div
        style={{
          width: '72px',
          height: '72px',
          background: feature.color,
          borderRadius: '22px', // Apple squircle approximation
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          fontSize: '2.2rem',
          boxShadow: isHovered && feature.ready 
            ? '0 10px 20px rgba(0,0,0,0.3), inset 0 1px 1px rgba(255,255,255,0.4)' 
            : '0 4px 10px rgba(0,0,0,0.2), inset 0 1px 1px rgba(255,255,255,0.4)',
          transform: isHovered && feature.ready ? 'scale(1.05)' : 'scale(1)',
          transition: 'all 0.2s cubic-bezier(0.175, 0.885, 0.32, 1.275)',
          position: 'relative'
        }}
      >
        <span style={{ filter: 'drop-shadow(0 2px 4px rgba(0,0,0,0.2))' }}>{feature.icon}</span>
        
        {/* Unread badge for some dynamic feel (fake for now on first item) */}
        {feature.id === 'f01' && (
          <div style={{
            position: 'absolute',
            top: '-4px',
            right: '-4px',
            background: '#ff3b30',
            color: 'white',
            borderRadius: '50%',
            width: '20px',
            height: '20px',
            fontSize: '11px',
            fontWeight: 'bold',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            border: '2px solid #1a1a1a'
          }}>3</div>
        )}
      </div>
      <span style={{
        marginTop: '0.6rem',
        color: '#f0f0f0',
        fontSize: '0.75rem',
        fontWeight: 500,
        textAlign: 'center',
        textShadow: '0 1px 2px rgba(0,0,0,0.8)',
        width: '100%',
        whiteSpace: 'nowrap',
        overflow: 'hidden',
        textOverflow: 'ellipsis'
      }}>
        {feature.name}
      </span>
    </Link>
  );
};

const HomePage = () => {
  // Group features by category
  const categories = [...new Set(features.map(f => f.category))];

  return (
    <div style={{ 
      height: '100%', 
      overflowY: 'auto',
      padding: '2rem',
      background: 'radial-gradient(circle at 50% -20%, #2a2a35, #111116)', // Sleek dark wallpaper feel
    }}>
      
      {/* iOS styled Status / Header */}
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        marginBottom: '3rem',
        paddingTop: '1rem'
      }}>
        <div style={{
          background: 'rgba(255,255,255,0.1)',
          backdropFilter: 'blur(20px)',
          WebkitBackdropFilter: 'blur(20px)',
          padding: '1rem 3rem',
          borderRadius: '30px',
          border: '1px solid rgba(255,255,255,0.1)',
          boxShadow: '0 10px 30px rgba(0,0,0,0.3)',
          textAlign: 'center'
        }}>
          <h1 style={{ 
            fontSize: '1.5rem', 
            fontWeight: 700, 
            margin: 0,
            letterSpacing: '0.5px'
          }}>OneBuk OS</h1>
          <p style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.85rem', margin: '0.2rem 0 0 0' }}>
            Version 1.0 (23 Modules)
          </p>
        </div>
      </div>

      <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '2.5rem' }}>
        
        {/* Render categories as "Folders" or sections */}
        {categories.map(category => (
          <div key={category} style={{
            background: 'rgba(255, 255, 255, 0.03)',
            borderRadius: '28px',
            padding: '1.5rem',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.05)'
          }}>
            <h2 style={{
              fontSize: '0.9rem',
              textTransform: 'uppercase',
              letterSpacing: '1px',
              color: 'rgba(255,255,255,0.4)',
              margin: '0 0 1.2rem 0.5rem',
              fontWeight: 600
            }}>
              {category}
            </h2>
            
            <div style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: '1.5rem 1rem',
              justifyContent: 'flex-start'
            }}>
              {features.filter(f => f.category === category).map(feature => (
                <div key={feature.id} style={{ flex: '0 0 80px', display: 'flex', justifyContent: 'center' }}>
                  <AppIcon feature={feature} />
                </div>
              ))}
            </div>
          </div>
        ))}

      </div>

      {/* iOS style bottom dock (optional visual flair) */}
      <div style={{
        position: 'fixed',
        bottom: '20px',
        left: '50%',
        transform: 'translateX(-50%)',
        background: 'rgba(255,255,255,0.15)',
        backdropFilter: 'blur(20px)',
        WebkitBackdropFilter: 'blur(20px)',
        padding: '12px 20px',
        borderRadius: '32px',
        border: '1px solid rgba(255,255,255,0.2)',
        display: 'flex',
        gap: '1.2rem',
        boxShadow: '0 20px 40px rgba(0,0,0,0.4)',
        zIndex: 100
      }}>
        {features.filter(f => f.ready).slice(0, 4).map(feature => (
          <AppIcon key={`dock-${feature.id}`} feature={{...feature, name: ''}} /> // No names in dock
        ))}
      </div>
      
      {/* Padding for dock */}
      <div style={{ height: '100px' }}></div>
    </div>
  );
};

export default HomePage;
