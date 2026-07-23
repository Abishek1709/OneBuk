document.addEventListener('DOMContentLoaded', () => {

    // ─────────────── STATE ───────────────
    let currentExplorer = null;
    let activeNodeId = null;
    let currentQuestion = null;
    let sessionCorrect = 0;
    let sessionTotal = 0;
    let sessionScoreGain = 0;
    let reflectionInterval = null;
    let observationInterval = null;

    // V2 State
    let v2NodeIds = [];
    let v2Profile = {};
    let v2DiscoveryHistory = [];
    let v2ProbeQuestions = [];
    let v2ProbeIndex = 0;
    let v2EvalQuestions = [];
    let v2EvalIndex = 0;
    let v2EvalResults = [];
    let v2CurrentActivity = null;

    // ─────────────── ELEMENTS ───────────────
    const loginScreen = document.getElementById('login-screen');
    const mainWorkspace = document.getElementById('dashboard-screen');
    const chatScroller = document.getElementById('chat-scroller');
    const chatInput = document.getElementById('chat-input');
    const intelFeed = document.getElementById('intel-sidebar-feed');
    const sidebarLabel = document.getElementById('sidebar-label');
    const btnResetLab = document.getElementById('btn-reset-lab');

    // ─────────────── INIT ───────────────
    loadExplorers();
    checkLLMStatus();

    // ═══════════════════════════════════════
    // PDF UPLOAD
    // ═══════════════════════════════════════
    const dropzone = document.getElementById('dropzone');
    const pdfInput = document.getElementById('pdf-input');
    const uploadProgress = document.getElementById('upload-progress');
    const progressFill = document.getElementById('progress-fill');
    const uploadStatus = document.getElementById('upload-status');
    const uploadResult = document.getElementById('upload-result');

    dropzone.addEventListener('click', () => pdfInput.click());
    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
        e.preventDefault(); dropzone.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0 && files[0].name.toLowerCase().endsWith('.pdf')) handlePDFUpload(files[0]);
    });
    pdfInput.addEventListener('change', (e) => { if (e.target.files.length > 0) handlePDFUpload(e.target.files[0]); });

    async function handlePDFUpload(file) {
        dropzone.style.display = 'none';
        uploadProgress.style.display = 'block';
        uploadStatus.textContent = `Uploading ${file.name}...`;
        progressFill.style.width = '20%';
        const formData = new FormData();
        formData.append('pdf', file);
        try {
            uploadStatus.textContent = 'AI is analyzing your textbook...';
            progressFill.style.width = '50%';
            const res = await fetch('/api/upload_pdf', { method: 'POST', body: formData });
            progressFill.style.width = '90%';
            const data = await res.json();
            if (data.error) { uploadStatus.textContent = `Error: ${data.error}`; progressFill.style.background = 'var(--accent-red)'; return; }
            progressFill.style.width = '100%';
            uploadProgress.style.display = 'none';
            uploadResult.style.display = 'block';
            uploadResult.textContent = data.message || `${data.nodes?.length || 0} topics extracted!`;
            addCompanionMessage(`📚 I found ${data.nodes?.length || 0} topics in your textbook! Drag the ones you want to study into the center plan builder.`, 'ai');
            if (data.nodes) {
                renderChapterList(data.nodes);
                document.getElementById('upload-panel').style.display = 'none';
                document.getElementById('builder-container').style.display = 'flex';
                loadProcessedBooks();
            }
        } catch (err) {
            uploadStatus.textContent = 'Upload failed. Please try again.';
            progressFill.style.background = 'var(--accent-red)';
        }
    }

    function renderChapterList(nodes) {
        switchSidebarMode('RESEARCH');
        if (!intelFeed) return;
        intelFeed.innerHTML = '';
        if (nodes.length === 0) { intelFeed.innerHTML = '<p class="text-dim text-sm" style="padding: 1rem;">No topics detected.</p>'; return; }
        nodes.forEach(n => {
            const div = document.createElement('div');
            div.className = 'discovery-node unlocked';
            div.draggable = true;
            div.dataset.id = n.id;
            div.style.animation = 'slideUp 0.3s ease forwards';
            div.innerHTML = `<span class="node-label">${n.name}</span><span class="node-status">${n.chapter} | Drag to build</span>`;
            div.ondragstart = (e) => e.dataTransfer.setData('node_id', n.id);
            intelFeed.appendChild(div);
        });
    }

    let currentSidebarMode = 'NONE';
    function switchSidebarMode(mode) {
        currentSidebarMode = mode;
        if (mode === 'RESEARCH') { sidebarLabel.textContent = 'RESEARCH EXTRACTION'; btnResetLab.style.display = 'inline-block'; }
        else if (mode === 'MASTERY') { sidebarLabel.textContent = 'KNOWLEDGE MASTERY'; btnResetLab.style.display = 'none'; }
    }

    btnResetLab.onclick = async () => {
        try {
            const res = await fetch('/api/reset_lab', { method: 'POST' });
            const data = await res.json();
            document.getElementById('upload-panel').style.display = 'block';
            document.getElementById('builder-container').style.display = 'none';
            document.getElementById('path-builder-zone').innerHTML = '<p class="builder-empty-text">Drop topics here to synthesize your path...</p>';
            intelFeed.innerHTML = '';
            sidebarLabel.textContent = 'SELECT RESEARCH PATH';
            btnResetLab.style.display = 'none';
            addCompanionMessage(data.message || "Lab reset.", "ai");
        } catch (e) { console.error('Reset error:', e); }
    };

    async function loadProcessedBooks() {
        try {
            const res = await fetch('/api/processed_books');
            const data = await res.json();
            const list = document.getElementById('processed-books-list');
            const section = document.getElementById('processed-books-section');
            if (data.books && data.books.length > 0) {
                section.style.display = 'block'; list.innerHTML = '';
                data.books.forEach(b => {
                    const card = document.createElement('div');
                    card.className = 'processed-book-card';
                    
                    const info = document.createElement('div');
                    info.className = 'book-card-info';
                    
                    const title = document.createElement('span');
                    title.className = 'book-card-title';
                    title.textContent = b.title;
                    title.title = b.title;
                    
                    const meta = document.createElement('span');
                    meta.className = 'book-card-meta';
                    meta.innerHTML = `📚 ${b.chapter_count} chapters`;
                    
                    info.appendChild(title);
                    info.appendChild(meta);
                    
                    const actions = document.createElement('div');
                    actions.className = 'book-card-actions';
                    
                    const btnLoad = document.createElement('button');
                    btnLoad.className = 'btn-book-load';
                    btnLoad.textContent = 'Load';
                    btnLoad.onclick = async () => { 
                        btnLoad.textContent = '⏱️ ...';
                        const cres = await fetch(`/api/processed_books/${b.id}`); 
                        const cdata = await cres.json(); 
                        if (cdata.nodes) { 
                            renderChapterList(cdata.nodes); 
                            document.getElementById('upload-panel').style.display = 'none'; 
                            document.getElementById('builder-container').style.display = 'flex'; 
                        } 
                        btnLoad.textContent = 'Load';
                    };
                    
                    const btnDel = document.createElement('button');
                    btnDel.className = 'btn-book-delete';
                    btnDel.innerHTML = '<i class="fa-solid fa-trash-can"></i>';
                    btnDel.title = 'Delete processed data';
                    btnDel.onclick = async () => { 
                        if (confirm(`Are you sure you want to delete the processed data for "${b.title}"?`)) {
                            await fetch(`/api/processed_books/${b.id}`, { method: 'DELETE' }); 
                            loadProcessedBooks(); 
                        }
                    };
                    
                    actions.appendChild(btnLoad);
                    actions.appendChild(btnDel);
                    
                    card.appendChild(info);
                    card.appendChild(actions);
                    list.appendChild(card);
                });
            } else { section.style.display = 'none'; }
        } catch (e) { console.error('Load books error:', e); }
    }

    async function checkLLMStatus() {
        try {
            const res = await fetch('/api/llm_status'); const data = await res.json();
            const dot = document.getElementById('llm-dot'); const text = document.getElementById('llm-status-text');
            if (data.available) { dot.classList.add('online'); text.textContent = `${data.model} — Ready`; }
            else { dot.classList.add('offline'); text.textContent = `${data.model} — Not downloaded`; }
        } catch { document.getElementById('llm-status-text').textContent = 'AI engine offline'; }
    }

    // ═══════════════════════════════════════
    // LOGIN
    // ═══════════════════════════════════════
    async function loadExplorers() {
        try {
            const res = await fetch('/api/students'); const students = await res.json();
            const list = document.getElementById('student-list'); list.innerHTML = '';
            students.forEach(s => {
                const div = document.createElement('div'); div.className = 'discovery-node'; div.style.cssText = 'cursor:pointer;display:flex;justify-content:space-between;align-items:center;';
                const infoDiv = document.createElement('div'); infoDiv.innerHTML = `<span class="node-label">${s.name}</span><span class="node-status">PREVIOUS EXPLORER | ${s.total_score} EXP</span>`;
                infoDiv.style.flex = "1"; infoDiv.onclick = () => login(s.student_id, s.name);
                const delBtn = document.createElement('button'); delBtn.className = 'btn-icon'; delBtn.innerHTML = '🗑️'; delBtn.style.cssText = 'color:var(--accent-red);background:transparent;border:1px solid currentColor;border-radius:4px;padding:0.2rem 0.5rem;margin-left:1rem;cursor:pointer;';
                delBtn.onclick = (e) => { e.stopPropagation(); if (confirm(`Delete ${s.name}?`)) deleteExplorer(s.student_id); };
                div.appendChild(infoDiv); div.appendChild(delBtn); list.appendChild(div);
            });
        } catch (e) { console.error('Load explorers error:', e); }
    }

    async function deleteExplorer(sid) {
        try { await fetch(`/api/students/${sid}`, { method: 'DELETE' }); if (currentExplorer && currentExplorer.student_id === sid) document.getElementById('btn-logout').click(); else loadExplorers(); } catch (e) { console.error(e); }
    }

    async function login(id, name) {
        if (!name && !id) return;
        try {
            const res = await fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ student_id: id, name: name }) });
            const data = await res.json();
            if (data.status === 'success') { currentExplorer = data; enterLab(); }
        } catch (e) { console.error('Login error:', e); }
    }

    document.getElementById('btn-login').addEventListener('click', () => { const name = document.getElementById('student-name').value.trim(); if (name) login(null, name); });
    document.getElementById('student-name').addEventListener('keypress', (e) => { if (e.key === 'Enter') { const name = document.getElementById('student-name').value.trim(); if (name) login(null, name); } });

    // ═══════════════════════════════════════
    // ENTER LAB
    // ═══════════════════════════════════════
    function enterLab() {
        loginScreen.style.display = 'none'; mainWorkspace.style.display = 'grid';
        document.getElementById('display-name').textContent = currentExplorer.name;
        startObserver(); startCompanionSenses();
        showWorkspace('plan');
        intelFeed.innerHTML = ''; sidebarLabel.textContent = 'SELECT RESEARCH PATH'; btnResetLab.style.display = 'none';
        document.getElementById('upload-panel').style.display = 'block';
        document.getElementById('builder-container').style.display = 'none';
        document.getElementById('path-builder-zone').innerHTML = '<p class="builder-empty-text">Drop topics here to synthesize your path...</p>';
        loadProcessedBooks();
        // Setup Builder Dropzone
        const builderZone = document.getElementById('path-builder-zone');
        builderZone.ondragover = (e) => { e.preventDefault(); builderZone.classList.add('dragover'); };
        builderZone.ondragleave = () => builderZone.classList.remove('dragover');
        builderZone.ondrop = (e) => {
            e.preventDefault(); builderZone.classList.remove('dragover');
            const nodeId = e.dataTransfer.getData('node_id'); if (!nodeId) return;
            const nodeEl = Array.from(intelFeed.children).find(el => el.dataset.id === nodeId);
            if (nodeEl) {
                const emptyText = document.querySelector('.builder-empty-text'); if (emptyText) emptyText.style.display = 'none';
                nodeEl.draggable = false;
                nodeEl.onclick = () => { intelFeed.appendChild(nodeEl); nodeEl.draggable = true; checkBuilder(); };
                builderZone.appendChild(nodeEl); checkBuilder();
            }
        };
    }

    function checkBuilder() {
        const nodes = document.getElementById('path-builder-zone').querySelectorAll('.discovery-node');
        const btn = document.getElementById('btn-generate-path');
        if (nodes.length > 0) { btn.style.display = 'inline-block'; } else { btn.style.display = 'none'; const et = document.querySelector('.builder-empty-text'); if (et) et.style.display = 'block'; }
    }

    // ═══════════════════════════════════════
    // V2: GENERATE PATH → DISCOVERY DIALOGUE
    // ═══════════════════════════════════════
    document.getElementById('btn-generate-path').addEventListener('click', async () => {
        const nodes = Array.from(document.getElementById('path-builder-zone').querySelectorAll('.discovery-node'));
        const extractedIds = []; nodes.forEach(el => { if (el.dataset.id) extractedIds.push(el.dataset.id); });
        if (extractedIds.length === 0) return;
        v2NodeIds = extractedIds;
        startDiscoveryPhase(extractedIds);
    });

    // ═══════════════════════════════════════
    // V2 PHASE 1: DISCOVERY DIALOGUE
    // ═══════════════════════════════════════
    async function startDiscoveryPhase(nodeIds) {
        const overlay = document.getElementById('discovery-overlay');
        const scroller = document.getElementById('discovery-chat-scroller');
        const input = document.getElementById('discovery-input');
        const btnSend = document.getElementById('btn-send-discovery');
        const btnFinalize = document.getElementById('btn-finalize-discovery');
        const typingEl = document.getElementById('discovery-typing');
        const progressBox = document.getElementById('discovery-progress-box');

        overlay.style.display = 'flex'; scroller.innerHTML = ''; btnFinalize.style.display = 'none'; progressBox.style.display = 'none';
        v2DiscoveryHistory = []; v2Profile = {};
        updatePhaseIndicator(1);

        // Mouse parallax effect
        const aura = document.getElementById('discovery-aura');
        const card = document.getElementById('discovery-card');
        overlay.onmousemove = (e) => {
            aura.style.left = `${e.clientX}px`; aura.style.top = `${e.clientY}px`;
            const rect = card.getBoundingClientRect();
            card.style.setProperty('--rx', `${-(e.clientY - rect.top - rect.height/2) / 25}deg`);
            card.style.setProperty('--ry', `${(e.clientX - rect.left - rect.width/2) / 25}deg`);
        };

        // Show typing indicator then fetch first message
        typingEl.style.display = 'flex';
        try {
            const res = await fetch('/api/discovery/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nodes: nodeIds }) });
            const data = await res.json();
            typingEl.style.display = 'none';
            addDiscoveryMsg(data.message, 'ai'); v2DiscoveryHistory.push(data.message); v2Profile = data.profile || {};
        } catch (e) {
            typingEl.style.display = 'none';
            addDiscoveryMsg("🔬 I see you've selected some interesting topics. What sparked your interest?", 'ai');
        }

        // Handle send
        const sendHandler = async () => {
            const val = input.value.trim(); if (!val) return;
            addDiscoveryMsg(val, 'user'); input.value = ''; v2DiscoveryHistory.push(val);
            typingEl.style.display = 'flex'; btnSend.disabled = true;

            try {
                const res = await fetch('/api/discovery/respond', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ answer: val }) });
                const data = await res.json();
                typingEl.style.display = 'none'; btnSend.disabled = false;
                addDiscoveryMsg(data.message, 'ai'); v2DiscoveryHistory.push(data.message); v2Profile = data.profile || v2Profile;

                if (data.ready || data.phase === 'discovery_complete') {
                    // Discovery complete - show build button
                    input.disabled = true; btnSend.disabled = true;
                    setTimeout(() => { btnFinalize.style.display = 'inline-block'; }, 800);
                }
            } catch (e) {
                typingEl.style.display = 'none'; btnSend.disabled = false;
                addDiscoveryMsg("I got enough info. Let's start your journey!", 'ai');
                setTimeout(() => { btnFinalize.style.display = 'inline-block'; }, 500);
            }
        };
        btnSend.onclick = sendHandler;
        input.onkeypress = (e) => { if (e.key === 'Enter') sendHandler(); };

        // Finalize: Build path then move to Phase 2
        btnFinalize.onclick = async () => {
            btnFinalize.style.display = 'none'; progressBox.style.display = 'block';
            document.getElementById('discovery-phase-title').textContent = 'BUILDING YOUR PATH...';
            const logEl = document.getElementById('discovery-log-stream');
            const logLabels = ["🚀 INITIALIZING...", "📚 INDEXING CHUNKS...", "🧠 RAG CONTEXT...", "🧬 SYNTHESIZING...", "🔬 GENERATING LABS...", "💾 BUILDING PATH...", "✨ FINALIZING..."];
            let logIdx = 0;
            const logIv = setInterval(() => { logIdx = (logIdx + 1) % logLabels.length; logEl.textContent = logLabels[logIdx]; }, 1200);

            try {
                const alignCtx = v2DiscoveryHistory.filter((_, i) => i % 2 === 1); // User messages only
                await fetch('/api/build_path', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nodes: nodeIds, alignment_context: alignCtx }) });
                clearInterval(logIv); logEl.textContent = "✅ PATH BUILT";
                document.getElementById('discovery-progress-fill').style.width = '100%';
            } catch (e) { clearInterval(logIv); logEl.textContent = "Built with defaults."; }

            // Close overlay and start Phase 2
            setTimeout(() => {
                overlay.style.display = 'none'; overlay.onmousemove = null;
                addCompanionMessage("✨ Your personalized learning path is ready! Starting knowledge probe...", 'ai');
                loadDiscoveryGraph();
                startProbePhase();
            }, 1500);
        };
    }

    function addDiscoveryMsg(text, sender) {
        const scroller = document.getElementById('discovery-chat-scroller');
        const div = document.createElement('div');
        div.className = `chat-bubble bubble-${sender}`;
        div.textContent = text; scroller.appendChild(div); scroller.scrollTop = scroller.scrollHeight;
    }

    function updatePhaseIndicator(activePhase) {
        document.querySelectorAll('.phase-dot').forEach(dot => {
            const p = parseInt(dot.dataset.phase);
            dot.classList.remove('phase-active', 'phase-done');
            if (p === activePhase) dot.classList.add('phase-active');
            else if (p < activePhase) dot.classList.add('phase-done');
        });
        document.querySelectorAll('.phase-line').forEach((line, i) => {
            line.classList.toggle('phase-line-done', i < activePhase - 1);
        });
    }

    // ═══════════════════════════════════════
    // V2 PHASE 2: KNOWLEDGE PROBE
    // ═══════════════════════════════════════
    async function startProbePhase() {
        showWorkspace('eval'); // Reuse eval workspace for probe
        updatePhaseIndicator(2);
        document.getElementById('eval-report').style.display = 'none';
        document.getElementById('eval-feedback').style.display = 'none';
        const badge = document.querySelector('.eval-badge');
        if (badge) badge.textContent = '🔬 KNOWLEDGE PROBE';

        try {
            const res = await fetch('/api/probe/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nodes: v2NodeIds, profile: v2Profile }) });
            const data = await res.json();
            v2ProbeQuestions = data.questions || [];
            v2ProbeIndex = 0;
            if (v2ProbeQuestions.length > 0) showProbeQuestion(0);
            else { addCompanionMessage("Probe complete — moving to activities!", 'ai'); startActivityPhase(); }
        } catch (e) { console.error('Probe error:', e); startActivityPhase(); }
    }

    function showProbeQuestion(idx) {
        const q = v2ProbeQuestions[idx]; if (!q) { finishProbePhase(); return; }
        document.getElementById('eval-progress').textContent = `Question ${idx + 1} of ${v2ProbeQuestions.length}`;
        document.getElementById('eval-progress-fill').style.width = `${((idx + 1) / v2ProbeQuestions.length) * 100}%`;
        document.getElementById('eval-bloom-level').textContent = q.bloom_level || 'UNDERSTAND';
        document.getElementById('eval-question-text').textContent = q.text || '';
        document.getElementById('eval-feedback').style.display = 'none';
        document.getElementById('eval-question-area').style.display = 'block';

        if (q.type === 'MCQ' && q.options) {
            document.getElementById('eval-mcq-options').style.display = 'grid';
            document.getElementById('eval-freetext-area').style.display = 'none';
            document.querySelectorAll('.eval-opt').forEach(btn => {
                const letter = btn.dataset.option;
                btn.querySelector('.option-text').textContent = q.options[letter] || '';
                btn.className = 'option-btn eval-opt'; btn.disabled = false;
                btn.onclick = () => submitProbeAnswer(q, letter);
            });
        } else {
            document.getElementById('eval-mcq-options').style.display = 'none';
            document.getElementById('eval-freetext-area').style.display = 'block';
            document.getElementById('eval-freetext-input').value = '';
            document.getElementById('btn-submit-eval-text').onclick = () => {
                const ans = document.getElementById('eval-freetext-input').value.trim();
                if (ans) submitProbeAnswer(q, ans);
            };
        }
    }

    async function submitProbeAnswer(question, answer) {
        // Disable inputs
        document.querySelectorAll('.eval-opt').forEach(b => { b.disabled = true; b.classList.add('disabled'); });
        try {
            const res = await fetch('/api/probe/evaluate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question, answer, nodes: v2NodeIds }) });
            const data = await res.json();
            const ev = data.evaluation || {};
            // Show feedback
            document.getElementById('eval-question-area').style.display = 'none';
            document.getElementById('eval-feedback').style.display = 'block';
            document.getElementById('eval-score-value').textContent = ev.score || 50;
            document.getElementById('eval-feedback-text').textContent = ev.feedback || 'Evaluated.';
            const gapsEl = document.getElementById('eval-gaps'); gapsEl.innerHTML = '';
            (ev.key_gaps || []).forEach(g => { const tag = document.createElement('span'); tag.className = 'eval-gap-tag'; tag.textContent = g; gapsEl.appendChild(tag); });
        } catch (e) {
            document.getElementById('eval-feedback').style.display = 'block';
            document.getElementById('eval-score-value').textContent = '50';
            document.getElementById('eval-feedback-text').textContent = 'Evaluated with defaults.';
        }
        document.getElementById('btn-eval-next').onclick = () => { v2ProbeIndex++; if (v2ProbeIndex < v2ProbeQuestions.length) showProbeQuestion(v2ProbeIndex); else finishProbePhase(); };
    }

    function finishProbePhase() {
        addCompanionMessage("📊 Probe complete! I've calibrated your baseline. Now let's do something fun!", 'ai');
        startActivityPhase();
    }

    // ═══════════════════════════════════════
    // V2 PHASE 3: ACTIVITY
    // ═══════════════════════════════════════
    async function startActivityPhase() {
        showWorkspace('activity'); updatePhaseIndicator(3);
        try {
            const res = await fetch('/api/activity/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nodes: v2NodeIds, profile: v2Profile }) });
            const data = await res.json();
            v2CurrentActivity = data.activity || {};
            renderActivity(data.activity, data.activity_type);
        } catch (e) { console.error('Activity gen error:', e); addCompanionMessage("Activity generation had an issue. Moving to session.", 'ai'); startLegacySession(); }
    }

    function renderActivity(activity, type) {
        const info = activity.type_info || {};
        document.getElementById('activity-icon').textContent = info.icon || '🔍';
        document.getElementById('activity-type-label').textContent = type || 'ACTIVITY';
        document.getElementById('activity-title').textContent = activity.title || 'Challenge';
        document.getElementById('activity-story').textContent = activity.story || '';
        document.getElementById('activity-feedback').style.display = 'none';
        document.getElementById('activity-hint').style.display = 'none';
        if (activity.hint) { document.getElementById('activity-hint').textContent = '💡 ' + activity.hint; }

        const content = document.getElementById('activity-content');
        content.innerHTML = '';

        if (type === 'MYSTERY') renderMystery(content, activity);
        else if (type === 'PUZZLE' || type === 'TIMELINE_SORT') renderOrdering(content, activity);
        else if (type === 'PATTERN_MATCH') renderPattern(content, activity);
        else if (type === 'CAUSE_EFFECT') renderMatching(content, activity);
        else if (type === 'ELIMINATION_GRID') renderElimination(content, activity);
        else if (type === 'EXPERIMENT') renderExperiment(content, activity);
        else if (type === 'CIRCUIT_LAB') { showWorkspace('sim'); showSimulation({ simulation: activity }); return; }
        else renderMystery(content, activity); // Default fallback

        document.getElementById('btn-show-hint').onclick = () => { const h = document.getElementById('activity-hint'); h.style.display = h.style.display === 'none' ? 'block' : 'none'; };
    }

    function renderMystery(container, act) {
        const grid = document.createElement('div'); grid.className = 'clue-grid';
        const clues = act.clues || [];
        clues.forEach(c => {
            const card = document.createElement('div'); card.className = 'clue-card'; card.dataset.id = c.id;
            card.innerHTML = `<span class="clue-icon">${c.icon || '🔎'}</span><span class="clue-text">${c.text}</span>`;
            card.onclick = () => card.classList.toggle('clue-selected');
            grid.appendChild(card);
        });
        container.appendChild(grid);
        document.getElementById('btn-submit-activity').onclick = () => {
            const selected = Array.from(container.querySelectorAll('.clue-selected')).map(el => el.dataset.id);
            submitActivity({ selected });
        };
    }

    function renderOrdering(container, act) {
        const list = document.createElement('div'); list.className = 'order-list'; list.id = 'order-list';
        const items = act.pieces || act.steps || [];
        items.forEach((item, i) => {
            const div = document.createElement('div'); div.className = 'order-item'; div.dataset.id = item.id; div.draggable = true;
            div.innerHTML = `<span class="order-number">${i + 1}</span><span>${item.text}</span>`;
            div.ondragstart = (e) => { e.dataTransfer.setData('text/plain', item.id); div.classList.add('dragging'); };
            div.ondragend = () => div.classList.remove('dragging');
            div.ondragover = (e) => { e.preventDefault(); const dragging = list.querySelector('.dragging'); if (dragging && dragging !== div) list.insertBefore(dragging, div); };
            list.appendChild(div);
        });
        container.appendChild(list);
        document.getElementById('btn-submit-activity').onclick = () => {
            const order = Array.from(list.querySelectorAll('.order-item')).map(el => el.dataset.id);
            submitActivity({ order });
            // Update numbers
            list.querySelectorAll('.order-number').forEach((n, i) => n.textContent = i + 1);
        };
    }

    function renderPattern(container, act) {
        if (act.sequence) {
            const seqDiv = document.createElement('div'); seqDiv.className = 'sequence-display';
            act.sequence.forEach((s, i) => {
                if (i > 0) { const arrow = document.createElement('span'); arrow.className = 'sequence-arrow'; arrow.textContent = '→'; seqDiv.appendChild(arrow); }
                const item = document.createElement('span'); item.className = s === '?' ? 'sequence-unknown' : 'sequence-item'; item.textContent = s; seqDiv.appendChild(item);
            });
            container.appendChild(seqDiv);
        }
        const grid = document.createElement('div'); grid.className = 'selection-grid';
        (act.options || []).forEach(o => {
            const card = document.createElement('div'); card.className = 'selection-card'; card.dataset.id = o.id; card.textContent = o.text;
            card.onclick = () => { grid.querySelectorAll('.selection-card').forEach(c => c.classList.remove('selected')); card.classList.add('selected'); };
            grid.appendChild(card);
        });
        container.appendChild(grid);
        document.getElementById('btn-submit-activity').onclick = () => {
            const sel = container.querySelector('.selection-card.selected');
            submitActivity({ selected: sel ? [sel.dataset.id] : [] });
        };
    }

    function renderMatching(container, act) {
        const mc = document.createElement('div'); mc.className = 'matching-container';
        const causeCol = document.createElement('div'); causeCol.className = 'matching-column';
        causeCol.innerHTML = '<div class="matching-column-label">CAUSES</div>';
        const arrowCol = document.createElement('div'); arrowCol.className = 'matching-arrows';
        const effectCol = document.createElement('div'); effectCol.className = 'matching-column';
        effectCol.innerHTML = '<div class="matching-column-label">EFFECTS</div>';
        const pairs = act.pairs || []; let activeCause = null; const mapping = {};
        pairs.forEach(p => {
            const causeItem = document.createElement('div'); causeItem.className = 'match-item'; causeItem.dataset.id = p.cause_id; causeItem.textContent = p.cause;
            causeItem.onclick = () => { causeCol.querySelectorAll('.match-item').forEach(i => i.classList.remove('match-active')); causeItem.classList.add('match-active'); activeCause = p.cause_id; };
            causeCol.appendChild(causeItem);
            const effectItem = document.createElement('div'); effectItem.className = 'match-item'; effectItem.dataset.id = p.effect_id; effectItem.textContent = p.effect;
            effectItem.onclick = () => {
                if (activeCause) { mapping[activeCause] = p.effect_id; causeCol.querySelector(`[data-id="${activeCause}"]`).classList.replace('match-active', 'match-paired'); effectItem.classList.add('match-paired'); activeCause = null; }
            };
            effectCol.appendChild(effectItem);
            arrowCol.innerHTML += '<span>→</span>';
        });
        mc.appendChild(causeCol); mc.appendChild(arrowCol); mc.appendChild(effectCol); container.appendChild(mc);
        document.getElementById('btn-submit-activity').onclick = () => submitActivity({ mapping });
    }

    function renderElimination(container, act) {
        const grid = document.createElement('div'); grid.className = 'elimination-grid';
        (act.suspects || []).forEach(s => {
            const card = document.createElement('div'); card.className = 'suspect-card'; card.dataset.id = s.id;
            card.innerHTML = `<div class="suspect-label">${s.label}</div><div class="suspect-desc">${s.description}</div>`;
            card.onclick = () => {
                if (card.classList.contains('eliminated')) return;
                grid.querySelectorAll('.suspect-card').forEach(c => c.classList.remove('suspect-selected'));
                card.classList.add('suspect-selected');
            };
            card.ondblclick = () => card.classList.toggle('eliminated');
            grid.appendChild(card);
        });
        container.appendChild(grid);
        if (act.clues) {
            const box = document.createElement('div'); box.className = 'clues-box'; box.innerHTML = '<h4>CLUES</h4>';
            const ul = document.createElement('ul'); act.clues.forEach(c => { const li = document.createElement('li'); li.textContent = c; ul.appendChild(li); });
            box.appendChild(ul); container.appendChild(box);
        }
        document.getElementById('btn-submit-activity').onclick = () => {
            const sel = container.querySelector('.suspect-selected');
            submitActivity({ selected: sel ? [sel.dataset.id] : [] });
        };
    }

    function renderExperiment(container, act) {
        const params = document.createElement('div'); params.className = 'experiment-params';
        const sliders = {}; const resultDiv = document.createElement('div'); resultDiv.className = 'experiment-result';
        resultDiv.innerHTML = `<div class="experiment-result-value" id="exp-result">0</div><div class="experiment-result-label">${act.result_label || 'Result'} (${act.result_unit || ''})</div>`;
        (act.parameters || []).forEach(p => {
            const group = document.createElement('div'); group.className = 'param-slider-group';
            group.innerHTML = `<div class="param-label"><span>${p.label} (${p.unit})</span><span id="val-${p.id}">${p.default}</span></div>`;
            const slider = document.createElement('input'); slider.type = 'range'; slider.className = 'param-slider';
            slider.min = p.min; slider.max = p.max; slider.step = p.step; slider.value = p.default;
            slider.oninput = () => { document.getElementById(`val-${p.id}`).textContent = slider.value; sliders[p.id] = parseFloat(slider.value); updateExpResult(); };
            sliders[p.id] = p.default; group.appendChild(slider); params.appendChild(group);
        });
        const updateExpResult = () => {
            try { const formula = act.result_formula || '0'; let expr = formula; for (const [k, v] of Object.entries(sliders)) expr = expr.replace(new RegExp(k, 'g'), v);
                document.getElementById('exp-result').textContent = eval(expr).toFixed(2); } catch { document.getElementById('exp-result').textContent = '?'; }
        };
        container.appendChild(params); container.appendChild(resultDiv); updateExpResult();
        document.getElementById('btn-submit-activity').onclick = () => submitActivity({ result: parseFloat(document.getElementById('exp-result').textContent) || 0 });
    }

    async function submitActivity(submission) {
        document.getElementById('btn-submit-activity').disabled = true;
        try {
            const res = await fetch('/api/activity/submit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ submission, nodes: v2NodeIds }) });
            const data = await res.json();
            document.getElementById('activity-feedback').style.display = 'block';
            document.getElementById('activity-feedback-icon').textContent = data.correct ? '🎉' : '🔄';
            document.getElementById('activity-feedback-text').textContent = data.feedback || '';
            document.getElementById('activity-feedback-score').textContent = `Score: ${data.score}/100`;
            addCompanionMessage(data.correct ? "We nailed it! 🎉" : "Not quite — let's review and try again next time.", 'ai');
        } catch (e) { console.error('Activity submit error:', e); }
        document.getElementById('btn-activity-next').onclick = () => { document.getElementById('btn-submit-activity').disabled = false; startEvaluationPhase(); };
    }

    // ═══════════════════════════════════════
    // V2 PHASE 5: EVALUATION
    // ═══════════════════════════════════════
    async function startEvaluationPhase() {
        showWorkspace('eval'); updatePhaseIndicator(5);
        document.getElementById('eval-report').style.display = 'none';
        document.getElementById('eval-feedback').style.display = 'none';
        const badge = document.querySelector('.eval-badge'); if (badge) badge.textContent = '📊 MASTERY EVALUATION';
        try {
            const res = await fetch('/api/evaluate/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ nodes: v2NodeIds, profile: v2Profile }) });
            const data = await res.json();
            v2EvalQuestions = data.questions || []; v2EvalIndex = 0; v2EvalResults = [];
            if (v2EvalQuestions.length > 0) showEvalQuestion(0);
            else finishEvaluation({});
        } catch (e) { console.error('Eval gen error:', e); finishEvaluation({}); }
    }

    function showEvalQuestion(idx) {
        const q = v2EvalQuestions[idx]; if (!q) { return; }
        document.getElementById('eval-progress').textContent = `Question ${idx + 1} of ${v2EvalQuestions.length}`;
        document.getElementById('eval-progress-fill').style.width = `${((idx + 1) / v2EvalQuestions.length) * 100}%`;
        document.getElementById('eval-bloom-level').textContent = q.bloom_level || 'EVALUATE';
        document.getElementById('eval-question-text').textContent = q.text || '';
        document.getElementById('eval-feedback').style.display = 'none';
        document.getElementById('eval-question-area').style.display = 'block';
        if (q.type === 'MCQ' && q.options) {
            document.getElementById('eval-mcq-options').style.display = 'grid';
            document.getElementById('eval-freetext-area').style.display = 'none';
            document.querySelectorAll('.eval-opt').forEach(btn => {
                const l = btn.dataset.option; btn.querySelector('.option-text').textContent = q.options[l] || '';
                btn.className = 'option-btn eval-opt'; btn.disabled = false;
                btn.onclick = () => submitEvalAnswer(q, l);
            });
        } else {
            document.getElementById('eval-mcq-options').style.display = 'none';
            document.getElementById('eval-freetext-area').style.display = 'block';
            document.getElementById('eval-freetext-input').value = '';
            document.getElementById('btn-submit-eval-text').onclick = () => { const a = document.getElementById('eval-freetext-input').value.trim(); if (a) submitEvalAnswer(q, a); };
        }
    }

    async function submitEvalAnswer(question, answer) {
        document.querySelectorAll('.eval-opt').forEach(b => { b.disabled = true; b.classList.add('disabled'); });
        try {
            const res = await fetch('/api/evaluate/submit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question, answer }) });
            const data = await res.json(); const ev = data.evaluation || {};
            v2EvalResults.push(ev);
            document.getElementById('eval-question-area').style.display = 'none';
            document.getElementById('eval-feedback').style.display = 'block';
            document.getElementById('eval-score-value').textContent = ev.score || 50;
            document.getElementById('eval-feedback-text').textContent = ev.feedback || '';
            const gapsEl = document.getElementById('eval-gaps'); gapsEl.innerHTML = '';
            (ev.key_gaps || []).forEach(g => { const t = document.createElement('span'); t.className = 'eval-gap-tag'; t.textContent = g; gapsEl.appendChild(t); });
            if (data.is_complete && data.report) { document.getElementById('btn-eval-next').textContent = 'VIEW REPORT →'; document.getElementById('btn-eval-next').onclick = () => showEvalReport(data.report, data.mastery_deltas); }
            else { document.getElementById('btn-eval-next').textContent = 'NEXT QUESTION →'; document.getElementById('btn-eval-next').onclick = () => { v2EvalIndex++; showEvalQuestion(v2EvalIndex); }; }
        } catch (e) { console.error('Eval submit error:', e); }
    }

    function showEvalReport(report, deltas) {
        document.getElementById('eval-question-area').style.display = 'none';
        document.getElementById('eval-feedback').style.display = 'none';
        document.getElementById('eval-report').style.display = 'block';
        document.getElementById('eval-report-text').textContent = report.text || 'Session complete!';
        const d = deltas || {};
        setTimeout(() => {
            ['theory','applied','experimental','synthesis'].forEach(dim => {
                const val = d[dim] || 0; const pct = Math.min(100, Math.max(0, 50 + val * 3));
                document.getElementById(`mastery-bar-${dim}`).style.width = `${pct}%`;
                document.getElementById(`mastery-val-${dim}`).textContent = `${val >= 0 ? '+' : ''}${val}`;
            });
        }, 300);
        const recsEl = document.getElementById('eval-recommendations'); recsEl.innerHTML = '';
        (report.recommendations || []).forEach(r => { const div = document.createElement('div'); div.className = 'eval-rec-item'; div.textContent = r; recsEl.appendChild(div); });
        document.getElementById('btn-eval-finish').onclick = () => { addCompanionMessage("🎓 Great session! Your mastery profile has been updated.", 'ai'); showSessionComplete(); };
    }

    function finishEvaluation(report) { showSessionComplete(); }

    // ═══════════════════════════════════════
    // LEGACY SESSION + MCQ + SIMULATION (preserved)
    // ═══════════════════════════════════════
    document.getElementById('btn-start-session').addEventListener('click', startLegacySession);

    async function startLegacySession() {
        try {
            sessionCorrect = 0; sessionTotal = 0; sessionScoreGain = 0;
            const btn = document.getElementById('btn-start-session'); btn.textContent = 'LOADING...'; btn.disabled = true;
            const res = await fetch('/api/start_session', { method: 'POST' }); const plan = await res.json();
            if (plan.error) { addCompanionMessage(`Error: ${plan.error}`, 'ai'); btn.textContent = 'BEGIN SESSION'; btn.disabled = false; return; }
            if (!plan.length) { addCompanionMessage("No concepts. Upload a textbook first!", 'ai'); btn.textContent = 'BEGIN SESSION'; btn.disabled = false; return; }
            document.getElementById('session-progress').style.display = 'block';
            addCompanionMessage(`Starting session with ${plan.length} concepts! 🚀`, 'ai'); loadNextStep();
        } catch (e) { console.error(e); document.getElementById('btn-start-session').textContent = 'BEGIN SESSION'; document.getElementById('btn-start-session').disabled = false; }
    }

    async function loadNextStep() {
        try {
            const res = await fetch('/api/next_step'); const data = await res.json();
            if (data.status === 'complete') { showSessionComplete(); return; }
            const idx = data.index || 0; const total = data.total || 1;
            document.getElementById('progress-label').textContent = `Step ${idx+1} of ${total}`;
            document.getElementById('progress-score').textContent = `+${sessionScoreGain}`;
            document.getElementById('session-progress-fill').style.width = `${((idx+1)/total)*100}%`;
            activeNodeId = data.step.node_id;
            document.getElementById('workspace-title').textContent = data.step.name || data.step.node_id;
            document.getElementById('workspace-subtitle').textContent = data.step.type || 'PRACTICE';
            if (data.question) showMCQ(data); else if (data.simulation) showSimulation(data); else loadNextStep();
        } catch (e) { console.error(e); }
    }

    function showMCQ(data) {
        showWorkspace('mcq'); currentQuestion = data.question;
        const cb = document.getElementById('concept-brief');
        if (data.concept && data.concept.definition) { cb.style.display = 'block'; document.getElementById('concept-definition').textContent = data.concept.definition; document.getElementById('concept-formula').textContent = data.concept.formula ? `Formula: ${data.concept.formula}` : ''; }
        else cb.style.display = 'none';
        document.getElementById('q-difficulty').textContent = currentQuestion.difficulty || 'L1';
        document.getElementById('q-node-name').textContent = data.step.name || '';
        document.getElementById('q-text').textContent = currentQuestion.question_text;
        document.querySelectorAll('#q-options .option-btn').forEach(btn => {
            const l = btn.dataset.option; btn.querySelector('.option-text').textContent = currentQuestion.options[l] || '';
            btn.className = 'option-btn'; btn.disabled = false; btn.onclick = () => selectAnswer(l);
        });
        document.getElementById('feedback-panel').style.display = 'none';
    }

    async function selectAnswer(letter) {
        document.querySelectorAll('#q-options .option-btn').forEach(b => { b.disabled = true; b.classList.add('disabled'); });
        document.querySelector(`#q-options .option-btn[data-option="${letter}"]`).classList.add('selected');
        try {
            const res = await fetch('/api/submit_answer', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ node_id: currentQuestion.node_id, selected_option: letter, correct_option: currentQuestion.correct_option, difficulty: currentQuestion.difficulty, specific_mistake: currentQuestion.mistakes?.[letter] || 'concept_confusion' }) });
            const result = await res.json();
            sessionTotal++; if (result.correct) sessionCorrect++; sessionScoreGain += (result.score_change || 0);
            document.querySelector(`#q-options .option-btn[data-option="${currentQuestion.correct_option}"]`).classList.add('correct');
            if (letter !== currentQuestion.correct_option) document.querySelector(`#q-options .option-btn[data-option="${letter}"]`).classList.add('incorrect');
            document.getElementById('feedback-panel').style.display = 'block';
            document.getElementById('feedback-icon').textContent = result.correct ? '✅' : '❌';
            document.getElementById('feedback-text').textContent = result.correct ? `Correct! +${result.score_change || 4} EXP` : `Incorrect. ${result.score_change || -1} EXP`;
            document.getElementById('feedback-explanation').textContent = currentQuestion.answer_explanation || result.feedback || '';
            document.getElementById('display-score').textContent = sessionScoreGain;
            addCompanionMessage(result.correct ? "Nice! 💡" : (result.feedback || "Tricky one..."), 'ai');
            loadDiscoveryGraph();
        } catch (e) { console.error(e); }
    }
    document.getElementById('btn-next-step').addEventListener('click', loadNextStep);

    // SIMULATION
    let currentSimTask = null;
    function showSimulation(data) {
        showWorkspace('sim'); currentSimTask = data.simulation; const sim = currentSimTask;
        document.getElementById('sim-target').textContent = `${sim.target_value||0} ${sim.unit||''}`;
        document.getElementById('sim-actual').textContent = '0.00';
        document.getElementById('sim-description').textContent = sim.description || '';
        const inv = document.getElementById('comp-inventory'); inv.innerHTML = '';
        (sim.components || []).forEach(c => {
            const div = document.createElement('div'); div.className = 'comp-item glass-panel'; div.draggable = true;
            div.innerHTML = `<span>${c.icon||'🔧'}</span><span>${c.label||c.value+''+(c.unit||'')}</span>`;
            div.dataset.id = c.id; div.ondragstart = (e) => e.dataTransfer.setData('application/json', JSON.stringify(c)); inv.appendChild(div);
        });
        document.querySelectorAll('.grid-slot').forEach(slot => {
            slot.innerHTML = ''; slot.ondragover = (e) => e.preventDefault();
            slot.ondrop = (e) => { e.preventDefault(); const comp = JSON.parse(e.dataTransfer.getData('application/json'));
                slot.innerHTML = `<div class="placed-comp" data-type="${comp.type}" data-val="${comp.value}" title="${comp.label||comp.type}">${comp.icon||'🔧'}</div>`; calculateLive(); };
        });
    }
    function calculateLive() {
        if (!currentSimTask) return; const type = currentSimTask.simulation_type || 'CIRCUIT';
        if (type === 'CIRCUIT') { let v=0, r=0; document.querySelectorAll('.placed-comp').forEach(c => { if(c.dataset.type==='Battery') v+=parseFloat(c.dataset.val); if(c.dataset.type==='Resistor') r+=parseFloat(c.dataset.val); }); document.getElementById('sim-actual').textContent = r>0?(v/r).toFixed(2):'0.00'; }
        else { let t=0; document.querySelectorAll('.placed-comp').forEach(c => t+=parseFloat(c.dataset.val)); document.getElementById('sim-actual').textContent = t.toFixed(2); }
    }
    document.getElementById('btn-run-experiment').addEventListener('click', async () => {
        const prediction = await promptPrediction();
        const components = []; document.querySelectorAll('.placed-comp').forEach(c => components.push({ type: c.dataset.type, value: parseFloat(c.dataset.val) }));
        if (v2CurrentActivity && v2CurrentActivity.activity_type === 'CIRCUIT_LAB') {
            try {
                const res = await fetch('/api/activity/submit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ submission: { components: components }, nodes: v2NodeIds }) });
                const data = await res.json();
                addCompanionMessage(data.correct ? `🎉 Experiment worked! ${data.feedback}` : (data.feedback || "Not quite, adjust and try again!"), 'ai');
                if (data.correct) {
                    document.getElementById('btn-run-experiment').disabled = true;
                    setTimeout(() => { document.getElementById('btn-run-experiment').disabled = false; startEvaluationPhase(); }, 2500);
                }
            } catch (e) { console.error(e); }
        } else {
            try {
                const res = await fetch('/api/submit_simulation', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ node_id: activeNodeId, target_value: parseFloat(document.getElementById('sim-target').textContent)||1.0, prediction: parseFloat(prediction), components }) });
                const result = await res.json(); sessionTotal++; if (result.correct) sessionCorrect++; sessionScoreGain += (result.score_change||0);
                addCompanionMessage(result.correct ? `🎉 Experiment worked! Actual: ${result.actual_value}` : (result.feedback || "Not quite, adjust and retry!"), 'ai');
                loadDiscoveryGraph(); setTimeout(loadNextStep, 2500);
            } catch (e) { console.error(e); }
        }
    });
    function promptPrediction() { return new Promise(resolve => { const l = document.getElementById('prediction-layer'); l.style.display = 'flex'; document.getElementById('btn-submit-prediction').onclick = () => { l.style.display = 'none'; resolve(document.getElementById('input-prediction').value||'0'); }; }); }

    // ═══════════════════════════════════════
    // WORKSPACE SWITCHING
    // ═══════════════════════════════════════
    function showWorkspace(mode) {
        ['plan','mcq','sim','complete','mastery-dashboard','activity','eval'].forEach(id => {
            const el = document.getElementById(id === 'mastery-dashboard' ? 'mastery-dashboard' : id + '-workspace');
            if (el) el.style.display = 'none';
        });
        document.getElementById('btn-start-session').style.display = 'none';
        const m = { plan: 'plan-workspace', mcq: 'mcq-workspace', sim: 'sim-workspace', complete: 'complete-workspace', mastery: 'mastery-dashboard', activity: 'activity-workspace', eval: 'eval-workspace' };
        const el = document.getElementById(m[mode]); if (el) el.style.display = 'flex';
    }

    function showSessionComplete() {
        showWorkspace('complete');
        document.getElementById('stat-correct').textContent = sessionCorrect;
        document.getElementById('stat-total').textContent = sessionTotal;
        document.getElementById('stat-score').textContent = `+${sessionScoreGain}`;
        document.getElementById('session-progress').style.display = 'none';
        addCompanionMessage(`Session complete! ${sessionCorrect}/${sessionTotal} right. ${sessionCorrect > sessionTotal/2 ? "Great progress!" : "Keep practicing!"}`, 'ai');
    }

    document.getElementById('btn-back-to-lab').onclick = () => showWorkspace('plan');
    document.getElementById('btn-new-session').addEventListener('click', () => showWorkspace('plan'));

    // DISCOVERY FEED
    async function loadDiscoveryGraph() {
        if (currentSidebarMode === 'RESEARCH') return;
        try {
            const res = await fetch('/api/mastery'); const data = await res.json();
            if (currentSidebarMode === 'RESEARCH') return;
            switchSidebarMode('MASTERY'); intelFeed.innerHTML = '';
            if (data.mastery && data.mastery.length > 0) {
                data.mastery.forEach(node => {
                    const div = document.createElement('div'); let sc = ''; const st = node.status || 'LOCKED';
                    if (st === 'MASTERED') sc = 'mastered'; else if (st === 'ACTIVE') sc = 'active'; else if (st === 'UNLOCKED') sc = 'unlocked';
                    div.className = `discovery-node ${sc}`;
                    div.innerHTML = `<span class="node-label">${node.name}</span><span class="node-status">${st} | ${Math.round(node.mastery_score||0)}%</span>`;
                    intelFeed.appendChild(div);
                });
            }
            if (data.total_score !== undefined) document.getElementById('display-score').textContent = data.total_score;
        } catch (e) { console.error(e); }
    }

    // SENSORS & COMPANION
    function startObserver() { observationInterval = setInterval(async () => { try { const r = await fetch('/api/hardware_status'); const d = await r.json(); document.getElementById('hw-status-badge').textContent = d.mode === 'PHYSICAL' ? 'LIVE' : 'VIRTUAL'; } catch {} }, 5000); }
    function startCompanionSenses() { reflectionInterval = setInterval(async () => { try { const r = await fetch(`/api/ai_reflect?node_id=${activeNodeId||'GLOBAL'}`); const d = await r.json(); document.getElementById('companion-mood').textContent = d.mood || '🤝 Syncing...'; } catch {} }, 20000); }

    async function discussWithCompanion() {
        const text = chatInput.value.trim(); if (!text) return;
        addCompanionMessage(text, 'user'); chatInput.value = '';
        try { const r = await fetch('/api/clarify_doubt', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ node_id: activeNodeId||'GLOBAL', query: text }) }); const d = await r.json(); addCompanionMessage(d.text, 'ai'); if (d.mood) document.getElementById('companion-mood').textContent = d.mood; }
        catch { addCompanionMessage("Sorry, couldn't process that.", 'ai'); }
    }

    function addCompanionMessage(text, sender) {
        const b = document.createElement('div'); b.className = `chat-bubble ${sender === 'ai' ? 'bubble-ai' : 'bubble-user'}`;
        b.textContent = text; chatScroller.appendChild(b); chatScroller.scrollTop = chatScroller.scrollHeight;
    }

    document.getElementById('btn-send-chat').addEventListener('click', discussWithCompanion);
    chatInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') discussWithCompanion(); });

    // LOGOUT
    document.getElementById('btn-logout').addEventListener('click', () => { clearInterval(reflectionInterval); clearInterval(observationInterval); currentExplorer = null; mainWorkspace.style.display = 'none'; loginScreen.style.display = 'flex'; });
    document.getElementById('btn-new-upload').addEventListener('click', () => { clearInterval(reflectionInterval); clearInterval(observationInterval); mainWorkspace.style.display = 'none'; loginScreen.style.display = 'flex'; document.getElementById('dropzone').style.display = 'block'; uploadProgress.style.display = 'none'; uploadResult.style.display = 'none'; });

});
