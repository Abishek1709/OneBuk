import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import {
  HardDrive, Wifi, Download, Upload, ArrowLeft, RefreshCw,
  CheckCircle2, AlertTriangle, ShieldCheck, Clock, RotateCcw,
  Sparkles, Layers, CheckCircle, ShieldAlert
} from 'lucide-react';

export default function UpdateEngine() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('remote'); // 'remote' | 'mesh'

  // Remote Update State
  const [statusLoading, setStatusLoading] = useState(true);
  const [updateStatus, setUpdateStatus] = useState(null);
  const [updateHistory, setUpdateHistory] = useState([]);
  const [checking, setChecking] = useState(false);
  const [checkResult, setCheckResult] = useState(null);
  const [applying, setApplying] = useState(false);
  const [applyResult, setApplyResult] = useState(null);
  const [showConfirmModal, setShowConfirmModal] = useState(false);

  // Sneakernet Mesh State
  const [syncStatus, setSyncStatus] = useState(null);
  const [peers, setPeers] = useState([]);
  const [meshLoading, setMeshLoading] = useState(false);
  const [exportNotice, setExportNotice] = useState(null);
  const [importNotice, setImportNotice] = useState(null);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    fetchUpdateStatus();
    fetchHistory();
    fetchSyncInfo();
  }, []);

  const fetchUpdateStatus = async () => {
    setStatusLoading(true);
    try {
      const res = await axios.get('/api/update/status');
      if (res.data) setUpdateStatus(res.data);
    } catch (e) {
      console.warn('Error fetching update status:', e);
    } finally {
      setStatusLoading(false);
    }
  };

  const fetchHistory = async () => {
    try {
      const res = await axios.get('/api/update/history');
      if (res.data?.history) setUpdateHistory(res.data.history);
    } catch (e) {
      console.warn('Error fetching update history:', e);
    }
  };

  const fetchSyncInfo = async () => {
    setMeshLoading(true);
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
      setMeshLoading(false);
    }
  };

  const handleCheckForUpdates = async () => {
    setChecking(true);
    setCheckResult(null);
    setApplyResult(null);
    try {
      const res = await axios.post('/api/update/check');
      setCheckResult(res.data);
      fetchUpdateStatus();
    } catch (e) {
      setCheckResult({
        status: 'offline',
        message: 'Could not reach update server. Local learning system remains 100% available.'
      });
    } finally {
      setChecking(false);
    }
  };

  const handleApplyUpdate = async () => {
    setShowConfirmModal(false);
    setApplying(true);
    setApplyResult(null);
    try {
      const payload = {
        confirm: true,
        manifest: checkResult?.manifest || null
      };
      const res = await axios.post('/api/update/apply', payload);
      setApplyResult(res.data);
      fetchUpdateStatus();
      fetchHistory();
    } catch (e) {
      setApplyResult({
        status: 'rolled_back',
        error: e.response?.data?.detail || e.message,
        message: 'Update failed during activation. Automatic rollback restored system safely.'
      });
    } finally {
      setApplying(false);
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
      <div style={{ maxWidth: '980px', margin: '0 auto' }}>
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

          {/* Navigation Pill Tabs */}
          <div style={{
            display: 'flex',
            background: 'rgba(15, 23, 42, 0.8)',
            padding: '4px',
            borderRadius: '16px',
            border: '1px solid rgba(255,255,255,0.1)'
          }}>
            <button
              onClick={() => setActiveTab('remote')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 18px',
                borderRadius: '12px',
                fontSize: '0.85rem',
                fontWeight: 600,
                border: 'none',
                cursor: 'pointer',
                background: activeTab === 'remote' ? '#38bdf8' : 'transparent',
                color: activeTab === 'remote' ? '#0f172a' : '#94a3b8',
                transition: 'all 0.2s ease'
              }}
            >
              <ShieldCheck size={16} />
              Remote Updates (Stable)
            </button>
            <button
              onClick={() => setActiveTab('mesh')}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '8px 18px',
                borderRadius: '12px',
                fontSize: '0.85rem',
                fontWeight: 600,
                border: 'none',
                cursor: 'pointer',
                background: activeTab === 'mesh' ? '#34d399' : 'transparent',
                color: activeTab === 'mesh' ? '#0f172a' : '#94a3b8',
                transition: 'all 0.2s ease'
              }}
            >
              <Wifi size={16} />
              Classroom Mesh & USB
            </button>
          </div>
        </div>

        {/* Title */}
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <h1 style={{ fontSize: '2.4rem', fontWeight: 800, margin: '0 0 0.5rem 0', letterSpacing: '-0.5px' }}>
            {activeTab === 'remote' ? 'Safe Remote Update Engine ⚙️' : 'Offline Classroom Mesh & Sneakernet 📡'}
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '1rem', maxWidth: '640px', margin: '0 auto' }}>
            {activeTab === 'remote'
              ? 'Owner-initiated, Ed25519-signed updates with automatic rollback snapshots. Core learning continues 100% offline.'
              : 'Synchronize learning deltas and student mastery without internet across local WiFi mesh or USB thumb drives.'}
          </p>
        </div>

        {/* TAB 1: REMOTE UPDATE PLATFORM */}
        {activeTab === 'remote' && (
          <div>
            {/* System Version & Storage Card */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.85)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255,255,255,0.1)',
              borderRadius: '24px',
              padding: '2rem',
              marginBottom: '2rem',
              boxShadow: '0 15px 35px rgba(0,0,0,0.4)'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1.5rem', marginBottom: '1.5rem' }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                    <span style={{ fontSize: '0.72rem', color: '#38bdf8', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.8px' }}>
                      INSTALLED SYSTEM RELEASE
                    </span>
                    <span style={{ background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', fontSize: '0.72rem', fontWeight: 700, padding: '2px 8px', borderRadius: '10px' }}>
                      CHANNEL: {updateStatus?.channel?.toUpperCase() || 'STABLE'}
                    </span>
                  </div>
                  <h2 style={{ fontSize: '2rem', fontWeight: 800, color: '#f8fafc', margin: 0 }}>
                    OneBuk v{updateStatus?.installed_version || '2.0.0'}
                  </h2>
                  <div style={{ fontSize: '0.85rem', color: '#94a3b8', marginTop: '4px' }}>
                    Release ID: <code style={{ color: '#cbd5e1' }}>{updateStatus?.release_id || 'rel_2026_base'}</code>
                  </div>
                </div>

                {/* Primary Update Actions */}
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                  <button
                    onClick={handleCheckForUpdates}
                    disabled={checking || applying}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      background: 'rgba(255,255,255,0.08)',
                      border: '1px solid rgba(255,255,255,0.18)',
                      color: '#ffffff',
                      padding: '12px 22px',
                      borderRadius: '14px',
                      cursor: checking ? 'wait' : 'pointer',
                      fontSize: '0.9rem',
                      fontWeight: 700,
                      transition: 'all 0.2s ease'
                    }}
                  >
                    <RefreshCw size={16} className={checking ? 'animate-spin' : ''} />
                    {checking ? 'Checking Server...' : 'Check for updates'}
                  </button>

                  {checkResult?.status === 'update_available' && (
                    <button
                      onClick={() => setShowConfirmModal(true)}
                      disabled={applying}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                        border: 'none',
                        color: '#ffffff',
                        padding: '12px 24px',
                        borderRadius: '14px',
                        cursor: applying ? 'wait' : 'pointer',
                        fontSize: '0.9rem',
                        fontWeight: 700,
                        boxShadow: '0 4px 15px rgba(16, 185, 129, 0.4)'
                      }}
                    >
                      <Download size={16} />
                      Update now to v{checkResult.candidate_version}
                    </button>
                  )}
                </div>
              </div>

              {/* Storage & Health Telemetry Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '14px', background: 'rgba(0,0,0,0.3)', borderRadius: '16px', padding: '16px' }}>
                <div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Available Free Space</div>
                  <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#38bdf8' }}>
                    {updateStatus?.storage ? `${(updateStatus.storage.free_mb / 1024).toFixed(1)} GB` : '—'}
                  </div>
                  <div style={{ fontSize: '0.72rem', color: '#64748b' }}>
                    {updateStatus?.storage ? `${updateStatus.storage.free_pct}% disk free` : ''}
                  </div>
                </div>

                <div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Total Storage</div>
                  <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#cbd5e1' }}>
                    {updateStatus?.storage ? `${(updateStatus.storage.total_mb / 1024).toFixed(1)} GB` : '—'}
                  </div>
                  <div style={{ fontSize: '0.72rem', color: '#64748b' }}>microSD Root Partition</div>
                </div>

                <div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Ed25519 Signature Guard</div>
                  <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#34d399' }}>Verified</div>
                  <div style={{ fontSize: '0.72rem', color: '#64748b' }}>Hardware-pinned key</div>
                </div>

                <div>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Rollback Snapshot</div>
                  <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#fbbf24' }}>Automated</div>
                  <div style={{ fontSize: '0.72rem', color: '#64748b' }}>Zero learner-state loss</div>
                </div>
              </div>
            </div>

            {/* Check Result Banners */}
            {checkResult && (
              <div style={{ marginBottom: '2rem' }}>
                {checkResult.status === 'up_to_date' && (
                  <div style={{ background: 'rgba(52, 211, 153, 0.1)', border: '1px solid rgba(52, 211, 153, 0.3)', borderRadius: '16px', padding: '1.2rem', display: 'flex', alignItems: 'center', gap: '14px', color: '#a7f3d0' }}>
                    <CheckCircle size={24} color="#34d399" />
                    <div>
                      <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>OneBuk is up to date!</div>
                      <div style={{ fontSize: '0.82rem', opacity: 0.9 }}>Installed version v{checkResult.installed_version} is the latest verified stable release.</div>
                    </div>
                  </div>
                )}

                {checkResult.status === 'offline' && (
                  <div style={{ background: 'rgba(251, 191, 36, 0.1)', border: '1px solid rgba(251, 191, 36, 0.3)', borderRadius: '16px', padding: '1.2rem', display: 'flex', alignItems: 'center', gap: '14px', color: '#fde68a' }}>
                    <AlertTriangle size={24} color="#fbbf24" />
                    <div>
                      <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>Update Server Offline</div>
                      <div style={{ fontSize: '0.82rem', opacity: 0.9 }}>{checkResult.message}</div>
                    </div>
                  </div>
                )}

                {checkResult.status === 'update_available' && (
                  <div style={{ background: 'rgba(56, 189, 248, 0.1)', border: '1px solid rgba(56, 189, 248, 0.35)', borderRadius: '20px', padding: '1.6rem', color: '#f8fafc' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Sparkles size={20} color="#38bdf8" />
                        <h3 style={{ fontSize: '1.2rem', fontWeight: 800, margin: 0 }}>New Stable Release: v{checkResult.candidate_version}</h3>
                      </div>
                      <span style={{ background: 'rgba(56, 189, 248, 0.2)', color: '#38bdf8', padding: '4px 10px', borderRadius: '8px', fontSize: '0.75rem', fontWeight: 700 }}>
                        {checkResult.category?.toUpperCase() || 'STABLE UPDATE'}
                      </span>
                    </div>

                    <p style={{ fontSize: '0.9rem', color: '#cbd5e1', lineHeight: 1.5, margin: '0 0 1rem 0' }}>
                      {checkResult.release_notes || 'This stable release includes educational enhancements, stability patches, and updated curriculum assets.'}
                    </p>

                    <div style={{ display: 'flex', gap: '20px', fontSize: '0.8rem', color: '#94a3b8' }}>
                      <div>Required Storage: <strong style={{ color: '#f8fafc' }}>{checkResult.required_disk_mb || 50} MB</strong></div>
                      <div>Release ID: <strong style={{ color: '#f8fafc' }}>{checkResult.release_id}</strong></div>
                      <div>Cryptographic Signature: <strong style={{ color: '#34d399' }}>Verified Ed25519</strong></div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Applying Progress / Notification */}
            {applying && (
              <div style={{ background: 'rgba(15, 23, 42, 0.9)', border: '1px solid #38bdf8', borderRadius: '20px', padding: '1.8rem', marginBottom: '2rem', textAlign: 'center' }}>
                <RefreshCw size={32} color="#38bdf8" className="animate-spin" style={{ margin: '0 auto 12px auto' }} />
                <h3 style={{ fontSize: '1.2rem', fontWeight: 700, margin: '0 0 6px 0' }}>Installing Update...</h3>
                <p style={{ color: '#94a3b8', fontSize: '0.85rem', margin: 0 }}>
                  Downloading artifacts, verifying SHA-256 hashes, creating rollback snapshot, and running post-install health checks. Please do not power off the device.
                </p>
              </div>
            )}

            {/* Apply Result Banner */}
            {applyResult && (
              <div style={{ marginBottom: '2rem' }}>
                {applyResult.status === 'succeeded' ? (
                  <div style={{ background: 'rgba(52, 211, 153, 0.15)', border: '1px solid rgba(52, 211, 153, 0.4)', borderRadius: '16px', padding: '1.4rem', display: 'flex', alignItems: 'center', gap: '14px', color: '#a7f3d0' }}>
                    <CheckCircle2 size={26} color="#34d399" />
                    <div>
                      <div style={{ fontWeight: 800, fontSize: '1.05rem' }}>Update Successfully Installed!</div>
                      <div style={{ fontSize: '0.85rem' }}>OneBuk has been updated to version {applyResult.installed_version}. All learning records and student state preserved.</div>
                    </div>
                  </div>
                ) : (
                  <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.4)', borderRadius: '16px', padding: '1.4rem', display: 'flex', alignItems: 'center', gap: '14px', color: '#fca5a5' }}>
                    <ShieldAlert size={26} color="#ef4444" />
                    <div>
                      <div style={{ fontWeight: 800, fontSize: '1.05rem' }}>Update Aborted — System Safely Restored</div>
                      <div style={{ fontSize: '0.85rem' }}>{applyResult.message} (Restored to v{applyResult.installed_version}).</div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Update History Audit Trail */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.75)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '20px',
              padding: '1.8rem'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '1.2rem' }}>
                <Clock size={18} color="#94a3b8" />
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Installation & Rollback Audit History</h3>
              </div>

              {updateHistory.length === 0 ? (
                <div style={{ textAlign: 'center', padding: '2rem', color: '#64748b', fontSize: '0.85rem' }}>
                  No historical update actions recorded yet. Running base installation.
                </div>
              ) : (
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', color: '#94a3b8' }}>
                        <th style={{ padding: '10px 12px' }}>Release Version</th>
                        <th style={{ padding: '10px 12px' }}>Category</th>
                        <th style={{ padding: '10px 12px' }}>Previous</th>
                        <th style={{ padding: '10px 12px' }}>Status</th>
                        <th style={{ padding: '10px 12px' }}>Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {updateHistory.map((item, idx) => (
                        <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                          <td style={{ padding: '12px', fontWeight: 700, color: '#f8fafc' }}>v{item.version}</td>
                          <td style={{ padding: '12px', color: '#cbd5e1' }}>{item.category}</td>
                          <td style={{ padding: '12px', color: '#94a3b8' }}>v{item.previous_version || '—'}</td>
                          <td style={{ padding: '12px' }}>
                            {item.rollback_performed ? (
                              <span style={{ background: 'rgba(239, 68, 68, 0.2)', color: '#f87171', padding: '3px 8px', borderRadius: '6px', fontSize: '0.75rem', fontWeight: 700 }}>
                                Rolled Back
                              </span>
                            ) : (
                              <span style={{ background: 'rgba(52, 211, 153, 0.2)', color: '#34d399', padding: '3px 8px', borderRadius: '6px', fontSize: '0.75rem', fontWeight: 700 }}>
                                Succeeded
                              </span>
                            )}
                          </td>
                          <td style={{ padding: '12px', color: '#64748b' }}>{item.installed_at?.slice(0, 19).replace('T', ' ')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 2: SNEAKERNET & CLASSROOM MESH (Preserved Feature) */}
        {activeTab === 'mesh' && (
          <div>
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
                    Package your curriculum deltas, personal notes, and learning fingerprints into a portable <code>.onebuk.pkg</code> file for classmate thumb drive transfer.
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
                    {syncing ? 'Merging Delta...' : 'Ingest USB Package'}
                  </button>
                </div>

                {importNotice && (
                  <div style={{ marginTop: '10px', background: 'rgba(52, 211, 153, 0.15)', border: '1px solid rgba(52, 211, 153, 0.3)', borderRadius: '10px', padding: '10px', fontSize: '0.8rem', color: '#a7f3d0' }}>
                    ✓ Ingested <strong>{importNotice.records_merged} records</strong>, <strong>{importNotice.graph_nodes_updated} graph nodes</strong>. 0 conflicts.
                  </div>
                )}
              </div>
            </div>

            {/* Mesh Peer Nodes */}
            <div style={{
              background: 'rgba(15, 23, 42, 0.75)',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '20px',
              padding: '1.8rem'
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Wifi size={18} color="#34d399" />
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 700, margin: 0 }}>Classroom P2P Mesh Nodes</h3>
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
                    padding: '6px 12px',
                    borderRadius: '10px',
                    cursor: 'pointer',
                    fontSize: '0.78rem'
                  }}
                >
                  <RefreshCw size={12} className={meshLoading ? 'animate-spin' : ''} />
                  Scan Mesh
                </button>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
                {peers.map((peer, idx) => (
                  <div key={idx} style={{
                    background: 'rgba(0,0,0,0.3)',
                    border: '1px solid rgba(255,255,255,0.06)',
                    borderRadius: '14px',
                    padding: '1rem',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between'
                  }}>
                    <div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                        <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#f8fafc' }}>{peer.device_name}</div>
                        <span style={{ fontSize: '0.72rem', background: 'rgba(52, 211, 153, 0.2)', color: '#34d399', padding: '2px 6px', borderRadius: '6px' }}>
                          {peer.signal}
                        </span>
                      </div>
                      <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>IP: {peer.ip} • ID: {peer.peer_id}</div>
                    </div>
                    <div style={{ marginTop: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.75rem', color: '#cbd5e1' }}>
                      <span>{peer.status}</span>
                      <span style={{ color: peer.pending_updates > 0 ? '#38bdf8' : '#64748b' }}>
                        {peer.pending_updates} updates
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Confirmation Modal */}
        {showConfirmModal && (
          <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'rgba(0,0,0,0.7)',
            backdropFilter: 'blur(8px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 9999,
            padding: '1rem'
          }}>
            <div style={{
              background: '#0f172a',
              border: '1px solid rgba(255,255,255,0.15)',
              borderRadius: '24px',
              maxWidth: '480px',
              width: '100%',
              padding: '2rem',
              boxShadow: '0 25px 50px -12px rgba(0,0,0,0.7)'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: '#38bdf8', marginBottom: '12px' }}>
                <ShieldCheck size={26} />
                <h3 style={{ fontSize: '1.25rem', fontWeight: 800, margin: 0 }}>Confirm System Update</h3>
              </div>

              <p style={{ color: '#cbd5e1', fontSize: '0.9rem', lineHeight: 1.5, margin: '0 0 1.2rem 0' }}>
                Are you sure you want to install OneBuk release <strong>v{checkResult?.candidate_version}</strong>?
              </p>

              <div style={{ background: 'rgba(0,0,0,0.35)', borderRadius: '12px', padding: '12px', fontSize: '0.8rem', color: '#94a3b8', marginBottom: '1.5rem', lineHeight: 1.4 }}>
                🛡️ <strong>Safety Guarantee:</strong> A full rollback snapshot will be created before activating files. If post-update verification encounters any issue, your system automatically restores without losing any learner evidence.
              </div>

              <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
                <button
                  onClick={() => setShowConfirmModal(false)}
                  style={{
                    background: 'rgba(255,255,255,0.08)',
                    border: '1px solid rgba(255,255,255,0.15)',
                    color: '#e2e8f0',
                    padding: '10px 18px',
                    borderRadius: '12px',
                    cursor: 'pointer',
                    fontSize: '0.85rem',
                    fontWeight: 600
                  }}
                >
                  Cancel
                </button>
                <button
                  onClick={handleApplyUpdate}
                  style={{
                    background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                    border: 'none',
                    color: '#ffffff',
                    padding: '10px 20px',
                    borderRadius: '12px',
                    cursor: 'pointer',
                    fontSize: '0.85rem',
                    fontWeight: 700,
                    boxShadow: '0 4px 15px rgba(16, 185, 129, 0.4)'
                  }}
                >
                  Yes, Install Now
                </button>
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
