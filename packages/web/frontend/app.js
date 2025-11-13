// Upbit Trading Bot - Frontend App

let apiUrl = localStorage.getItem('apiUrl') || 'http://localhost:8000';
let ws = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('apiUrlInput').value = apiUrl;
    connectWebSocket();
    loadAllData();
    setupAutoRefresh();
});

// WebSocket Connection
function connectWebSocket() {
    const wsUrl = apiUrl.replace('http', 'ws') + '/ws';

    if (ws) {
        ws.close();
    }

    ws = new WebSocket(wsUrl);

    ws.onopen = () => {
        console.log('WebSocket connected');
        updateConnectionStatus(true);
    };

    ws.onclose = () => {
        console.log('WebSocket disconnected');
        updateConnectionStatus(false);
        setTimeout(connectWebSocket, 5000);
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleWebSocketMessage(data);
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        updateConnectionStatus(false);
    };
}

function updateConnectionStatus(connected) {
    const status = document.getElementById('connectionStatus');
    if (connected) {
        status.textContent = '연결됨';
        status.classList.remove('disconnected');
    } else {
        status.textContent = '연결 끊김';
        status.classList.add('disconnected');
    }
}

function handleWebSocketMessage(data) {
    console.log('WebSocket message:', data);

    if (data.type === 'notification') {
        addNotification(data);
    } else if (data.type === 'price_update') {
        updatePrice(data);
    } else if (data.type === 'trade_update') {
        loadTrades();
    }
}

// API Functions
async function fetchAPI(endpoint, options = {}) {
    try {
        const response = await fetch(apiUrl + endpoint, options);
        if (!response.ok) {
            throw new Error(`API request failed: ${response.status}`);
        }
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showNotification('error', 'API 오류', error.message);
        return null;
    }
}

// Tab Switching
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });
    event.target.classList.add('active');

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');

    // Load data for specific tabs
    if (tabName === 'strategies') {
        loadStrategiesList();
    } else if (tabName === 'backtest') {
        loadBacktestHistory();
        loadStrategyOptions();
    } else if (tabName === 'api') {
        loadAPIExplorer();
    }
}

// Load All Data
async function loadAllData() {
    await Promise.all([
        loadPortfolio(),
        loadPrices(),
        loadStrategiesSummary(),
        loadTrades(),
        loadNotifications()
    ]);
}

// Portfolio
async function loadPortfolio() {
    const data = await fetchAPI('/api/portfolio/current');
    const container = document.getElementById('portfolio');

    if (data) {
        container.innerHTML = `
            <div class="stat">
                <span class="stat-label">총 자산</span>
                <span class="stat-value">${(data.total_value || 0).toLocaleString()} KRW</span>
            </div>
            <div class="stat">
                <span class="stat-label">현금</span>
                <span class="stat-value">${(data.total_krw || 0).toLocaleString()} KRW</span>
            </div>
            <div class="stat">
                <span class="stat-label">암호화폐</span>
                <span class="stat-value">${(data.total_crypto_value || 0).toLocaleString()} KRW</span>
            </div>
            <div class="stat">
                <span class="stat-label">보유 종목</span>
                <span class="stat-value">${(data.holdings || []).length}개</span>
            </div>
        `;
    }
}

// Prices
async function loadPrices() {
    const data = await fetchAPI('/api/market/prices?tickers=KRW-BTC,KRW-ETH,KRW-XRP');
    const container = document.getElementById('prices');

    if (data && data.prices) {
        let html = '';
        for (const [ticker, price] of Object.entries(data.prices)) {
            html += `
                <div class="stat">
                    <span class="stat-label">${ticker}</span>
                    <span class="stat-value">${(price || 0).toLocaleString()} KRW</span>
                </div>
            `;
        }
        container.innerHTML = html;
    }
}

// Strategies Summary
async function loadStrategiesSummary() {
    const data = await fetchAPI('/api/strategies/');
    const container = document.getElementById('strategies-summary');

    if (data && data.strategies) {
        if (data.strategies.length === 0) {
            container.innerHTML = '<p style="color: #8b98a5;">활성 전략 없음</p>';
        } else {
            let html = '';
            data.strategies.forEach(strategy => {
                html += `
                    <div class="stat">
                        <span class="stat-label">${strategy.name}</span>
                        <span class="stat-value">${strategy.ticker}</span>
                    </div>
                `;
            });
            container.innerHTML = html;
        }
    }
}

// Strategies List (Full)
async function loadStrategiesList() {
    const data = await fetchAPI('/api/strategies/');
    const container = document.getElementById('strategies-list');

    if (data && data.strategies) {
        if (data.strategies.length === 0) {
            container.innerHTML = '<p style="color: #8b98a5; text-align: center; padding: 40px;">활성 전략이 없습니다. 전략을 추가해보세요.</p>';
        } else {
            let html = '';
            data.strategies.forEach(strategy => {
                html += `
                    <div class="strategy-card">
                        <div class="strategy-header">
                            <div>
                                <div class="strategy-name">${strategy.name}</div>
                                <div style="color: #8b98a5; font-size: 13px; margin-top: 5px;">${strategy.ticker}</div>
                            </div>
                            <div>
                                <span class="strategy-status active">활성</span>
                            </div>
                        </div>
                        <div class="action-buttons">
                            <button class="btn btn-small" onclick="checkStrategySignal('${strategy.name}_${strategy.ticker}')">시그널 확인</button>
                            <button class="btn btn-small btn-danger" onclick="removeStrategy('${strategy.name}_${strategy.ticker}')">삭제</button>
                        </div>
                    </div>
                `;
            });
            container.innerHTML = html;
        }
    }
}

// Trades
async function loadTrades() {
    const data = await fetchAPI('/api/trading/trades?limit=10');
    const container = document.getElementById('trades');

    if (data && data.trades) {
        if (data.trades.length === 0) {
            container.innerHTML = '<p style="color: #8b98a5;">거래 내역 없음</p>';
        } else {
            let html = '<table><thead><tr><th>시간</th><th>코인</th><th>구분</th><th>가격</th><th>수량</th><th>금액</th><th>수익률</th></tr></thead><tbody>';
            data.trades.forEach(trade => {
                const pl = trade.profit_loss_percent;
                const plClass = pl > 0 ? 'positive' : pl < 0 ? 'negative' : '';
                const plText = pl ? `${pl.toFixed(2)}%` : '-';
                const time = new Date(trade.created_at).toLocaleString('ko-KR');

                html += `
                    <tr>
                        <td>${time}</td>
                        <td>${trade.ticker}</td>
                        <td style="color: ${trade.side === 'buy' ? '#00ba7c' : '#f4212e'}">${trade.side.toUpperCase()}</td>
                        <td>${trade.price.toLocaleString()}</td>
                        <td>${trade.volume.toFixed(8)}</td>
                        <td>${trade.total_amount.toLocaleString()}</td>
                        <td class="${plClass}">${plText}</td>
                    </tr>
                `;
            });
            html += '</tbody></table>';
            container.innerHTML = html;
        }
    }
}

// Notifications
async function loadNotifications() {
    const data = await fetchAPI('/api/notifications/?limit=5');
    const container = document.getElementById('notifications');

    if (data && data.notifications) {
        if (data.notifications.length === 0) {
            container.innerHTML = '<p style="color: #8b98a5;">알림 없음</p>';
        } else {
            container.innerHTML = '';
            data.notifications.forEach(notif => {
                addNotificationToDOM(notif, container);
            });
        }
    }
}

function addNotification(notif) {
    const container = document.getElementById('notifications');
    addNotificationToDOM(notif, container);
}

function addNotificationToDOM(notif, container) {
    const div = document.createElement('div');
    div.className = `notification ${notif.severity}`;
    div.innerHTML = `
        <div class="notification-title">${notif.title}</div>
        <div class="notification-message">${notif.message}</div>
    `;
    container.insertBefore(div, container.firstChild);
}

function showNotification(severity, title, message) {
    addNotification({ severity, title, message });
}

// Trading Functions
async function executeBuy() {
    const ticker = document.getElementById('buyTicker').value;
    const amount = parseFloat(document.getElementById('buyAmount').value);

    if (!amount || amount <= 0) {
        showNotification('error', '입력 오류', '금액을 입력하세요.');
        return;
    }

    const confirmed = confirm(`${ticker}를 ${amount.toLocaleString()} KRW 매수하시겠습니까?`);
    if (!confirmed) return;

    const data = await fetchAPI('/api/trading/buy', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker, amount })
    });

    if (data && data.success) {
        showNotification('success', '매수 완료', `${ticker} 매수가 완료되었습니다.`);
        loadAllData();
    }
}

async function executeSell() {
    const ticker = document.getElementById('sellTicker').value;
    const volume = parseFloat(document.getElementById('sellVolume').value) || null;

    const confirmed = confirm(`${ticker}를 ${volume ? volume + '개' : '전체'} 매도하시겠습니까?`);
    if (!confirmed) return;

    const data = await fetchAPI('/api/trading/sell', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker, volume })
    });

    if (data && data.success) {
        showNotification('success', '매도 완료', `${ticker} 매도가 완료되었습니다.`);
        loadAllData();
    }
}

// Strategy Functions
async function loadStrategiesFromConfig() {
    const data = await fetchAPI('/api/strategies/load-from-config', {
        method: 'POST'
    });

    if (data && data.success) {
        showNotification('success', '전략 로드 완료', `${data.strategies.length}개의 전략이 로드되었습니다.`);
        loadStrategiesList();
    }
}

async function checkStrategySignal(strategyName) {
    const data = await fetchAPI(`/api/strategies/${strategyName}/signal`);

    if (data) {
        const message = `시그널: ${data.signal}\n이유: ${data.reason}`;
        showNotification('info', `${strategyName} 시그널`, message);
    }
}

async function removeStrategy(strategyName) {
    const confirmed = confirm(`${strategyName} 전략을 삭제하시겠습니까?`);
    if (!confirmed) return;

    const response = await fetch(`${apiUrl}/api/strategies/${strategyName}`, {
        method: 'DELETE'
    });

    if (response.ok) {
        showNotification('success', '전략 삭제', `${strategyName} 전략이 삭제되었습니다.`);
        loadStrategiesList();
    }
}

async function createStrategy() {
    const strategyType = document.getElementById('strategyType').value;
    const ticker = document.getElementById('strategyTicker').value;
    const paramsText = document.getElementById('strategyParams').value;

    let params;
    try {
        params = JSON.parse(paramsText);
    } catch (e) {
        showNotification('error', '파라미터 오류', 'JSON 형식이 올바르지 않습니다.');
        return;
    }

    const data = await fetchAPI('/api/strategies/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            strategy_key: strategyType,
            ticker: ticker,
            params: params
        })
    });

    if (data && data.success) {
        showNotification('success', '전략 생성', '전략이 성공적으로 생성되었습니다.');
        closeModal('createStrategyModal');
        loadStrategiesList();
    }
}

// Backtest Functions
async function loadStrategyOptions() {
    const data = await fetchAPI('/api/strategies/');
    const select = document.getElementById('backtestStrategy');

    if (data && data.strategies) {
        let html = '<option value="">전략을 선택하세요</option>';
        data.strategies.forEach(strategy => {
            const name = `${strategy.name}_${strategy.ticker}`;
            html += `<option value="${name}">${strategy.name} (${strategy.ticker})</option>`;
        });
        select.innerHTML = html;
    }
}

async function runBacktest() {
    const strategyName = document.getElementById('backtestStrategy').value;
    const startDate = document.getElementById('backtestStartDate').value;
    const endDate = document.getElementById('backtestEndDate').value;

    if (!strategyName) {
        showNotification('error', '입력 오류', '전략을 선택하세요.');
        return;
    }

    showNotification('info', '백테스트 실행 중', '백테스트를 실행하고 있습니다...');

    const data = await fetchAPI('/api/backtest/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            strategy_name: strategyName,
            start_date: startDate,
            end_date: endDate
        })
    });

    if (data && data.success) {
        const results = data.results;
        const container = document.getElementById('backtestResults');

        container.innerHTML = `
            <div class="card" style="background: #1c1f23; margin-top: 20px;">
                <h3 style="margin-bottom: 15px;">백테스트 결과</h3>
                <div class="stat">
                    <span class="stat-label">수익률</span>
                    <span class="stat-value ${results.total_return_percent >= 0 ? 'positive' : 'negative'}">
                        ${results.total_return_percent.toFixed(2)}%
                    </span>
                </div>
                <div class="stat">
                    <span class="stat-label">총 거래 수</span>
                    <span class="stat-value">${results.total_trades}회</span>
                </div>
                <div class="stat">
                    <span class="stat-label">승률</span>
                    <span class="stat-value">${results.win_rate.toFixed(2)}%</span>
                </div>
                <div class="stat">
                    <span class="stat-label">최대 손실(MDD)</span>
                    <span class="stat-value negative">${results.max_drawdown.toFixed(2)}%</span>
                </div>
                <div class="stat">
                    <span class="stat-label">샤프 비율</span>
                    <span class="stat-value">${results.sharpe_ratio.toFixed(2)}</span>
                </div>
            </div>
        `;

        showNotification('success', '백테스트 완료', `수익률: ${results.total_return_percent.toFixed(2)}%`);
        loadBacktestHistory();
    }
}

async function loadBacktestHistory() {
    const data = await fetchAPI('/api/backtest/results?limit=10');
    const container = document.getElementById('backtestHistory');

    if (data && data.results) {
        if (data.results.length === 0) {
            container.innerHTML = '<p style="color: #8b98a5;">백테스트 결과 없음</p>';
        } else {
            let html = '<table><thead><tr><th>전략</th><th>코인</th><th>수익률</th><th>승률</th><th>거래수</th><th>날짜</th></tr></thead><tbody>';
            data.results.forEach(result => {
                html += `
                    <tr>
                        <td>${result.strategy_name}</td>
                        <td>${result.ticker}</td>
                        <td class="${result.total_return_percent >= 0 ? 'positive' : 'negative'}">
                            ${result.total_return_percent.toFixed(2)}%
                        </td>
                        <td>${result.win_rate.toFixed(2)}%</td>
                        <td>${result.total_trades}</td>
                        <td>${new Date(result.created_at).toLocaleDateString('ko-KR')}</td>
                    </tr>
                `;
            });
            html += '</tbody></table>';
            container.innerHTML = html;
        }
    }
}

// API Explorer
function loadAPIExplorer() {
    const container = document.getElementById('apiEndpoints');

    const endpoints = [
        { method: 'GET', url: '/api/market/tickers', desc: '모든 티커 조회' },
        { method: 'GET', url: '/api/market/price/KRW-BTC', desc: 'BTC 가격 조회' },
        { method: 'GET', url: '/api/portfolio/current', desc: '포트폴리오 조회' },
        { method: 'GET', url: '/api/strategies/', desc: '전략 목록 조회' },
        { method: 'POST', url: '/api/strategies/load-from-config', desc: '설정에서 전략 로드' },
        { method: 'GET', url: '/api/trading/trades', desc: '거래 내역 조회' },
        { method: 'GET', url: '/api/notifications/', desc: '알림 조회' }
    ];

    let html = '';
    endpoints.forEach(endpoint => {
        html += `
            <div class="api-explorer">
                <div style="margin-bottom: 10px;">
                    <span class="api-method ${endpoint.method.toLowerCase()}">${endpoint.method}</span>
                    <span class="api-url">${endpoint.url}</span>
                </div>
                <div style="color: #8b98a5; font-size: 13px; margin-bottom: 10px;">${endpoint.desc}</div>
                <button class="btn btn-small" onclick="testAPI('${endpoint.method}', '${endpoint.url}')">테스트</button>
            </div>
        `;
    });

    container.innerHTML = html;
}

async function testAPI(method, url) {
    const options = method === 'POST' ? { method: 'POST' } : {};
    const data = await fetchAPI(url, options);

    if (data) {
        const resultDiv = document.createElement('div');
        resultDiv.className = 'json-viewer';
        resultDiv.textContent = JSON.stringify(data, null, 2);

        const explorer = event.target.parentElement;
        const existing = explorer.querySelector('.json-viewer');
        if (existing) {
            existing.remove();
        }
        explorer.appendChild(resultDiv);
    }
}

// Modal Functions
function openCreateStrategyModal() {
    document.getElementById('createStrategyModal').classList.add('active');
}

function openSettings() {
    document.getElementById('settingsModal').classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

function saveSettings() {
    const newUrl = document.getElementById('apiUrlInput').value;
    apiUrl = newUrl;
    localStorage.setItem('apiUrl', apiUrl);
    closeModal('settingsModal');
    connectWebSocket();
    loadAllData();
    showNotification('success', '설정 저장', 'API 서버 URL이 저장되었습니다.');
}

// Auto Refresh
function setupAutoRefresh() {
    setInterval(() => {
        if (document.getElementById('dashboard-tab').classList.contains('active')) {
            loadAllData();
        }
    }, 30000); // 30 seconds
}

// Close modals when clicking outside
window.onclick = function(event) {
    if (event.target.classList.contains('modal')) {
        event.target.classList.remove('active');
    }
}
