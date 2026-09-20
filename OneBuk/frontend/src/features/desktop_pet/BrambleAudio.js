/**
 * BrambleAudio - Procedural Web Audio Sound Engine & Companion TTS for Bramble
 * Synthesizes zero-asset, zero-download cute creature vocalizations,
 * purrs, wing flutters, straw sips, celebration fanfares, and companion speech.
 */
export class BrambleAudio {
  constructor() {
    this.ctx = null;
    this.muted = false;
    
    let initialVol = 0.25;
    let initialReadAloud = false;
    try {
      const savedVol = localStorage.getItem('onebuk_bramble_volume');
      if (savedVol !== null) initialVol = parseFloat(savedVol);
      initialReadAloud = localStorage.getItem('onebuk_bramble_read_aloud') === 'true';
    } catch (_) {}

    this.masterVolume = Math.max(0, Math.min(1, isNaN(initialVol) ? 0.25 : initialVol));
    this.readAloudEnabled = initialReadAloud;
  }

  ensureContext() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) {
        this.ctx = new AudioCtx();
      }
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
  }

  setMuted(muted) {
    this.muted = muted;
  }

  setVolume(vol) {
    const clamped = Math.max(0, Math.min(1, vol));
    this.masterVolume = clamped;
    try {
      localStorage.setItem('onebuk_bramble_volume', clamped.toString());
    } catch (_) {}
  }

  getVolume() {
    return this.masterVolume;
  }

  setReadAloud(enabled) {
    this.readAloudEnabled = Boolean(enabled);
    try {
      localStorage.setItem('onebuk_bramble_read_aloud', this.readAloudEnabled ? 'true' : 'false');
    } catch (_) {}
  }

  isReadAloudEnabled() {
    return this.readAloudEnabled;
  }

  speak(text, { pitch = 1.25, rate = 1.05 } = {}) {
    if (!this.readAloudEnabled || this.muted) return;
    if (!('speechSynthesis' in window)) return;
    try {
      window.speechSynthesis.cancel();
      // Remove dragon header prefix if present
      const cleanText = text.replace(/^🐲\s*Bramble\s*·?\s*Companion:?\s*/i, '').trim();
      if (!cleanText) return;

      const utterance = new SpeechSynthesisUtterance(cleanText);
      utterance.pitch = pitch;
      utterance.rate = rate;
      utterance.volume = Math.max(0.2, this.masterVolume * 2.0);

      // Attempt to find a gentle friendly English voice
      const voices = window.speechSynthesis.getVoices();
      const naturalVoice = voices.find(v => (v.lang.startsWith('en') && (v.name.includes('Natural') || v.name.includes('Samantha') || v.name.includes('Google') || v.name.includes('Jenny'))));
      if (naturalVoice) {
        utterance.voice = naturalVoice;
      }

      window.speechSynthesis.speak(utterance);
    } catch (e) {
      console.warn('Companion speech synthesis error:', e);
    }
  }

  play(soundType = 'chirp') {
    if (this.muted) return;
    try {
      this.ensureContext();
      if (!this.ctx) return;

      switch (soundType) {
        case 'chirp':
        case 'peep':
          this.playChirp();
          break;
        case 'purr':
          this.playPurr();
          break;
        case 'flutter':
          this.playFlutter();
          break;
        case 'water_sip':
        case 'glug':
          this.playWaterSip();
          break;
        case 'chime':
        case 'bell':
          this.playChime();
          break;
        case 'celebrate':
        case 'fanfare':
          this.playCelebrate();
          break;
        case 'heat_whew':
          this.playHeatWhew();
          break;
        default:
          this.playChirp();
          break;
      }
    } catch (e) {
      // AudioContext policy suppression fallback
    }
  }

  /**
   * High-pitch rising chirps (baby dragon friendly peep)
   */
  playChirp() {
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();

    osc.type = 'sine';
    osc.frequency.setValueAtTime(540, now);
    osc.frequency.exponentialRampToValueAtTime(1050, now + 0.12);

    gain.gain.setValueAtTime(this.masterVolume * 0.4, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.12);

    osc.connect(gain);
    gain.connect(this.ctx.destination);

    osc.start(now);
    osc.stop(now + 0.12);
  }

  /**
   * Warm, vibrating purr created by AM (amplitude modulation)
   */
  playPurr() {
    const now = this.ctx.currentTime;
    const carrier = this.ctx.createOscillator();
    const lfo = this.ctx.createOscillator();
    const lfoGain = this.ctx.createGain();
    const masterGain = this.ctx.createGain();

    carrier.type = 'triangle';
    carrier.frequency.setValueAtTime(135, now);
    carrier.frequency.linearRampToValueAtTime(175, now + 0.35);

    lfo.type = 'sine';
    lfo.frequency.setValueAtTime(22, now); // 22Hz purr flutter

    lfoGain.gain.setValueAtTime(0.6, now);
    lfo.connect(carrier.frequency);

    masterGain.gain.setValueAtTime(this.masterVolume * 0.35, now);
    masterGain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);

    carrier.connect(masterGain);
    masterGain.connect(this.ctx.destination);

    carrier.start(now);
    lfo.start(now);
    carrier.stop(now + 0.35);
    lfo.stop(now + 0.35);
  }

  /**
   * Soft wing flutter using shaped noise burst
   */
  playFlutter() {
    const bufferSize = this.ctx.sampleRate * 0.15;
    const buffer = this.ctx.createBuffer(1, bufferSize, this.ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < bufferSize; i++) {
      data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (bufferSize * 0.3));
    }

    const noise = this.ctx.createBufferSource();
    noise.buffer = buffer;

    const filter = this.ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(450, this.ctx.currentTime);

    const gain = this.ctx.createGain();
    gain.gain.setValueAtTime(this.masterVolume * 0.3, this.ctx.currentTime);

    noise.connect(filter);
    filter.connect(gain);
    gain.connect(this.ctx.destination);

    noise.start();
  }

  /**
   * Water straw sipping & bubble pop
   */
  playWaterSip() {
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();

    osc.type = 'triangle';
    osc.frequency.setValueAtTime(320, now);
    osc.frequency.exponentialRampToValueAtTime(680, now + 0.08);

    gain.gain.setValueAtTime(this.masterVolume * 0.45, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.09);

    osc.connect(gain);
    gain.connect(this.ctx.destination);

    osc.start(now);
    osc.stop(now + 0.09);
  }

  /**
   * Harmonious crystalline bell chime for wellness prompts
   */
  playChime() {
    const now = this.ctx.currentTime;
    const freqs = [880, 1320, 1760]; // A5, E6, A6 major triad
    freqs.forEach((freq, idx) => {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();

      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, now + idx * 0.04);

      const noteTime = now + idx * 0.04;
      gain.gain.setValueAtTime(this.masterVolume * 0.25, noteTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, noteTime + 0.5);

      osc.connect(gain);
      gain.connect(this.ctx.destination);

      osc.start(noteTime);
      osc.stop(noteTime + 0.55);
    });
  }

  /**
   * Cheerful victory fanfare arpeggio (C5, E5, G5, C6)
   */
  playCelebrate() {
    const now = this.ctx.currentTime;
    const notes = [523.25, 659.25, 783.99, 1046.50];
    notes.forEach((freq, idx) => {
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();

      osc.type = 'triangle';
      const noteTime = now + idx * 0.09;
      osc.frequency.setValueAtTime(freq, noteTime);

      gain.gain.setValueAtTime(this.masterVolume * 0.35, noteTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, noteTime + 0.4);

      osc.connect(gain);
      gain.connect(this.ctx.destination);

      osc.start(noteTime);
      osc.stop(noteTime + 0.45);
    });
  }

  /**
   * Gentle relief exhale sigh
   */
  playHeatWhew() {
    const now = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const gain = this.ctx.createGain();

    osc.type = 'sine';
    osc.frequency.setValueAtTime(350, now);
    osc.frequency.exponentialRampToValueAtTime(180, now + 0.35);

    gain.gain.setValueAtTime(this.masterVolume * 0.2, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);

    osc.connect(gain);
    gain.connect(this.ctx.destination);

    osc.start(now);
    osc.stop(now + 0.35);
  }
}

export const brambleAudio = new BrambleAudio();
