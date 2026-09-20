import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { HardDrive, Wifi, Download, Upload, ArrowLeft, RefreshCw, CheckCircle2, ShieldAlert, Cpu } from 'lucide-react';

export default function UpdateEngine() {
  const navigate = useNavigate();
  const [syncStatus, setSyncStatus] = useState(null);
  const [peers, setPeers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [exportNotice, setExportNotice] = useState(null);
  const [importNotice, setImportNotice] = useState(null);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    fetchSyncInfo();
  }, []);

  const fetchSyncInfo = async () => {
    setLoading(true);
    try {
      const [statusRes, peersRes] = await Promise.all([
        axios.get('/api/system/sync-status').catch(() => ({ data: null })),
        axios.get('/api/system/peers').catch(() => ({ data: { peers: [] } }))
      ]);
      if (statusRes.data?.node) setSyncStatus(statusRes.data.node);
      if (peersRes.data?.peers) setPeers(peersRes.data.peers);
    } catch (e) {
      console.warn('Sync info error:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleExportBundle = async () => {
    try {
      const res = await axios.post('/api/system/export-bundle');
      if (res.data?.status === 'success') {
        setExportNotice(res.data);
      }
    } catch (e) {
      console.error('Export error:', e);
    }
  };

  const handleImportBundle = async () => {
    setSyncing(true);
    try {
      const res = await axios.post('/api/system/import-bundle', {
        bundle_name: 'class10_physics_delta_mesh_v2.pkg'
      });
      if (res.data?.status === 'success') {
        setImportNotice(res.data);
      }
    } catch (e) {
      console.error('Import error:', e);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div style={{
      minHeight: 'calc(100vh - 60px)',
      background: 'radial-gradient(circle at 50% 0%, #1e293b 0%, #090d16 100%)',
      padding: '2.5rem 2rem',
      color: '#f8fafc'
    }}>
      <div style={{ maxWidth: '950px', margin: '0 auto' }}>
        {/* Top Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
          <button
            onClick={() => navigate('/')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              background: 'rgba(255,255,255,0.06)',
              border: '1px solid rgba(255,255,255,0.12)',
              color: '#cbd5e1',
              padding: '8px 16px',
              borderRadius: '12px',
              cursor: 'pointer',
              fontSize: '0.85rem'
            }}
          >
            <ArrowLeft size={16} />
            Back to OS
          </button>

          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(52, 211, 153, 0.15)', color: '#34d399', padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem', fontWeight: 700 }}>
            <Wifi size={15} />
            Zero-Internet Sneakernet Active
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            Update Engine & Offline Mesh ⚙️
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '600px', margin: '0 auto' }}>
            Empowers completely offline classrooms. Synchronizes curriculum graph deltas and student progress via local WiFi mesh or USB sneakernet thumb drives without internet.
          </p>
        </div>

        {/* Node Telemetry Card */}
        {syncStatus && (
          <div style={{
            background: 'rgba(15, 23, 42, 0.85)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255,255,255,0.1)',
            borderRadius: '24px',
            padding: '1.8rem 2rem',
            marginBottom: '2rem',
            boxShadow: '0 15px 35px rgba(0,0,0,0.4)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.2rem' }}>
              <div>
                <span style={{ fontSize: '0.72rem', color: '#38bdf8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                  LOCAL STATION TELEMETRY
                </span>
                <h3 style={{ fontSize: '1.4rem', fontWeight: 800, color: '#f8fafc', margin: '4px 0' }}>
                  {syncStatus.node_id} ({syncStatus.os_version})
                </h3>
                <div style={{ fontSize: '0.82rem', color: '#94a3b8' }}>
                  Mesh Protocol: <strong>{syncStatus.mesh_mode}</strong> • Last Sync: {syncStatus.last_sync}
                </div>
              </div>

              <button
                onClick={fetchSyncInfo}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  background: 'rgba(255,255,255,0.06)',
                  border: '1px solid rgba(255,255,255,0.15)',
                  color: '#e2e8f0',
                  padding: '8px 14px',
                  borderRadius: '12px',
                  cursor: 'pointer',
                  fontSize: '0.8rem',
                  fontWeight: 600
                }}
              >
                <RefreshCw size={14} />
                Refresh Radar
              </button>
            </div>

            {/* Storage Utilization Bars */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', background: 'rgba(0,0,0,0.25)', borderRadius: '16px', padding: '14px' }}>
              <div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>SQLite Cognitive DB</div>
                <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#38bdf8' }}>{syncStatus.storage?.sqlite_db_mb} MB</div>
              </div>
              <div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Knowledge Graph Cache</div>
                <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#34d399' }}>{syncStatus.storage?.knowledge_graph_mb} MB</div>
              </div>
              <div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Offline Textbook PDFs</div>
                <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#fbbf24' }}>{syncStatus.storage?.offline_pdf_mb} MB</div>
              </div>
              <div>
                <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Free Disk Storage</div>
                <div style={{ fontSize: '1.15rem', fontWeight: 800, color: '#a855f7' }}>{syncStatus.storage?.free_disk_gb} GB</div>
              </div>
            </div>
          </div>
        )}

        {/* Sneakernet USB Actions */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '2rem' }}>
          {/* Export Bundle */}
          <div style={{
            background: 'rgba(15, 23, 42, 0.8)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '20px',
            padding: '1.6rem',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between'
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#38bdf8', marginBottom: '8px' }}>
                <Download size={20} />
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Create USB Export Package</h3>
              </div>
              <p style={{ fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.5, margin: 0 }}>
                Package your solved challenges, personal curriculum notes, and learning graph delta into a portable `.onebuk.pkg` file for classmate USB transfer.
              </p>
            </div>

            <div style={{ marginTop: '1.2rem' }}>
              <button
                onClick={handleExportBundle}
                style={{
                  width: '100%',
                  background: 'linear-gradient(135deg, #0284c7 0%, #0369a1 100%)',
                  border: 'none',
                  color: '#ffffff',
                  padding: '10px',
                  borderRadius: '12px',
                  fontWeight: 700,
                  fontSize: '0.85rem',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '6px'
                }}
              >
                <Download size={16} />
                Generate Offline Package (.pkg)
              </button>
            </div>

            {exportNotice && (
              <div style={{ marginTop: '10px', background: 'rgba(56, 189, 248, 0.15)', border: '1px solid rgba(56, 189, 248, 0.3)', borderRadius: '10px', padding: '10px', fontSize: '0.8rem', color: '#bae6fd' }}>
                ✓ Generated <strong>{exportNotice.file_name}</strong> ({exportNotice.size_kb} KB). Copy to thumb drive.
              </div>
            )}
          </div>

          {/* Import Bundle */}
          <div style={{
            background: 'rgba(15, 23, 42, 0.8)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: '20px',
            padding: '1.6rem',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between'
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: '#34d399', marginBottom: '8px' }}>
                <Upload size={20} />
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Import USB Sync Package</h3>
              </div>
              <p style={{ fontSize: '0.85rem', color: '#94a3b8', lineHeight: 1.5, margin: 0 }}>
                Merge a curriculum update bundle or teacher lesson pack from an inserted USB drive into your local offline database with zero conflicts.
              </p>
            </div>

            <div style={{ marginTop: '1.2rem' }}>
              <button
                onClick={handleImportBundle}
                disabled={syncing}
                style={{
                  width: '100%',
                  background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                  border: 'none',
                  color: '#ffffff',
                  padding: '10px',
                  borderRadius: '12px',
                  fontWeight: 700,
                  fontSize: '0.85rem',
                  cursor: syncing ? 'wait' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: '6px'
                }}
              >
                <Upload size={16} />
                {syncing ? 'Merging Package...' : 'Ingest USB Package'}
              </button>
            </div>

            {importNotice && (
              <div style={{ marginTop: '10px', background: 'rgba(52, 211, 153, 0.15)', border: '1px solid rgba(52, 211, 153, 0.3)', borderRadius: '10px', padding: '10px', fontSize: '0.8rem', color: '#a7f3d0' }}>
                ✓ {importNotice.message} ({importNotice.records_merged} records merged).
              </div>
            )}
          </div>
        </div>

        {/* Local Mesh Network Radar */}
        <div style={{
          background: 'rgba(15, 23, 42, 0.85)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255,255,255,0.08)',
          borderRadius: '24px',
          padding: '1.8rem'
        }}>
          <h3 style={{ fontSize: '1.15rem', fontWeight: 700, margin: '0 0 1rem 0', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Wifi size={18} color="#34d399" />
            Detected Local Mesh Peers ({peers.length})
          </h3>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {peers.map(p => (
              <div
                key={p.peer_id}
                style={{
                  background: 'rgba(255,255,255,0.03)',
                  padding: '12px 16px',
                  borderRadius: '14px',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  border: '1px solid rgba(255,255,255,0.05)'
                }}
              >
                <div>
                  <div style={{ fontSize: '0.95rem', fontWeight: 700, color: '#f1f5f9' }}>{p.device_name}</div>
                  <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>IP: {p.ip} • Signal: {p.signal}</div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <span style={{
                    fontSize: '0.75rem',
                    fontWeight: 700,
                    color: p.status === 'In Sync' ? '#34d399' : '#38bdf8',
                    background: p.status === 'In Sync' ? 'rgba(52, 211, 153, 0.12)' : 'rgba(56, 189, 248, 0.12)',
                    padding: '4px 10px',
                    borderRadius: '8px'
                  }}>
                    {p.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
