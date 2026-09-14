/**
 * OneBuk Mission Control Dashboard — Frontend Application
 * ========================================================
 * Vanilla ES6+ JavaScript. No frameworks.
 * Handles: Pi telemetry polling, task kanban, QA tickets, meetings, reports.
 */

// ─────────────────────────────────────────────────────────────────────────────
// CONFIG
// ─────────────────────────────────────────────────────────────────────────────
const API = '';  // Same origin
const POLL_INTERVAL = 15000; // 15 seconds

// Agent Village team colors (loaded from API, fallback here)
let TEAMS = [];
const TEAM_COLORS_FALLBACK = {
    'Governor': '#e74c3c',
    'Evidence Engine': '#3498db',
    'Student Brain': '#9b59b6',
    'Knowledge Graph': '#2ecc71',
    'Diagnostic': '#e67e22',
    'Pedagogy': '#1abc9c',
    'Coach': '#f39c12',
    'Simulation': '#00bcd4',
    'Hardware Bridge': '#795548',
    'Resource Monitor': '#607d8b',
    'Documentation & Compliance': '#ff5722',
    'QA Team': '#c0392b',
    'Unassigned': '#6e7681',
};

// ─────────────────────────────────────────────────────────────────────────────
// UTILITIES
// ─────────────────────────────────────────────────────────────────────────────

async function apiFetch(path, options = {}) {
    try {
        const resp = await fetch(`${API}${path}`, {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        return await resp.json();
    } catch (err) {
        console.error(`API error: ${path}`, err);
        return null;
    }
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatDate(dateStr) {
    if (!dateStr) return '—';
    try {
        const d = new Date(dateStr);
        return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
    } catch {
        return dateStr;
    }
}

function formatDateTime(dateStr) {
    if (!dateStr) return '—';
    try {
        const d = new Date(dateStr);
        return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
    } catch {
        return dateStr;
    }
}

function getTeamColor(teamName) {
    const team = TEAMS.find(t => t.name === teamName);
    if (team) return team.color;
    return TEAM_COLORS_FALLBACK[teamName] || '#6e7681';
}

// ─────────────────────────────────────────────────────────────────────────────
// TOAST NOTIFICATIONS
// ─────────────────────────────────────────────────────────────────────────────

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    const icons = { success: '✅', error: '❌', info: 'ℹ️' };
    toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span> ${escapeHtml(message)}`;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ─────────────────────────────────────────────────────────────────────────────
// CLOCK
// ─────────────────────────────────────────────────────────────────────────────

function updateClock() {
    const el = document.getElementById('clock');
    if (el) el.textContent = new Date().toLocaleTimeString('en-IN', { hour12: true });
}
setInterval(updateClock, 1000);
updateClock();

// ─────────────────────────────────────────────────────────────────────────────
// TAB NAVIGATION
// ─────────────────────────────────────────────────────────────────────────────

document.querySelectorAll('.nav-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        const panel = document.getElementById(`panel-${tab.dataset.tab}`);
        if (panel) panel.classList.add('active');
    });
});

// ─────────────────────────────────────────────────────────────────────────────
// MODAL MANAGEMENT
// ─────────────────────────────────────────────────────────────────────────────

function openModal(type, editData = null) {
    const overlay = document.getElementById(`modal-${type}`);
    if (!overlay) return;
    overlay.classList.add('active');

    if (type === 'task') {
        const titleEl = document.getElementById('modal-task-title');
        if (editData) {
            titleEl.textContent = 'Edit Task';
            document.getElementById('task-edit-id').value = editData.id;
            document.getElementById('task-title').value = editData.title || '';
            document.getElementById('task-description').value = editData.description || '';
            document.getElementById('task-assignee').value = editData.assignee || 'Unassigned';
            document.getElementById('task-priority').value = editData.priority || 'MEDIUM';
            document.getElementById('task-status').value = editData.status || 'TODO';
        } else {
            titleEl.textContent = 'New Task';
            document.getElementById('task-edit-id').value = '';
            document.getElementById('task-title').value = '';
            document.getElementById('task-description').value = '';
            document.getElementById('task-assignee').value = 'Unassigned';
            document.getElementById('task-priority').value = 'MEDIUM';
            document.getElementById('task-status').value = 'TODO';
        }
    } else if (type === 'ticket') {
        const titleEl = document.getElementById('modal-ticket-title');
        if (editData) {
            titleEl.textContent = 'Edit Ticket';
            document.getElementById('ticket-edit-id').value = editData.id;
            document.getElementById('ticket-title').value = editData.title || '';
            document.getElementById('ticket-description').value = editData.description || '';
            document.getElementById('ticket-category').value = editData.category || 'BUG';
            document.getElementById('ticket-severity').value = editData.severity || 'MEDIUM';
            document.getElementById('ticket-reported-by').value = editData.reported_by || 'QA Team';
            document.getElementById('ticket-assigned-to').value = editData.assigned_to || '';
            document.getElementById('ticket-status').value = editData.status || 'OPEN';
            document.getElementById('ticket-resolution').value = editData.resolution || '';
        } else {
            titleEl.textContent = 'New QA Ticket';
            document.getElementById('ticket-edit-id').value = '';
            document.getElementById('ticket-title').value = '';
            document.getElementById('ticket-description').value = '';
            document.getElementById('ticket-category').value = 'BUG';
            document.getElementById('ticket-severity').value = 'MEDIUM';
            document.getElementById('ticket-reported-by').value = 'QA Team';
            document.getElementById('ticket-assigned-to').value = '';
            document.getElementById('ticket-status').value = 'OPEN';
            document.getElementById('ticket-resolution').value = '';
        }
    } else if (type === 'meeting') {
        document.getElementById('meeting-title').value = '';
        document.getElementById('meeting-date').value = new Date().toISOString().split('T')[0];
        document.getElementById('meeting-attendees').value = '';
        document.getElementById('meeting-agenda').value = '';
        document.getElementById('meeting-decisions').value = '';
    }
}

function closeModal(type) {
    const overlay = document.getElementById(`modal-${type}`);
    if (overlay) overlay.classList.remove('active');
}

// Close modals on overlay click
document.querySelectorAll('.modal-overlay').forEach(overlay => {
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) overlay.classList.remove('active');
    });
});

// Close modals on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal-overlay.active').forEach(m => m.classList.remove('active'));
    }
});

// ─────────────────────────────────────────────────────────────────────────────
// PI TELEMETRY
// ─────────────────────────────────────────────────────────────────────────────

async function updateTelemetry() {
    const data = await apiFetch('/api/pi/telemetry');
    if (!data) return;

    // Status dot
    const dot = document.getElementById('pi-dot');
    const statusEl = document.getElementById('pi-status');
    dot.className = 'status-dot ' + (data.status === 'ONLINE' ? 'online' : data.status === 'OFFLINE' ? 'offline' : 'unknown');
    statusEl.textContent = data.status;
    statusEl.style.color = data.status === 'ONLINE' ? 'var(--status-online)' : data.status === 'OFFLINE' ? 'var(--status-offline)' : 'var(--text-secondary)';

    // Latency
    document.getElementById('pi-latency').textContent = data.latency_ms != null ? `${data.latency_ms}ms` : '—';

    // Temperature
    const tempBadge = document.getElementById('pi-temp-badge');
    if (data.temperature_c != null) {
        tempBadge.textContent = `${data.temperature_c}°C`;
        tempBadge.className = 'temp-badge ' + (data.temperature_c < 60 ? 'cool' : data.temperature_c < 70 ? 'warm' : 'hot');
    } else {
        tempBadge.textContent = '—';
        tempBadge.className = 'temp-badge';
    }

    // RAM
    const ramFill = document.getElementById('pi-ram-fill');
    const ramText = document.getElementById('pi-ram-text');
    if (data.ram_percent != null) {
        ramFill.style.width = `${Math.min(data.ram_percent, 100)}%`;
        ramFill.className = 'fill ' + (data.ram_percent < 60 ? 'low' : data.ram_percent < 85 ? 'medium' : 'high');
        ramText.textContent = `${data.ram_used_mb?.toFixed(0) || '?'} / ${data.ram_total_mb?.toFixed(0) || '?'} MB (${data.ram_percent}%)`;
    } else {
        ramFill.style.width = '0%';
        ramText.textContent = '—';
    }

    // CPU
    const cpuFill = document.getElementById('pi-cpu-fill');
    const cpuText = document.getElementById('pi-cpu-text');
    if (data.cpu_percent != null) {
        cpuFill.style.width = `${Math.min(data.cpu_percent, 100)}%`;
        cpuFill.className = 'fill ' + (data.cpu_percent < 50 ? 'low' : data.cpu_percent < 80 ? 'medium' : 'high');
        cpuText.textContent = `${data.cpu_percent}%`;
    } else {
        cpuFill.style.width = '0%';
        cpuText.textContent = '—';
    }

    // Throttle
    const throttleEl = document.getElementById('pi-throttle');
    if (data.throttled_desc) {
        throttleEl.textContent = data.throttled_desc;
        throttleEl.style.color = data.throttled_desc === 'No throttling' ? 'var(--accent-green)' : 'var(--accent-red)';
    } else {
        throttleEl.textContent = '—';
        throttleEl.style.color = '';
    }

    // Uptime
    document.getElementById('pi-uptime').textContent = data.uptime_human || '—';

    // Last updated
    document.getElementById('pi-last-updated').textContent = data.last_updated ? `Updated: ${data.last_updated}` : '';
}

// ─────────────────────────────────────────────────────────────────────────────
// TASKS — KANBAN BOARD
// ─────────────────────────────────────────────────────────────────────────────

let allTasks = [];

async function loadTasks() {
    const tasks = await apiFetch('/api/tasks');
    if (!tasks) return;
    allTasks = tasks;
    renderKanban(tasks);
}

function renderKanban(tasks) {
    const columns = { TODO: [], IN_PROGRESS: [], DONE: [], BLOCKED: [] };
    tasks.forEach(t => {
        const status = columns[t.status] !== undefined ? t.status : 'TODO';
        columns[status].push(t);
    });

    for (const [status, items] of Object.entries(columns)) {
        const col = document.getElementById(`col-${status}`);
        const countEl = document.getElementById(`count-${status}`);
        if (!col || !countEl) continue;
        countEl.textContent = items.length;
        col.innerHTML = items.length === 0
            ? '<div class="empty-state" style="padding: 20px;"><div class="empty-text" style="font-size: 12px;">No tasks</div></div>'
            : items.map(t => renderTaskCard(t)).join('');
    }
}

function renderTaskCard(task) {
    const teamColor = getTeamColor(task.assignee);
    return `
        <div class="task-card" onclick='openModal("task", ${JSON.stringify(task).replace(/'/g, "&#39;")})'>
            <div class="card-title">${escapeHtml(task.title)}</div>
            ${task.description ? `<div class="card-description">${escapeHtml(task.description)}</div>` : ''}
            <div class="card-meta">
                <span class="badge-team" style="background: ${teamColor}">${escapeHtml(task.assignee)}</span>
                <span class="badge badge-priority-${task.priority}">${task.priority}</span>
            </div>
        </div>
    `;
}

async function saveTask() {
    const editId = document.getElementById('task-edit-id').value;
    const data = {
        title: document.getElementById('task-title').value.trim(),
        description: document.getElementById('task-description').value.trim(),
        assignee: document.getElementById('task-assignee').value,
        priority: document.getElementById('task-priority').value,
        status: document.getElementById('task-status').value,
    };

    if (!data.title) {
        showToast('Task title is required', 'error');
        return;
    }

    let result;
    if (editId) {
        result = await apiFetch(`/api/tasks/${editId}`, { method: 'PUT', body: JSON.stringify(data) });
        if (result) showToast('Task updated', 'success');
    } else {
        result = await apiFetch('/api/tasks', { method: 'POST', body: JSON.stringify(data) });
        if (result) showToast('Task created', 'success');
    }

    closeModal('task');
    loadTasks();
}

async function deleteTask(id) {
    if (!confirm('Delete this task?')) return;
    const result = await apiFetch(`/api/tasks/${id}`, { method: 'DELETE' });
    if (result) {
        showToast('Task deleted', 'success');
        loadTasks();
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// TICKETS — TABLE VIEW
// ─────────────────────────────────────────────────────────────────────────────

let allTickets = [];

async function loadTickets() {
    const statusFilter = document.getElementById('filter-ticket-status')?.value || '';
    const severityFilter = document.getElementById('filter-ticket-severity')?.value || '';
    let path = '/api/tickets?';
    if (statusFilter) path += `status=${statusFilter}&`;
    if (severityFilter) path += `severity=${severityFilter}&`;

    const tickets = await apiFetch(path);
    if (!tickets) return;
    allTickets = tickets;
    renderTickets(tickets);
}

function renderTickets(tickets) {
    const tbody = document.getElementById('tickets-body');
    const emptyEl = document.getElementById('tickets-empty');
    const tableEl = document.getElementById('tickets-table');

    if (tickets.length === 0) {
        tableEl.style.display = 'none';
        emptyEl.style.display = '';
        return;
    }
    tableEl.style.display = '';
    emptyEl.style.display = 'none';

    tbody.innerHTML = tickets.map(t => `
        <tr class="clickable" onclick='openModal("ticket", ${JSON.stringify(t).replace(/'/g, "&#39;")})'>
            <td><strong>#${t.id}</strong></td>
            <td>${escapeHtml(t.title)}</td>
            <td><span class="badge badge-severity-${t.severity}">${t.severity}</span></td>
            <td><span class="badge badge-status-${t.status}">${t.status.replace('_', ' ')}</span></td>
            <td>${escapeHtml(t.category || '')}</td>
            <td>${escapeHtml(t.reported_by || '')}</td>
            <td>${escapeHtml(t.assigned_to || '—')}</td>
            <td style="font-size: 12px; color: var(--text-secondary);">${formatDateTime(t.created_at)}</td>
            <td>
                <button class="btn btn-sm btn-danger" onclick="event.stopPropagation(); deleteTicket(${t.id})">🗑</button>
            </td>
        </tr>
    `).join('');
}

async function saveTicket() {
    const editId = document.getElementById('ticket-edit-id').value;
    const data = {
        title: document.getElementById('ticket-title').value.trim(),
        description: document.getElementById('ticket-description').value.trim(),
        category: document.getElementById('ticket-category').value,
        severity: document.getElementById('ticket-severity').value,
        reported_by: document.getElementById('ticket-reported-by').value.trim(),
        assigned_to: document.getElementById('ticket-assigned-to').value,
        status: document.getElementById('ticket-status').value,
        resolution: document.getElementById('ticket-resolution').value.trim(),
    };

    if (!data.title) {
        showToast('Ticket title is required', 'error');
        return;
    }

    let result;
    if (editId) {
        result = await apiFetch(`/api/tickets/${editId}`, { method: 'PUT', body: JSON.stringify(data) });
        if (result) showToast('Ticket updated', 'success');
    } else {
        result = await apiFetch('/api/tickets', { method: 'POST', body: JSON.stringify(data) });
        if (result) showToast('Ticket created', 'success');
    }

    closeModal('ticket');
    loadTickets();
}

async function deleteTicket(id) {
    if (!confirm('Delete this ticket?')) return;
    const result = await apiFetch(`/api/tickets/${id}`, { method: 'DELETE' });
    if (result) {
        showToast('Ticket deleted', 'success');
        loadTickets();
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// MEETINGS
// ─────────────────────────────────────────────────────────────────────────────

async function loadMeetings() {
    const meetings = await apiFetch('/api/meetings');
    if (!meetings) return;
    renderMeetings(meetings);
}

function renderMeetings(meetings) {
    const container = document.getElementById('meetings-list');
    const emptyEl = document.getElementById('meetings-empty');

    if (meetings.length === 0) {
        container.innerHTML = '';
        emptyEl.style.display = '';
        return;
    }
    emptyEl.style.display = 'none';

    container.innerHTML = meetings.map(m => `
        <div class="meeting-card">
            <div class="meeting-header">
                <div class="meeting-title">📅 ${escapeHtml(m.title)}</div>
                <div class="meeting-date">${formatDate(m.date)}</div>
            </div>
            ${m.attendees ? `<div class="meeting-detail"><strong>Attendees:</strong> ${escapeHtml(m.attendees)}</div>` : ''}
            ${m.agenda ? `<div class="meeting-detail"><strong>Agenda:</strong> ${escapeHtml(m.agenda)}</div>` : ''}
            ${m.decisions ? `<div class="meeting-detail"><strong>Decisions:</strong> ${escapeHtml(m.decisions)}</div>` : ''}
        </div>
    `).join('');
}

async function saveMeeting() {
    const data = {
        title: document.getElementById('meeting-title').value.trim(),
        date: document.getElementById('meeting-date').value,
        attendees: document.getElementById('meeting-attendees').value.trim(),
        agenda: document.getElementById('meeting-agenda').value.trim(),
        decisions: document.getElementById('meeting-decisions').value.trim(),
    };

    if (!data.title) {
        showToast('Meeting title is required', 'error');
        return;
    }

    const result = await apiFetch('/api/meetings', { method: 'POST', body: JSON.stringify(data) });
    if (result) {
        showToast('Meeting logged', 'success');
        closeModal('meeting');
        loadMeetings();
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// REPORTS
// ─────────────────────────────────────────────────────────────────────────────

async function loadReports() {
    const reports = await apiFetch('/api/reports');
    if (!reports) return;
    renderReports(reports);
}

function renderReports(reports) {
    const grid = document.getElementById('reports-grid');
    const emptyEl = document.getElementById('reports-empty');

    if (reports.length === 0) {
        grid.innerHTML = '';
        emptyEl.style.display = '';
        return;
    }
    emptyEl.style.display = 'none';

    grid.innerHTML = reports.map(r => {
        const verdictLower = (r.verdict || '').toLowerCase().replace(/[^a-z]/g, '');
        const verdictClass = verdictLower.includes('pass') || verdictLower.includes('approved') ? 'pass' : verdictLower.includes('fail') ? 'fail' : '';
        return `
            <div class="report-card">
                <div class="report-title">${escapeHtml(r.title)}</div>
                <div class="report-meta">
                    <span>📅 ${escapeHtml(r.date)}</span>
                    <span>👥 ${escapeHtml(r.author)}</span>
                    <span class="badge badge-verdict-${verdictClass}">${escapeHtml(r.verdict)}</span>
                </div>
                <div style="margin-top: 8px; font-size: 12px; color: var(--text-muted);">
                    ${escapeHtml(r.report_id)} · ${escapeHtml(r.category)}
                </div>
            </div>
        `;
    }).join('');
}

// ─────────────────────────────────────────────────────────────────────────────
// TEAM DROPDOWNS
// ─────────────────────────────────────────────────────────────────────────────

async function loadTeams() {
    const teams = await apiFetch('/api/teams');
    if (teams) TEAMS = teams;

    // Populate all assignee dropdowns
    const teamOptions = [
        '<option value="Unassigned">Unassigned</option>',
        ...(TEAMS.length > 0 ? TEAMS : Object.keys(TEAM_COLORS_FALLBACK).filter(k => k !== 'Unassigned')).map(t => {
            const name = typeof t === 'string' ? t : t.name;
            return `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`;
        })
    ].join('');

    const taskAssignee = document.getElementById('task-assignee');
    const ticketAssignee = document.getElementById('ticket-assigned-to');
    if (taskAssignee) taskAssignee.innerHTML = teamOptions;
    if (ticketAssignee) ticketAssignee.innerHTML = '<option value="">Unassigned</option>' + teamOptions.replace('<option value="Unassigned">Unassigned</option>', '');
}

// ─────────────────────────────────────────────────────────────────────────────
// INITIALIZATION
// ─────────────────────────────────────────────────────────────────────────────

async function init() {
    console.log('🚀 OneBuk Mission Control initializing...');

    // Load teams first (for dropdowns)
    await loadTeams();

    // Load all data
    await Promise.all([
        updateTelemetry(),
        loadTasks(),
        loadTickets(),
        loadMeetings(),
        loadReports(),
    ]);

    // Start telemetry polling
    setInterval(updateTelemetry, POLL_INTERVAL);

    console.log('✅ OneBuk Mission Control ready');
}

// Boot
document.addEventListener('DOMContentLoaded', init);
