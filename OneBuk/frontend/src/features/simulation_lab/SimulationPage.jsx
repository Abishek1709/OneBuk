import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import PhysicsEngine from './engines/PhysicsEngine';
import ConceptEngine from './engines/ConceptEngine';
import StimulationEngine from './engines/StimulationEngine';
import CircuitLabEngine from './engines/CircuitLabEngine';
import VariablePanel from './VariablePanel';
import SuggestionPills from '../../components/SuggestionPills';
import TaskProgressBanner from '../../components/TaskProgressBanner';

const SimulationPage = () => {
  const { conceptId } = useParams();
  const navigate = useNavigate();
  const studentId = localStorage.getItem('student_id') || '1';
  const [schema, setSchema] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [variableState, setVariableState] = useState({});

  const isCircuitConcept = Boolean(conceptId && (conceptId.startsWith('EC_') || conceptId === 'circuit' || conceptId === 'circuits'));
  const [activeTab, setActiveTab] = useState(
    conceptId === 'stimulation' || conceptId === 'f03' ? 'stimulation' : (isCircuitConcept ? 'circuit' : 'physics')
  );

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
        if (res.data.engine_type === 'stimulation') {
          setActiveTab('stimulation');
        } else if (res.data.simulation_type === 'circuit' || isCircuitConcept) {
          setActiveTab('circuit');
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
        width: '800px',
        marginBottom: '20px',
        border: '1px solid rgba(255,255,255,0.08)'
      }}>
        {isCircuitConcept && (
          <button 
            onClick={() => setActiveTab('circuit')}
            style={{
              flex: 1,
              padding: '10px 0',
              background: activeTab === 'circuit' ? 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)' : 'transparent',
              color: '#fff',
              border: 'none',
              borderRadius: '12px',
              cursor: 'pointer',
              fontWeight: 'bold',
              boxShadow: activeTab === 'circuit' ? '0 4px 12px rgba(2,132,199,0.3)' : 'none',
              transition: 'all 0.2s'
            }}
          >
            ⚡ Circuit Learning Lab
          </button>
        )}
        <button 
          onClick={() => setActiveTab('physics')}
          style={{
            flex: 1,
            padding: '10px 0',
            background: activeTab === 'physics' ? '#fff' : 'transparent',
            color: activeTab === 'physics' ? '#000' : '#ccc',
            border: 'none',
            borderRadius: '12px',
            cursor: 'pointer',
            fontWeight: 'bold',
            transition: 'all 0.2s'
          }}
        >
          🔬 Physics Sandbox
        </button>
        <button 
          onClick={() => setActiveTab('stimulation')}
          style={{
            flex: 1,
            padding: '10px 0',
            background: activeTab === 'stimulation' ? 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)' : 'transparent',
            color: '#fff',
            border: 'none',
            borderRadius: '12px',
            cursor: 'pointer',
            fontWeight: 'bold',
            boxShadow: activeTab === 'stimulation' ? '0 4px 12px rgba(2,132,199,0.3)' : 'none',
            transition: 'all 0.2s'
          }}
        >
          🧠 Neural Stimulation Lab
        </button>
      </div>

      <div style={{ position: 'relative', width: '800px', paddingBottom: '4rem' }}>
        {activeTab === 'circuit' ? (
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
