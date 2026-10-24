import React, { useState, useEffect, useRef } from 'react';
import { useTopic } from '../../context/TopicContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { 
  Mic, MicOff, Volume2, VolumeX, ArrowLeft, Sparkles, 
  HelpCircle, Check, Play, RefreshCw, Sliders, Award, User
} from 'lucide-react';

const VOICE_PERSONAS = [
  {
    id: 'socratic',
    name: 'Socratic Coach',
    desc: 'Thoughtful, calm, encouraging tutor tone',
    pitch: 1.0,
    rate: 1.0,
    icon: '🎓'
  },
  {
    id: 'bramble',
    name: 'Bramble Drake',
    desc: 'Cheerful, curious, playful baby dragon voice',
    pitch: 1.35,
    rate: 1.08,
    icon: '🐲'
  },
  {
    id: 'volt',
    name: 'Professor Volt',
    desc: 'Authoritative, precise, deep academic lecture tone',
    pitch: 0.85,
    rate: 0.95,
    icon: '⚡'
  }
];

export default function VoiceMode() {
  const { activeContext } = useTopic();
  const navigate = useNavigate();
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [voiceSupported, setVoiceSupported] = useState(true);

  // Audio / Speech Customization
  const [voices, setVoices] = useState([]);
  const [selectedVoiceIndex, setSelectedVoiceIndex] = useState(0);
  const [selectedPersona, setSelectedPersona] = useState('socratic');
  const [pitch, setPitch] = useState(1.0);
  const [rate, setRate] = useState(1.0);
  const [showSettings, setShowSettings] = useState(false);

  // Conversation & Drills
  const [conversation, setConversation] = useState([
    {
      sender: 'ai',
      text: "Hello! I am your OneBuk Voice Tutor. Press the microphone and speak freely, or try an oral exam drill on circuit physics!",
      time: 'Just now'
    }
  ]);
  const [drills, setDrills] = useState([]);
  const [activeDrill, setActiveDrill] = useState(null);
  const [drillEval, setDrillEval] = useState(null);
  const [evaluating, setEvaluating] = useState(false);

  const recognitionRef = useRef(null);

  // Load available system voices
  useEffect(() => {
    const updateVoices = () => {
      if ('speechSynthesis' in window) {
        const vList = window.speechSynthesis.getVoices();
        if (vList && vList.length > 0) {
          setVoices(vList);
          // Try to select an English voice by default
          const defaultIdx = vList.findIndex(v => v.lang.startsWith('en'));
          if (defaultIdx !== -1) setSelectedVoiceIndex(defaultIdx);
        }
      }
    };

    updateVoices();
    if ('speechSynthesis' in window) {
      window.speechSynthesis.onvoiceschanged = updateVoices;
    }
  }, []);

  // Initialize Speech Recognition
  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.lang = 'en-US';

      recognition.onstart = () => setIsListening(true);
      recognition.onend = () => setIsListening(false);
      recognition.onerror = (e) => {
        console.warn('Speech recognition error:', e);
        setIsListening(false);
      };
      recognition.onresult = (e) => {
        const text = e.results[0][0].transcript;
        setTranscript(text);
        if (activeDrill) {
          handleEvaluateDrill(text, activeDrill.id);
        } else {
          handleSendVoiceQuery(text);
        }
      };

      recognitionRef.current = recognition;
    } else {
      setVoiceSupported(false);
    }

    // Fetch oral practice drills
    axios.get('/api/voice/drills').then(res => {
      if (res.data?.drills) setDrills(res.data.drills);
    }).catch(e => console.warn('Voice drills fetch error:', e));

    return () => {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
    };
  }, [activeDrill]);

  const speakText = (text) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = rate;
    utterance.pitch = pitch;

    if (voices.length > 0 && voices[selectedVoiceIndex]) {
      utterance.voice = voices[selectedVoiceIndex];
    }

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
  };

  const applyPersona = (persona) => {
    setSelectedPersona(persona.id);
    setPitch(persona.pitch);
    setRate(persona.rate);
    speakText(`Switched voice profile to ${persona.name}. How does this sound to you?`);
  };

  const toggleMic = () => {
    if (!recognitionRef.current) return;
    if (isListening) {
      recognitionRef.current.stop();
    } else {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      setIsSpeaking(false);
      try {
        recognitionRef.current.start();
      } catch (e) {
        console.warn('Mic start error:', e);
      }
    }
  };

  const handleSendVoiceQuery = async (queryText) => {
    const text = queryText || transcript;
    if (!text.trim()) return;

    const userMsg = { sender: 'user', text, time: 'Just now' };
    setConversation(prev => [...prev, userMsg]);
    setTranscript('');

    try {
      const res = await axios.post('/api/voice/ask', { query: text });
      if (res.data?.spoken_response) {
        const aiMsg = { sender: 'ai', text: res.data.spoken_response, time: 'Just now' };
        setConversation(prev => [...prev, aiMsg]);
        speakText(res.data.spoken_response);
      }
    } catch (e) {
      const fallback = "Ohm's Law states Voltage equals Current times Resistance (V = I * R). What circuit parameter would you like to explore next?";
      setConversation(prev => [...prev, { sender: 'ai', text: fallback, time: 'Just now' }]);
      speakText(fallback);
    }
  };

  const handleStartDrill = (drill) => {
    setActiveDrill(drill);
    setDrillEval(null);
    const intro = `Oral Drill: ${drill.question}`;
    setConversation(prev => [...prev, { sender: 'ai', text: intro, time: 'Just now' }]);
    speakText(intro);
  };

  const handleEvaluateDrill = async (spokenText, drillId) => {
    setEvaluating(true);
    try {
      const res = await axios.post('/api/voice/evaluate-oral-drill', {
        drill_id: drillId,
        spoken_answer: spokenText
      });
      setDrillEval(res.data);
      const evalFeedback = res.data.feedback;
      setConversation(prev => [
        ...prev,
        { sender: 'user', text: spokenText, time: 'Just now' },
        { sender: 'ai', text: `Score: ${res.data.score}/100 · ${evalFeedback}`, time: 'Just now' }
      ]);
      speakText(evalFeedback);
    } catch (err) {
      console.warn('Oral drill evaluation error:', err);
    } finally {
      setEvaluating(false);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 15%, var(--ob-bg-elevated) 0%, var(--ob-bg-canvas) 100%)',
      padding: '2rem',
      color: 'var(--ob-text-primary)'
    }}>
      <div style={{ maxWidth: '900px', margin: '0 auto' }}>
        {/* Header Bar */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
          <button
            onClick={() => {
              if (window.speechSynthesis) window.speechSynthesis.cancel();
              navigate('/');
            }}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid var(--ob-border-subtle)',
              color: 'var(--ob-text-secondary)',
              padding: '8px 14px',
              borderRadius: '10px',
              cursor: 'pointer',
              fontSize: '0.85rem'
            }}
          >
            <ArrowLeft size={16} />
            Back to Dashboard
          </button>

          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={() => setShowSettings(!showSettings)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                background: showSettings ? 'rgba(76, 125, 255, 0.2)' : 'rgba(255,255,255,0.06)',
                border: '1px solid var(--ob-border-subtle)',
                color: showSettings ? 'var(--ob-accent-primary)' : 'var(--ob-text-secondary)',
                padding: '6px 12px',
                borderRadius: '10px',
                cursor: 'pointer',
                fontSize: '0.82rem',
                fontWeight: 600
              }}
            >
              <Sliders size={14} /> Voice Tuning
            </button>
            <div style={{ 
              display: 'flex', 
              alignItems: 'center', 
              gap: '6px', 
              background: 'rgba(56, 189, 248, 0.12)', 
              color: '#38bdf8', 
              padding: '6px 12px', 
              borderRadius: '20px', 
              fontSize: '0.8rem', 
              fontWeight: 700 
            }}>
              <span>🎙️ Voice Mode</span>
            </div>
          </div>
        </div>

        {/* Audio Tuning Panel (Collapsible) */}
        {showSettings && (
          <div style={{
            background: 'var(--ob-bg-card)',
            border: '1px solid var(--ob-border-subtle)',
            borderRadius: '16px',
            padding: '1.5rem',
            marginBottom: '1.5rem',
            display: 'grid',
            gridTemplateColumns: '1.2fr 1fr',
            gap: '1.5rem'
          }}>
            {/* Persona Presets */}
            <div>
              <h4 style={{ margin: '0 0 10px 0', fontSize: '0.9rem', color: 'var(--ob-text-primary)' }}>
                Character Persona Preset:
              </h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {VOICE_PERSONAS.map(p => (
                  <div
                    key={p.id}
                    onClick={() => applyPersona(p)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '10px',
                      padding: '8px 12px',
                      borderRadius: '8px',
                      cursor: 'pointer',
                      background: selectedPersona === p.id ? 'rgba(76, 125, 255, 0.15)' : 'rgba(255,255,255,0.02)',
                      border: `1px solid ${selectedPersona === p.id ? 'var(--ob-accent-primary)' : 'var(--ob-border-subtle)'}`
                    }}
                  >
                    <span style={{ fontSize: '1.3rem' }}>{p.icon}</span>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--ob-text-primary)' }}>{p.name}</div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--ob-text-secondary)' }}>{p.desc}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Pitch & Rate Sliders */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                  Speech Pitch: {pitch.toFixed(2)}x
                </label>
                <input
                  type="range"
                  min="0.6"
                  max="1.5"
                  step="0.05"
                  value={pitch}
                  onChange={(e) => setPitch(parseFloat(e.target.value))}
                  style={{ width: '100%', accentColor: 'var(--ob-accent-primary)' }}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                  Speech Speed: {rate.toFixed(2)}x
                </label>
                <input
                  type="range"
                  min="0.75"
                  max="1.4"
                  step="0.05"
                  value={rate}
                  onChange={(e) => setRate(parseFloat(e.target.value))}
                  style={{ width: '100%', accentColor: 'var(--ob-accent-primary)' }}
                />
              </div>

              {voices.length > 0 && (
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, color: 'var(--ob-text-secondary)', marginBottom: '4px' }}>
                    System Voice ({voices.length} detected):
                  </label>
                  <select
                    value={selectedVoiceIndex}
                    onChange={(e) => setSelectedVoiceIndex(parseInt(e.target.value))}
                    style={{
                      width: '100%',
                      padding: '8px',
                      background: 'var(--ob-bg-canvas)',
                      border: '1px solid var(--ob-border-subtle)',
                      borderRadius: '8px',
                      color: 'var(--ob-text-primary)',
                      fontSize: '0.78rem'
                    }}
                  >
                    {voices.map((v, i) => (
                      <option key={i} value={i}>
                        {v.name} ({v.lang})
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <button
                onClick={() => speakText("Testing the audio synthesis settings with the current persona configuration.")}
                style={{
                  padding: '8px',
                  background: 'rgba(76, 125, 255, 0.15)',
                  border: '1px solid rgba(76, 125, 255, 0.3)',
                  color: 'var(--ob-accent-primary)',
                  borderRadius: '8px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '0.8rem'
                }}
              >
                🔊 Play Voice Test
              </button>
            </div>
          </div>
        )}

        {/* Pulsating Voice Visualizer Orb */}
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', margin: '2rem 0' }}>
          <div
            onClick={toggleMic}
            style={{
              width: '130px',
              height: '130px',
              borderRadius: '50%',
              background: isListening
                ? 'radial-gradient(circle, #f43f5e 0%, #be123c 100%)'
                : isSpeaking
                ? 'radial-gradient(circle, #38bdf8 0%, #0284c7 100%)'
                : 'radial-gradient(circle, var(--ob-accent-primary) 0%, #3058c4 100%)',
              boxShadow: isListening
                ? '0 0 50px rgba(244, 63, 94, 0.6), 0 0 100px rgba(244, 63, 94, 0.3)'
                : isSpeaking
                ? '0 0 50px rgba(56, 189, 248, 0.6), 0 0 100px rgba(56, 189, 248, 0.3)'
                : '0 0 30px rgba(76, 125, 255, 0.4)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              cursor: 'pointer',
              transform: isListening || isSpeaking ? 'scale(1.08)' : 'scale(1)',
              transition: 'all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275)'
            }}
          >
            {isListening ? (
              <Mic size={44} color="#ffffff" />
            ) : isSpeaking ? (
              <Volume2 size={44} color="#ffffff" />
            ) : (
              <MicOff size={44} color="rgba(255,255,255,0.8)" />
            )}
          </div>

          <div style={{ 
            marginTop: '1rem', 
            fontWeight: 700, 
            fontSize: '0.95rem', 
            color: isListening ? '#f43f5e' : isSpeaking ? '#38bdf8' : 'var(--ob-text-secondary)' 
          }}>
            {isListening 
              ? 'Listening to your speech... (Speak your answer)' 
              : isSpeaking 
              ? 'Tutor is speaking aloud...' 
              : 'Tap Orb to Speak'}
          </div>
        </div>

        {/* Oral Practice Drills Row */}
        {drills.length > 0 && (
          <div style={{ marginBottom: '1.5rem' }}>
            <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--ob-text-primary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Award size={15} style={{ color: 'var(--ob-accent-amber)' }} /> Socratic Oral Drills (Spoken Evaluation):
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '10px' }}>
              {drills.map((d) => {
                const isSelected = activeDrill?.id === d.id;
                return (
                  <div
                    key={d.id}
                    onClick={() => handleStartDrill(d)}
                    style={{
                      padding: '12px',
                      borderRadius: '10px',
                      background: isSelected ? 'rgba(76, 125, 255, 0.15)' : 'var(--ob-bg-card)',
                      border: `1px solid ${isSelected ? 'var(--ob-accent-primary)' : 'var(--ob-border-subtle)'}`,
                      cursor: 'pointer',
                      transition: 'all 0.2s'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--ob-accent-primary)' }}>
                        {d.concept_id}
                      </span>
                      <span style={{ fontSize: '0.7rem', color: isSelected ? 'var(--ob-status-success)' : 'var(--ob-text-secondary)' }}>
                        {isSelected ? '● Active' : 'Start Drill →'}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--ob-text-primary)', lineHeight: 1.4 }}>
                      {d.question}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Live Conversation Stream */}
        <div style={{
          background: 'var(--ob-bg-card)',
          border: '1px solid var(--ob-border-subtle)',
          borderRadius: '16px',
          padding: '1.5rem',
          maxHeight: '320px',
          overflowY: 'auto',
          display: 'flex',
          flexDirection: 'column',
          gap: '12px'
        }}>
          {conversation.map((msg, index) => (
            <div
              key={index}
              style={{
                alignSelf: msg.sender === 'user' ? 'flex-end' : 'flex-start',
                maxWidth: '80%',
                background: msg.sender === 'user' 
                  ? 'var(--ob-accent-primary)' 
                  : 'rgba(255, 255, 255, 0.04)',
                border: msg.sender === 'user' ? 'none' : '1px solid var(--ob-border-subtle)',
                color: '#fff',
                padding: '10px 14px',
                borderRadius: msg.sender === 'user' ? '14px 14px 2px 14px' : '14px 14px 14px 2px',
                fontSize: '0.88rem',
                lineHeight: 1.5
              }}
            >
              <div style={{ fontSize: '0.7rem', opacity: 0.7, marginBottom: '2px' }}>
                {msg.sender === 'user' ? 'You (Spoken)' : 'OneBuk Socratic Voice'}
              </div>
              {msg.text}
            </div>
          ))}
        </div>

        {/* Fallback Text Input */}
        <div style={{ display: 'flex', gap: '8px', marginTop: '1rem' }}>
          <input
            type="text"
            placeholder="Or type a question for the voice engine to speak..."
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSendVoiceQuery()}
            style={{
              flex: 1,
              padding: '10px 14px',
              background: 'var(--ob-bg-card)',
              border: '1px solid var(--ob-border-subtle)',
              borderRadius: '10px',
              color: 'var(--ob-text-primary)',
              fontSize: '0.85rem'
            }}
          />
          <button
            onClick={() => handleSendVoiceQuery()}
            style={{
              padding: '10px 16px',
              background: 'var(--ob-accent-primary)',
              border: 'none',
              borderRadius: '10px',
              color: '#fff',
              fontWeight: 600,
              fontSize: '0.85rem',
              cursor: 'pointer'
            }}
          >
            Ask & Speak
          </button>
        </div>
      </div>
    </div>
  );
}
