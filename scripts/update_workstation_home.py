path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\OneBuk\frontend\src\features\workstation\WorkstationHome.jsx'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update imports
old_icons = """  Loader2 
} from 'lucide-react';"""

new_icons = """  Loader2,
  Play,
  Zap,
  Swords,
  Trophy
} from 'lucide-react';"""

assert old_icons in content, "old_icons not found"
content = content.replace(old_icons, new_icons, 1)

# 2. Add village state and fetch
old_state = """  const [books, setBooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null); // { type: 'success' | 'error', message: string }"""

new_state = """  const [books, setBooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null); // { type: 'success' | 'error', message: string }
  const [villageState, setVillageState] = useState({
    resources: null,
    readyActivities: [],
    activeJobs: []
  });"""

assert old_state in content, "old_state not found"
content = content.replace(old_state, new_state, 1)

old_fetch_eff = """  useEffect(() => {
    fetchBooks();
  }, []);"""

new_fetch_eff = """  const fetchVillageData = async () => {
    try {
      const [stateRes, compRes, jobsRes] = await Promise.all([
        axios.get('/api/village/game/state').catch(() => ({ data: {} })),
        axios.get('/api/village/completed').catch(() => ({ data: {} })),
        axios.get('/api/village/active-jobs').catch(() => ({ data: {} }))
      ]);
      setVillageState({
        resources: stateRes.data?.resources || null,
        readyActivities: compRes.data?.ready_activities || [],
        activeJobs: jobsRes.data?.active_jobs || []
      });
    } catch (e) {
      console.warn('Could not fetch village data:', e);
    }
  };

  useEffect(() => {
    fetchBooks();
    fetchVillageData();
  }, []);"""

assert old_fetch_eff in content, "old_fetch_eff not found"
content = content.replace(old_fetch_eff, new_fetch_eff, 1)

# 3. Add Village Initiatives Section right above User Uploaded Books Section
target_section_insert = "      {/* ── 2. User Uploaded Books Section ── */}"

village_section_code = """      {/* ── 2. Village OS Initiatives & Ready Learning Experiences ── */}
      <div style={{
        background: 'linear-gradient(135deg, rgba(20, 26, 40, 0.95) 0%, rgba(13, 19, 32, 0.95) 100%)',
        border: '1px solid rgba(76, 125, 255, 0.25)',
        borderRadius: '20px',
        padding: '1.5rem',
        boxShadow: '0 8px 32px rgba(0,0,0,0.3)',
        display: 'flex',
        flexDirection: 'column',
        gap: '1.25rem'
      }}>
        {/* Header with Village Level, Resources, and Navigate to Village */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{
              width: '42px',
              height: '42px',
              borderRadius: '12px',
              background: 'linear-gradient(135deg, #4C7DFF 0%, #2563EB 100%)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '1.4rem',
              boxShadow: '0 4px 12px rgba(76, 125, 255, 0.35)'
            }}>
              🏛️
            </div>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <h2 style={{ fontSize: '1.15rem', fontWeight: 800, margin: 0, color: '#ffffff' }}>
                  Village OS Learning Initiatives
                </h2>
                <span style={{
                  background: 'rgba(76, 125, 255, 0.15)',
                  border: '1px solid rgba(76, 125, 255, 0.3)',
                  color: '#38bdf8',
                  padding: '2px 8px',
                  borderRadius: '12px',
                  fontSize: '0.72rem',
                  fontWeight: 800
                }}>
                  Level {villageState.resources?.level || 21} Town Hall
                </span>
              </div>
              <div style={{ fontSize: '0.78rem', color: '#94a3b8', marginTop: '2px' }}>
                Autonomous multi-agent production engine synthesizing zero-latency learning experiences.
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              gap: '12px',
              background: 'rgba(0,0,0,0.3)',
              padding: '6px 14px',
              borderRadius: '12px',
              border: '1px solid rgba(255,255,255,0.08)',
              fontSize: '0.8rem',
              fontWeight: 700
            }}>
              <span style={{ color: '#fbbf24' }}>💰 {(villageState.resources?.gold || 171260).toLocaleString()} Gold</span>
              <span style={{ color: '#38bdf8' }}>✨ {(villageState.resources?.mastery_spark || 98901).toLocaleString()} Sparks</span>
              <span style={{ color: '#a78bfa' }}>💎 {villageState.resources?.gems || 188} Gems</span>
            </div>
            <button
              onClick={() => navigate('/village')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '8px 14px',
                borderRadius: '10px',
                background: 'linear-gradient(135deg, #4C7DFF 0%, #2563EB 100%)',
                color: '#fff',
                border: 'none',
                fontSize: '0.8rem',
                fontWeight: 700,
                cursor: 'pointer',
                boxShadow: '0 4px 12px rgba(76, 125, 255, 0.3)'
              }}
            >
              <Layers size={14} />
              <span>Enter Village OS</span>
              <ArrowRight size={14} />
            </button>
          </div>
        </div>

        {/* Ready Learning Experiences Gallery */}
        <div>
          <div style={{ fontSize: '0.78rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.8px', color: '#8B96AB', marginBottom: '8px' }}>
            Ready Village Learning Experiences ({villageState.readyActivities.length} Published Across Curriculum)
          </div>
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(230px, 1fr))',
            gap: '12px'
          }}>
            {villageState.readyActivities.slice(0, 4).map((act) => {
              const cid = act.concept_ids?.[0] || 'EC_05';
              const route = act.activity_type === 'SIMULATION'
                ? (cid.startsWith('MATT') ? `/lab/${cid}?facility=particle_kinetics` : cid.startsWith('OPT') ? `/lab/${cid}?facility=ray_optics` : cid.startsWith('MAG') ? `/lab/${cid}?facility=lorentz_field` : `/lab/${cid}?facility=circuit_lab`)
                : act.activity_type === 'QUIZ'
                ? `/learn/${cid}`
                : act.activity_type === 'GAME'
                ? `/games/match`
                : `/arena`;
              return (
                <div
                  key={act.activity_id}
                  onClick={() => navigate(route)}
                  style={{
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    borderRadius: '12px',
                    padding: '12px',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    minHeight: '100px',
                    transition: 'all 0.18s ease'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.borderColor = '#4C7DFF';
                    e.currentTarget.style.background = 'rgba(76, 125, 255, 0.08)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)';
                    e.currentTarget.style.background = 'rgba(255,255,255,0.03)';
                  }}
                >
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <span style={{
                        fontSize: '0.65rem',
                        fontWeight: 800,
                        textTransform: 'uppercase',
                        padding: '2px 6px',
                        borderRadius: '6px',
                        background: act.activity_type === 'SIMULATION' ? 'rgba(56, 189, 248, 0.15)' : act.activity_type === 'GAME' ? 'rgba(234, 179, 8, 0.15)' : 'rgba(168, 85, 247, 0.15)',
                        color: act.activity_type === 'SIMULATION' ? '#38bdf8' : act.activity_type === 'GAME' ? '#facc15' : '#c084fc'
                      }}>
                        {act.activity_type}
                      </span>
                      <span style={{ fontSize: '0.68rem', color: '#8B96AB' }}>
                        {act.concept_ids?.[0] || ''}
                      </span>
                    </div>
                    <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#f8fafc', lineHeight: 1.3 }}>
                      {act.title}
                    </div>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '0.72rem', color: '#4C7DFF', fontWeight: 700, marginTop: '8px' }}>
                    <Play size={12} fill="#4C7DFF" />
                    <span>Launch Experience →</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

""" + target_section_insert

assert target_section_insert in content, "target_section_insert not found"
content = content.replace(target_section_insert, village_section_code, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("SUCCESS: WorkstationHome.jsx updated with Village initiatives section")
