import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { BrambleModel } from '../features/desktop_pet/BrambleModel';
import { PetState, PetMood, SCIENCE_FACTS } from '../features/desktop_pet/BrambleBrainFSM';
import { wellnessService } from '../features/desktop_pet/BrambleWellnessService';
import { brambleAudio } from '../features/desktop_pet/BrambleAudio';
import WorkstationNavbar from '../features/workstation/WorkstationNavbar';
import { Heart, Droplets, Eye, Sparkles, Flame, Moon, RotateCcw, Volume2, VolumeX, ShieldCheck } from 'lucide-react';

export const PetLoungePage = () => {
  const canvasRef = useRef(null);
  const modelRef = useRef(null);
  const [activeAnim, setActiveAnim] = useState('IDLE');
  const [bellyColor, setBellyColor] = useState('#fff176');
  const [happiness, setHappiness] = useState(100);
  const [waterCount, setWaterCount] = useState(() => wellnessService.getStats().waterCount);
  const [fact, setFact] = useState(SCIENCE_FACTS[0]);
  const [brambleVolume, setBrambleVolume] = useState(() => brambleAudio.getVolume());
  const [readAloud, setReadAloud] = useState(() => brambleAudio.isReadAloudEnabled());
  const [petScale, setPetScale] = useState(() => {
    try {
      const saved = localStorage.getItem('onebuk_bramble_scale');
      if (saved) {
        const val = parseFloat(saved);
        if (!isNaN(val)) return val;
      }
    } catch (_) {}
    return 0.28;
  });

  useEffect(() => {
    const handleScaleEvent = (e) => {
      if (e.detail && typeof e.detail === 'number') {
        setPetScale(e.detail);
      }
    };
    window.addEventListener('bramble:scale', handleScaleEvent);
    return () => window.removeEventListener('bramble:scale', handleScaleEvent);
  }, []);

  const handleScaleChange = (newScale) => {
    const clamped = Math.round(Math.max(0.18, Math.min(0.55, newScale)) * 100) / 100;
    setPetScale(clamped);
    try {
      localStorage.setItem('onebuk_bramble_scale', clamped.toString());
      window.dispatchEvent(new CustomEvent('bramble:scale', { detail: clamped }));
    } catch (_) {}
  };

  useEffect(() => {
    if (!canvasRef.current) return;
    const container = canvasRef.current;
    const width = container.clientWidth;
    const height = container.clientHeight;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0f172a);

    // Decorative 3D Pedestal / Floating Island
    const islandGeo = new THREE.CylinderGeometry(5.5, 4.5, 1.2, 32);
    const islandMat = new THREE.MeshStandardMaterial({
      color: 0x1e293b,
      roughness: 0.6,
      metalness: 0.1
    });
    const island = new THREE.Mesh(islandGeo, islandMat);
    island.position.y = -2.2;
    scene.add(island);

    // Glowing Magic Ring on Pedestal
    const ringGeo = new THREE.TorusGeometry(5.0, 0.08, 16, 64);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x10b981 });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = -1.55;
    scene.add(ring);

    // Soft Floating Dust Particles
    const partGeo = new THREE.BufferGeometry();
    const partCount = 80;
    const partPos = new Float32Array(partCount * 3);
    for (let i = 0; i < partCount * 3; i += 3) {
      partPos[i] = (Math.random() - 0.5) * 16;
      partPos[i + 1] = Math.random() * 8 - 2;
      partPos[i + 2] = (Math.random() - 0.5) * 16;
    }
    partGeo.setAttribute('position', new THREE.BufferAttribute(partPos, 3));
    const partMat = new THREE.PointsMaterial({
      color: 0x34d399,
      size: 0.15,
      transparent: true,
      opacity: 0.6
    });
    const particles = new THREE.Points(partGeo, partMat);
    scene.add(particles);

    // Lighting: Studio 3-Point PBR Setup
    const ambLight = new THREE.AmbientLight(0xfffbeb, 0.4);
    scene.add(ambLight);

    const mainLight = new THREE.DirectionalLight(0xfffbeb, 1.8);
    mainLight.position.set(6, 14, 8);
    scene.add(mainLight);

    const fillLight = new THREE.DirectionalLight(0xbae6fd, 0.7);
    fillLight.position.set(-6, 6, 6);
    scene.add(fillLight);

    const rimLight = new THREE.DirectionalLight(0x34d399, 1.8);
    rimLight.position.set(-5, 8, -8);
    scene.add(rimLight);

    // Camera
    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
    camera.position.set(0, 2.5, 12);
    camera.lookAt(0, 0, 0);

    // Model
    const model = new BrambleModel();
    model.root.position.set(0, -0.6, 0);
    model.root.scale.set(1.4, 1.4, 1.4);
    scene.add(model.root);
    modelRef.current = model;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    // Orbital Drag Controls
    let isDragging = false;
    let prevMouseX = 0;
    let prevMouseY = 0;
    let targetRotationY = 0;
    let targetRotationX = 0.2;

    const onMouseDown = (e) => {
      isDragging = true;
      prevMouseX = e.clientX;
      prevMouseY = e.clientY;
    };

    const onMouseMove = (e) => {
      if (!isDragging) return;
      const deltaX = e.clientX - prevMouseX;
      const deltaY = e.clientY - prevMouseY;
      targetRotationY += deltaX * 0.01;
      targetRotationX = Math.max(-0.2, Math.min(0.6, targetRotationX + deltaY * 0.005));
      prevMouseX = e.clientX;
      prevMouseY = e.clientY;
    };

    const onMouseUp = () => {
      isDragging = false;
    };

    container.addEventListener('mousedown', onMouseDown);
    window.addEventListener('mousemove', onMouseMove);
    window.addEventListener('mouseup', onMouseUp);

    let lastTime = performance.now();
    let animId = null;

    const animate = () => {
      const now = performance.now();
      const dt = Math.min((now - lastTime) / 1000, 0.1);
      lastTime = now;

      // Smooth Orbit Camera
      camera.position.x = Math.sin(targetRotationY) * 12;
      camera.position.z = Math.cos(targetRotationY) * 12;
      camera.position.y = 2.5 + targetRotationX * 6;
      camera.lookAt(0, 0, 0);

      // Dust Animation
      particles.rotation.y += dt * 0.05;

      // Model Update
      model.update(dt, activeAnim, PetMood.HAPPY, { x: 0, y: 0 }, false);

      renderer.render(scene, camera);
      animId = requestAnimationFrame(animate);
    };

    animId = requestAnimationFrame(animate);

    const handleResize = () => {
      if (!container) return;
      const w = container.clientWidth;
      const h = container.clientHeight;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(animId);
      container.removeEventListener('mousedown', onMouseDown);
      window.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('mouseup', onMouseUp);
      window.removeEventListener('resize', handleResize);
      if (renderer.domElement && renderer.domElement.parentNode) {
        renderer.domElement.parentNode.removeChild(renderer.domElement);
      }
    };
  }, [activeAnim]);

  const handleColorChange = (hex) => {
    setBellyColor(hex);
    if (modelRef.current) {
      if (modelRef.current.bellyLight) {
        modelRef.current.bellyLight.color.set(hex);
      }
      if (modelRef.current.matBelly) {
        modelRef.current.matBelly.emissive.set(hex);
        modelRef.current.matBelly.color.set(hex);
      }
    }
  };

  const handlePet = () => {
    setHappiness(Math.min(100, happiness + 10));
    setActiveAnim('HAPPY_PET');
    setTimeout(() => setActiveAnim('IDLE'), 2500);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <WorkstationNavbar />

      <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: 3D Stage */}
        <div className="lg:col-span-2 bg-slate-900/60 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl relative flex flex-col h-[580px]">
          <div className="absolute top-4 left-4 z-10 bg-slate-900/80 backdrop-blur-md px-3.5 py-1.5 rounded-full border border-slate-700/60 text-xs font-semibold text-emerald-400 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
            <span>Interactive 3D Sanctuary • Click & Drag to Orbit</span>
          </div>

          <div ref={canvasRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

          {/* Quick Animation Selector Toolbar */}
          <div className="absolute bottom-4 left-4 right-4 z-10 flex flex-wrap items-center justify-center gap-2 bg-slate-950/85 backdrop-blur-md p-2 rounded-2xl border border-slate-800">
            {[
              { id: 'IDLE', label: 'Idle Rest', icon: '🐾' },
              { id: 'WALKING', label: 'Waddle Walk', icon: '🚶' },
              { id: 'FLYING', label: '3D Flight', icon: '🦅' },
              { id: 'PERCH_WINDOW', label: 'Ledge Perch', icon: '⚓' },
              { id: 'DRINK_WATER', label: 'Drink Water', icon: '💧' },
              { id: 'STRETCH', label: 'Wing Stretch', icon: '🧘' },
              { id: 'HEAT_PANIC', label: 'Heat Panic', icon: '🔥' },
              { id: 'CELEBRATE', label: 'Celebrate', icon: '🎉' },
              { id: 'MARSHMALLOW_BREAK', label: 'Marshmallow', icon: '🍢' },
              { id: 'NAP', label: 'Cozy Nap', icon: '💤' },
              { id: 'DANGLING', label: 'Dangle Flutter', icon: '✨' }
            ].map(item => (
              <button
                key={item.id}
                onClick={() => setActiveAnim(item.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-medium transition-all flex items-center gap-1.5 ${
                  activeAnim === item.id
                    ? 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/25 scale-105'
                    : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                }`}
              >
                <span>{item.icon}</span>
                <span>{item.label}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Right Col: Companion Health Dashboard & Customizer */}
        <div className="flex flex-col gap-5">
          {/* Card 1: Profile & Happiness */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-5 shadow-xl flex flex-col gap-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-2xl bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-2xl">
                  🐲
                </div>
                <div>
                  <h2 className="text-base font-bold text-slate-100">Bramble</h2>
                  <p className="text-xs text-emerald-400 font-medium">Pygmy Drake • Study Guardian</p>
                </div>
              </div>
              <button
                onClick={handlePet}
                className="bg-pink-500/20 hover:bg-pink-500/30 text-pink-300 border border-pink-500/30 px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all active:scale-95"
              >
                <Heart size={14} className="text-pink-400 fill-pink-400" />
                <span>Pet Me</span>
              </button>
            </div>

            {/* Health & Habits Progress Bars */}
            <div className="space-y-3 pt-1">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-400 flex items-center gap-1.5"><Heart size={12} className="text-pink-400" /> Happiness</span>
                  <span className="font-bold text-pink-400">{happiness}%</span>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-pink-500 to-rose-400 transition-all duration-500" style={{ width: `${happiness}%` }} />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-400 flex items-center gap-1.5"><Droplets size={12} className="text-blue-400" /> Today's Hydration</span>
                  <span className="font-bold text-blue-400">{waterCount} / 8 Glasses</span>
                </div>
                <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-blue-500 to-cyan-400 transition-all duration-500" style={{ width: `${(waterCount / 8) * 100}%` }} />
                </div>
              </div>
            </div>
          </div>

          {/* Card 2: Bioluminescent Belly Glow Customization */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-5 shadow-xl flex flex-col gap-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Belly Glow Aura</h3>
            <p className="text-xs text-slate-300">Tune Bramble's bioluminescent frequency:</p>
            <div className="flex items-center gap-2.5 pt-1">
              {[
                { hex: '#fff176', label: 'Warm Amber' },
                { hex: '#34d399', label: 'Moss Emerald' },
                { hex: '#38bdf8', label: 'Astral Cyan' },
                { hex: '#c084fc', label: 'Cosmic Violet' },
                { hex: '#fb7185', label: 'Rose Pink' }
              ].map(c => (
                <button
                  key={c.hex}
                  onClick={() => handleColorChange(c.hex)}
                  style={{ backgroundColor: c.hex }}
                  className={`w-9 h-9 rounded-2xl transition-all shadow-md ${
                    bellyColor === c.hex ? 'ring-4 ring-white/30 scale-110' : 'opacity-70 hover:opacity-100 hover:scale-105'
                  }`}
                  title={c.label}
                />
              ))}
            </div>
          </div>

          {/* Card: Desktop Companion Scale */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-5 shadow-xl flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">Desktop Dragon Size</h3>
              <span className="text-xs font-bold text-emerald-400">{Math.round(petScale * 100)}%</span>
            </div>
            <p className="text-xs text-slate-300">Set Bramble's persistent scale across all OneBuk screens:</p>
            <div className="flex items-center gap-3 pt-1">
              <button
                onClick={() => handleScaleChange(petScale - 0.05)}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl border border-slate-700 transition-all active:scale-95"
              >
                - Smaller
              </button>
              <div className="flex-1 bg-slate-800 h-2.5 rounded-full overflow-hidden">
                <div
                  className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full transition-all duration-200"
                  style={{ width: `${Math.max(0, Math.min(100, ((petScale - 0.18) / (0.55 - 0.18)) * 100))}%` }}
                />
              </div>
              <button
                onClick={() => handleScaleChange(petScale + 0.05)}
                className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-bold rounded-xl border border-slate-700 transition-all active:scale-95"
              >
                + Larger
              </button>
            </div>
          </div>

          {/* Card: Bramble Audio & Soundboard Studio */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-5 shadow-xl flex flex-col gap-3.5">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <Volume2 size={13} className="text-emerald-400" /> Audio & Soundboard Studio
              </h3>
              <span className="text-xs font-bold text-emerald-400">{Math.round(brambleVolume * 100)}%</span>
            </div>

            {/* Volume Slider */}
            <div className="flex items-center gap-3">
              <span className="text-xs text-slate-400">Volume</span>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={brambleVolume}
                onChange={(e) => {
                  const val = parseFloat(e.target.value);
                  setBrambleVolume(val);
                  brambleAudio.setVolume(val);
                }}
                className="flex-1 accent-emerald-500 h-1.5 bg-slate-800 rounded-lg cursor-pointer"
              />
            </div>

            {/* Read Aloud Toggle */}
            <div className="flex items-center justify-between pt-1 border-t border-slate-800">
              <div>
                <div className="text-xs font-semibold text-slate-200">Read Aloud Speech Bubbles</div>
                <div className="text-[11px] text-slate-400">Bramble speaks tips and greetings aloud</div>
              </div>
              <button
                onClick={() => {
                  const next = !readAloud;
                  setReadAloud(next);
                  brambleAudio.setReadAloud(next);
                  if (next) brambleAudio.speak("Voice enabled! I will read my speech bubbles aloud now!");
                }}
                className={`px-3 py-1 text-xs font-bold rounded-xl transition-all ${
                  readAloud ? 'bg-emerald-500 text-slate-950 shadow-md shadow-emerald-500/30' : 'bg-slate-800 text-slate-400'
                }`}
              >
                {readAloud ? '✓ Enabled' : 'Disabled'}
              </button>
            </div>

            {/* Soundboard Triggers */}
            <div className="pt-1 border-t border-slate-800">
              <div className="text-[11px] font-semibold text-slate-400 mb-2">Creature Vocalization Soundboard:</div>
              <div className="grid grid-cols-3 gap-1.5">
                {[
                  { type: 'chirp', label: '🐣 Chirp' },
                  { type: 'purr', label: '🐱 Purr' },
                  { type: 'flutter', label: '🕊️ Flutter' },
                  { type: 'water_sip', label: '🥤 Water Sip' },
                  { type: 'chime', label: '🔔 Chime' },
                  { type: 'celebrate', label: '🎉 Fanfare' }
                ].map(s => (
                  <button
                    key={s.type}
                    onClick={() => brambleAudio.play(s.type)}
                    className="px-2 py-1.5 bg-slate-800/80 hover:bg-slate-700/80 text-slate-300 text-[11px] font-medium rounded-lg border border-slate-700/50 transition-all active:scale-95"
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>
          </div>


          {/* Card 3: Science Fact Card */}
          <div className="bg-gradient-to-br from-emerald-950/40 to-slate-900/80 border border-emerald-500/20 rounded-3xl p-5 shadow-xl flex flex-col gap-2.5">
            <div className="flex items-center justify-between text-xs font-bold text-emerald-400">
              <span className="flex items-center gap-1.5"><span>{fact.icon}</span> {fact.topic}</span>
              <button
                onClick={() => setFact(SCIENCE_FACTS[Math.floor(Math.random() * SCIENCE_FACTS.length)])}
                className="text-slate-400 hover:text-emerald-300 transition-colors p-1"
                title="Next Fact"
              >
                <RotateCcw size={13} />
              </button>
            </div>
            <p className="text-xs text-slate-200 leading-relaxed">
              "{fact.text}"
            </p>
          </div>
        </div>
      </main>
    </div>
  );
};
