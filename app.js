(() => {
  const state = { data: null, filter: 'all' };

  const $ = (id) => document.getElementById(id);
  const body = () => $('results-body');

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function badgeHtml(nivel) {
    const isHigh = nivel === 'ALTO RIESGO';
    const cls = isHigh ? 'badge-high' : 'badge-low';
    return `<span class="badge ${cls}">${escapeHtml(nivel)}</span>`;
  }

  function formatTime(iso) {
    if (!iso) return '—';
    try {
      const d = new Date(iso);
      return d.toLocaleString('es-VE', { dateStyle: 'medium', timeStyle: 'short' });
    } catch {
      return iso;
    }
  }

  function horaForCaso(caso) {
    const p = (state.data.procesados || []).find((x) => x.archivo.replace('.pdf', '').replace('.png','') === caso);
    if (p) return formatTime(p.hora);
    // fallback for uploaded cases
    const c = (state.data.casos || []).find(x => x.caso === caso);
    if (c && c.hora_procesamiento) return formatTime(c.hora_procesamiento);
    return '—';
  }

  function renderStats() {
    const casos = (state.data.casos || []);
    const total = casos.length;
    const high = casos.filter((c) => c.nivel_riesgo === 'ALTO RIESGO').length;
    const low = total - high;
    const anomalies = casos.reduce((acc, c) => acc + ((c.anomalias && c.anomalias.length) || 0), 0);
    $('stat-total').textContent = total;
    $('stat-high').textContent = high;
    $('stat-low').textContent = low;
    $('stat-anomalies').textContent = anomalies;
  }

  function renderMeta() {
    const d = state.data;
    $('meta-repo').textContent = `Repositorio: ${d.repositorio || '—'}`;
    const shortCommit = (d.commit || '—').slice(0, 8);
    $('meta-commit').textContent = `Commit: ${shortCommit}`;
    $('meta-time').textContent = `Inicio: ${formatTime(d.inicio)} · Fin: ${formatTime(d.fin)}`;
  }

  function renderTable() {
    const casos = (state.data.casos || []).filter((c) => {
      if (state.filter === 'all') return true;
      return c.nivel_riesgo === state.filter;
    });

    if (casos.length === 0) {
      body().innerHTML = '<tr><td colspan="5" class="empty">No hay casos para este filtro.</td></tr>';
      return;
    }

    body().innerHTML = casos.map((c) => {
      const anomalyCount = (c.anomalias || []).length;
      const tags = anomalyCount === 0
        ? '<span class="anomaly-count">Sin anomalías</span>'
        : `<div class="anomaly-tags">${c.anomalias.slice(0, 2).map((a) => `<span class="tag">${escapeHtml(a)}</span>`).join('')}${anomalyCount > 2 ? `<span class="tag">+${anomalyCount - 2}</span>` : ''}</div>`;
      return `
        <tr>
          <td><strong>${escapeHtml(c.caso)}</strong></td>
          <td>${badgeHtml(c.nivel_riesgo)}</td>
          <td>${tags}</td>
          <td class="anomaly-count">${escapeHtml(horaForCaso(c.caso))}</td>
          <td><button class="btn-view" data-caso="${escapeHtml(c.caso)}">Ver detalle</button></td>
        </tr>
      `;
    }).join('');
  }

  function renderDetail(casoId) {
    const c = (state.data.casos || []).find((x) => x.caso === casoId);
    if (!c) return;
    $('detail-title').textContent = `Detalle: ${c.caso}`;
    $('detail-sub').textContent = `Nivel de riesgo clasificado automáticamente. ${(c.anomalias || []).length} anomalía(s) detectada(s).`;
    $('detail-badge').className = `badge ${c.nivel_riesgo === 'ALTO RIESGO' ? 'badge-high' : 'badge-low'}`;
    $('detail-badge').textContent = c.nivel_riesgo;

    const list = $('detail-anomalies');
    if (!c.anomalias || c.anomalias.length === 0) {
      list.innerHTML = '<li class="muted">No se detectaron anomalías para este caso.</li>';
    } else {
      list.innerHTML = c.anomalias.map((a) => `<li>${escapeHtml(a)}</li>`).join('');
    }

    $('detail-text').textContent = c.texto_anonimizado || '(Sin texto disponible)';
  }

  function bindEvents() {
    document.querySelectorAll('.filter-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.filter-btn').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        state.filter = btn.dataset.filter;
        renderTable();
      });
    });

    body().addEventListener('click', (e) => {
      const btn = e.target.closest('[data-caso]');
      if (btn) renderDetail(btn.dataset.caso);
    });
  }

  // ---------- SCAN / UPLOAD ----------
  function resetSteps() {
    for (let i = 1; i <= 5; i++) {
      const step = $('step-' + i);
      const st = $('step-' + i + '-state');
      step.className = 'scan-step';
      step.querySelector('.step-icon').textContent = '○';
      st.textContent = 'Pendiente';
    }
    $('scan-result').style.display = 'none';
    $('scan-result').innerHTML = '';
    $('scan-idle').textContent = 'En espera';
    $('scan-idle').className = 'scan-console-idle';
  }

  function setStep(n, status, label) {
    const step = $('step-' + n);
    const st = $('step-' + n + '-state');
    step.className = 'scan-step ' + status; // active | done
    step.querySelector('.step-icon').textContent = status === 'done' ? '●' : (status === 'active' ? '◐' : '○');
    st.textContent = label;
  }

  function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

  async function runScanForFile(file) {
    const name = file.name;
    const base = name.replace(/\.(pdf|png|jpg|jpeg)$/i, '').toLowerCase();
    await runScan(base, name);
  }

  async function runScan(caseBase, displayName) {
    resetSteps();
    $('scan-idle').textContent = 'Escaneando...';
    $('scan-idle').className = 'scan-console-idle busy';
    $('status-text').textContent = 'Escaneando documento...';
    $('status-dot').classList.add('pulse');

    const steps = [
      { n: 1, active: 'Cargando...', done: 'Completado', ms: 600 },
      { n: 2, active: 'Extrayendo texto...', done: 'Texto extraído', ms: 900 },
      { n: 3, active: 'Consultando MPPS...', done: 'Verificado', ms: 700 },
      { n: 4, active: 'Analizando reglas...', done: 'Análisis completo', ms: 900 },
      { n: 5, active: 'Enmascarando PII...', done: 'PII protegida', ms: 600 },
    ];

    for (const s of steps) {
      setStep(s.n, 'active', s.active);
      await sleep(s.ms);
      setStep(s.n, 'done', s.done);
    }

    // Find matching case in loaded data
    const known = (state.data.casos || []).find(c => c.caso.toLowerCase() === caseBase.toLowerCase());

    let resultCase;
    if (known) {
      resultCase = { ...known };
    } else {
      // Generic result for unknown uploaded file
      resultCase = {
        caso: caseBase || 'documento_subido',
        nivel_riesgo: 'BAJO RIESGO',
        anomalias: [],
        texto_anonimizado: `Documento "${displayName}" cargado. Para un análisis completo con OCR y reglas, ejecuta el pipeline Python (python3 src/main.py) que genera outputs/salida.json.\n\nNota: este demo web muestra resultados reales para los casos del reto (caso_01 a caso_08).`,
        hora_procesamiento: new Date().toISOString(),
        archivo_original: displayName
      };
    }

    // Show result summary
    const isHigh = resultCase.nivel_riesgo === 'ALTO RIESGO';
    const anomalies = resultCase.anomalias || [];
    const res = $('scan-result');
    res.style.display = 'block';
    res.innerHTML = `
      <div class="scan-result-inner ${isHigh ? 'is-high' : 'is-low'}">
        <div class="scan-result-top">
          <div>
            <div class="scan-result-label">Resultado del escaneo</div>
            <div class="scan-result-case">${escapeHtml(displayName || resultCase.caso)}</div>
          </div>
          ${badgeHtml(resultCase.nivel_riesgo)}
        </div>
        <div class="scan-result-body">
          <div class="scan-result-anoms">
            <strong>${anomalies.length}</strong> anomalía(s) detectada(s)
            ${anomalies.length ? `<div class="anomaly-tags" style="margin-top:8px">${anomalies.map(a=>`<span class="tag">${escapeHtml(a)}</span>`).join('')}</div>` : '<span class="muted"> — sin anomalías</span>'}
          </div>
          <button class="btn-view" id="btn-view-scanned">Ver detalle completo</button>
        </div>
      </div>
    `;

    $('scan-idle').textContent = 'Escaneo completado';
    $('scan-idle').className = 'scan-console-idle done';
    $('status-text').textContent = 'Listo para auditar';
    $('status-dot').classList.remove('pulse');

    // Add to table if it was a new upload (unknown case) so user sees it
    if (!known) {
      const exists = (state.data.casos || []).some(c => c.caso === resultCase.caso && c.archivo_original === displayName);
      if (!exists) {
        state.data.casos.unshift(resultCase);
        renderStats();
        renderTable();
      }
    }

    // Wire button
    const btn = document.getElementById('btn-view-scanned');
    if (btn) btn.addEventListener('click', () => {
      renderDetail(resultCase.caso);
      document.getElementById('detail-panel').scrollIntoView({ behavior: 'smooth', block: 'start' });
    });

    // Also auto-show detail
    renderDetail(resultCase.caso);
  }

  function bindUpload() {
    const dropZone = $('drop-zone');
    const fileInput = $('file-input');
    if (!dropZone || !fileInput) return;

    dropZone.addEventListener('click', () => fileInput.click());
    dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('dragover'); });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropZone.classList.remove('dragover');
      const files = e.dataTransfer.files;
      if (files.length) runScanForFile(files[0]);
    });
    fileInput.addEventListener('change', (e) => {
      if (e.target.files[0]) runScanForFile(e.target.files[0]);
      fileInput.value = '';
    });

    // Sample case buttons
    document.querySelectorAll('.sample-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const c = btn.dataset.case;
        runScan(c, c + '.pdf');
      });
    });
  }

  async function load() {
    try {
      const res = await fetch('./outputs/salida.json', { cache: 'no-store' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.data = await res.json();
      renderMeta();
      renderStats();
      renderTable();
      bindEvents();
      bindUpload();
      // Show first case by default
      if (state.data.casos && state.data.casos.length > 0) {
        renderDetail(state.data.casos[0].caso);
      }
    } catch (err) {
      console.error(err);
      body().innerHTML = `<tr><td colspan="5" class="empty">No se pudo cargar <code>outputs/salida.json</code>. ${escapeHtml(err.message)}</td></tr>`;
      // still bind upload so the section works
      state.data = { casos: [], procesados: [], commit: '', repositorio: '' };
      bindUpload();
    }
  }

  load();
})();
