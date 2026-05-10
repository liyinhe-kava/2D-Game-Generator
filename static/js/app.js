/* ── 游戏生成器 AI - 前端逻辑 ──────────────────────────────── */

// ── 初始化 ────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  M.Sidenav.init(document.getElementById('drawer'));
  M.textareaAutoResize(document.getElementById('gameDescription'));
  M.Modal.init(document.getElementById('settingsModal'));
  M.Modal.init(document.getElementById('authModal'));
  var elems = document.querySelectorAll('select');
  M.FormSelect.init(elems);
  loadConfig();
  checkAuth();
});

const socket = io();

// ── 运行时设置（从设置面板读取）─────────────────────────────
let maxRetries = 2;

// ── 当前游戏上下文 ──────────────────────────────────────────
let currentGameId = null;
let currentConversationId = null;
let isLoggedIn = false;

function getMaxRetries() {
  const val = parseInt(document.getElementById('settingsMaxRetries').value);
  return isNaN(val) ? 2 : Math.max(0, Math.min(100, val));
}

// ── 认证 ──────────────────────────────────────────────────────
function checkAuth() {
  fetch('/api/user/status')
    .then(r => r.json())
    .then(data => {
      if (data.logged_in) {
        isLoggedIn = true;
        document.getElementById('userInfo').style.display = 'flex';
        document.getElementById('loginBtn').style.display = 'none';
        document.getElementById('userNameDisplay').textContent = data.username;
        document.getElementById('userGameCount').textContent = data.game_count + ' 个对话';
        document.getElementById('drawerSubtitle').textContent = '用户: ' + data.username;
        loadHistory();
      } else {
        isLoggedIn = false;
        document.getElementById('userInfo').style.display = 'none';
        document.getElementById('loginBtn').style.display = 'flex';
        document.getElementById('drawerSubtitle').textContent = '多智能体协作管线';
      }
    });
}

function showAuthError(msg) {
  const el = document.getElementById('authError');
  el.textContent = msg;
  el.style.display = 'block';
}

function hideAuthError() {
  document.getElementById('authError').style.display = 'none';
}

function doLogin() {
  const username = document.getElementById('authUsername').value.trim();
  const password = document.getElementById('authPassword').value;

  if (!username || !password) {
    showAuthError('请输入用户名和密码');
    return;
  }

  hideAuthError();
  fetch('/api/user/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.ok) {
        M.Modal.getInstance(document.getElementById('authModal')).close();
        isLoggedIn = true;
        currentConversationId = null;
        currentGameId = null;
        document.getElementById('userInfo').style.display = 'flex';
        document.getElementById('loginBtn').style.display = 'none';
        document.getElementById('userNameDisplay').textContent = data.username;
        document.getElementById('userGameCount').textContent = data.game_count + ' 个对话';
        document.getElementById('drawerSubtitle').textContent = '用户: ' + data.username;
        document.getElementById('authUsername').value = '';
        document.getElementById('authPassword').value = '';
        document.getElementById('previewCard').style.display = 'none';
        document.getElementById('previewFrame').src = '';
        closeImprove();
        clearLog();
        loadHistory();
        showToast('欢迎回来，' + data.username + '！已加载 ' + data.game_count + ' 个对话');
      } else {
        showAuthError(data.error || '登录失败');
      }
    })
    .catch(err => {
      showAuthError('网络错误: ' + err.message);
    });
}

function doRegister() {
  const username = document.getElementById('authUsername').value.trim();
  const password = document.getElementById('authPassword').value;

  if (!username || !password) {
    showAuthError('请输入用户名和密码');
    return;
  }
  if (password.length < 3) {
    showAuthError('密码至少需要 3 个字符');
    return;
  }

  hideAuthError();
  fetch('/api/user/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.ok) {
        M.Modal.getInstance(document.getElementById('authModal')).close();
        isLoggedIn = true;
        currentConversationId = null;
        currentGameId = null;
        document.getElementById('userInfo').style.display = 'flex';
        document.getElementById('loginBtn').style.display = 'none';
        document.getElementById('userNameDisplay').textContent = data.username;
        document.getElementById('userGameCount').textContent = '0 个对话';
        document.getElementById('drawerSubtitle').textContent = '用户: ' + data.username;
        document.getElementById('authUsername').value = '';
        document.getElementById('authPassword').value = '';
        document.getElementById('previewCard').style.display = 'none';
        document.getElementById('previewFrame').src = '';
        closeImprove();
        clearLog();
        loadHistory();
        showToast('注册成功！欢迎，' + data.username + '！');
      } else {
        showAuthError(data.error || '注册失败');
      }
    })
    .catch(err => {
      showAuthError('网络错误: ' + err.message);
    });
}

function logout() {
  fetch('/api/user/logout', { method: 'POST' })
    .then(r => r.json())
    .then(() => {
      isLoggedIn = false;
      currentConversationId = null;
      currentGameId = null;
      document.getElementById('userInfo').style.display = 'none';
      document.getElementById('loginBtn').style.display = 'flex';
      document.getElementById('drawerSubtitle').textContent = '多智能体协作管线';
      document.getElementById('previewCard').style.display = 'none';
      document.getElementById('previewFrame').src = '';
      closeImprove();
      clearLog();
      document.getElementById('historyList').innerHTML =
        '<div class="center-align" style="padding:20px;color:#999;">请登录查看对话记录</div>';
      showToast('已退出登录');
    });
}

// ── 配置 ──────────────────────────────────────────────────────
function loadConfig() {
  fetch('/api/config')
    .then(r => r.json())
    .then(cfg => {
      updateModeUI(cfg);
      document.getElementById('settingsProvider').value = cfg.llm_provider || 'openai';
      document.getElementById('settingsModel').value = cfg.llm_model || 'gpt-4o';
      document.getElementById('settingsBase').value = cfg.llm_api_base || '';
      M.FormSelect.init(document.getElementById('settingsProvider'));
    });
}

function updateModeUI(cfg) {
  const badge = document.getElementById('modeBadge');
  badge.textContent = cfg.llm_enabled ? 'LLM增强' : '模板';
  badge.style.background = cfg.llm_enabled ? 'rgba(3,218,198,0.3)' : 'rgba(255,255,255,0.15)';
  document.getElementById('apiStatus').textContent =
    cfg.llm_enabled ? `${cfg.llm_provider} / ${cfg.llm_model}` : '模板模式（未配置API密钥，使用内置模板）';

  const settingsBadge = document.getElementById('settingsModeBadge');
  settingsBadge.textContent = cfg.llm_enabled ? 'LLM 增强模式' : '模板模式';
  settingsBadge.style.background = cfg.llm_enabled ? 'rgba(3,218,198,0.2)' : 'rgba(0,0,0,0.08)';
  settingsBadge.style.color = cfg.llm_enabled ? '#018786' : '#666';
}

// ── 提供商切换自动填充 ──────────────────────────────────────
const PROVIDER_DEFAULTS = {
  openai:    { model: 'gpt-4o',         base: '' },
  deepseek:  { model: 'deepseek-chat',  base: 'https://api.deepseek.com' },
  anthropic: { model: 'claude-sonnet-4-6', base: '' },
};

function onProviderChange() {
  const provider = document.getElementById('settingsProvider').value;
  const def = PROVIDER_DEFAULTS[provider] || {};
  document.getElementById('settingsModel').value = def.model || '';
  document.getElementById('settingsBase').value = def.base || '';
}

function saveSettings() {
  const provider = document.getElementById('settingsProvider').value;
  const model = document.getElementById('settingsModel').value.trim();
  const apiKey = document.getElementById('settingsKey').value.trim();
  const apiBase = document.getElementById('settingsBase').value.trim();

  const btn = document.querySelector('#settingsModal .modal-footer .btn');
  btn.disabled = true;
  btn.innerHTML = '<div class="preloader-wrapper small active" style="width:16px;height:16px;"><div class="spinner-layer"><div class="circle-clipper left"><div class="circle"></div></div></div></div> 应用...';

  fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ provider, model, api_key: apiKey, api_base: apiBase }),
  })
    .then(r => r.json())
    .then(cfg => {
      updateModeUI(cfg);
      M.Modal.getInstance(document.getElementById('settingsModal')).close();
      showToast(cfg.llm_enabled ? `已切换到 LLM 增强模式 (${cfg.llm_provider})` : '已切换到模板模式');
      btn.disabled = false;
      btn.innerHTML = '<i class="material-icons left">check</i>应用设置';
    })
    .catch(err => {
      showToast('设置失败：' + err.message);
      btn.disabled = false;
      btn.innerHTML = '<i class="material-icons left">check</i>应用设置';
    });
}

function fillDemoKey() {
  document.getElementById('settingsKey').value = 'sk-your-api-key-here';
  document.getElementById('settingsModel').value = 'gpt-4o';
  showToast('请替换为你的真实 API 密钥');
}

function clearApiKey() {
  document.getElementById('settingsKey').value = '';
  document.getElementById('settingsBase').value = '';
  fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ api_key: '' }),
  })
    .then(r => r.json())
    .then(cfg => {
      updateModeUI(cfg);
      M.Modal.getInstance(document.getElementById('settingsModal')).close();
      showToast('已切换到模板模式');
    });
}

// ── 快速示例 ──────────────────────────────────────────────────
function setExample(text) {
  document.getElementById('gameDescription').value = text;
  M.textareaAutoResize(document.getElementById('gameDescription'));
  document.getElementById('gameDescription').focus();
}

// ── 生成游戏 ──────────────────────────────────────────────────
function generateGame() {
  const desc = document.getElementById('gameDescription').value.trim();
  if (!desc) {
    showToast('请先描述你想创建的游戏');
    return;
  }

  const btn = document.getElementById('generateBtn');
  btn.disabled = true;
  btn.innerHTML = '<div class="preloader-wrapper small active" style="width:20px;height:20px;"><div class="spinner-layer"><div class="circle-clipper left"><div class="circle"></div></div></div></div> 生成中...';

  resetAgentStates();
  clearLog();
  document.getElementById('previewCard').style.display = 'none';
  closeImprove();

  document.getElementById('statusDot').classList.add('active');
  document.getElementById('statusText').textContent = '生成中...';
  document.getElementById('activityPulse').style.display = 'inline-block';

  addLog('system', 'start', '启动游戏生成管线...');
  addLog('system', 'info', `输入："${desc.substring(0, 80)}${desc.length > 80 ? '...' : ''}"`);
  if (isLoggedIn) {
    addLog('system', 'info', '已登录，对话将自动保存');
  } else {
    addLog('system', 'warning', '未登录，对话不会保存。请先登录以保留记录。');
  }

  const retries = getMaxRetries();
  socket.emit('generate_game', { description: desc, max_retries: retries, conversation_id: currentConversationId });
}

function resetAgentStates() {
  ['orchestrator', 'architect', 'designer', 'graphics', 'coder', 'reviewer'].forEach(name => {
    const node = document.getElementById(`agent-${name}`);
    if (node) {
      node.className = 'agent-node';
      const status = node.querySelector('.agent-status');
      if (status) status.textContent = '';
    }
  });
}

// ── Socket 事件 ───────────────────────────────────────────────
socket.on('connect', () => {
  console.log('已连接服务器');
});

socket.on('disconnect', () => {
  document.getElementById('statusDot').classList.remove('active');
  document.getElementById('statusDot').classList.add('error');
  document.getElementById('statusText').textContent = '连接断开';
});

socket.on('log', (data) => {
  updateAgentState(data.agent, data.status, data.message);
  addLog(data.agent, data.status, data.message);
});

socket.on('generation_complete', (data) => {
  const genBtn = document.getElementById('generateBtn');
  genBtn.disabled = false;
  genBtn.innerHTML = '<i class="material-icons left">smart_toy</i>生成游戏<span class="agent-count">5个智能体</span>';

  const impBtn = document.getElementById('improveBtn');
  if (impBtn) {
    impBtn.disabled = false;
    impBtn.innerHTML = '<i class="material-icons left">upgrade</i>改进游戏';
  }

  document.getElementById('statusDot').classList.remove('active');
  document.getElementById('statusText').textContent = '就绪';
  document.getElementById('activityPulse').style.display = 'none';

  currentConversationId = data.game_id;
  currentGameId = data.game_id;

  showPreview(data);
  loadHistory();
  if (isLoggedIn) {
    showToast(`游戏「${data.title}」生成成功！已保存到对话。`);
  } else {
    showToast(`游戏「${data.title}」生成成功！登录后可保存。`);
  }
});

// ── Agent 状态 UI ─────────────────────────────────────────────
function updateAgentState(agent, status, message) {
  const node = document.getElementById(`agent-${agent}`);
  if (!node) return;

  node.className = 'agent-node';
  const statusEl = node.querySelector('.agent-status');
  if (statusEl) statusEl.textContent = '';

  switch (status) {
    case 'working':
    case 'thinking':
      node.classList.add('working');
      if (statusEl) statusEl.textContent = '处理中...';
      break;
    case 'done':
      node.classList.add('done');
      if (statusEl) statusEl.textContent = '完成';
      break;
    case 'error':
      node.classList.add('error');
      if (statusEl) statusEl.textContent = '出错';
      break;
    case 'warning':
      node.classList.add('working');
      if (statusEl) statusEl.textContent = '警告';
      break;
    case 'start':
      node.classList.add('working');
      break;
  }
}

// ── 日志控制台 ────────────────────────────────────────────────
function addLog(agent, status, message, timestamp) {
  const console = document.getElementById('logConsole');
  const entry = document.createElement('div');
  entry.className = `log-entry ${status}`;

  const time = timestamp
    ? new Date(timestamp).toLocaleTimeString('zh-CN', { hour12: false })
    : new Date().toLocaleTimeString('zh-CN', { hour12: false });
  entry.innerHTML = `
    <span class="log-time">${time}</span>
    <span class="agent-name">[${agent}]</span>
    <span>${escapeHtml(message)}</span>
  `;
  console.appendChild(entry);
  console.scrollTop = console.scrollHeight;

  while (console.children.length > 100) {
    console.removeChild(console.firstChild);
  }
}

function clearLog() {
  const console = document.getElementById('logConsole');
  console.innerHTML = '';
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ── 预览 ──────────────────────────────────────────────────────
function showPreview(data) {
  document.getElementById('previewCard').style.display = 'block';
  document.getElementById('previewTitle').textContent = data.title || '游戏预览';
  document.getElementById('downloadLink').href = data.download_url || '#';
  document.getElementById('previewFrame').src = data.preview_url || '';

  currentGameId = data.game_id || null;
  showImproveCard(data.title || '');

  document.getElementById('previewCard').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function closePreview() {
  document.getElementById('previewCard').style.display = 'none';
  document.getElementById('previewFrame').src = '';
  closeImprove();
}

// ── 改进功能 ─────────────────────────────────────────────────
function showImproveCard(title) {
  document.getElementById('improveCard').style.display = 'block';
  document.getElementById('improveTarget').textContent = '当前：' + title;
  document.getElementById('improveFeedback').value = '';
}

function closeImprove() {
  document.getElementById('improveCard').style.display = 'none';
  currentGameId = null;
}

function improveGame() {
  const feedback = document.getElementById('improveFeedback').value.trim();
  if (!feedback) {
    showToast('请输入改进意见');
    return;
  }
  if (!currentGameId) {
    showToast('没有可改进的游戏，请先生成');
    return;
  }

  const btn = document.getElementById('improveBtn');
  btn.disabled = true;
  btn.innerHTML = '<div class="preloader-wrapper small active" style="width:16px;height:16px;"><div class="spinner-layer"><div class="circle-clipper left"><div class="circle"></div></div></div></div> 改进中...';

  resetAgentStates();
  clearLog();
  document.getElementById('statusDot').classList.add('active');
  document.getElementById('statusText').textContent = '改进中...';
  document.getElementById('activityPulse').style.display = 'inline-block';

  addLog('system', 'start', '启动游戏改进管线...');
  addLog('system', 'info', `改进意见："${feedback.substring(0, 80)}"`);

  const retries = getMaxRetries();
  socket.emit('improve_game', { game_id: currentGameId, feedback: feedback, max_retries: retries });
}

function fullscreenPreview() {
  const iframe = document.getElementById('previewFrame');
  const src = iframe.src;
  if (!src || src === 'about:blank') return;

  const overlay = document.createElement('div');
  overlay.className = 'fullscreen-overlay';
  overlay.innerHTML = `
    <iframe src="${src}"></iframe>
    <button class="fullscreen-close" onclick="this.parentElement.remove()">
      <i class="material-icons">close</i>
    </button>
  `;
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) overlay.remove();
  });
  document.body.appendChild(overlay);
}

// ── 历史记录 / 存档 ────────────────────────────────────────────
function loadHistory() {
  socket.emit('get_history');
}

socket.on('history', (games) => {
  const list = document.getElementById('historyList');
  if (!games.length) {
    list.innerHTML = '<div class="center-align" style="padding:20px;color:#999;">暂无对话记录<br><span style="font-size:11px;">点击上方按钮开始新对话</span></div>';
    return;
  }
  list.innerHTML = games.map(g => {
    const msgCount = g.message_count || 0;
    const isDraft = g.game_type === 'draft' && g.version === 0;
    const icon = isDraft ? 'chat_bubble_outline' : 'sports_esports';
    const badge = isDraft ? '<span class="badge" style="font-size:9px;background:#ff6d00;margin-left:4px;">草稿</span>' : `<span class="badge" style="font-size:9px;background:#6200ee;margin-left:4px;">${escapeHtml(g.game_type)}</span>`;
    return `
    <li>
      <a href="#" onclick="loadGame('${g.id}')" title="${escapeHtml(g.description || '')}" style="display:flex;align-items:center;justify-content:space-between;">
        <span style="display:flex;align-items:center;gap:4px;overflow:hidden;">
          <i class="material-icons" style="font-size:20px;">${icon}</i>
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escapeHtml(g.title)}</span>
          ${badge}
          ${msgCount > 0 ? `<span style="font-size:9px;color:#999;">${msgCount}条</span>` : ''}
        </span>
        <i class="material-icons delete-game-btn" onclick="event.stopPropagation();deleteGame('${g.id}')" title="删除此对话" style="font-size:16px;color:#bdbdbd;flex-shrink:0;">delete_outline</i>
      </a>
    </li>`;
  }).join('');

  if (isLoggedIn) {
    document.getElementById('userGameCount').textContent = games.length + ' 个对话';
  }
});

function loadGame(gameId) {
  Promise.all([
    fetch(`/api/history`).then(r => r.json()),
    fetch(`/api/chat/${gameId}`).then(r => r.json()),
  ])
    .then(([games, chat]) => {
      const game = games.find(g => g.id === gameId);
      if (!game) return;

      if (game.html_code) {
        showPreview({
          title: game.title,
          game_id: gameId,
          preview_url: `/preview/${gameId}`,
          download_url: `/download/${gameId}`,
        });
      } else {
        document.getElementById('previewCard').style.display = 'none';
        document.getElementById('previewFrame').src = '';
        closeImprove();
      }

      currentConversationId = gameId;
      if (chat && chat.messages && chat.messages.length > 0) {
        clearLog();
        chat.messages.forEach(msg => {
          addLog(msg.agent, msg.status, msg.message, msg.timestamp);
        });
      } else if (game.game_type === 'draft') {
        clearLog();
        addLog('system', 'info', '新对话已创建，输入游戏描述开始。', null);
      }

      M.Sidenav.getInstance(document.getElementById('drawer')).close();
    });
}

function deleteGame(gameId) {
  if (!confirm('确定删除这个游戏存档吗？此操作不可恢复。')) return;

  fetch(`/api/user/games?id=${encodeURIComponent(gameId)}`, { method: 'DELETE' })
    .then(r => r.json())
    .then(data => {
      if (data.ok) {
        // Also clear preview if currently viewing this game
        if (currentGameId === gameId) {
          document.getElementById('previewCard').style.display = 'none';
          document.getElementById('previewFrame').src = '';
          closeImprove();
        }
        loadHistory();
        showToast('游戏存档已删除');
      }
    });
}

function newConversation() {
  const title = (document.getElementById('gameDescription').value.trim() || '新对话').substring(0, 30);
  fetch('/api/conversations/new', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: title }),
  })
    .then(r => r.json())
    .then(data => {
      if (data.ok) {
        currentConversationId = data.conversation_id;
        currentGameId = null;
        document.getElementById('previewCard').style.display = 'none';
        document.getElementById('previewFrame').src = '';
        closeImprove();
        clearLog();
        addLog('system', 'info', '新对话已创建，输入游戏描述开始。', null);
        document.getElementById('gameDescription').value = '';
        document.getElementById('gameDescription').focus();
        loadHistory();
      }
    });
}

function clearHistory() {
  if (!isLoggedIn) {
    showToast('请先登录以管理存档');
    return;
  }
  if (!confirm('确定清空所有存档吗？此操作不可恢复。')) return;

  fetch('/api/history')
    .then(r => r.json())
    .then(games => {
      const deletions = games.map(g =>
        fetch(`/api/user/games?id=${encodeURIComponent(g.id)}`, { method: 'DELETE' })
      );
      return Promise.all(deletions);
    })
    .then(() => {
      document.getElementById('previewCard').style.display = 'none';
      document.getElementById('previewFrame').src = '';
      closeImprove();
      loadHistory();
      showToast('所有存档已清空');
    });
}

// ── Auth modal enter key ─────────────────────────────────────
document.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && document.getElementById('authModal').classList.contains('open')) {
    const username = document.getElementById('authUsername').value.trim();
    const password = document.getElementById('authPassword').value;
    // Login by default on Enter, register if shift is held
    if (e.shiftKey) {
      doRegister();
    } else {
      doLogin();
    }
  }
});

// ── Toast 提示 ────────────────────────────────────────────────
function showToast(message) {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.style.display = 'block';
  toast.style.animation = 'none';
  toast.offsetHeight;
  toast.style.animation = 'toast-in 0.3s ease-out';
  clearTimeout(toast._timeout);
  toast._timeout = setTimeout(() => {
    toast.style.display = 'none';
  }, 2500);
}

// ── 快捷键 ────────────────────────────────────────────────────
document.addEventListener('keydown', (e) => {
  if (e.ctrlKey && e.key === 'Enter') {
    generateGame();
  }
});
