import React from 'react';

/**
 * TactilePillWidget — Apple / Teenage Engineering inspired glowing pill widget.
 * Directly synthesized from Reference Image 1 (Strain / Sync widgets).
 *
 * @param {Object} props
 * @param {'magenta'|'cyan'|'amber'|'emerald'} [props.variant='cyan']
 * @param {string} props.label - Small upper text, e.g. "Strain" or "Sync"
 * @param {string|number} [props.value] - Dot-matrix value, e.g. "32%" or "74%"
 * @param {React.ReactNode} [props.icon] - Optional icon or status dot
 * @param {boolean} [props.showGrip=false] - Whether to show tactile acoustic dot texture
 * @param {boolean} [props.active=false] - For toggle pill mode
 * @param {Function} [props.onClick] - Click handler
 * @param {Object} [props.style] - Custom styles
 */
export default function TactilePillWidget({
  variant = 'cyan',
  label,
  value,
  icon,
  showGrip = false,
  active = false,
  onClick,
  style = {},
  className = '',
  title,
  tooltip
}) {
  const [showTooltip, setShowTooltip] = React.useState(false);
  const pillClass = `ob-pill-${variant}`;
  const hintText = tooltip || title;

  return (
    <div
      onClick={onClick}
      onMouseEnter={() => setShowTooltip(true)}
      onMouseLeave={() => setShowTooltip(false)}
      title={hintText}
      className={`ob-pill-widget ${pillClass} ${className}`}
      style={{
        cursor: (onClick || hintText) ? 'pointer' : 'default',
        padding: '6px 14px',
        display: 'inline-flex',
        alignItems: 'center',
        gap: '10px',
        position: 'relative',
        ...style
      }}
    >
      {/* Interactive hover/tap tooltip popup */}
      {showTooltip && hintText && (
        <div style={{
          position: 'absolute',
          bottom: 'calc(100% + 8px)',
          left: '50%',
          transform: 'translateX(-50%)',
          background: 'var(--ob-bg-surface-elevated)',
          color: 'var(--ob-text-primary)',
          border: '1px solid var(--ob-border-focus)',
          borderRadius: '8px',
          padding: '6px 12px',
          fontSize: '0.75rem',
          lineHeight: 1.4,
          whiteSpace: 'normal',
          minWidth: '200px',
          maxWidth: '280px',
          textAlign: 'center',
          boxShadow: 'var(--ob-shadow-card)',
          zIndex: 1000,
          pointerEvents: 'none'
        }}>
          {hintText}
        </div>
      )}
      {/* Optional acoustic grip texture background overlay */}
      {showGrip && (
        <div
          className="ob-tactile-grip"
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            bottom: 0,
            width: '20px',
            opacity: 0.35,
            pointerEvents: 'none'
          }}
        />
      )}

      {/* Icon / Status indicator */}
      {icon && (
        <span style={{ display: 'flex', alignItems: 'center', flexShrink: 0 }}>
          {icon}
        </span>
      )}

      {/* Label and Dot-Matrix Value */}
      <div style={{ display: 'flex', alignItems: 'baseline', gap: '6px' }}>
        {label && (
          <span
            style={{
              fontSize: '0.72rem',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.8px',
              opacity: 0.85
            }}
          >
            {label}
          </span>
        )}

        {value !== undefined && value !== null && (
          <span
            className="ob-dot-matrix ob-dot-matrix-glow"
            style={{
              fontSize: '0.86rem'
            }}
          >
            {value}
          </span>
        )}
      </div>

      {/* Toggle indicator dot if active */}
      {active !== undefined && (
        <div
          style={{
            width: '7px',
            height: '7px',
            borderRadius: '50%',
            background: 'currentColor',
            boxShadow: '0 0 8px currentColor',
            marginLeft: '2px'
          }}
        />
      )}
    </div>
  );
}
