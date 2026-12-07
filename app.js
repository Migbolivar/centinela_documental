(() => {
  const state = { data: null, filter: 'all' };

  const $ = (id) => document.getElementById(id);
  const body = $('results-body');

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
    const p = (state.data.procesados || []).find((x) => x.archivo.replace('.pdf', '') === caso);
    return p ? formatTime(p.hora) : '—';
  }

  function renderStats() {
    const casos = state.data.casos || [];
    const total = casos.length;
    const high = casos.filter((c) => c.nivel_riesgo === 'ALTO RIESGO').length;
    const low = total - high;
    const anomalies = casos.reduce((acc, c) => acc + (c.anomalias ? c.anomalias.length : 0), 0);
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
      body.innerHTML = '<tr><td colspan="5" class="empty">No hay casos para este filtro.</td></tr>';
      return;
    }

    body.innerHTML = casos.map((c) => {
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
    $('detail-sub').textContent = `Nivel de riesgo clasificado automáticamente. ${c.anomalias.length} anomalía(s) detectada(s).`;
    $('detail-badge').className = `badge ${c.nivel_riesgo === 'ALTO RIESGO' ? 'badge-high' : 'badge-low'}`;
    $('detail-badge').textContent = c.nivel_riesgo;

    const list = $('detail-anomalies');
    if (!c.anomalias || c.anomalias.length === 0) {
      list.innerHTML = '<li class="muted">No se detectaron anomalías para este caso.</li>';
    } else {
      list.innerHTML = c.anomalias.map((a) => `<li>${escapeHtml(a)}</li>`).join('');
    }

    $('detail-text').textContent = c.texto_anonimizado || '(Sin texto disponible)';
    document.getElementById('detail-panel').scrollIntoView({ behavior: 'smooth', block: 'start' });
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

    body.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-caso]');
      if (btn) renderDetail(btn.dataset.caso);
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
      // Show first case by default
      if (state.data.casos && state.data.casos.length > 0) {
        renderDetail(state.data.casos[0].caso);
      }
    } catch (err) {
      console.error(err);
      body.innerHTML = `<tr><td colspan="5" class="empty">No se pudo cargar <code>outputs/salida.json</code>. ${escapeHtml(err.message)}</td></tr>`;
    }
  }

  load();
})();
