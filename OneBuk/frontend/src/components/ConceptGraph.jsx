import React, { useRef, useEffect, useState, useCallback, useMemo } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import axios from 'axios';

const ConceptGraph = ({ onNodeClick, timeOffset = 0 }) => {
  const fgRef = useRef();
  const [rawGraph, setRawGraph] = useState({ nodes: [], edges: [] });
  const [expandedBooks, setExpandedBooks] = useState(new Set());
  const [hoveredNode, setHoveredNode] = useState(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 600 });

  // ACSE Decay Constants
  const HALF_LIVES = { recall: 48, conceptual: 240, application: 96 };

  const loadData = useCallback(async () => {
    try {
      const sId = localStorage.getItem('student_id') || '1';
      const res = await axios.get(`/api/graph?student_id=${sId}`);
      if (res.data && Array.isArray(res.data.nodes)) {
        setRawGraph({ nodes: res.data.nodes, edges: Array.isArray(res.data.edges) ? res.data.edges : [] });
      }
    } catch (err) {
      console.error("Critical Error loading Brain Map:", err);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const getBaseColor = (bookId) => {
    const colors = ['#3B82F6', '#F43F5E', '#10B981', '#F59E0B', '#8B5CF6', '#EC4899', '#06B6D4', '#F97316', '#84CC16', '#6366F1'];
    const id = parseInt(bookId) || 0;
    return colors[Math.abs(id) % colors.length];
  };

  const graphData = useMemo(() => {
    try {
      const visibleNodes = [];
      const visibleLinks = [];
      const bookSeeds = new Map();
      const nodeDepth = new Map();

      if (!rawGraph.nodes || rawGraph.nodes.length === 0) return { nodes: [], links: [] };

      // 1. Generate Seeds
      rawGraph.nodes.forEach(n => {
        const bId = n.book_id ?? 0;
        if (!bookSeeds.has(bId)) {
          const seed = {
            id: `seed_${bId}`,
            label: n.book_title || (bId === 0 ? "Core Foundations" : `Knowledge Source ${bId}`),
            isSeed: true,
            book_id: bId,
            color: getBaseColor(bId),
            level: 0,
            fx: bId === 0 ? 0 : (bId * 300 - 600),
            fy: -300
          };
          bookSeeds.set(bId, seed);
          visibleNodes.push(seed);
        }
      });

      // 2. Hierarchical Depth (BFS)
      const adjacency = new Map();
      rawGraph.edges.forEach(e => {
        const s = (e.source && typeof e.source === 'object') ? e.source.id : e.source;
        const t = (e.target && typeof e.target === 'object') ? e.target.id : e.target;
        if (s && t) {
          if (!adjacency.has(s)) adjacency.set(s, []);
          adjacency.get(s).push(t);
        }
      });

      expandedBooks.forEach(bId => {
        const bookNodes = rawGraph.nodes.filter(n => (n.book_id ?? 0) === bId);
        const bookNodeIds = new Set(bookNodes.map(n => n.id));
        const incoming = new Set();
        rawGraph.edges.forEach(e => {
          const s = (e.source && typeof e.source === 'object') ? e.source.id : e.source;
          const t = (e.target && typeof e.target === 'object') ? e.target.id : e.target;
          if (bookNodeIds.has(t) && bookNodeIds.has(s)) incoming.add(t);
        });

        const roots = bookNodes.filter(n => !incoming.has(n.id));
        (roots.length ? roots : bookNodes.slice(0, 1)).forEach(root => {
          const queue = [{ id: root.id, d: 1 }];
          const visited = new Set();
          while (queue.length > 0) {
            const { id, d } = queue.shift();
            if (!visited.has(id)) {
              visited.add(id);
              nodeDepth.set(id, Math.min(nodeDepth.get(id) || 99, d));
              const neighbors = adjacency.get(id) || [];
              neighbors.forEach(neighbor => {
                if (bookNodeIds.has(neighbor)) queue.push({ id: neighbor, d: d + 1 });
              });
            }
          }
        });
      });

      // 3. Build Final Graph with Hybrid Layout & Simulated Decay
      rawGraph.nodes.forEach(n => {
        const bId = n.book_id ?? 0;
        if (expandedBooks.has(bId)) {
          const depth = nodeDepth.get(n.id) || 1;
          
          // Apply Simulated Decay
          let decayedCP = { ...n.cognitive_profile };
          if (timeOffset > 0 && decayedCP) {
            const hours = timeOffset * 24;
            Object.keys(decayedCP).forEach(dim => {
              if (HALF_LIVES[dim]) {
                decayedCP[dim] = decayedCP[dim] * (0.5 ** (hours / HALF_LIVES[dim]));
              }
            });
          }

          const avgMastery = decayedCP ? (Object.values(decayedCP).reduce((a,b)=>a+b, 0) / 3) : n.mastery;

          const node = { 
            ...n, 
            level: depth, 
            color: getBaseColor(bId),
            cognitive_profile: decayedCP,
            mastery: avgMastery,
            bkt_score: avgMastery, // Ensure bkt_score maps to mastery
            mastered: avgMastery >= 0.8
          };
          
          if (depth === 1) {
            const seed = bookSeeds.get(bId);
            const siblings = rawGraph.nodes.filter(sn => (sn.book_id ?? 0) === bId && nodeDepth.get(sn.id) === 1);
            const idx = siblings.findIndex(s => s.id === n.id);
            node.fx = (seed.fx || 0) + (idx * 120 - (siblings.length * 60));
            node.fy = -150;
          }

          visibleNodes.push(node);
          if (depth === 1) {
            visibleLinks.push({ source: `seed_${bId}`, target: n.id, isSeedLink: true, color: getBaseColor(bId), type: 'prerequisite' });
          }
        }
      });

      const visibleIds = new Set(visibleNodes.map(n => n.id));
      rawGraph.edges.forEach(e => {
        const s = (e.source && typeof e.source === 'object') ? e.source.id : e.source;
        const t = (e.target && typeof e.target === 'object') ? e.target.id : e.target;
        if (visibleIds.has(s) && visibleIds.has(t)) {
          const sourceNode = rawGraph.nodes.find(n => n.id === s);
          visibleLinks.push({ 
            source: s, 
            target: t, 
            isSeedLink: false, 
            color: getBaseColor(sourceNode?.book_id ?? 0),
            level: nodeDepth.get(s) || 1,
            type: e.type || 'prerequisite'
          });
        }
      });

      return { nodes: visibleNodes, links: visibleLinks };
    } catch (err) {
      console.error("Error in Brain Map computation:", err);
      return { nodes: [], links: [] };
    }
  }, [rawGraph, expandedBooks, timeOffset]);

  const toggleBook = (node) => {
    if (node.isSeed) {
      setExpandedBooks(prev => {
        const next = new Set(prev);
        if (next.has(node.book_id)) next.delete(node.book_id);
        else next.add(node.book_id);
        return next;
      });
    } else {
      onNodeClick && onNodeClick(node);
    }
  };

  useEffect(() => {
    const updateSize = () => {
      const container = document.querySelector('.graph-wrapper');
      if (container) setDimensions({ width: container.clientWidth, height: container.clientHeight });
    };
    updateSize(); window.addEventListener('resize', updateSize);
    return () => window.removeEventListener('resize', updateSize);
  }, []);

  useEffect(() => {
    if (fgRef.current && graphData.nodes.length > 0) {
      fgRef.current.d3Force('charge').strength(-800);
      fgRef.current.d3Force('link').distance(l => l.isSeedLink ? 140 : 100);
      fgRef.current.d3ReheatSimulation();
      
      // Auto zoom to fit the newly loaded or expanded graph nodes
      setTimeout(() => {
        if (fgRef.current) {
          fgRef.current.zoomToFit(600, 100);
        }
      }, 200);
    }
  }, [graphData]);

  const getMasteryColor = (score) => {
    if (score >= 0.8) return '#1fdb96'; // Green
    if (score >= 0.4) return '#f5a822'; // Amber
    return '#3a4d6b'; // Muted
  };

  return (
    <div className="graph-wrapper" style={{ width: '100%', height: '100%', position: 'relative' }}>
      <button 
        onClick={() => fgRef.current && fgRef.current.zoomToFit(600, 100)}
        style={{
          position: 'absolute',
          bottom: '24px',
          right: '24px',
          background: 'rgba(77, 158, 255, 0.15)',
          border: '1px solid rgba(77, 158, 255, 0.4)',
          color: '#4d9eff',
          borderRadius: '999px',
          padding: '8px 16px',
          fontSize: '0.78rem',
          fontWeight: 700,
          cursor: 'pointer',
          backdropFilter: 'blur(12px)',
          transition: 'all 0.2s',
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          boxShadow: '0 4px 12px rgba(0,0,0,0.25)',
          zIndex: 10
        }}
        onMouseEnter={(e) => {
          e.target.style.background = '#4d9eff';
          e.target.style.color = '#fff';
        }}
        onMouseLeave={(e) => {
          e.target.style.background = 'rgba(77, 158, 255, 0.15)';
          e.target.style.color = '#4d9eff';
        }}
      >
        🎯 Center Map
      </button>
      <ForceGraph2D
        ref={fgRef}
        graphData={graphData}
        width={dimensions.width}
        height={dimensions.height}
        backgroundColor="rgba(0,0,0,0)"
        
        // --- Links ---
        linkColor={l => {
          if (l.type === 'misconception') return '#ff4444';
          if (l.type === 'analogy') return '#8B5CF6';
          
          const isHighlighted = hoveredNode && (
            (l.source?.id || l.source) === hoveredNode.id || 
            (l.target?.id || l.target) === hoveredNode.id
          );
          if (isHighlighted) return '#fff';
          if (hoveredNode) return 'rgba(255,255,255,0.02)';
          return l.color + '66'; 
        }}
        linkDashArray={l => l.type === 'analogy' ? [3, 2] : null}
        linkWidth={l => {
          if (l.type === 'misconception') return 3;
          return l.isSeedLink ? 1.5 : (hoveredNode && ((l.source?.id || l.source) === hoveredNode.id) ? 3 : 2);
        }}
        linkDirectionalArrowLength={l => l.isSeedLink ? 0 : 5}
        linkDirectionalArrowRelPos={0.8}
        linkCurvature={l => l.type === 'analogy' ? 0.3 : 0.1}
        
        // --- Tooltips (Cognitive Profile) ---
        nodeLabel={node => {
          if (node.isSeed) return node.label;
          const cp = node.cognitive_profile || {};
          return `
            <div style="background: rgba(0,0,0,0.9); padding: 12px; border-radius: 8px; border: 1px solid ${node.color}">
              <strong style="color: ${node.color}">${node.label}</strong><br/>
              <div style="margin-top: 8px; font-size: 0.8rem">
                Recall: ${Math.round((cp.recall || 0) * 100)}%<br/>
                Conceptual: ${Math.round((cp.conceptual || 0) * 100)}%<br/>
                Application: ${Math.round((cp.application || 0) * 100)}%<br/>
                <hr style="opacity: 0.2; margin: 8px 0;"/>
                <span style="color: ${node.instability > 0.4 ? '#ff4444' : '#00ff88'}">
                  Stability: ${Math.round((node.stability || 0) * 100)}%<br/>
                  Instability Risk: ${Math.round((node.instability || 0) * 100)}%
                </span>
              </div>
            </div>
          `;
        }}

        // --- Nodes ---
        onNodeClick={toggleBook}
        onNodeHover={setHoveredNode}
        nodeCanvasObject={(node, ctx, globalScale) => {
          const isHovered = hoveredNode?.id === node.id;
          const importance = node.importance || 0.5;
          const baseRadius = node.isSeed ? 18 : (node.level === 1 ? 10 : 6) + (importance * 10);
          const radius = baseRadius * (isHovered ? 1.25 : 1);
          const color = node.color || '#fff';
          const mastery = node.mastery || 0;
          const mColor = getMasteryColor(mastery);

          // 1. Instability Pulse / Active Node Pulse (Predictive Warning or Active state)
          if (node.is_active || (mastery >= 0.4 && mastery < 0.8) || node.instability > 0.4) {
            const pulse = (Math.sin(Date.now() / 300) + 1) / 2;
            ctx.beginPath();
            ctx.arc(node.x, node.y, radius + 6 + 4 * pulse, 0, 2 * Math.PI);
            ctx.strokeStyle = node.instability > 0.4 ? `rgba(255, 68, 68, ${0.4 * pulse})` : mColor + '99';
            ctx.lineWidth = 1.5;
            ctx.stroke();
          }

          // 2. Glow matching mastery color
          ctx.beginPath();
          ctx.arc(node.x, node.y, radius + 4, 0, 2 * Math.PI);
          ctx.fillStyle = mColor + '20';
          ctx.fill();

          // 3. Main Body (uses book color but glows by mastery)
          ctx.beginPath();
          ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI);
          ctx.fillStyle = color;
          
          if (node.mastered) {
            ctx.shadowBlur = 12;
            ctx.shadowColor = '#00ff88';
          }
          ctx.fill();
          ctx.shadowBlur = 0;

          // 4. Border for hierarchy
          ctx.lineWidth = 2 / globalScale;
          ctx.strokeStyle = node.level === 1 ? 'rgba(255,255,255,0.8)' : 'rgba(255,255,255,0.2)';
          ctx.stroke();

          // Icon for seeds
          if (node.isSeed) {
            ctx.font = `${18 / globalScale}px serif`;
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(node.book_id === 0 ? '⚛️' : '📚', node.x, node.y);
          }

          // Label: Fade out until hovered, or if it is seed node
          if (node.isSeed || isHovered) {
            const fontSize = node.isSeed ? 14 : (node.level === 1 ? 12 : 10);
            ctx.font = `${node.level <= 1 ? 'bold' : '500'} ${fontSize / globalScale}px Outfit, sans-serif`;
            ctx.fillStyle = '#fff';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'top';
            ctx.fillText(node.label || '', node.x, node.y + radius + 5);
          }
        }}
        nodeCanvasObjectMode={() => 'replace'}
      />

      <div style={{ position: 'absolute', bottom: '1.5rem', left: '1.5rem', pointerEvents: 'none' }}>
        <div style={{ background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(10px)', padding: '1rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.1)', color: '#fff' }}>
          <div style={{ fontSize: '0.7rem', opacity: 0.6, marginBottom: '0.5rem', textTransform: 'uppercase', letterSpacing: '1px' }}>System Status</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1rem', fontSize: '0.8rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#fff' }}></div> Seed Node
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#00ff88' }}></div> Mastered
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ width: '12px', height: '2px', background: '#8B5CF6' }}></div> Analogy
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{ width: '12px', height: '2px', background: '#ff4444' }}></div> Misconception
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ConceptGraph;


