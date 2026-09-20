import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { features } from '../config/features';

const AppIcon = ({ feature }) => {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <div
      style={{ position: 'relative', width: '80px' }}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <Link
        to={feature.ready ? feature.appRoute : `/app/${feature.id}`}
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          textDecoration: 'none',
          opacity: feature.ready ? 1 : 0.45,
          cursor: feature.ready ? 'pointer' : 'default',
          width: '80px',
        }}
        title={`${feature.name} • ${feature.desc}`}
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

      {/* Info Icon Button */}
      <Link
        to={`/app/${feature.id}`}
        title={`Inspect ${feature.name} Architecture`}
        style={{
          position: 'absolute',
          top: '-2px',
          right: '2px',
          width: '18px',
          height: '18px',
          borderRadius: '50%',
          background: 'rgba(15, 23, 42, 0.9)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          color: '#94a3b8',
          fontSize: '10px',
          fontWeight: 'bold',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          textDecoration: 'none',
          opacity: isHovered ? 1 : 0,
          transition: 'opacity 0.2s ease',
          zIndex: 5
        }}
      >
        ⓘ
      </Link>
    </div>
  );
};

const CATEGORY_TIERS = {
  'Core Learning': {
    title: 'Tier 1: Core Curriculum',
    badge: 'Essential Daily Tools',
    badgeColor: 'var(--ob-status-mastered)',
    desc: 'Foundational day-to-day modules: 3D companion sanctuary, textbook PDF ingestion, neural mastery graph, and targeted exam coach.'
  },
  'Explore': {
    title: 'Tier 2: Exploration & Labs',
    badge: 'Interactive Sandboxes',
    badgeColor: 'var(--ob-accent-primary)',
    desc: 'Interactive physics lab models, narrative choose-your-own-adventure science stories, Formula Forge derivations, and writing partner.'
  },
  'Community': {
    title: 'Tier 3: Community & Challenges',
    badge: 'Peer Collaboration',
    badgeColor: 'var(--ob-accent-warm)',
    desc: '1v1 challenge arena with ghost matchmaking, peer-to-peer tutoring, Socratic debate club, and school talent showcase.'
  },
  'Accessibility': {
    title: 'Tier 4: Accessibility & Wellbeing',
    badge: 'Engagement & Support',
    badgeColor: '#a855f7',
    desc: 'Hands-free voice recognition, regional dialect translation, cognitive reset mindful pauses, morning daily sparks, and arcade learning games.'
  },
  'System': {
    title: 'Tier 5: Educator & Infrastructure',
    badge: 'Classroom Operations',
    badgeColor: 'var(--ob-text-secondary)',
    desc: 'Educator command console, mesh network class radio broadcasts, parent weekly digest, and offline peer synchronization.'
  }
};

const HomePage = () => {
  const [selectedFilter, setSelectedFilter] = useState('All');
  const categories = [...new Set(features.map(f => f.category))];
  const displayedCategories = selectedFilter === 'All' ? categories : [selectedFilter];

  return (
    <div style={{ 
      height: '100%', 
      overflowY: 'auto',
      padding: '2rem 1.5rem',
      background: 'var(--ob-bg-canvas)',
      transition: 'background 0.25s ease'
    }}>
      
      {/* Header with Title and Tier Filter Tabs */}
      <div style={{ 
        maxWidth: '960px',
        margin: '0 auto 2.5rem auto',
        textAlign: 'center',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: '1rem'
      }}>
        <div style={{
          background: 'var(--ob-bg-surface)',
          padding: '1.2rem 2.5rem',
          borderRadius: '24px',
          border: '1px solid var(--ob-border-subtle)',
          boxShadow: 'var(--ob-shadow-card)',
          display: 'inline-block'
        }}>
          <h1 style={{ 
            fontSize: '1.6rem', 
            fontWeight: 800, 
            margin: 0,
            color: 'var(--ob-text-primary)',
            letterSpacing: '-0.3px'
          }}>OneBuk OS Modular Suite</h1>
          <p style={{ color: 'var(--ob-text-secondary)', fontSize: '0.85rem', margin: '0.3rem 0 0 0' }}>
            23 Integrated Applications • Categorized by Learning Tier
          </p>
        </div>

        {/* Tier Filter Tabs */}
        <div style={{
          display: 'flex',
          gap: '6px',
          flexWrap: 'wrap',
          justifyContent: 'center',
          background: 'var(--ob-bg-surface-elevated)',
          padding: '4px 6px',
          borderRadius: 'var(--ob-radius-full)',
          border: '1px solid var(--ob-border-subtle)'
        }}>
          {['All', 'Core Learning', 'Explore', 'Community', 'Accessibility', 'System'].map(tab => {
            const isSelected = selectedFilter === tab;
            const label = tab === 'All' ? '✨ All 23 Apps' : tab === 'Core Learning' ? 'Core' : tab;
            return (
              <button
                key={tab}
                onClick={() => setSelectedFilter(tab)}
                style={{
                  background: isSelected ? 'var(--ob-accent-primary)' : 'transparent',
                  color: isSelected ? '#ffffff' : 'var(--ob-text-secondary)',
                  border: 'none',
                  borderRadius: 'var(--ob-radius-full)',
                  padding: '5px 14px',
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.2s ease'
                }}
              >
                {label}
              </button>
            );
          })}
        </div>
      </div>

      <div style={{ maxWidth: '960px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '2rem' }}>
        
        {/* Render categories as Tiered Sections with Explanatory Subheaders */}
        {displayedCategories.map(category => {
          const tierInfo = CATEGORY_TIERS[category] || {
            title: category,
            badge: 'Feature Suite',
            badgeColor: 'var(--ob-accent-primary)',
            desc: 'Curated specialized modules designed for academic mastery.'
          };

          return (
            <div key={category} style={{
              background: 'var(--ob-bg-surface)',
              borderRadius: '24px',
              padding: '1.8rem',
              border: '1px solid var(--ob-border-subtle)',
              boxShadow: 'var(--ob-shadow-card)'
            }}>
              {/* Category Header with Tier Badge and One-line Description */}
              <div style={{ marginBottom: '1.4rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                  <h2 style={{
                    fontSize: '1.05rem',
                    color: 'var(--ob-text-primary)',
                    margin: 0,
                    fontWeight: 800,
                    letterSpacing: '-0.2px'
                  }}>
                    {tierInfo.title}
                  </h2>
                  <span style={{
                    fontSize: '0.68rem',
                    fontWeight: 700,
                    textTransform: 'uppercase',
                    letterSpacing: '0.6px',
                    padding: '2px 8px',
                    borderRadius: 'var(--ob-radius-full)',
                    background: 'rgba(255, 255, 255, 0.06)',
                    color: tierInfo.badgeColor,
                    border: '1px solid var(--ob-border-subtle)'
                  }}>
                    {tierInfo.badge}
                  </span>
                </div>
                <p style={{
                  fontSize: '0.82rem',
                  color: 'var(--ob-text-secondary)',
                  margin: '4px 0 0 0',
                  lineHeight: 1.45
                }}>
                  {tierInfo.desc}
                </p>
              </div>
              
              <div style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: '1.5rem 1.2rem',
                justifyContent: 'flex-start'
              }}>
                {features.filter(f => f.category === category).map(feature => (
                  <div key={feature.id} style={{ flex: '0 0 80px', display: 'flex', justifyContent: 'center' }}>
                    <AppIcon feature={feature} />
                  </div>
                ))}
              </div>
            </div>
          );
        })}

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
