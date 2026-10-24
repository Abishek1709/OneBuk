import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import PhysicsEngine from './engines/PhysicsEngine';
import ConceptEngine from './engines/ConceptEngine';
import StimulationEngine from './engines/StimulationEngine';
import CircuitLabEngine from './engines/CircuitLabEngine';
import RayOpticsEngine from './engines/RayOpticsEngine';
import ReactionKineticsEngine from './engines/ReactionKineticsEngine';
import LorentzFieldEngine from './engines/LorentzFieldEngine';
import VariablePanel from './VariablePanel';
import SuggestionPills from '../../components/SuggestionPills';
import TaskProgressBanner from '../../components/TaskProgressBanner';

const SimulationPage = () => {
  const { conceptId = 'EC_05' } = useParams();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const [schema, setSchema] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [variableState, setVariableState] = useState({});

  const cIdLower = (conceptId || '').toLowerCase();
  const isCircuitConcept = Boolean(conceptId && (conceptId.startsWith('EC_') || cIdLower.includes('circuit')));
  const isOpticsConcept = Boolean(conceptId && (conceptId.startsWith('OPT_') || cIdLower.includes('optic')));
  const isChemConcept = Boolean(conceptId && (conceptId.startsWith('CHEM_') || cIdLower.includes('chem')));
  const isMagnetConcept = Boolean(conceptId && (conceptId.startsWith('MAG_') || cIdLower.includes('magnet')));

  const getDefaultTab = () => {
    if (conceptId === 'stimulation' || conceptId === 'f03') return 'stimulation';
    if (isOpticsConcept) return 'optics';
    if (isChemConcept) return 'chemistry';
    if (isMagnetConcept) return 'magnetism';
    if (isCircuitConcept) return 'circuit';
    return 'physics';
  };

  const [activeTab, setActiveTab] = useState(getDefaultTab());

  useEffect(() => {
    const generateSimulation = async () => {
      if (conceptId === 'stimulation' || conceptId === 'f03') {
        setSchema({
          title: "Neural Stimulation Sandbox",
          description: "Closed-loop micro-stimulation, spiking dynamics, and regulatory watchdogs.",
          variables: [],
          engine_type: "stimulation"
        });
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const res = await axios.get(`/api/simulation/${conceptId}`);
        setSchema(res.data);
        const eng = res.data.engine_type || res.data.simulation_type;
        if (eng === 'chemistry' || eng === 'particle_kinetics') {
          setActiveTab('chemistry');
        } else if (eng === 'optics' || eng === 'ray_optics') {
          setActiveTab('optics');
        } else if (eng === 'magnetism' || eng === 'lorentz') {
          setActiveTab('magnetism');
        } else if (eng === 'stimulation') {
          setActiveTab('stimulation');
        } else if (eng === 'circuit' || isCircuitConcept) {
          setActiveTab('circuit');
        } else {
          setActiveTab('physics');
        }
        
        // Initialize default variables
        const initialVars = {};
        if (res.data.variables) {
          res.data.variables.forEach(v => {
            initialVars[v.id] = v.default;
          });
        }
        setVariableState(initialVars);
        
      } catch (err) {
        setError("Failed to generate simulation. Our AI is currently taking a coffee break.");
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    if (conceptId) {
      generateSimulation();
    }
  }, [conceptId]);

  const handleVariableChange = (id, val) => {
    setVariableState(prev => ({ ...prev, [id]: val }));
    
    // Log the interaction back to the backend asynchronously
    axios.post(`/api/simulation/${conceptId}/event`, {
      action: 'variable_changed',
      variable_id: id,
      new_value: val
    }).catch(e => console.log('Event log failed', e));
  };

  if (loading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '80vh' }}>
        <div className="spinner" style={{ fontSize: '3rem', animation: 'spin 2s linear infinite' }}>⚙️</div>
        <h2 style={{ marginTop: '20px', color: '#aaa' }}>AI is building your simulation...</h2>
        <p style={{ color: '#666' }}>Analyzing textbook context for {conceptId.replace('_', ' ')}</p>
      </div>
    );
  }

  if (error || !schema) {
    return <div style={{ color: '#ff3b30', textAlign: 'center', marginTop: '50px' }}>{error}</div>;
  }

  return (
    <div style={{ 
      position: 'relative', 
      height: 'calc(100vh - 80px)', 
      display: 'flex', 
      flexDirection: 'column',
      alignItems: 'center',
      padding: '2rem',
      overflowY: 'auto'
    }}>
      <div style={{ width: '800px', marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <button onClick={() => navigate(-1)} style={{ background: 'transparent', border: '1px solid #555', color: '#fff', padding: '5px 15px', borderRadius: '15px', cursor: 'pointer', marginBottom: '10px' }}>
            ← Back
          </button>
          <h1 style={{ margin: 0, fontSize: '2rem' }}>{schema.title || 'Simulation Lab'}</h1>
          <p style={{ color: '#aaa', margin: '5px 0 0 0' }}>{schema.description}</p>
        </div>
      </div>

      {/* Phase 6 Intelligence: Suggestions & Active Task Tracking */}
      <div style={{ width: '800px', marginBottom: '15px' }}>
        <SuggestionPills studentId={studentId} currentConceptId={conceptId} />
        <TaskProgressBanner studentId={studentId} conceptId={conceptId} />
      </div>

      {/* Tabs Selector */}
      <div style={{
        display: 'flex',
        background: 'rgba(255,255,255,0.05)',
        padding: '5px',
        borderRadius: '16px',
        width: '100%',
        maxWidth: '850px',
        marginBottom: '20px',
        border: '1px solid rgba(255,255,255,0.08)',
        gap: '4px',
        flexWrap: 'wrap'
      }}>
        <button 
          onClick={() => setActiveTab('optics')}
          style={{
            flex: 1,
            minWidth: '110px',
            padding: '9px 12px',
            background: activeTab === 'optics' ? 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '0.8rem',
            boxShadow: activeTab === 'optics' ? '0 4px 12px rgba(2,132,199,0.3)' : 'none',
            transition: 'all 0.2s'
          }}
        >
          🔭 Ray Optics
        </button>
        <button 
          onClick={() => setActiveTab('chemistry')}
          style={{
            flex: 1,
            minWidth: '110px',
            padding: '9px 12px',
            background: activeTab === 'chemistry' ? 'linear-gradient(135deg, #059669 0%, #047857 100%)' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '0.8rem',
            boxShadow: activeTab === 'chemistry' ? '0 4px 12px rgba(5,150,105,0.3)' : 'none',
            transition: 'all 0.2s'
          }}
        >
          🧪 Kinetics
        </button>
        <button 
          onClick={() => setActiveTab('magnetism')}
          style={{
            flex: 1,
            minWidth: '110px',
            padding: '9px 12px',
            background: activeTab === 'magnetism' ? 'linear-gradient(135deg, #d97706 0%, #b45309 100%)' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '0.8rem',
            boxShadow: activeTab === 'magnetism' ? '0 4px 12px rgba(217,119,6,0.3)' : 'none',
            transition: 'all 0.2s'
          }}
        >
          🧲 Lorentz Field
        </button>
        <button 
          onClick={() => setActiveTab('circuit')}
          style={{
            flex: 1,
            minWidth: '110px',
            padding: '9px 12px',
            background: activeTab === 'circuit' ? 'linear-gradient(135deg, #4f46e5 0%, #4338ca 100%)' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '0.8rem',
            boxShadow: activeTab === 'circuit' ? '0 4px 12px rgba(79,70,229,0.3)' : 'none',
            transition: 'all 0.2s'
          }}
        >
          ⚡ Circuits
        </button>
        <button 
          onClick={() => setActiveTab('physics')}
          style={{
            flex: 1,
            minWidth: '110px',
            padding: '9px 12px',
            background: activeTab === 'physics' ? '#fff' : 'transparent',
            color: activeTab === 'physics' ? '#000' : '#ccc',
            border: 'none',
            borderRadius: '10px',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '0.8rem',
            transition: 'all 0.2s'
          }}
        >
          ⚛️ Sandbox
        </button>
        <button 
          onClick={() => setActiveTab('stimulation')}
          style={{
            flex: 1,
            minWidth: '110px',
            padding: '9px 12px',
            background: activeTab === 'stimulation' ? 'linear-gradient(135deg, #7c3aed 0%, #6d28d9 100%)' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '10px',
            cursor: 'pointer',
            fontWeight: 'bold',
            fontSize: '0.8rem',
            boxShadow: activeTab === 'stimulation' ? '0 4px 12px rgba(124,58,237,0.3)' : 'none',
            transition: 'all 0.2s'
          }}
        >
          🧠 Neural Lab
        </button>
      </div>

      <div style={{ position: 'relative', width: '100%', maxWidth: '850px', paddingBottom: '4rem' }}>
        {activeTab === 'optics' ? (
          <RayOpticsEngine conceptId={conceptId} />
        ) : activeTab === 'chemistry' ? (
          <ReactionKineticsEngine conceptId={conceptId} />
        ) : activeTab === 'magnetism' ? (
          <LorentzFieldEngine conceptId={conceptId} />
        ) : activeTab === 'circuit' ? (
          <CircuitLabEngine schema={schema} conceptId={conceptId} />
        ) : activeTab === 'physics' ? (
          <>
            <VariablePanel 
              variables={schema.variables} 
              state={variableState} 
              onChange={handleVariableChange} 
            />
            {schema.engine_type === 'physics' ? (
              <PhysicsEngine schema={schema} variableState={variableState} />
            ) : (
              <ConceptEngine schema={schema} />
            )}
          </>
        ) : (
          <StimulationEngine schema={schema} />
        )}
      </div>
    </div>
  );
};

export default SimulationPage;
