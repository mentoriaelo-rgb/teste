// ── State ────────────────────────────────────────────────────────────────────
const state = {
  carousel: null,
  generated: null,
};

// ── Utils ────────────────────────────────────────────────────────────────────
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

function showAlert(container, message, type = 'error') {
  const el = document.createElement('div');
  el.className = `alert alert-${type}`;
  el.innerHTML = `<span>${type === 'error' ? '⚠' : '✓'}</span><span>${message}</span>`;
  container.prepend(el);
  setTimeout(() => el.remove(), 6000);
}

function setLoading(btn, loading, originalText) {
  if (loading) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner"></span> Aguarde...`;
  } else {
    btn.disabled = false;
    btn.innerHTML = originalText;
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

function updateSteps(active) {
  $$('.step').forEach((s, i) => {
    s.classList.remove('active', 'done');
    if (i + 1 < active) s.classList.add('done');
    if (i + 1 === active) s.classList.add('active');
  });
}

// ── Extract ──────────────────────────────────────────────────────────────────
$('#extract-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = $('#btn-extract');
  const url = $('#ig-url').value.trim();

  if (!url) return;

  setLoading(btn, true, '🔍 Extrair Estrutura');
  $('#extract-result').innerHTML = '';
  $('#generate-section').style.display = 'none';
  $('#result-section').style.display = 'none';
  state.carousel = null;

  try {
    const res = await fetch('/api/extract', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        url,
        ig_username: $('#ig-user').value.trim(),
        ig_password: $('#ig-pass').value.trim(),
      }),
    });

    const json = await res.json();
    if (!res.ok) throw new Error(json.detail || 'Erro desconhecido');

    state.carousel = json.data;
    renderStructure(json.data);
    $('#generate-section').style.display = 'block';
    updateSteps(2);
  } catch (err) {
    showAlert($('#extract-result'), err.message);
  } finally {
    setLoading(btn, false, '🔍 Extrair Estrutura');
  }
});

// ── Render structure ─────────────────────────────────────────────────────────
function renderStructure(data) {
  const container = $('#extract-result');

  const triggersHtml = data.engagement_triggers.length
    ? data.engagement_triggers.map(t => `<span class="trigger-tag">${t}</span>`).join('')
    : '<span class="text-muted" style="font-size:0.8rem;color:var(--text-muted)">Nenhum detectado</span>';

  const hashtagsHtml = data.hashtags.length
    ? data.hashtags.map(h => `<span class="hashtag">#${h}</span>`).join('')
    : '<span style="color:var(--text-muted);font-size:0.8rem">Sem hashtags</span>';

  const slidesHtml = data.slides.map(s => `
    <div class="slide-thumb">
      ${s.image_url
        ? `<img src="${s.image_url}" alt="Slide ${s.index}" loading="lazy" onerror="this.style.display='none';this.nextElementSibling.style.display='flex'">
           <div class="slide-type-icon" style="display:none">🖼</div>`
        : `<div class="slide-type-icon">${s.type === 'video' ? '🎬' : '🖼'}</div>`}
      <span class="slide-num">${s.index}</span>
    </div>
  `).join('');

  const bodyHtml = data.body_lines.length
    ? data.body_lines.map((l, i) => `<div style="margin-bottom:4px"><span style="color:var(--text-muted);font-size:0.75rem">${i + 1}.</span> ${l}</div>`).join('')
    : '<span style="color:var(--text-muted);font-size:0.8rem">—</span>';

  container.innerHTML = `
    <div class="card" style="margin-top:1rem">
      <div class="structure-header">
        <div class="card-title" style="margin:0">
          <div class="icon">📐</div> Estrutura Extraída
        </div>
        <span class="slide-count-badge">
          ${data.slide_count} ${data.slide_count === 1 ? 'slide' : 'slides'}
        </span>
      </div>

      <div class="structure-section">
        <div class="structure-label">🎣 Hook (Gancho)</div>
        <div class="structure-value">${escHtml(data.hook) || '—'}</div>
      </div>

      <div class="structure-section">
        <div class="structure-label">📝 Corpo do Caption (${data.body_lines.length} linhas)</div>
        <div class="structure-value">${bodyHtml}</div>
      </div>

      <div class="structure-section">
        <div class="structure-label">🎯 CTA (Chamada para ação)</div>
        <div class="structure-value">${escHtml(data.cta) || '—'}</div>
      </div>

      <div class="structure-section">
        <div class="structure-label">⚡ Gatilhos de Engajamento</div>
        <div class="trigger-list">${triggersHtml}</div>
      </div>

      <div class="structure-section">
        <div class="structure-label">😀 Emojis usados</div>
        <div style="font-size:1.2rem;letter-spacing:4px;margin-top:0.25rem">
          ${data.emojis.join(' ') || '—'}
        </div>
      </div>

      <div class="structure-section">
        <div class="structure-label">🔖 Hashtags (${data.hashtags.length})</div>
        <div class="hashtag-list">${hashtagsHtml}</div>
      </div>

      ${data.slides.length > 0 ? `
      <div class="structure-section">
        <div class="structure-label">🖼 Slides</div>
        <div class="slides-grid">${slidesHtml}</div>
      </div>
      ` : ''}

      ${data.has_link_in_bio ? `
      <div style="margin-top:0.5rem;font-size:0.8rem;color:var(--warning)">
        🔗 Referencia link na bio
      </div>` : ''}
    </div>
  `;
}

// ── Generate ─────────────────────────────────────────────────────────────────
$('#generate-form').addEventListener('submit', async (e) => {
  e.preventDefault();

  if (!state.carousel) {
    showAlert($('#generate-alerts'), 'Primeiro extraia um carrossel!');
    return;
  }

  const btn = $('#btn-generate');
  setLoading(btn, true, '✨ Gerar Conteúdo com IA');
  $('#generate-alerts').innerHTML = '';
  $('#result-section').style.display = 'none';

  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        carousel_data: state.carousel,
        icp: $('#icp').value.trim(),
        topic: $('#topic').value.trim(),
        tone: $('#tone').value,
        api_key: $('#api-key').value.trim(),
      }),
    });

    const json = await res.json();
    if (!res.ok) throw new Error(json.detail || 'Erro desconhecido');

    state.generated = json.data;
    renderGenerated(json.data);
    $('#result-section').style.display = 'block';
    updateSteps(3);
    $('#result-section').scrollIntoView({ behavior: 'smooth' });
  } catch (err) {
    showAlert($('#generate-alerts'), err.message);
  } finally {
    setLoading(btn, false, '✨ Gerar Conteúdo com IA');
  }
});

// ── Render generated ─────────────────────────────────────────────────────────
function renderGenerated(data) {
  const container = $('#result-content');

  const slidesHtml = (data.slides || []).map(s => `
    <div class="gen-slide">
      <div class="gen-slide-header">
        <div class="gen-slide-num">${s.slide}</div>
        <div class="gen-slide-title">${escHtml(s.titulo || '')}</div>
      </div>
      ${s.subtitulo ? `<div class="gen-slide-subtitle">${escHtml(s.subtitulo)}</div>` : ''}
      ${s.visual_sugerido ? `
        <div class="gen-slide-visual">
          <span>🎨</span>
          <span>${escHtml(s.visual_sugerido)}</span>
        </div>
      ` : ''}
    </div>
  `).join('');

  const hashtagsHtml = (data.hashtags || []).map(h => {
    const tag = h.startsWith('#') ? h : '#' + h;
    return `<span class="hashtag">${escHtml(tag)}</span>`;
  }).join('');

  container.innerHTML = `
    <div class="panel-grid">
      <!-- LEFT: Slides -->
      <div>
        <div class="section-title">📱 Slides Gerados</div>
        <div class="generated-slides">${slidesHtml}</div>
      </div>

      <!-- RIGHT: Caption + Insights -->
      <div>
        <div class="section-title">✍️ Caption</div>
        <div class="caption-box">${escHtml(data.caption || '')}</div>
        <div class="copy-btn-wrap">
          <button class="btn btn-secondary btn-sm" onclick="handleCopyCaption(this)">
            📋 Copiar Caption
          </button>
        </div>

        ${data.hashtags?.length ? `
        <div style="margin-top:1.5rem">
          <div class="section-title">🔖 Hashtags</div>
          <div class="hashtag-list">${hashtagsHtml}</div>
          <div class="copy-btn-wrap" style="margin-top:0.5rem">
            <button class="btn btn-secondary btn-sm" onclick="handleCopyHashtags(this)">
              📋 Copiar Hashtags
            </button>
          </div>
        </div>
        ` : ''}

        ${data.hook_analise ? `
        <div style="margin-top:1.5rem">
          <div class="insight-label">🧠 Por que o Hook funciona</div>
          <div class="insight-box">${escHtml(data.hook_analise)}</div>
        </div>
        ` : ''}

        ${data.cta_analise ? `
        <div style="margin-top:0.75rem">
          <div class="insight-label">🎯 Por que o CTA converte</div>
          <div class="insight-box">${escHtml(data.cta_analise)}</div>
        </div>
        ` : ''}

        ${data.dicas_design ? `
        <div style="margin-top:0.75rem">
          <div class="insight-label">🎨 Dicas de Design</div>
          <div class="insight-box">${escHtml(data.dicas_design)}</div>
        </div>
        ` : ''}

        <div style="margin-top:1.5rem">
          <button class="btn btn-primary btn-full" onclick="handleRegenerate()">
            🔄 Gerar Novamente
          </button>
        </div>
      </div>
    </div>
  `;
}

// ── Actions ──────────────────────────────────────────────────────────────────
async function handleCopyCaption(btn) {
  if (!state.generated?.caption) return;
  const ok = await copyText(state.generated.caption);
  const orig = btn.innerHTML;
  btn.innerHTML = ok ? '✓ Copiado!' : '❌ Erro';
  setTimeout(() => { btn.innerHTML = orig; }, 2000);
}

async function handleCopyHashtags(btn) {
  if (!state.generated?.hashtags) return;
  const text = state.generated.hashtags.map(h => h.startsWith('#') ? h : '#' + h).join(' ');
  const ok = await copyText(text);
  const orig = btn.innerHTML;
  btn.innerHTML = ok ? '✓ Copiado!' : '❌ Erro';
  setTimeout(() => { btn.innerHTML = orig; }, 2000);
}

function handleRegenerate() {
  $('#generate-form').dispatchEvent(new Event('submit'));
}

// ── Helpers ──────────────────────────────────────────────────────────────────
function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/\n/g, '<br>');
}
