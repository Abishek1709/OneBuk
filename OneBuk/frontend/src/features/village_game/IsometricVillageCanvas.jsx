import React, { useRef, useEffect, useState } from 'react';

// Web Audio API Synthesizer for tactile game feedback
const playSound = (type) => {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);

    if (type === 'select') {
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(320, ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(480, ctx.currentTime + 0.1);
      gain.gain.setValueAtTime(0.2, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, ctx.currentTime + 0.12);
      osc.start();
      osc.stop(ctx.currentTime + 0.12);
    } else if (type === 'coin') {
      osc.type = 'sine';
      osc.frequency.setValueAtTime(987.77, ctx.currentTime); // B5
      osc.frequency.setValueAtTime(1318.51, ctx.currentTime + 0.08); // E6
      gain.gain.setValueAtTime(0.25, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, ctx.currentTime + 0.3);
      osc.start();
      osc.stop(ctx.currentTime + 0.3);
    } else if (type === 'fanfare') {
      osc.type = 'square';
      osc.frequency.setValueAtTime(440, ctx.currentTime);
      osc.frequency.setValueAtTime(554.37, ctx.currentTime + 0.1);
      osc.frequency.setValueAtTime(659.25, ctx.currentTime + 0.2);
      gain.gain.setValueAtTime(0.15, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.01, ctx.currentTime + 0.4);
      osc.start();
      osc.stop(ctx.currentTime + 0.4);
    }
  } catch (e) {
    // AudioContext blocked or not supported
  }
};

export default function IsometricVillageCanvas({
  buildings = [],
  residents = [],
  onSelectBuilding,
  onCollectSpark
}) {
  const canvasRef = useRef(null);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const [hoveredBuilding, setHoveredBuilding] = useState(null);

  // Animated smoke & villager state
  const smokeParticles = useRef([]);
  const villagersRef = useRef([]);

  // Initialize villager positions & targets
  useEffect(() => {
    villagersRef.current = residents.map((r, idx) => ({
      ...r,
      x: r.current_x || 5.0,
      y: r.current_y || 5.0,
      targetX: r.current_x || 5.0,
      targetY: r.current_y || 5.0,
      bubble: r.speech_quip || "Studying!",
      bubbleTimer: Math.random() * 100 + 50
    }));
  }, [residents]);

  // Isometric projection math
  // Grid coordinates (gx, gy) -> Screen coordinates (sx, sy)
  const TILE_W = 72;
  const TILE_H = 36;
  const GRID_SIZE = 11;

  const toScreen = (gx, gy, originX, originY) => {
    const sx = originX + (gx - gy) * (TILE_W / 2) + pan.x;
    const sy = originY + (gx + gy) * (TILE_H / 2) + pan.y;
    return { x: sx, y: sy };
  };

  const toGrid = (sx, sy, originX, originY) => {
    const adjX = sx - originX - pan.x;
    const adjY = sy - originY - pan.y;
    const gx = Math.round((adjX / (TILE_W / 2) + adjY / (TILE_H / 2)) / 2);
    const gy = Math.round((adjY / (TILE_H / 2) - adjX / (TILE_W / 2)) / 2);
    return { gx, gy };
  };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let animationId;
    let frameCount = 0;

    const render = () => {
      frameCount++;
      const width = canvas.width;
      const height = canvas.height;
      const originX = width / 2;
      const originY = height / 5;

      ctx.clearRect(0, 0, width, height);

      // 1. Background Lush Grass Floor
      ctx.fillStyle = '#4B8B3B'; // Deep grass green
      ctx.fillRect(0, 0, width, height);

      // Draw subtle decorative terrain texture
      ctx.fillStyle = '#448035';
      for (let i = 0; i < width; i += 60) {
        for (let j = 0; j < height; j += 60) {
          if ((i + j) % 120 === 0) {
            ctx.beginPath();
            ctx.arc(i, j, 12, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }

      // 2. Isometric Terrain Grid (Checkerboard grass tiles like Clash of Clans)
      for (let gx = 0; gx < GRID_SIZE; gx++) {
        for (let gy = 0; gy < GRID_SIZE; gy++) {
          const { x, y } = toScreen(gx, gy, originX, originY);
          const isAlt = (gx + gy) % 2 === 0;

          ctx.beginPath();
          ctx.moveTo(x, y - TILE_H / 2);
          ctx.lineTo(x + TILE_W / 2, y);
          ctx.lineTo(x, y + TILE_H / 2);
          ctx.lineTo(x - TILE_W / 2, y);
          ctx.closePath();

          ctx.fillStyle = isAlt ? '#5BAE45' : '#65BD4D'; // Clash vibrant checkerboard
          ctx.fill();

          ctx.strokeStyle = 'rgba(40, 90, 30, 0.25)';
          ctx.lineWidth = 1;
          ctx.stroke();

          // Cobblestone path lines linking buildings
          if (gx === 5 || gy === 5) {
            ctx.beginPath();
            ctx.arc(x, y, 4, 0, Math.PI * 2);
            ctx.fillStyle = '#8C9A86';
            ctx.fill();
          }
        }
      }

      // 3. Perimeter Walls (Stone walls around perimeter like Clash of Clans)
      for (let i = 1; i < GRID_SIZE - 1; i++) {
        [ { gx: 1, gy: i }, { gx: GRID_SIZE - 2, gy: i }, { gx: i, gy: 1 }, { gx: i, gy: GRID_SIZE - 2 } ].forEach(wall => {
          // Leave open gateways at path intersections
          if ((wall.gx === 5 && (wall.gy === 1 || wall.gy === GRID_SIZE - 2)) ||
              (wall.gy === 5 && (wall.gx === 1 || wall.gx === GRID_SIZE - 2))) {
            return;
          }
          const { x, y } = toScreen(wall.gx, wall.gy, originX, originY);
          drawWall(ctx, x, y);
        });
      }

      // 4. Update Smoke Particles from chimneys & campfire
      if (frameCount % 6 === 0) {
        buildings.forEach(b => {
          if (b.building_type === 'town_hall' || b.building_type === 'cottage' || b.building_type === 'simulation_lab') {
            const { x, y } = toScreen(b.grid_x, b.grid_y, originX, originY);
            smokeParticles.current.push({
              x: x + (b.building_type === 'cottage' ? 8 : -10),
              y: y - 50,
              radius: 4,
              opacity: 0.6,
              vx: (Math.random() - 0.5) * 0.4,
              vy: -0.8 - Math.random() * 0.5
            });
          }
        });
      }

      // Render smoke particles
      for (let i = smokeParticles.current.length - 1; i >= 0; i--) {
        const p = smokeParticles.current[i];
        p.x += p.vx;
        p.y += p.vy;
        p.radius += 0.08;
        p.opacity -= 0.008;

        if (p.opacity <= 0) {
          smokeParticles.current.splice(i, 1);
        } else {
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(220, 220, 220, ${p.opacity})`;
          ctx.fill();
        }
      }

      // 5. Render Buildings (Sorted by Y depth for correct isometric overlap)
      const sortedBuildings = [...buildings].sort((a, b) => (a.grid_x + a.grid_y) - (b.grid_x + b.grid_y));

      sortedBuildings.forEach(b => {
        const { x, y } = toScreen(b.grid_x, b.grid_y, originX, originY);
        const isHovered = hoveredBuilding && hoveredBuilding.id === b.id;

        // Shadow under building
        ctx.beginPath();
        ctx.ellipse(x, y + 10, 36, 18, 0, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(0, 0, 0, 0.25)';
        ctx.fill();

        // Highlight selection ring
        if (isHovered) {
          ctx.beginPath();
          ctx.ellipse(x, y + 10, 42, 22, 0, 0, Math.PI * 2);
          ctx.strokeStyle = '#FFE600';
          ctx.lineWidth = 3;
          ctx.stroke();
        }

        // Draw specific stylized building type
        drawBuilding(ctx, b, x, y, frameCount);

        // Floating level badge
        drawLevelBadge(ctx, b, x, y);
      });

      // 6. Update and Render Villagers & Bramble
      villagersRef.current.forEach((v, idx) => {
        // Simple wandering pathfinding
        if (Math.hypot(v.x - v.targetX, v.y - v.targetY) < 0.1) {
          if (Math.random() < 0.02) {
            // Pick a new waypoint along cobblestone paths (gx=5 or gy=5)
            if (Math.random() < 0.5) {
              v.targetX = 5.0;
              v.targetY = 2.0 + Math.random() * 6.0;
            } else {
              v.targetY = 5.0;
              v.targetX = 2.0 + Math.random() * 6.0;
            }
            v.bubbleTimer = 180; // Show speech bubble
          }
        } else {
          const dx = v.targetX - v.x;
          const dy = v.targetY - v.y;
          const dist = Math.hypot(dx, dy);
          v.x += (dx / dist) * 0.02 * (v.speed || 1.0);
          v.y += (dy / dist) * 0.02 * (v.speed || 1.0);
        }

        const { x, y } = toScreen(v.x, v.y, originX, originY);
        drawVillager(ctx, v, x, y, frameCount);

        // Floating speech bubble
        if (v.bubbleTimer > 0) {
          v.bubbleTimer--;
          drawSpeechBubble(ctx, v.bubble, x, y - 28);
        }
      });

      animationId = requestAnimationFrame(render);
    };

    render();
    return () => cancelAnimationFrame(animationId);
  }, [buildings, pan, hoveredBuilding]);

  // Helper: Draw Stone Wall Segment
  const drawWall = (ctx, x, y) => {
    ctx.fillStyle = '#6E7A8A';
    ctx.beginPath();
    ctx.moveTo(x, y - 16);
    ctx.lineTo(x + 12, y - 10);
    ctx.lineTo(x + 12, y + 4);
    ctx.lineTo(x, y - 2);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#8B97A6';
    ctx.beginPath();
    ctx.moveTo(x, y - 16);
    ctx.lineTo(x - 12, y - 10);
    ctx.lineTo(x - 12, y + 4);
    ctx.lineTo(x, y - 2);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#A3AFBD';
    ctx.beginPath();
    ctx.moveTo(x, y - 16);
    ctx.lineTo(x + 12, y - 10);
    ctx.lineTo(x, y - 4);
    ctx.lineTo(x - 12, y - 10);
    ctx.closePath();
    ctx.fill();
  };

  // Helper: Draw Building Types
  const drawBuilding = (ctx, b, x, y, frameCount) => {
    switch (b.building_type) {
      case 'town_hall':
        // Town Hall: Golden roof fortress with arched door and banner
        ctx.fillStyle = '#7A3E26'; // Base stone
        ctx.fillRect(x - 28, y - 36, 56, 36);

        // Roof: Golden multi-tier
        ctx.fillStyle = '#F39C12';
        ctx.beginPath();
        ctx.moveTo(x, y - 62);
        ctx.lineTo(x + 34, y - 40);
        ctx.lineTo(x, y - 30);
        ctx.lineTo(x - 34, y - 40);
        ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = '#D68910';
        ctx.lineWidth = 2;
        ctx.stroke();

        // Top cupola
        ctx.fillStyle = '#E67E22';
        ctx.fillRect(x - 8, y - 72, 16, 12);
        ctx.fillStyle = '#F1C40F';
        ctx.beginPath();
        ctx.moveTo(x, y - 80);
        ctx.lineTo(x + 10, y - 72);
        ctx.lineTo(x - 10, y - 72);
        ctx.closePath();
        ctx.fill();

        // Door arch
        ctx.fillStyle = '#2C1D11';
        ctx.beginPath();
        ctx.arc(x, y - 6, 10, Math.PI, 0);
        ctx.lineTo(x + 10, y);
        ctx.lineTo(x - 10, y);
        ctx.closePath();
        ctx.fill();

        // Glowing shield banner
        ctx.fillStyle = '#4C7DFF';
        ctx.fillRect(x - 6, y - 26, 12, 14);
        ctx.fillStyle = '#FFF';
        ctx.font = 'bold 9px sans-serif';
        ctx.fillText('⚡', x - 4, y - 16);
        break;

      case 'observatory':
        // Student Brain Observatory: Celestial dome with orbital rings
        ctx.fillStyle = '#5D6D7E';
        ctx.fillRect(x - 22, y - 32, 44, 32);

        // Purple glowing crystal dome
        const pulse = Math.sin(frameCount * 0.05) * 4;
        const grad = ctx.createRadialGradient(x, y - 36, 4, x, y - 36, 20 + pulse);
        grad.addColorStop(0, '#D980FA');
        grad.addColorStop(0.7, '#8E44AD');
        grad.addColorStop(1, '#5B2C6F');

        ctx.beginPath();
        ctx.arc(x, y - 34, 18, 0, Math.PI * 2);
        ctx.fillStyle = grad;
        ctx.fill();

        // Orbit ring
        ctx.beginPath();
        ctx.ellipse(x, y - 34, 24, 8, Math.PI / 4, 0, Math.PI * 2);
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.6)';
        ctx.lineWidth = 1.5;
        ctx.stroke();
        break;

      case 'spark_battery':
        // Mastery Spark Battery: Glass vessel with bubbling elixir/plasma
        ctx.fillStyle = '#B7950B';
        ctx.fillRect(x - 18, y - 10, 36, 10);

        // Glass cylinder
        ctx.fillStyle = 'rgba(76, 125, 255, 0.3)';
        ctx.fillRect(x - 14, y - 38, 28, 28);
        ctx.strokeStyle = '#F1C40F';
        ctx.strokeRect(x - 14, y - 38, 28, 28);

        // Electric plasma liquid
        const liquidH = 18 + Math.sin(frameCount * 0.08) * 2;
        ctx.fillStyle = '#4C7DFF';
        ctx.fillRect(x - 12, y - 10 - liquidH, 24, liquidH);

        // Spark bubble
        ctx.fillStyle = '#FFF';
        ctx.beginPath();
        ctx.arc(x - 4, y - 20, 3, 0, Math.PI * 2);
        ctx.arc(x + 5, y - 16, 2, 0, Math.PI * 2);
        ctx.fill();
        break;

      case 'simulation_lab':
        // Physics Lab: Alchemy cauldron & ray optics prism
        ctx.fillStyle = '#34495E';
        ctx.fillRect(x - 20, y - 26, 40, 26);

        // Cauldron
        ctx.beginPath();
        ctx.arc(x, y - 16, 14, 0, Math.PI);
        ctx.fillStyle = '#1B2631';
        ctx.fill();

        // Bubbling green liquid
        ctx.beginPath();
        ctx.arc(x, y - 16, 10, 0, Math.PI * 2);
        ctx.fillStyle = '#2ECC71';
        ctx.fill();

        // Prism on table
        ctx.beginPath();
        ctx.moveTo(x + 12, y - 36);
        ctx.lineTo(x + 20, y - 24);
        ctx.lineTo(x + 4, y - 24);
        ctx.closePath();
        ctx.fillStyle = 'rgba(0, 230, 255, 0.8)';
        ctx.fill();
        break;

      case 'arena_camp':
        // Arena Camp: Red training ground with swords
        ctx.fillStyle = '#BA4A00';
        ctx.beginPath();
        ctx.ellipse(x, y - 8, 26, 14, 0, 0, Math.PI * 2);
        ctx.fill();

        // Crossed swords
        ctx.strokeStyle = '#FFF';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(x - 8, y - 24);
        ctx.lineTo(x + 8, y - 8);
        ctx.moveTo(x + 8, y - 24);
        ctx.lineTo(x - 8, y - 8);
        ctx.stroke();

        // Red battle flag
        ctx.fillStyle = '#C0392B';
        ctx.fillRect(x - 18, y - 36, 10, 8);
        ctx.strokeStyle = '#333';
        ctx.beginPath();
        ctx.moveTo(x - 18, y - 36);
        ctx.lineTo(x - 18, y - 8);
        ctx.stroke();
        break;

      default:
        // Standard cottage / workshop
        ctx.fillStyle = '#873600';
        ctx.fillRect(x - 18, y - 24, 36, 24);

        // Thatch/tile roof
        ctx.fillStyle = '#D35400';
        ctx.beginPath();
        ctx.moveTo(x, y - 40);
        ctx.lineTo(x + 22, y - 24);
        ctx.lineTo(x - 22, y - 24);
        ctx.closePath();
        ctx.fill();

        // Glowing window
        ctx.fillStyle = '#F39C12';
        ctx.fillRect(x - 6, y - 16, 12, 10);
        break;
    }
  };

  // Helper: Draw Level Badge above building
  const drawLevelBadge = (ctx, b, x, y) => {
    ctx.fillStyle = 'rgba(0, 0, 0, 0.65)';
    ctx.beginPath();
    ctx.roundRect(x - 20, y - 56, 40, 16, 4);
    ctx.fill();
    ctx.strokeStyle = '#F1C40F';
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = '#F1C40F';
    ctx.font = 'bold 9px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(`★ Lv.${b.level}`, x, y - 45);
  };

  // Helper: Draw Villager Avatar (including Bramble!)
  const drawVillager = (ctx, v, x, y, frameCount) => {
    const isBramble = v.name.toLowerCase().includes('bramble');
    const bob = Math.sin(frameCount * 0.15) * 2;

    if (isBramble) {
      // Bramble: Cute red sprout pet
      ctx.fillStyle = '#E74C3C'; // Red body
      ctx.beginPath();
      ctx.arc(x, y - 10 + bob, 8, 0, Math.PI * 2);
      ctx.fill();

      // Eyes & Spectacles
      ctx.fillStyle = '#FFF';
      ctx.beginPath();
      ctx.arc(x - 3, y - 11 + bob, 2.5, 0, Math.PI * 2);
      ctx.arc(x + 3, y - 11 + bob, 2.5, 0, Math.PI * 2);
      ctx.fill();

      // Green sprout antenna
      ctx.strokeStyle = '#2ECC71';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x, y - 18 + bob);
      ctx.lineTo(x + 2, y - 23 + bob);
      ctx.stroke();
    } else {
      // Human Scholar/Villager
      // Shadow
      ctx.fillStyle = 'rgba(0, 0, 0, 0.2)';
      ctx.beginPath();
      ctx.ellipse(x, y, 6, 3, 0, 0, Math.PI * 2);
      ctx.fill();

      // Tunic
      ctx.fillStyle = v.color || '#3498DB';
      ctx.fillRect(x - 4, y - 12 + bob, 8, 8);

      // Head
      ctx.fillStyle = '#FDEDEC';
      ctx.beginPath();
      ctx.arc(x, y - 16 + bob, 4, 0, Math.PI * 2);
      ctx.fill();

      // Hair
      ctx.fillStyle = '#5D4037';
      ctx.beginPath();
      ctx.arc(x, y - 18 + bob, 4, Math.PI, 0);
      ctx.fill();
    }
  };

  // Helper: Draw Speech Bubble
  const drawSpeechBubble = (ctx, text, x, y) => {
    ctx.font = 'bold 9px sans-serif';
    const metrics = ctx.measureText(text);
    const bubbleW = metrics.width + 12;

    ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
    ctx.beginPath();
    ctx.roundRect(x - bubbleW / 2, y - 14, bubbleW, 16, 4);
    ctx.fill();
    ctx.strokeStyle = '#4C7DFF';
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.fillStyle = '#F2F5FA';
    ctx.textAlign = 'center';
    ctx.fillText(text, x, y - 3);
  };

  // Mouse Handlers for Drag Panning & Building Selection
  const handleMouseDown = (e) => {
    setIsDragging(true);
    setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
  };

  const handleMouseMove = (e) => {
    if (isDragging) {
      setPan({ x: e.clientX - dragStart.x, y: e.clientY - dragStart.y });
    } else {
      // Detect hovered building
      const canvas = canvasRef.current;
      const rect = canvas.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;
      const originX = canvas.width / 2;
      const originY = canvas.height / 5;

      const found = buildings.find(b => {
        const { x, y } = toScreen(b.grid_x, b.grid_y, originX, originY);
        return Math.hypot(mouseX - x, mouseY - y) < 32;
      });
      setHoveredBuilding(found || null);
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  const handleClick = (e) => {
    if (hoveredBuilding) {
      playSound('select');
      if (onSelectBuilding) onSelectBuilding(hoveredBuilding);
    }
  };

  return (
    <div style={{ position: 'relative', width: '100%', height: '620px', borderRadius: '16px', overflow: 'hidden', border: '2px solid rgba(76, 125, 255, 0.25)', boxShadow: '0 12px 36px rgba(0, 0, 0, 0.5)' }}>
      <canvas
        ref={canvasRef}
        width={1280}
        height={620}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onClick={handleClick}
        style={{
          width: '100%',
          height: '100%',
          cursor: isDragging ? 'grabbing' : hoveredBuilding ? 'pointer' : 'grab',
          display: 'block'
        }}
      />

      {/* Floating Canvas Controls & Building Tooltip */}
      {hoveredBuilding && (
        <div style={{
          position: 'absolute',
          bottom: '16px',
          left: '50%',
          transform: 'translateX(-50%)',
          background: 'rgba(19, 26, 40, 0.95)',
          border: '1px solid var(--ob-accent-primary)',
          borderRadius: '10px',
          padding: '8px 18px',
          color: '#F2F5FA',
          fontSize: '0.85rem',
          fontWeight: 700,
          boxShadow: '0 8px 24px rgba(0, 0, 0, 0.6)',
          display: 'flex',
          alignItems: 'center',
          gap: '10px',
          pointerEvents: 'none',
          backdropFilter: 'blur(8px)'
        }}>
          <span>★ {hoveredBuilding.name} (Level {hoveredBuilding.level})</span>
          <span style={{ fontSize: '0.75rem', color: 'var(--ob-accent-primary)', fontWeight: 500 }}>Click to Inspect & Upgrade →</span>
        </div>
      )}
    </div>
  );
}
