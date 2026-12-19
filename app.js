/* ARVAN AI dashboard: MT5 read-only API integration. No order placement. */
(() => {
  const $ = id => document.getElementById(id);
  const host = $('chartHost');
  if (!host) return;
  let timeframe = 'M5';
  let apiBase = (localStorage.getItem('arvanApiBase') || '').replace(/\/$/, '');
  let apiKey = sessionStorage.getItem('arvanApiKey') || '';
  let candles = [];
  let refreshInProgress = false;

  host.innerHTML = '<div class="controls"><button data-tf="M5">M5</button><button data-tf="M15">M15</button><button data-tf="H1">H1</button></div><canvas id="marketChart"></canvas><div id="chartMessage" style="font-size:11px;color:var(--muted);margin-top:8px">داده هنوز دریافت نشده است.</div>';
  const canvas = $('marketChart');
  const ctx = canvas.getContext('2d');

  function message(text) { $('chartMessage').textContent = text; }

  function formatUtc(value) {
    if (!value) return '—';
    const date = new Date(value);
    if (!Number.isFinite(date.getTime())) return '—';
    return date.toISOString().replace('T', ' ').slice(0, 19);
  }

  function isValidCandle(c) {
    if (!c || typeof c !== 'object') return false;
    const rawValues = ['open', 'high', 'low', 'close'].map(key => c[key]);
    if (rawValues.some(value => value === null || value === undefined || (typeof value === 'string' && value.trim() === ''))) return false;
    const values = rawValues.map(Number);
    if (!values.every(Number.isFinite)) return false;
    const [open, high, low, close] = values;
    return high >= Math.max(open, close) && low <= Math.min(open, close) && high >= low;
  }
  function safeNumber(value, digits = 2) {
    if (value === null || value === undefined || (typeof value === 'string' && value.trim() === '')) return '—';
    const number = Number(value);
    return Number.isFinite(number) ? number.toFixed(digits) : '—';
  }

  function setRefreshState(active) {
    const button = $('refreshBtn');
    button.disabled = active;
    button.textContent = active ? 'در حال دریافت…' : 'به‌روزرسانی';
    button.style.opacity = active ? '.65' : '1';
  }
  function showOffline(reason) {
    $('apiLatency').textContent = '—';
    $('bridgeHealth').textContent = 'نامشخص';
    $('healthWarnings').textContent = '—';
    $('dashboardUpdate').textContent = 'ناموفق · ' + new Date().toISOString().replace('T', ' ').slice(0, 19);
    $('connection').textContent = 'قطع';
    $('connection').style.color = 'var(--red)';
    $('connectionDetail').textContent = reason || 'اتصال برقرار نشد';
    $('modeBadge').textContent = '● حالت DEMO / آفلاین';
    $('price').textContent = '—';
    $('quoteTime').textContent = '—';
    $('tickAge').textContent = '—';
    $('spreadValue').textContent = '—';
    $('atrPercent').textContent = '—';
    $('ask').textContent = 'Ask: —';
    $('signal').textContent = 'WAIT · بدون داده';
    $('signalNote').textContent = 'برای جلوگیری از نمایش قیمت ساختگی، داده‌ای نشان داده نمی‌شود.';
    $('rsi').textContent = $('ema20').textContent = $('ema50').textContent = $('atr').textContent = $('multiSignal').textContent = '—';
    candles = [];
    draw();
    message('اتصال API برقرار نیست. آدرس API را تنظیم و دوباره تلاش کنید.');
  }

  async function getJson(path) {
    const headers = apiKey ? { 'X-API-Key': apiKey } : {};
    const response = await fetch(apiBase + path, { cache: 'no-store', headers });
    if (!response.ok) throw new Error('HTTP ' + response.status + ' در ' + path);
    return response.json();
  }

  async function refresh() {
    if (refreshInProgress) return;
    if (!apiBase) { showOffline('API تنظیم نشده'); return; }
    refreshInProgress = true;
    const requestStartedAt = performance.now();
    setRefreshState(true);
    $('connectionDetail').textContent = 'در حال اتصال…';
    try {
      const [health, latest, candleData, analysis, multiAnalysis] = await Promise.all([
        getJson('/health'),
        getJson('/latest?symbol=XAUUSD'),
        getJson('/candles?symbol=XAUUSD&timeframe=' + timeframe + '&count=120'),
        getJson('/analysis?symbol=XAUUSD&timeframe=' + timeframe + '&count=300'),
        getJson('/multi-analysis?symbol=XAUUSD&count=300')
      ]);
      if (!health.connected) throw new Error('ترمینال MT5 وصل نیست');
      const diagnostic = health.diagnostics || {};
      $('bridgeHealth').textContent = diagnostic.status === 'healthy' ? 'سالم' : 'نیازمند بررسی';
      $('bridgeHealth').style.color = diagnostic.status === 'healthy' ? 'var(--green)' : 'var(--red)';
      const warningMap = {
        'MT5 terminal is not connected': 'ترمینال MT5 قطع است',
        'No logged-in MT5 account detected': 'حساب MT5 وارد نشده',
        'Tick age is unavailable': 'سن قیمت در دسترس نیست'
      };
      const warnings = Array.isArray(diagnostic.warnings) ? diagnostic.warnings.map(item => warningMap[item] || item) : [];
      $('healthWarnings').textContent = warnings.length ? warnings.join('؛ ') : 'بدون هشدار';
      $('healthWarnings').style.color = warnings.length ? 'var(--red)' : 'var(--green)';
      $('connection').textContent = 'وصل';
      $('connection').style.color = 'var(--green)';
      const freshness = latest.tick_freshness || 'unknown';
      const freshnessFa = { fresh: 'تازه', delayed: 'با تأخیر', stale: 'کهنه', unknown: 'نامشخص', clock_mismatch: 'اختلاف ساعت' };
      $('connectionDetail').textContent = (health.terminal || 'MT5 connected') + ' | قیمت: ' + (freshnessFa[freshness] || freshness) + ' (' + (latest.tick_age_seconds == null ? '—' : latest.tick_age_seconds + 's') + ')';
      $('modeBadge').textContent = '● داده MT5 · فقط خواندنی';
      $('symbol').textContent = latest.symbol || 'XAUUSD';
      $('price').textContent = safeNumber(latest.bid, 2);
      $('tickAge').textContent = latest.tick_age_seconds == null ? '—' : latest.tick_age_seconds;
      $('quoteTime').textContent = formatUtc(latest.time);
      $('dashboardUpdate').textContent = new Date().toISOString().replace('T', ' ').slice(0, 19);
      $('apiLatency').textContent = Math.round(performance.now() - requestStartedAt);
      $('ask').textContent = 'Ask: ' + safeNumber(latest.ask, 2);
      const askNumber = latest.ask === null || latest.ask === undefined || latest.ask === '' ? NaN : Number(latest.ask);
      const bidNumber = latest.bid === null || latest.bid === undefined || latest.bid === '' ? NaN : Number(latest.bid);
      const spread = askNumber - bidNumber;
      $('spreadValue').textContent = Number.isFinite(askNumber) && Number.isFinite(bidNumber) && Number.isFinite(spread) ? spread.toFixed(2) : '—';
      $('tfValue').textContent = timeframe;
      const receivedCandles = Array.isArray(candleData.candles) ? candleData.candles : [];
      candles = receivedCandles.filter(isValidCandle);
      draw();
      message('کندل‌های معتبر MT5: ' + candles.length + ' از ' + receivedCandles.length + ' | تایم: ' + timeframe);
      const signalMap = { BUY_BIAS: 'BUY BIAS · تمایل خرید', SELL_BIAS: 'SELL BIAS · تمایل فروش', WAIT: 'WAIT · انتظار' };
      $('signal').textContent = signalMap[analysis.signal] || 'WAIT';
      $('signal').style.color = analysis.signal === 'BUY_BIAS' ? 'var(--green)' : analysis.signal === 'SELL_BIAS' ? 'var(--red)' : 'var(--muted)';
      $('signalNote').textContent = (analysis.reasons || []).join(' | ') || analysis.disclaimer || 'تحلیل در دسترس نیست.';
      const combined = multiAnalysis.combined || {};
      const multiMap = {
        aligned_bullish: 'هم‌جهت صعودی',
        aligned_bearish: 'هم‌جهت نزولی',
        conflict: 'تعارض؛ انتظار',
        higher_timeframe_conflict: 'تعارض M15/H1',
        higher_timeframes_bullish: 'تمایل بالاتر صعودی؛ بدون تأیید M5',
        higher_timeframes_bearish: 'تمایل بالاتر نزولی؛ بدون تأیید M5',
        mixed: 'ترکیبی؛ انتظار',
        unavailable: 'داده ناکافی'
      };
      $('multiSignal').textContent = multiMap[combined.alignment] || 'نامشخص';
      const indicators = analysis.indicators || {};
      $('rsi').textContent = safeNumber(indicators.rsi14, 1);
      $('ema20').textContent = safeNumber(indicators.ema20);
      $('ema50').textContent = safeNumber(indicators.ema50);
      $('atr').textContent = safeNumber(indicators.atr14);
      $('atrPercent').textContent = Number.isFinite(Number(indicators.atr_percent_of_price)) ? safeNumber(indicators.atr_percent_of_price, 4) + '%' : '—';
    } catch (error) {
      showOffline(error.message || 'خطای اتصال');
    } finally {
      refreshInProgress = false;
      setRefreshState(false);
    }
  }

  function draw() {
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(280, rect.width);
    const height = 220;
    canvas.width = width * dpr; canvas.height = height * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.strokeStyle = '#24344b'; ctx.lineWidth = 1;
    for (let i = 0; i < 5; i++) {
      const y = 10 + (height - 20) * i / 4;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
    }
    if (!candles.length) {
      ctx.fillStyle = '#91a4bd'; ctx.textAlign = 'center';
      ctx.fillText('داده واقعی در انتظار اتصال API', width / 2, height / 2);
      return;
    }
    const min = Math.min(...candles.map(c => Number(c.low)));
    const max = Math.max(...candles.map(c => Number(c.high)));
    const span = max - min || 1;
    const pad = 8, step = (width - 2 * pad) / candles.length, body = Math.max(2, step * .58);
    const y = value => 10 + (max - value) / span * (height - 20);
    candles.forEach((c, i) => {
      const open = Number(c.open), close = Number(c.close), high = Number(c.high), low = Number(c.low);
      const x = pad + i * step + step / 2;
      ctx.strokeStyle = ctx.fillStyle = close >= open ? '#32d296' : '#ff6b78';
      ctx.beginPath(); ctx.moveTo(x, y(high)); ctx.lineTo(x, y(low)); ctx.stroke();
      const top = y(Math.max(open, close)), bottom = y(Math.min(open, close));
      ctx.fillRect(x - body / 2, top, body, Math.max(1, bottom - top));
    });
  }

  function normalizeApiBase(value) {
    const trimmed = value.trim();
    if (!trimmed) return '';
    let parsed;
    try { parsed = new URL(trimmed); } catch (_) { throw new Error('آدرس API معتبر نیست.'); }
    if (!['http:', 'https:'].includes(parsed.protocol) || !parsed.hostname || parsed.username || parsed.password || parsed.search || parsed.hash) {
      throw new Error('آدرس API باید HTTP/HTTPS معتبر باشد و اطلاعات ورود، query یا fragment نداشته باشد.');
    }
    return parsed.href.replace(/\/$/, '');
  }

  $('settingsBtn').addEventListener('click', () => {
    const entered = prompt('آدرس پایه API (مثلاً http://IP-VPS:8000). خالی کردن آن اتصال را غیرفعال می‌کند:', apiBase);
    if (entered === null) return;
    try { apiBase = normalizeApiBase(entered); }
    catch (error) { alert(error.message); return; }
    if (apiBase) localStorage.setItem('arvanApiBase', apiBase);
    else localStorage.removeItem('arvanApiBase');
    const enteredKey = prompt('کلید API (اگر روی سرور ARVAN_API_KEY تنظیم شده است وارد کنید؛ در غیر این صورت خالی بگذارید):', apiKey);
    if (enteredKey !== null) {
      apiKey = enteredKey.trim();
      if (apiKey) sessionStorage.setItem('arvanApiKey', apiKey);
      else sessionStorage.removeItem('arvanApiKey');
    }
    refresh();
  });
  $('refreshBtn').addEventListener('click', refresh);
  host.querySelectorAll('[data-tf]').forEach(button => button.addEventListener('click', () => {
    timeframe = button.dataset.tf;
    $('tfValue').textContent = timeframe;
    host.querySelectorAll('[data-tf]').forEach(b => b.style.borderColor = b === button ? 'var(--accent)' : 'var(--line)');
    refresh();
  }));
  window.addEventListener('resize', draw);
  // Refresh quietly every 30 seconds; the guard prevents overlapping requests.
  window.setInterval(refresh, 30000);
  showOffline(apiBase ? 'منتظر اتصال API' : 'API تنظیم نشده');
})();
