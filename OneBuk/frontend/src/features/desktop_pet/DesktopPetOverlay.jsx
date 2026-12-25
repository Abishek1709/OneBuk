import React, { useEffect, useRef, useState, useCallback } from 'react';
import { useLocation } from 'react-router-dom';
import * as THREE from 'three';
import { BrambleModel } from './BrambleModel';
import { BrambleBrainFSM, PetState } from './BrambleBrainFSM';
import { brambleAudio } from './BrambleAudio';
import { wellnessService } from './BrambleWellnessService';
import MiniDragonSprite from './MiniDragonSprite';
import {
  Heart,
  Droplets,
  Sparkles,
  Moon,
  Volume2,
  VolumeX,
  Eye,
  Flame,
  ChevronUp,
  ChevronDown,
  Minus,
  Plus,
  Compass,
  Zap,
  Activity,
  Award
} from 'lucide-react';

const FullDesktopPetOverlay = () => {
  const mountRef = useRef(null);
  const fsmRef = useRef(null);
  const modelRef = useRef(null);
  const sceneRef = useRef(null);
  const cameraRef = useRef(null);
  const rendererRef = useRef(null);

  const [speech, setSpeech] = useState(null);
  const lastSpeechRef = useRef(null);
  const [dockOpen, setDockOpen] = useState(false);
  const [muted, setMuted] = useState(false);
  const [readAloud, setReadAloud] = useState(() => brambleAudio.isReadAloudEnabled());
  const [roamMode, setRoamMode] = useState('FREE');
  const [pettingEffects, setPettingEffects] = useState([]);
  const [petStateName, setPetStateName] = useState('IDLE');
  const [fsmPosState, setFsmPosState] = useState({ x: 300, y: 300 });
  const [scaleFactor, setScaleFactor] = useState(() => {
    try {
      const saved = localStorage.getItem('onebuk_bramble_scale');
      if (saved) {
        const val = parseFloat(saved);
        if (!isNaN(val) && val >= 0.15 && val <= 0.65) return val;
      }
    } catch (_) {}
    return 0.28;
  });

  const location = useLocation();
  const [mascotMode, setMascotMode] = useState(() => {
    return localStorage.getItem('onebuk_mascot_mode') || 'contextual';
  });

  useEffect(() => {
    const handleMode = (e) => {
      if (e.detail) setMascotMode(e.detail);
    };
    window.addEventListener('onebuk:mascot:mode', handleMode);
    return () => window.removeEventListener('onebuk:mascot:mode', handleMode);
  }, []);

  // Synchronize 3D mascot costume & quips when a topic is primed anywhere across the platform
  useEffect(() => {
    const handleTopicPrimed = (e) => {
      const topic = e.detail?.topic;
      if (topic) {
        if (modelRef.current && typeof modelRef.current.setTopicTheme === 'function') {
          modelRef.current.setTopicTheme(topic);
        }
        if (fsmRef.current && typeof fsmRef.current.setTopicFocus === 'function') {
          fsmRef.current.setTopicFocus(topic);
        }
      }
    };
    window.addEventListener('onebuk:topic:primed', handleTopicPrimed);
    return () => window.removeEventListener('onebuk:topic:primed', handleTopicPrimed);
  }, []);

  // Contextual visibility: active on Learn, Lessons, Lab, and Pet Lounge; quiet on Home, Progress, Apps
  const isContextualScreen = location.pathname.startsWith('/learn') ||
                             location.pathname.startsWith('/lesson') ||
                             location.pathname.startsWith('/simulate') ||
                             location.pathname.startsWith('/lab') ||
                             location.pathname.startsWith('/pet') ||
                             location.pathname.startsWith('/companion');

  const isMascotVisible = mascotMode === 'always' ? true :
                          mascotMode === 'minimal' ? false :
                          isContextualScreen;

  // Drive metrics for UI display
  const [drives, setDrives] = useState({
    energy: 85,
    mood: 90,
    curiosity: 60,
    friendshipBond: 40
  });

  // Wellness metrics
  const [wellness, setWellness] = useState(() => wellnessService.getStats());

  // Mouse & Dragging State
  const isDraggingRef = useRef(false);
  const dragStartPosRef = useRef({ x: 0, y: 0 });
  const hasMovedSignificantlyRef = useRef(false);
  const mouseScreenRef = useRef({ x: 0, y: 0 });

  // Sound toggle sync
  const toggleMute = () => {
    const nextMuted = !muted;
    setMuted(nextMuted);
    brambleAudio.setMuted(nextMuted);
  };

  useEffect(() => {
    const width = window.innerWidth;
    const height = window.innerHeight;

    // 1. Initialize FSM & Locomotion
    const fsm = new BrambleBrainFSM({ width, height });
    fsm.pos = { x: Math.max(80, width - 140), y: Math.max(80, height - 75), z: 0 };
    fsm.targetPos = { ...fsm.pos };
    fsmRef.current = fsm;
    setFsmPosState({ ...fsm.pos });
    setRoamMode(fsm.roamMode);

    // 2. Setup Three.js WebGL Scene with 100% Alpha Transparency
    const scene = new THREE.Scene();
    sceneRef.current = scene;

    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.set(0, 0, 35);
    cameraRef.current = camera;

    const renderer = new THREE.WebGLRenderer({
      alpha: true,
      antialias: true,
      premultipliedAlpha: false
    });
    renderer.setClearColor(0x000000, 0); // 100% transparent clear color
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;

    // Direct overlay canvas style (completely click-through)
    renderer.domElement.style.position = 'absolute';
    renderer.domElement.style.top = '0';
    renderer.domElement.style.left = '0';
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.pointerEvents = 'none';
    renderer.domElement.style.background = 'transparent';
    rendererRef.current = renderer;

    if (mountRef.current) {
      mountRef.current.innerHTML = '';
      mountRef.current.appendChild(renderer.domElement);
    }

    // 3. Studio 3-Point PBR Lighting for Cinematic Form & Depth
    const ambientLight = new THREE.AmbientLight(0xfffbeb, 0.38);
    scene.add(ambientLight);

    // Warm Golden Key Light
    const keyLight = new THREE.DirectionalLight(0xfffbeb, 1.8);
    keyLight.position.set(8, 14, 12);
    scene.add(keyLight);

    // Soft Blue Fill Light
    const fillLight = new THREE.DirectionalLight(0xbae6fd, 0.7);
    fillLight.position.set(-8, 6, 8);
    scene.add(fillLight);

    // Emerald Rim Light (Creates sharp silhouette for velvety moss)
    const rimLight = new THREE.DirectionalLight(0x34d399, 1.9);
    rimLight.position.set(-6, 8, -10);
    scene.add(rimLight);

    // 4. Procedural Bramble Model Rig
    const model = new BrambleModel();
    model.root.scale.set(scaleFactor, scaleFactor, scaleFactor);
    scene.add(model.root);
    modelRef.current = model;

    const initialTopic = localStorage.getItem('onebuk_primed_topic') || 'Electric Circuits';
    model.setTopicTheme(initialTopic);

    // 2D Screen to 3D World coordinate projection
    const getScreenWorldRatio = () => {
      const fovRad = (camera.fov * Math.PI) / 180;
      const visibleHeightAtZ0 = 2 * Math.tan(fovRad / 2) * camera.position.z;
      const visibleWidthAtZ0 = visibleHeightAtZ0 * camera.aspect;
      return { visibleWidthAtZ0, visibleHeightAtZ0 };
    };

    const screenToWorld = (screenX, screenY, depthZ = 0) => {
      const { visibleWidthAtZ0, visibleHeightAtZ0 } = getScreenWorldRatio();
      const worldX = (screenX / window.innerWidth - 0.5) * visibleWidthAtZ0;
      const worldY = -(screenY / window.innerHeight - 0.5) * visibleHeightAtZ0;
      return new THREE.Vector3(worldX, worldY, depthZ);
    };

    // 5. Animation Render Loop
    let lastTime = performance.now();
    let animFrameId = null;
    let prevState = fsm.state;

    const animate = () => {
      const now = performance.now();
      const dt = Math.min((now - lastTime) / 1000, 0.1);
      lastTime = now;

      fsm.step(dt, mouseScreenRef.current);

      // Sound triggers on state changes
      if (fsm.state !== prevState) {
        if (fsm.state === PetState.DRINK_WATER) {
          brambleAudio.play('water_sip');
        } else if (fsm.state === PetState.FLYING) {
          brambleAudio.play('flutter');
        } else if (fsm.state === PetState.STRETCH) {
          brambleAudio.play('chime');
        } else if (fsm.state === PetState.HEAT_PANIC) {
          brambleAudio.play('heat_whew');
        } else if (fsm.state === PetState.CELEBRATE) {
          brambleAudio.play('chirp');
        }
        prevState = fsm.state;
      }

      setPetStateName(fsm.state);
      setSpeech(fsm.activeSpeech);
      if (fsm.activeSpeech?.text && fsm.activeSpeech.text !== lastSpeechRef.current) {
        lastSpeechRef.current = fsm.activeSpeech.text;
        brambleAudio.speak(fsm.activeSpeech.text);
      }
      setFsmPosState({ x: fsm.pos.x, y: fsm.pos.y });
      setDrives({ ...fsm.drives });

      // Synchronize 3D model position
      const worldPos = screenToWorld(fsm.pos.x, fsm.pos.y, fsm.pos.z);
      model.root.position.lerp(worldPos, 0.25);

      // Facing orientation & banking roll
      const targetRotY = fsm.facing > 0 ? Math.PI / 4 : -Math.PI / 4;
      model.root.rotation.y = THREE.MathUtils.lerp(model.root.rotation.y, targetRotY, 0.12);
      if (fsm.rot) {
        model.root.rotation.z = THREE.MathUtils.lerp(model.root.rotation.z, fsm.rot.z || 0, 0.15);
        model.root.rotation.x = THREE.MathUtils.lerp(model.root.rotation.x, fsm.rot.x || 0, 0.15);
      }

      // Update Skeletal Animations with Mouse Gaze
      model.update(dt, fsm.state, fsm.mood, mouseScreenRef.current, fsm.isDragged);

      renderer.render(scene, camera);
      animFrameId = requestAnimationFrame(animate);
    };

    animFrameId = requestAnimationFrame(animate);

    // Window Resize Handler
    const handleResize = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
      fsm.setBounds(w, h);
    };
    window.addEventListener('resize', handleResize);

    // Global Mouse Tracking for Gaze Raycasting
    const handleGlobalMouseMove = (e) => {
      mouseScreenRef.current = {
        x: (e.clientX / window.innerWidth) * 2 - 1,
        y: -(e.clientY / window.innerHeight) * 2 + 1
      };
    };
    window.addEventListener('mousemove', handleGlobalMouseMove);

    // Custom Event Listeners (OneBuk Circuit Solver & Telemetry Bridges)
    const handleCircuitBurnout = () => {
      fsm.handleCircuitBurnout();
      brambleAudio.play('chirp');
    };
    const handleCircuitSuccess = () => {
      fsm.handleCircuitSuccess();
      brambleAudio.play('chime');
    };
    const handleCpuAlert = (e) => {
      fsm.drives.thermalLoad = e.detail?.load || 85;
    };

    window.addEventListener('onebuk:circuit:burnout', handleCircuitBurnout);
    window.addEventListener('onebuk:circuit:success', handleCircuitSuccess);
    window.addEventListener('onebuk:system:cpu', handleCpuAlert);

    return () => {
      cancelAnimationFrame(animFrameId);
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('mousemove', handleGlobalMouseMove);
      window.removeEventListener('onebuk:circuit:burnout', handleCircuitBurnout);
      window.removeEventListener('onebuk:circuit:success', handleCircuitSuccess);
      window.removeEventListener('onebuk:system:cpu', handleCpuAlert);
      if (renderer.domElement && renderer.domElement.parentNode) {
        renderer.domElement.parentNode.removeChild(renderer.domElement);
      }
    };
  }, []);

  // Update 3D model scale dynamically whenever scaleFactor changes without scene tear-down
  useEffect(() => {
    if (modelRef.current && modelRef.current.root) {
      modelRef.current.root.scale.set(scaleFactor, scaleFactor, scaleFactor);
    }
  }, [scaleFactor]);

  // Synchronize scale across all tabs, pages, and Pet Lounge
  useEffect(() => {
    const handleScaleEvent = (e) => {
      if (e.detail && typeof e.detail === 'number') {
        const val = Math.max(0.18, Math.min(0.55, e.detail));
        setScaleFactor(val);
      }
    };
    const handleStorage = (e) => {
      if (e.key === 'onebuk_bramble_scale' && e.newValue) {
        const val = parseFloat(e.newValue);
        if (!isNaN(val)) setScaleFactor(Math.max(0.18, Math.min(0.55, val)));
      }
    };
    window.addEventListener('bramble:scale', handleScaleEvent);
    window.addEventListener('storage', handleStorage);
    return () => {
      window.removeEventListener('bramble:scale', handleScaleEvent);
      window.removeEventListener('storage', handleStorage);
    };
  }, []);

  // --- MOUSE & TOUCH INTERACTIONS ---

  const handlePointerDown = (e) => {
    isDraggingRef.current = true;
    hasMovedSignificantlyRef.current = false;
    dragStartPosRef.current = { x: e.clientX, y: e.clientY };

    if (fsmRef.current) {
      fsmRef.current.startDrag(e.clientX, e.clientY);
      brambleAudio.play('chirp');
    }
  };

  const handlePointerMove = (e) => {
    if (isDraggingRef.current && fsmRef.current) {
      const dist = Math.hypot(e.clientX - dragStartPosRef.current.x, e.clientY - dragStartPosRef.current.y);
      if (dist > 5) hasMovedSignificantlyRef.current = true;
      fsmRef.current.updateDrag(e.clientX, e.clientY);
    }
  };

  const handlePointerUp = (e) => {
    if (isDraggingRef.current && fsmRef.current) {
      isDraggingRef.current = false;
      fsmRef.current.endDrag();

      if (!hasMovedSignificantlyRef.current) {
        fsmRef.current.pet();
        brambleAudio.play('purr');
        spawnHearts(e.clientX, e.clientY);
      }
    }
  };

  const spawnHearts = (x, y) => {
    const id = Date.now() + Math.random();
    setPettingEffects(prev => [...prev, { id, x, y }]);
    setTimeout(() => {
      setPettingEffects(prev => prev.filter(item => item.id !== id));
    }, 1200);
  };

  const handleDrink = () => {
    if (fsmRef.current) {
      fsmRef.current.triggerHydration();
      const updated = wellnessService.logWaterIntake();
      setWellness(wellnessService.getStats());
      brambleAudio.play('water_sip');
    }
  };

  const handleStretch = () => {
    if (fsmRef.current) {
      fsmRef.current.triggerStretch();
      const updated = wellnessService.logStretchCompleted();
      setWellness(wellnessService.getStats());
      brambleAudio.play('chime');
    }
  };

  const handleFact = () => {
    if (fsmRef.current) {
      fsmRef.current.triggerRandomFact();
      brambleAudio.play('chirp');
    }
  };

  const handleCelebrate = () => {
    if (fsmRef.current) {
      fsmRef.current.triggerCelebration('Learning milestone reached!');
      brambleAudio.play('chime');
    }
  };

  const handleNap = () => {
    if (fsmRef.current) {
      fsmRef.current.transitionTo(PetState.NAP);
      fsmRef.current.say('zZz... Cozy nap time! Wake me when ready to study! 💤', 4.0, '💤');
    }
  };

  const handleToggleRoam = () => {
    if (fsmRef.current) {
      const newMode = fsmRef.current.toggleRoamMode();
      setRoamMode(newMode);
      fsmRef.current.say(
        newMode === 'FREE' ? '🕊️ Free roam enabled! Exploring workspace!' : '⚓ Roosting on taskbar!',
        3.5,
        newMode === 'FREE' ? '🕊️' : '⚓'
      );
    }
  };

  const adjustScale = (delta) => {
    const newScale = Math.round(Math.max(0.18, Math.min(0.55, scaleFactor + delta)) * 100) / 100;
    setScaleFactor(newScale);
    try {
      localStorage.setItem('onebuk_bramble_scale', newScale.toString());
      window.dispatchEvent(new CustomEvent('bramble:scale', { detail: newScale }));
    } catch (_) {}
    if (modelRef.current && modelRef.current.root) {
      modelRef.current.root.scale.set(newScale, newScale, newScale);
    }
  };

  return (
    <>
      {/* 1. Transparent Fullscreen WebGL Canvas Overlay (Never Blocks Clicks) */}
      <div
        ref={mountRef}
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          width: '100vw',
          height: '100vh',
          pointerEvents: 'none',
          zIndex: 9998,
          overflow: 'hidden',
          background: 'transparent',
          display: isMascotVisible ? 'block' : 'none'
        }}
      />

      {isMascotVisible && (
        <>
          {/* 2. Bramble Interactive Click & Drag Hitbox (Small, Compact Size) */}
          <div
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            style={{
              position: 'fixed',
              left: `${fsmPosState.x - 34}px`,
              top: `${fsmPosState.y - 34}px`,
              width: '68px',
              height: '68px',
              borderRadius: '50%',
              cursor: isDraggingRef.current ? 'grabbing' : 'grab',
              zIndex: 9999,
              touchAction: 'none',
              pointerEvents: 'auto',
              background: 'transparent'
            }}
            title="Bramble the Pygmy Drake • Click to pet, drag to pick up!"
          />

          {/* 3. Standardized Socratic Speech Bubble with Explicit Speaker Header */}
          {speech && (() => {
            const clearance = Math.round(48 + scaleFactor * 120);
            const isBelow = fsmPosState.y < (clearance + 50);
            const bubbleLeft = Math.min(window.innerWidth - 150, Math.max(150, fsmPosState.x));
            const arrowOffset = Math.max(-80, Math.min(80, fsmPosState.x - bubbleLeft));

            return (
              <div
                style={{
                  position: 'fixed',
                  left: `${bubbleLeft}px`,
                  top: isBelow ? `${fsmPosState.y + clearance - 10}px` : `${Math.max(20, fsmPosState.y - clearance)}px`,
                  transform: isBelow ? 'translate(-50%, 0)' : 'translate(-50%, -100%)',
                  zIndex: 10000,
                  maxWidth: '300px',
                  minWidth: '160px',
                  background: 'var(--ob-bg-surface-elevated)',
                  backdropFilter: 'blur(16px)',
                  color: 'var(--ob-text-primary)',
                  padding: '10px 14px',
                  borderRadius: '16px',
                  boxShadow: 'var(--ob-shadow-card)',
                  border: '1px solid var(--ob-border-hover)',
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '10px',
                  pointerEvents: 'auto',
                  animation: 'fadeIn 0.2s ease-out'
                }}
              >
                {/* Directional speech pointer arrow pointing to Bramble */}
                <div
                  style={{
                    position: 'absolute',
                    left: `calc(50% + ${arrowOffset}px)`,
                    transform: 'translateX(-50%)',
                    ...(isBelow
                      ? {
                          top: '-7px',
                          width: 0,
                          height: 0,
                          borderLeft: '7px solid transparent',
                          borderRight: '7px solid transparent',
                          borderBottom: '7px solid var(--ob-bg-surface-elevated)'
                        }
                      : {
                          bottom: '-7px',
                          width: 0,
                          height: 0,
                          borderLeft: '7px solid transparent',
                          borderRight: '7px solid transparent',
                          borderTop: '7px solid var(--ob-bg-surface-elevated)'
                        })
                  }}
                />
                <span style={{ fontSize: '1.25rem', flexShrink: 0, lineHeight: 1.1 }}>{speech.icon || '💬'}</span>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px' }}>
                    <div style={{
                      fontSize: '0.68rem',
                      fontWeight: 700,
                      textTransform: 'uppercase',
                      letterSpacing: '0.6px',
                      color: 'var(--ob-accent-primary)'
                    }}>
                      🐲 Bramble · Companion
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        brambleAudio.speak(speech.text);
                      }}
                      style={{
                        background: 'transparent',
                        border: 'none',
                        color: 'var(--ob-accent-primary)',
                        cursor: 'pointer',
                        padding: '0 2px',
                        display: 'flex',
                        alignItems: 'center'
                      }}
                      title="Read speech aloud"
                    >
                      <Volume2 size={12} />
                    </button>
                  </div>
                  <div style={{ fontSize: '12px', lineHeight: '1.45', fontWeight: 500, color: 'var(--ob-text-primary)' }}>
                    {speech.text}
                  </div>
                </div>
              </div>
            );
          })()}

          {/* 4. Heart Sparkle Effects when Petted */}
          {pettingEffects.map(p => (
        <div
          key={p.id}
          style={{
            position: 'fixed',
            left: `${p.x}px`,
            top: `${p.y - 25}px`,
            pointerEvents: 'none',
            zIndex: 10001,
            color: '#f472b6',
            fontSize: '18px',
            fontWeight: 700
          }}
        >
          💖 ✨
        </div>
      ))}

      {/* 5. Sleek Collapsible Floating Control Dock (Bottom-Right) */}
      <div
        style={{
          position: 'fixed',
          bottom: '16px',
          right: '16px',
          zIndex: 10000,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'flex-end',
          gap: '8px',
          pointerEvents: 'auto'
        }}
      >
        {dockOpen && (
          <div
            style={{
              background: 'rgba(15, 23, 42, 0.96)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(51, 65, 85, 0.8)',
              borderRadius: '20px',
              padding: '12px 14px',
              boxShadow: '0 20px 40px rgba(0, 0, 0, 0.7)',
              width: '260px',
              display: 'flex',
              flexDirection: 'column',
              gap: '10px',
              fontSize: '11px',
              color: '#f1f5f9'
            }}
          >
            {/* Header with Mute & Title */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingBottom: '6px', borderBottom: '1px solid rgba(51, 65, 85, 0.6)' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontWeight: 700, color: '#34d399' }}>
                <span>Bramble Companion</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <a
                  href="/pet"
                  style={{
                    color: '#94a3b8',
                    textDecoration: 'none',
                    fontSize: '10px',
                    background: 'rgba(255,255,255,0.06)',
                    padding: '2px 6px',
                    borderRadius: '6px'
                  }}
                  title="Open 3D Lounge"
                >
                  Lounge ↗
                </a>
                <button
                  onClick={() => {
                    const next = !readAloud;
                    setReadAloud(next);
                    brambleAudio.setReadAloud(next);
                    if (next) brambleAudio.speak("Voice read-aloud active!");
                  }}
                  style={{
                    background: readAloud ? 'rgba(52, 211, 153, 0.2)' : 'transparent',
                    border: readAloud ? '1px solid rgba(52, 211, 153, 0.4)' : '1px solid transparent',
                    color: readAloud ? '#34d399' : '#94a3b8',
                    cursor: 'pointer',
                    padding: '1px 5px',
                    borderRadius: '4px',
                    fontSize: '10px',
                    fontWeight: 600
                  }}
                  title={readAloud ? 'Disable Read Aloud' : 'Enable Read Aloud'}
                >
                  🗣️ {readAloud ? 'ON' : 'OFF'}
                </button>
                <button
                  onClick={toggleMute}
                  style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: '2px' }}
                  title={muted ? 'Unmute Sound' : 'Mute Sound'}
                >
                  {muted ? <VolumeX size={14} /> : <Volume2 size={14} />}
                </button>
              </div>
            </div>

            {/* Live Internal Drive Gauges */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px', background: 'rgba(30, 41, 59, 0.6)', padding: '6px 8px', borderRadius: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', color: '#94a3b8' }}>
                <Zap size={11} style={{ color: '#fbbf24' }} />
                <span>Energy: <strong style={{ color: '#fef08a' }}>{Math.round(drives.energy)}%</strong></span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', color: '#94a3b8' }}>
                <Heart size={11} style={{ color: '#f472b6' }} />
                <span>Mood: <strong style={{ color: '#fbcfe8' }}>{Math.round(drives.mood)}%</strong></span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', color: '#94a3b8' }}>
                <Droplets size={11} style={{ color: '#60a5fa' }} />
                <span>Water: <strong style={{ color: '#bae6fd' }}>{wellness.waterCount}/{wellness.waterGoal}</strong></span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '10px', color: '#94a3b8' }}>
                <Award size={11} style={{ color: '#a78bfa' }} />
                <span>Bond: <strong style={{ color: '#ddd6fe' }}>{Math.round(drives.friendshipBond)}%</strong></span>
              </div>
            </div>

            {/* Size Slider Controls */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'rgba(30, 41, 59, 0.6)', padding: '4px 8px', borderRadius: '10px' }}>
              <span style={{ fontSize: '10px', color: '#94a3b8' }}>Pet Scale: <strong>{Math.round(scaleFactor * 100)}%</strong></span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <button
                  onClick={() => adjustScale(-0.06)}
                  style={{ background: 'rgba(255,255,255,0.08)', border: 'none', color: '#f1f5f9', borderRadius: '6px', width: '22px', height: '22px', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}
                  title="Make Smaller"
                >
                  <Minus size={12} />
                </button>
                <button
                  onClick={() => adjustScale(0.06)}
                  style={{ background: 'rgba(255,255,255,0.08)', border: 'none', color: '#f1f5f9', borderRadius: '6px', width: '22px', height: '22px', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}
                  title="Make Bigger"
                >
                  <Plus size={12} />
                </button>
              </div>
            </div>

            {/* Quick Actions Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              <button
                onClick={handleDrink}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  background: 'rgba(59, 130, 246, 0.18)',
                  border: '1px solid rgba(59, 130, 246, 0.35)',
                  color: '#93c5fd',
                  padding: '6px 8px',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  fontSize: '11px',
                  fontWeight: 600
                }}
              >
                <Droplets size={13} style={{ color: '#60a5fa' }} />
                <span>Drink Water</span>
              </button>

              <button
                onClick={handleStretch}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  background: 'rgba(16, 185, 129, 0.18)',
                  border: '1px solid rgba(16, 185, 129, 0.35)',
                  color: '#6ee7b7',
                  padding: '6px 8px',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  fontSize: '11px',
                  fontWeight: 600
                }}
              >
                <Eye size={13} style={{ color: '#34d399' }} />
                <span>20-20-20 Eye</span>
              </button>

              <button
                onClick={handleFact}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  background: 'rgba(245, 158, 11, 0.18)',
                  border: '1px solid rgba(245, 158, 11, 0.35)',
                  color: '#fcd34d',
                  padding: '6px 8px',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  fontSize: '11px',
                  fontWeight: 600
                }}
              >
                <Sparkles size={13} style={{ color: '#fbbf24' }} />
                <span>Science Fact</span>
              </button>

              <button
                onClick={handleCelebrate}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  background: 'rgba(249, 115, 22, 0.18)',
                  border: '1px solid rgba(249, 115, 22, 0.35)',
                  color: '#fdba74',
                  padding: '6px 8px',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  fontSize: '11px',
                  fontWeight: 600
                }}
              >
                <Flame size={13} style={{ color: '#fb923c' }} />
                <span>Celebrate</span>
              </button>
            </div>

            {/* Roaming & Nap Controls */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              <button
                onClick={handleToggleRoam}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '5px',
                  background: roamMode === 'FREE' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(148, 163, 184, 0.15)',
                  border: '1px solid rgba(148, 163, 184, 0.3)',
                  color: roamMode === 'FREE' ? '#6ee7b7' : '#94a3b8',
                  padding: '6px',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  fontSize: '10px',
                  fontWeight: 600
                }}
              >
                <Compass size={12} />
                <span>{roamMode === 'FREE' ? 'Free Roam' : 'Taskbar Only'}</span>
              </button>

              <button
                onClick={handleNap}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '5px',
                  background: 'rgba(99, 102, 241, 0.2)',
                  border: '1px solid rgba(99, 102, 241, 0.35)',
                  color: '#a5b4fc',
                  padding: '6px',
                  borderRadius: '10px',
                  cursor: 'pointer',
                  fontSize: '10px',
                  fontWeight: 600
                }}
              >
                <Moon size={12} />
                <span>Nap Mode</span>
              </button>
            </div>
          </div>
        )}

        {/* Clean OS Dock Button */}
        <button
          onClick={() => setDockOpen(!dockOpen)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '7px',
            background: '#FAF9F5',
            border: '1px solid #CCC6BA',
            color: '#22252A',
            padding: '7px 13px',
            borderRadius: '8px',
            boxShadow: '0 4px 12px rgba(34, 37, 42, 0.12)',
            fontSize: '12px',
            fontWeight: 600,
            cursor: 'pointer',
            transition: 'all 0.15s ease'
          }}
        >
          <span style={{ width: '8px', height: '8px', borderRadius: '99px', background: '#3B6E5C' }} />
          <span>Bramble</span>
          {dockOpen ? <ChevronDown size={14} color="#5C626B" /> : <ChevronUp size={14} color="#5C626B" />}
        </button>
      </div>
        </>
      )}
    </>
  );
};

export const DesktopPetOverlay = () => {
  const [lumiMode, setLumiMode] = useState(() => {
    return localStorage.getItem('onebuk_lumi_mode') || 'active';
  });

  useEffect(() => {
    const handleLumiMode = (e) => {
      if (e.detail) {
        setLumiMode(e.detail);
        localStorage.setItem('onebuk_lumi_mode', e.detail);
      }
    };
    window.addEventListener('onebuk:lumi:mode', handleLumiMode);
    return () => window.removeEventListener('onebuk:lumi:mode', handleLumiMode);
  }, []);



  if (lumiMode === 'off') {
    return null;
  }

  return <FullDesktopPetOverlay />;
};

