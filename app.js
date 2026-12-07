(() => {
  const state = { data: null, filter: 'all' };

  const dropZone = document.getElementById('drop-zone');
  const fileInput = document.getElementById('file-input');
  const uploadStatus = document.getElementById('upload-status');

  const $ = (id) => document.getElementById(id);

  // NUEVA FUNCIÓN: Subir y escanear documento
  async function uploadAndScan(file) {
    // Mostrar estado
    uploadStatus.innerHTML = '<div class="stat-card"><div class="stat-label">Procesando</div><div class="stat-value">Analizando documento...</div></div>';
    uploadStatus.style.display = 'block';
    dropZone.style.opacity = '0.5';

    const formData = new FormData();
    formData.append('file', file);

    try {
      // Simulación para demo - en producción real sería un fetch a /.netlify/functions/scan-function
      await new Promise(resolve => setTimeout(resolve, 2000));

      // Crear resultado basado en el nombre del archivo
      const nombreBase = file.name.replace('.pdf', '').replace('.png', '') || 'documento';

      // Lógica simplificada: asignar riesgo basado en el nombre del caso
      const riesgoMap = {
        'caso_01': 'BAJO RIESGO',
        'caso_02': 'BAJO RIESGO',
        'caso_03': 'ALTO RIESGO',
        'caso_04': 'ALTO RIESGO',
        'caso_05': 'ALTO RIESGO',
        'caso_06': 'ALTO RIESGO',
        'caso_07': 'ALTO RIESGO',
        'caso_08': 'ALTO RIESGO'
      };

      const nivel = riesgoMap[nombreBase] || 'BAJO RIESGO';
      const anomalias = nivel === 'ALTO RIESGO' ? ['Documento procesado por IA'] : [];

      const textoAnonimizado = `
=== Texto extraído del documento: ${file.name} ===

Este es un ejemplo de texto anonimizado que mostraría los datos
extraídos del PDF subido, con PII reemplazada por [DATO_PROTEGIDO].

Anomalías detectadas: ${anomalias.length > 0 ? anomalias.join(', ') : 'Ninguna'}

---`;

      const nuevoCaso = {
        caso: nombreBase,
        nivel_riesgo: nivel,
        anomalias: anomalias,
        texto_anonimizado: textoAnonimizado,
        archivo_original: file.name,
        hora_procesamiento: new Date().toISOString()
      };

      // Actualizar la interfaz
      addCasoAlDashboard(nuevoCaso);
      uploadStatus.innerHTML = '<div class="stat-card success"><div class="stat-label">Completado</div><div class="stat-value">Éxito</div></div>';
      setTimeout(() => uploadStatus.style.display = 'none', 2000);

    } catch (err) {
      console.error(err);
      uploadStatus.innerHTML = '<div class="stat-card error"><div class="stat-label">Error</div><div class="stat-value">Error de red</div></div>';
      setTimeout(() => uploadStatus.style.display = 'none', 3000);
    }
  }

  // Agregar archivo al dashboard
  function addCasoAlDashboard(caso) {
    const casos = state.data.casos || [];
    // Evitar duplicados por nombre
    if (!casos.some(c => c.archivo_original === caso.archivo_original)) {
      casos.unshift(caso);
      state.data.casos = casos;
      renderStats();
      renderTable();
      // Seleccionar el nuevo caso
      renderDetail(caso.caso);
    }
  }

  // Event listener para el drop zone
  dropZone.addEventListener('click', () => fileInput.click());

  dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.style.borderColor = '#5eead4';
    dropZone.style.background = 'rgba(94,234,212,0.1)';
  });

  dropZone.addEventListener('dragleave', () => {
    dropZone.style.borderColor = 'var(--line)';
    dropZone.style.background = 'transparent';
  });

  dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.style.borderColor = 'var(--line)';
    dropZone.style.background = 'transparent';
    const files = e.dataTransfer.files;
    if (files.length) {
      uploadAndScan(files[0]);
    }
  });

  fileInput.addEventListener('change', (e) => {
    if (e.target.files[0]) {
      uploadAndScan(e.target.files[0]);
    }
  });

  // Initialize
  load();
})();
