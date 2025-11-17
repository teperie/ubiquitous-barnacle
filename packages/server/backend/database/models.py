"""Database models"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
import enum

Base = declarative_base()


class OrderSide(str, enum.Enum):
    """Order side enumeration"""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, enum.Enum):
    """Order type enumeration"""
    MARKET = "market"
    LIMIT = "limit"


class OrderStatus(str, enum.Enum):
    """Order status enumeration"""
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    FAILED = "failed"


class TradingMode(str, enum.Enum):
    """Trading mode enumeration"""
    SIMULATION = "simulation"
    REAL = "real"


class Trade(Base):
    """Trade model"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    uuid = Column(String(100), unique=True, index=True, nullable=True)  # Upbit order UUID
    ticker = Column(String(20), nullable=False, index=True)
    side = Column(SQLEnum(OrderSide), nullable=False)
    order_type = Column(SQLEnum(OrderType), nullable=False)
    status = Column(SQLEnum(OrderStatus), nullable=False, default=OrderStatus.PENDING)
    price = Column(Float, nullable=False)  # Order price or execution price
    volume = Column(Float, nullable=False)  # Amount of cryptocurrency
    total_amount = Column(Float, nullable=False)  # Total in KRW
    fee = Column(Float, default=0.0)
    strategy_name = Column(String(100), nullable=True)
    trading_mode = Column(SQLEnum(TradingMode), nullable=False)
    profit_loss = Column(Float, nullable=True)  # Realized profit/loss
    profit_loss_percent = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    executed_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Trade {self.ticker} {self.side} {self.volume} @ {self.price}>"


class StrategyLog(Base):
    """Strategy execution log"""
    __tablename__ = "strategy_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    strategy_name = Column(String(100), nullable=False, index=True)
    ticker = Column(String(20), nullable=False)
    signal = Column(String(20), nullable=False)  # buy, sell, hold
    price = Column(Float, nullable=False)
    indicators = Column(Text, nullable=True)  # JSON string of indicator values
    message = Column(Text, nullable=True)
    executed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<StrategyLog {self.strategy_name} {self.signal} for {self.ticker}>"


class PortfolioSnapshot(Base):
    """Portfolio snapshot at a point in time"""
    __tablename__ = "portfolio_snapshots"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    total_krw = Column(Float, nullable=False)
    total_crypto_value = Column(Float, nullable=False)
    total_value = Column(Float, nullable=False)
    holdings = Column(Text, nullable=True)  # JSON string of current holdings
    profit_loss = Column(Float, nullable=True)
    profit_loss_percent = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f"<PortfolioSnapshot {self.total_value} KRW at {self.created_at}>"


class UltraFastPosition(Base):
    """Ultra Fast Scalping active position"""
    __tablename__ = "ultra_fast_positions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(50), nullable=False, index=True)
    ticker = Column(String(20), nullable=False, index=True)
    buy_price = Column(Float, nullable=False)
    buy_amount = Column(Float, nullable=False)  # KRW amount
    buy_time = Column(DateTime, nullable=False)

    # 현재 상태
    current_price = Column(Float, nullable=True)
    profit_pct = Column(Float, nullable=True)
    profit_krw = Column(Float, nullable=True)

    # 부분 매도 정보
    partial_sells = Column(Integer, default=0)  # 부분 매도 횟수
    total_sold_ratio = Column(Float, default=0.0)  # 총 매도 비율 (0.0 ~ 1.0)

    # 마지막 매도 정보
    sell_price = Column(Float, nullable=True)
    sell_time = Column(DateTime, nullable=True)
    sell_reason = Column(String(200), nullable=True)

    # 상태
    is_active = Column(Boolean, default=True, index=True)  # True: 보유중, False: 매도완료

    # 메타데이터
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<UltraFastPosition {self.ticker} session={self.session_id} active={self.is_active}>"


class BacktestResult(Base):
    """Backtest result"""
    __tablename__ = "backtest_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    strategy_name = Column(String(100), nullable=False, index=True)
    ticker = Column(String(20), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    initial_balance = Column(Float, nullable=False)
    final_balance = Column(Float, nullable=False)
    total_return = Column(Float, nullable=False)
    total_return_percent = Column(Float, nullable=False)
    total_trades = Column(Integer, nullable=False)
    winning_trades = Column(Integer, nullable=False)
    losing_trades = Column(Integer, nullable=False)
    win_rate = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    sharpe_ratio = Column(Float, nullable=True)
    parameters = Column(Text, nullable=True)  # JSON string of strategy parameters
    trade_history = Column(Text, nullable=True)  # JSON string of all trades
    equity_curve = Column(Text, nullable=True)  # JSON string of equity over time
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<BacktestResult {self.strategy_name} {self.total_return_percent:.2f}%>"


class Notification(Base):
    """Notification/Alert model"""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    event_type = Column(String(50), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="info")  # info, warning, error, success
    ticker = Column(String(20), nullable=True)
    read = Column(Boolean, default=False)
    data = Column(Text, nullable=True)  # Additional JSON data
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    def __repr__(self):
        return f"<Notification {self.event_type}: {self.title}>"


class SystemConfig(Base):
    """System configuration key-value store"""
    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<SystemConfig {self.key}={self.value}>"


class WebsocketTickData(Base):
    """WebSocket raw tick data (for real-time analysis)"""
    __tablename__ = "websocket_tick_data"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    trade_price = Column(Float, nullable=False)
    trade_volume = Column(Float, nullable=False)
    ask_bid = Column(String(5), nullable=False)  # 'ASK' or 'BID'
    sequential_id = Column(Integer, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<WebsocketTickData {self.ticker} {self.trade_price} @{self.timestamp}>"


class WebsocketAggregatedTick(Base):
    """5-second aggregated tick data"""
    __tablename__ = "websocket_aggregated_ticks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    open_price = Column(Float, nullable=False)
    high_price = Column(Float, nullable=False)
    low_price = Column(Float, nullable=False)
    close_price = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    trade_count = Column(Integer, nullable=False)
    buy_volume = Column(Float, nullable=False)
    sell_volume = Column(Float, nullable=False)
    fill_ratio = Column(Float, nullable=False)  # 매수 비율
    timestamp = Column(DateTime, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<WebsocketAggregatedTick {self.ticker} {self.close_price} @{self.timestamp}>"


class WebsocketTrade(Base):
    """WebSocket-based ultra-fast scalping trades"""
    __tablename__ = "websocket_trades"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(50), nullable=False, index=True)
    ticker = Column(String(20), nullable=False, index=True)
    entry_pattern = Column(String(20), nullable=False)  # Pattern A, B, C
    entry_price = Column(Float, nullable=False)
    entry_amount = Column(Float, nullable=False)  # KRW
    entry_time = Column(DateTime, nullable=False)

    # 매도 정보
    exit_price = Column(Float, nullable=True)
    exit_time = Column(DateTime, nullable=True)
    exit_reason = Column(String(200), nullable=True)

    # 수익/손실
    profit_krw = Column(Float, nullable=True)
    profit_pct = Column(Float, nullable=True)

    # 포지션 정보
    stop_loss = Column(Float, nullable=False)
    take_profit = Column(Float, nullable=False)
    holding_seconds = Column(Integer, nullable=True)
    max_holding_seconds = Column(Integer, nullable=False)

    # 상태
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<WebsocketTrade {self.ticker} {self.entry_pattern} session={self.session_id}>"


class AutomatedTradingSession(Base):
    """Automated trading session metadata"""
    __tablename__ = "automated_trading_sessions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    session_id = Column(String(50), unique=True, nullable=False, index=True)
    status = Column(String(20), nullable=False, default="running")  # running, paused, stopped, completed
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)

    # Configuration
    max_entries_per_coin = Column(Integer, default=2)
    position_size_pct = Column(Float, default=0.35)  # 35%
    take_profit_pct = Column(Float, default=0.01)  # 1%
    stop_loss_pct = Column(Float, default=-0.005)  # -0.5%
    max_holding_seconds = Column(Integer, default=40)

    # Session statistics
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    breakeven_trades = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)

    # Financial metrics
    total_profit_krw = Column(Float, default=0.0)
    total_loss_krw = Column(Float, default=0.0)
    net_profit_krw = Column(Float, default=0.0)

    # Pattern breakdown
    pattern_a_trades = Column(Integer, default=0)
    pattern_b_trades = Column(Integer, default=0)
    pattern_c_trades = Column(Integer, default=0)

    # Exit breakdown
    tp_exits = Column(Integer, default=0)
    sl_exits = Column(Integer, default=0)
    time_exits = Column(Integer, default=0)
    manual_exits = Column(Integer, default=0)

    # Risk metrics
    max_drawdown = Column(Float, default=0.0)
    profit_factor = Column(Float, default=0.0)
    avg_holding_seconds = Column(Float, default=0.0)
    max_consecutive_losses = Column(Integer, default=0)

    # Metadata
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AutomatedTradingSession {self.session_id} status={self.status}>"


class AutomatedTrade(Base):
    """Individual automated trade record with full analytics"""
    __tablename__ = "automated_trades"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    trade_id = Column(String(50), unique=True, nullable=False, index=True)
    session_id = Column(String(50), nullable=False, index=True)
    ticker = Column(String(20), nullable=False, index=True)

    # Entry details
    pattern_type = Column(String(1), nullable=False)  # A, B, C
    entry_price = Column(Float, nullable=False)
    entry_amount_krw = Column(Float, nullable=False)
    entry_time = Column(DateTime, nullable=False)

    # Entry indicators
    volume_ratio = Column(Float, nullable=True)  # Pattern-specific volume metrics
    fill_ratio = Column(Float, nullable=True)  # For Pattern A execution strength
    bid_pressure = Column(Float, nullable=True)  # For Pattern B orderbook pressure
    recovery_pct = Column(Float, nullable=True)  # For Pattern C V-recovery %

    # Exit details
    exit_price = Column(Float, nullable=True)
    exit_time = Column(DateTime, nullable=True)
    exit_reason = Column(String(50), nullable=True)  # take_profit, stop_loss, time_limit, manual

    # P/L metrics
    profit_krw = Column(Float, nullable=True)
    profit_pct = Column(Float, nullable=True)
    holding_seconds = Column(Integer, nullable=True)

    # Position parameters
    stop_loss_price = Column(Float, nullable=False)
    take_profit_price = Column(Float, nullable=False)
    max_holding_seconds = Column(Integer, nullable=False)

    # Status
    status = Column(String(20), nullable=False, default="open")  # open, closed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AutomatedTrade {self.trade_id} {self.ticker} {self.pattern_type} P/L={self.profit_pct:.2%}>"
