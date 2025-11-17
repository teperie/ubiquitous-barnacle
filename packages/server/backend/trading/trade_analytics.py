"""
Trade Analytics and Performance Tracking
Real-time analytics for automated trading sessions
"""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)


@dataclass
class TradeStats:
    """Statistics for a single trade"""
    trade_id: str
    ticker: str
    pattern_type: str
    entry_price: float
    entry_time: datetime
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    exit_reason: Optional[str] = None
    profit_krw: Optional[float] = None
    profit_pct: Optional[float] = None
    holding_seconds: Optional[int] = None
    status: str = "open"  # open, closed, cancelled


@dataclass
class SessionMetrics:
    """Metrics for a trading session"""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None

    # Trade counts
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    breakeven_trades: int = 0

    # Pattern breakdown
    pattern_a_trades: int = 0
    pattern_b_trades: int = 0
    pattern_c_trades: int = 0

    # Exit breakdown
    tp_exits: int = 0
    sl_exits: int = 0
    time_exits: int = 0
    manual_exits: int = 0

    # Financial metrics
    total_profit_krw: float = 0.0
    total_loss_krw: float = 0.0
    net_profit_krw: float = 0.0
    total_profit_pct: float = 0.0

    # Performance metrics
    win_rate: float = 0.0
    avg_win_krw: float = 0.0
    avg_loss_krw: float = 0.0
    profit_factor: float = 0.0  # gross profit / gross loss
    avg_holding_seconds: float = 0.0

    # Risk metrics
    max_drawdown: float = 0.0
    max_consecutive_losses: int = 0

    # Per-pattern metrics
    pattern_metrics: Dict = field(default_factory=lambda: {
        "A": {"trades": 0, "wins": 0, "win_rate": 0.0, "avg_profit": 0.0},
        "B": {"trades": 0, "wins": 0, "win_rate": 0.0, "avg_profit": 0.0},
        "C": {"trades": 0, "wins": 0, "win_rate": 0.0, "avg_profit": 0.0},
    })

    # Ticker metrics
    ticker_metrics: Dict = field(default_factory=dict)

    trades: List[TradeStats] = field(default_factory=list)


class TradeAnalytics:
    """
    Real-time trade analytics and performance tracking

    Responsibilities:
    - Track individual trades
    - Calculate session metrics
    - Monitor drawdown and risk metrics
    - Generate performance reports
    - Identify pattern performance
    """

    def __init__(self):
        """Initialize analytics"""
        self.session_metrics: Dict[str, SessionMetrics] = {}
        self.trade_history: Dict[str, List[TradeStats]] = defaultdict(list)

        logger.info("[TradeAnalytics] Initialized")

    # ============================================================================
    # Session Management
    # ============================================================================

    def create_session(self, session_id: str) -> SessionMetrics:
        """Create new trading session metrics"""
        metrics = SessionMetrics(
            session_id=session_id,
            start_time=datetime.now()
        )
        self.session_metrics[session_id] = metrics
        logger.info(f"[TradeAnalytics] Session created: {session_id}")
        return metrics

    def end_session(self, session_id: str) -> Optional[SessionMetrics]:
        """End trading session and finalize metrics"""
        metrics = self.session_metrics.get(session_id)
        if not metrics:
            logger.warning(f"[TradeAnalytics] Session not found: {session_id}")
            return None

        metrics.end_time = datetime.now()
        logger.info(f"[TradeAnalytics] Session ended: {session_id}")
        return metrics

    # ============================================================================
    # Trade Recording
    # ============================================================================

    def record_entry(
        self,
        session_id: str,
        trade_id: str,
        ticker: str,
        pattern_type: str,
        entry_price: float,
    ) -> None:
        """Record trade entry"""
        metrics = self.session_metrics.get(session_id)
        if not metrics:
            logger.warning(f"[TradeAnalytics] Session not found: {session_id}")
            return

        trade = TradeStats(
            trade_id=trade_id,
            ticker=ticker,
            pattern_type=pattern_type,
            entry_price=entry_price,
            entry_time=datetime.now(),
        )

        metrics.total_trades += 1
        metrics.trades.append(trade)
        self.trade_history[session_id].append(trade)

        # Update pattern count
        if pattern_type == "A":
            metrics.pattern_a_trades += 1
        elif pattern_type == "B":
            metrics.pattern_b_trades += 1
        elif pattern_type == "C":
            metrics.pattern_c_trades += 1

        logger.debug(f"[TradeAnalytics] Entry recorded: {ticker} {pattern_type}")

    def record_exit(
        self,
        session_id: str,
        trade_id: str,
        exit_price: float,
        exit_reason: str,
    ) -> Optional[TradeStats]:
        """Record trade exit and calculate P/L"""
        metrics = self.session_metrics.get(session_id)
        if not metrics:
            logger.warning(f"[TradeAnalytics] Session not found: {session_id}")
            return None

        # Find the trade
        trade = None
        for t in metrics.trades:
            if t.trade_id == trade_id:
                trade = t
                break

        if not trade:
            logger.warning(f"[TradeAnalytics] Trade not found: {trade_id}")
            return None

        # Update trade
        trade.exit_price = exit_price
        trade.exit_time = datetime.now()
        trade.exit_reason = exit_reason
        trade.status = "closed"

        # Calculate P/L
        trade.profit_pct = (exit_price - trade.entry_price) / trade.entry_price
        trade.profit_krw = (exit_price - trade.entry_price) * (
            trade.entry_price * 1000  # Approximate volume from entry price
        )

        # Calculate holding time
        holding_time = trade.exit_time - trade.entry_time
        trade.holding_seconds = int(holding_time.total_seconds())

        # Update session metrics
        self._update_session_metrics(metrics, trade, exit_reason)

        logger.debug(
            f"[TradeAnalytics] Exit recorded: {trade.ticker} "
            f"P/L {trade.profit_pct:.2%}"
        )

        return trade

    def _update_session_metrics(
        self,
        metrics: SessionMetrics,
        trade: TradeStats,
        exit_reason: str,
    ) -> None:
        """Update session metrics after trade exit"""
        # Determine exit type
        if exit_reason == "take_profit":
            metrics.tp_exits += 1
        elif exit_reason == "stop_loss":
            metrics.sl_exits += 1
        elif exit_reason == "time_limit":
            metrics.time_exits += 1
        else:
            metrics.manual_exits += 1

        # Update win/loss metrics
        if trade.profit_pct > 0:
            metrics.winning_trades += 1
            metrics.total_profit_krw += trade.profit_krw
        elif trade.profit_pct < 0:
            metrics.losing_trades += 1
            metrics.total_loss_krw += abs(trade.profit_krw)
        else:
            metrics.breakeven_trades += 1

        # Update net profit
        metrics.net_profit_krw = metrics.total_profit_krw - metrics.total_loss_krw

        # Update pattern metrics
        pattern = trade.pattern_type
        if pattern in metrics.pattern_metrics:
            p_metrics = metrics.pattern_metrics[pattern]
            p_metrics["trades"] += 1
            if trade.profit_pct > 0:
                p_metrics["wins"] += 1
            p_metrics["win_rate"] = (
                p_metrics["wins"] / p_metrics["trades"]
                if p_metrics["trades"] > 0
                else 0.0
            )

        # Update ticker metrics
        if trade.ticker not in metrics.ticker_metrics:
            metrics.ticker_metrics[trade.ticker] = {
                "trades": 0,
                "wins": 0,
                "win_rate": 0.0,
                "total_profit": 0.0,
            }

        t_metrics = metrics.ticker_metrics[trade.ticker]
        t_metrics["trades"] += 1
        if trade.profit_pct > 0:
            t_metrics["wins"] += 1
        t_metrics["win_rate"] = (
            t_metrics["wins"] / t_metrics["trades"]
            if t_metrics["trades"] > 0
            else 0.0
        )
        t_metrics["total_profit"] += trade.profit_krw

    # ============================================================================
    # Analytics and Reporting
    # ============================================================================

    def calculate_metrics(self, session_id: str) -> Optional[SessionMetrics]:
        """Calculate comprehensive session metrics"""
        metrics = self.session_metrics.get(session_id)
        if not metrics:
            return None

        if metrics.total_trades == 0:
            logger.warning(f"[TradeAnalytics] No trades for session: {session_id}")
            return metrics

        # Win rate
        metrics.win_rate = (
            metrics.winning_trades / metrics.total_trades
            if metrics.total_trades > 0
            else 0.0
        )

        # Average win/loss
        metrics.avg_win_krw = (
            metrics.total_profit_krw / metrics.winning_trades
            if metrics.winning_trades > 0
            else 0.0
        )
        metrics.avg_loss_krw = (
            metrics.total_loss_krw / metrics.losing_trades
            if metrics.losing_trades > 0
            else 0.0
        )

        # Profit factor
        metrics.profit_factor = (
            metrics.total_profit_krw / metrics.total_loss_krw
            if metrics.total_loss_krw > 0
            else 0.0 if metrics.total_profit_krw == 0 else float('inf')
        )

        # Average holding time
        holding_times = [
            t.holding_seconds for t in metrics.trades
            if t.holding_seconds is not None
        ]
        metrics.avg_holding_seconds = (
            statistics.mean(holding_times) if holding_times else 0.0
        )

        # Max drawdown
        metrics.max_drawdown = self._calculate_max_drawdown(metrics.trades)

        # Consecutive losses
        metrics.max_consecutive_losses = self._calculate_max_consecutive_losses(
            metrics.trades
        )

        # Update pattern metrics with averages
        for pattern, p_metrics in metrics.pattern_metrics.items():
            if p_metrics["trades"] > 0:
                pattern_trades = [
                    t for t in metrics.trades
                    if t.pattern_type == pattern and t.status == "closed"
                ]
                if pattern_trades:
                    avg_profit = sum(
                        t.profit_krw for t in pattern_trades
                    ) / len(pattern_trades)
                    p_metrics["avg_profit"] = avg_profit

        logger.info(
            f"[TradeAnalytics] Metrics calculated: "
            f"Trades: {metrics.total_trades}, "
            f"Win Rate: {metrics.win_rate:.1%}, "
            f"Net P/L: {metrics.net_profit_krw:.0f} KRW"
        )

        return metrics

    def _calculate_max_drawdown(self, trades: List[TradeStats]) -> float:
        """Calculate maximum drawdown from equity curve"""
        if not trades:
            return 0.0

        equity = 0.0
        peak = 0.0
        max_dd = 0.0

        for trade in trades:
            if trade.status == "closed" and trade.profit_krw is not None:
                equity += trade.profit_krw
                if equity > peak:
                    peak = equity

                drawdown = (peak - equity) / peak if peak > 0 else 0.0
                if drawdown > max_dd:
                    max_dd = drawdown

        return max_dd

    def _calculate_max_consecutive_losses(
        self,
        trades: List[TradeStats]
    ) -> int:
        """Calculate maximum consecutive losing trades"""
        max_consecutive = 0
        current_consecutive = 0

        for trade in trades:
            if trade.status == "closed" and trade.profit_pct is not None:
                if trade.profit_pct < 0:
                    current_consecutive += 1
                    max_consecutive = max(max_consecutive, current_consecutive)
                else:
                    current_consecutive = 0

        return max_consecutive

    def get_session_summary(self, session_id: str) -> Dict:
        """Get comprehensive session summary"""
        metrics = self.calculate_metrics(session_id)
        if not metrics:
            return {}

        return {
            "session_id": session_id,
            "status": "running" if metrics.end_time is None else "completed",
            "start_time": metrics.start_time.isoformat(),
            "end_time": metrics.end_time.isoformat() if metrics.end_time else None,
            "duration_seconds": (
                int((metrics.end_time - metrics.start_time).total_seconds())
                if metrics.end_time
                else None
            ),
            "trades": {
                "total": metrics.total_trades,
                "winning": metrics.winning_trades,
                "losing": metrics.losing_trades,
                "breakeven": metrics.breakeven_trades,
                "win_rate": f"{metrics.win_rate:.1%}",
            },
            "patterns": {
                "A": {
                    "trades": metrics.pattern_a_trades,
                    "win_rate": f"{metrics.pattern_metrics['A']['win_rate']:.1%}",
                    "avg_profit": f"{metrics.pattern_metrics['A']['avg_profit']:.0f} KRW",
                },
                "B": {
                    "trades": metrics.pattern_b_trades,
                    "win_rate": f"{metrics.pattern_metrics['B']['win_rate']:.1%}",
                    "avg_profit": f"{metrics.pattern_metrics['B']['avg_profit']:.0f} KRW",
                },
                "C": {
                    "trades": metrics.pattern_c_trades,
                    "win_rate": f"{metrics.pattern_metrics['C']['win_rate']:.1%}",
                    "avg_profit": f"{metrics.pattern_metrics['C']['avg_profit']:.0f} KRW",
                },
            },
            "exits": {
                "take_profit": metrics.tp_exits,
                "stop_loss": metrics.sl_exits,
                "time_limit": metrics.time_exits,
                "manual": metrics.manual_exits,
            },
            "profitability": {
                "net_profit_krw": metrics.net_profit_krw,
                "total_profit_krw": metrics.total_profit_krw,
                "total_loss_krw": metrics.total_loss_krw,
                "avg_win_krw": metrics.avg_win_krw,
                "avg_loss_krw": metrics.avg_loss_krw,
                "profit_factor": f"{metrics.profit_factor:.2f}",
            },
            "risk": {
                "max_drawdown": f"{metrics.max_drawdown:.1%}",
                "max_consecutive_losses": metrics.max_consecutive_losses,
                "avg_holding_seconds": f"{metrics.avg_holding_seconds:.1f}s",
            },
            "tickers": {
                ticker: {
                    "trades": t_metrics["trades"],
                    "win_rate": f"{t_metrics['win_rate']:.1%}",
                    "total_profit": f"{t_metrics['total_profit']:.0f} KRW",
                }
                for ticker, t_metrics in metrics.ticker_metrics.items()
            },
        }

    def get_trade_list(
        self,
        session_id: str,
        status: Optional[str] = None,
    ) -> List[Dict]:
        """Get list of trades with optional filtering"""
        metrics = self.session_metrics.get(session_id)
        if not metrics:
            return []

        trades = metrics.trades
        if status:
            trades = [t for t in trades if t.status == status]

        return [
            {
                "trade_id": t.trade_id,
                "ticker": t.ticker,
                "pattern": t.pattern_type,
                "entry_price": t.entry_price,
                "exit_price": t.exit_price,
                "entry_time": t.entry_time.isoformat(),
                "exit_time": t.exit_time.isoformat() if t.exit_time else None,
                "exit_reason": t.exit_reason,
                "profit_krw": t.profit_krw,
                "profit_pct": f"{t.profit_pct:.2%}" if t.profit_pct else None,
                "holding_seconds": t.holding_seconds,
                "status": t.status,
            }
            for t in trades
        ]

    def get_pattern_performance(self, session_id: str) -> Dict:
        """Get detailed performance breakdown by pattern"""
        metrics = self.calculate_metrics(session_id)
        if not metrics:
            return {}

        return {
            "session_id": session_id,
            "patterns": {
                pattern: {
                    "total_trades": metrics[f"pattern_{pattern}_trades"],
                    "winning_trades": p_metrics["wins"],
                    "losing_trades": metrics[f"pattern_{pattern}_trades"] - p_metrics["wins"],
                    "win_rate": f"{p_metrics['win_rate']:.1%}",
                    "avg_profit": f"{p_metrics['avg_profit']:.0f} KRW",
                }
                for pattern, p_metrics in metrics.pattern_metrics.items()
            },
        }


# Global instance
_analytics: Optional[TradeAnalytics] = None


def get_trade_analytics() -> TradeAnalytics:
    """Get or create global trade analytics instance"""
    global _analytics
    if _analytics is None:
        _analytics = TradeAnalytics()
    return _analytics
