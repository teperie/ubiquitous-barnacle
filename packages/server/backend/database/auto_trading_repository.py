"""
Automated Trading Database Repository
Handles CRUD operations for automated trading data
"""

import logging
from typing import Optional, List, Dict
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

from backend.database.models import (
    AutomatedTradingSession,
    AutomatedTrade,
)

logger = logging.getLogger(__name__)


class AutoTradingRepository:
    """Repository for automated trading database operations"""

    def __init__(self, db: Session):
        """Initialize repository with database session"""
        self.db = db

    # ============================================================================
    # Automated Trading Session Operations
    # ============================================================================

    def create_session(
        self,
        session_id: str,
        max_entries_per_coin: int = 2,
        position_size_pct: float = 0.35,
        take_profit_pct: float = 0.01,
        stop_loss_pct: float = -0.005,
        max_holding_seconds: int = 40,
    ) -> AutomatedTradingSession:
        """Create new automated trading session"""
        session = AutomatedTradingSession(
            session_id=session_id,
            status="running",
            start_time=datetime.utcnow(),
            max_entries_per_coin=max_entries_per_coin,
            position_size_pct=position_size_pct,
            take_profit_pct=take_profit_pct,
            stop_loss_pct=stop_loss_pct,
            max_holding_seconds=max_holding_seconds,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        logger.info(f"[Repository] Session created: {session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[AutomatedTradingSession]:
        """Get session by ID"""
        return self.db.query(AutomatedTradingSession).filter(
            AutomatedTradingSession.session_id == session_id
        ).first()

    def update_session_status(
        self,
        session_id: str,
        status: str,
    ) -> Optional[AutomatedTradingSession]:
        """Update session status"""
        session = self.get_session(session_id)
        if not session:
            return None

        session.status = status
        if status in ("stopped", "completed"):
            session.end_time = datetime.utcnow()

        self.db.commit()
        self.db.refresh(session)
        logger.info(f"[Repository] Session {session_id} status updated: {status}")
        return session

    def update_session_metrics(
        self,
        session_id: str,
        metrics: Dict,
    ) -> Optional[AutomatedTradingSession]:
        """Update session with calculated metrics"""
        session = self.get_session(session_id)
        if not session:
            return None

        # Update all metrics from dict
        for key, value in metrics.items():
            if hasattr(session, key):
                setattr(session, key, value)

        self.db.commit()
        self.db.refresh(session)
        logger.debug(f"[Repository] Session metrics updated: {session_id}")
        return session

    def list_sessions(
        self,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[AutomatedTradingSession]:
        """List sessions with optional filtering"""
        query = self.db.query(AutomatedTradingSession)

        if status:
            query = query.filter(AutomatedTradingSession.status == status)

        return query.order_by(
            desc(AutomatedTradingSession.start_time)
        ).limit(limit).offset(offset).all()

    # ============================================================================
    # Automated Trade Operations
    # ============================================================================

    def create_trade(
        self,
        trade_id: str,
        session_id: str,
        ticker: str,
        pattern_type: str,
        entry_price: float,
        entry_amount_krw: float,
        stop_loss_price: float,
        take_profit_price: float,
        max_holding_seconds: int,
        entry_indicators: Optional[Dict] = None,
    ) -> AutomatedTrade:
        """Create new automated trade record"""
        trade = AutomatedTrade(
            trade_id=trade_id,
            session_id=session_id,
            ticker=ticker,
            pattern_type=pattern_type,
            entry_price=entry_price,
            entry_amount_krw=entry_amount_krw,
            entry_time=datetime.utcnow(),
            stop_loss_price=stop_loss_price,
            take_profit_price=take_profit_price,
            max_holding_seconds=max_holding_seconds,
            status="open",
        )

        # Store pattern-specific indicators
        if entry_indicators:
            if "volume_ratio" in entry_indicators:
                trade.volume_ratio = entry_indicators["volume_ratio"]
            if "fill_ratio" in entry_indicators:
                trade.fill_ratio = entry_indicators["fill_ratio"]
            if "bid_pressure" in entry_indicators:
                trade.bid_pressure = entry_indicators["bid_pressure"]
            if "recovery_pct" in entry_indicators:
                trade.recovery_pct = entry_indicators["recovery_pct"]

        self.db.add(trade)
        self.db.commit()
        self.db.refresh(trade)
        logger.info(f"[Repository] Trade created: {trade_id}")
        return trade

    def get_trade(self, trade_id: str) -> Optional[AutomatedTrade]:
        """Get trade by ID"""
        return self.db.query(AutomatedTrade).filter(
            AutomatedTrade.trade_id == trade_id
        ).first()

    def update_trade_exit(
        self,
        trade_id: str,
        exit_price: float,
        exit_reason: str,
        profit_krw: Optional[float] = None,
        profit_pct: Optional[float] = None,
        holding_seconds: Optional[int] = None,
    ) -> Optional[AutomatedTrade]:
        """Update trade with exit information"""
        trade = self.get_trade(trade_id)
        if not trade:
            return None

        trade.exit_price = exit_price
        trade.exit_time = datetime.utcnow()
        trade.exit_reason = exit_reason
        trade.profit_krw = profit_krw
        trade.profit_pct = profit_pct
        trade.holding_seconds = holding_seconds
        trade.status = "closed"

        self.db.commit()
        self.db.refresh(trade)
        logger.info(
            f"[Repository] Trade exited: {trade_id} "
            f"P/L {profit_pct:.2%}" if profit_pct else "unknown"
        )
        return trade

    def get_session_trades(
        self,
        session_id: str,
        status: Optional[str] = None,
    ) -> List[AutomatedTrade]:
        """Get all trades for a session with optional status filter"""
        query = self.db.query(AutomatedTrade).filter(
            AutomatedTrade.session_id == session_id
        )

        if status:
            query = query.filter(AutomatedTrade.status == status)

        return query.order_by(AutomatedTrade.entry_time).all()

    def get_ticker_entry_count(
        self,
        session_id: str,
        ticker: str,
    ) -> int:
        """Get number of open entries for a ticker in session"""
        return self.db.query(AutomatedTrade).filter(
            and_(
                AutomatedTrade.session_id == session_id,
                AutomatedTrade.ticker == ticker,
                AutomatedTrade.status == "open",
            )
        ).count()

    def get_pattern_trades(
        self,
        session_id: str,
        pattern_type: str,
    ) -> List[AutomatedTrade]:
        """Get all trades of a specific pattern type"""
        return self.db.query(AutomatedTrade).filter(
            and_(
                AutomatedTrade.session_id == session_id,
                AutomatedTrade.pattern_type == pattern_type,
            )
        ).all()

    def list_trades(
        self,
        session_id: Optional[str] = None,
        ticker: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AutomatedTrade]:
        """List trades with optional filtering"""
        query = self.db.query(AutomatedTrade)

        if session_id:
            query = query.filter(AutomatedTrade.session_id == session_id)
        if ticker:
            query = query.filter(AutomatedTrade.ticker == ticker)
        if status:
            query = query.filter(AutomatedTrade.status == status)

        return query.order_by(
            desc(AutomatedTrade.entry_time)
        ).limit(limit).offset(offset).all()

    # ============================================================================
    # Analytics and Reporting
    # ============================================================================

    def get_session_statistics(self, session_id: str) -> Dict:
        """Get session statistics from database"""
        session = self.get_session(session_id)
        if not session:
            return {}

        trades = self.get_session_trades(session_id)

        return {
            "session_id": session_id,
            "status": session.status,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "total_trades": session.total_trades,
            "winning_trades": session.winning_trades,
            "losing_trades": session.losing_trades,
            "win_rate": f"{session.win_rate:.1%}",
            "net_profit_krw": session.net_profit_krw,
            "total_profit_krw": session.total_profit_krw,
            "total_loss_krw": session.total_loss_krw,
            "profit_factor": f"{session.profit_factor:.2f}",
            "patterns": {
                "A": {"trades": session.pattern_a_trades},
                "B": {"trades": session.pattern_b_trades},
                "C": {"trades": session.pattern_c_trades},
            },
            "exits": {
                "take_profit": session.tp_exits,
                "stop_loss": session.sl_exits,
                "time_limit": session.time_exits,
                "manual": session.manual_exits,
            },
            "risk": {
                "max_drawdown": f"{session.max_drawdown:.1%}",
                "max_consecutive_losses": session.max_consecutive_losses,
                "avg_holding_seconds": f"{session.avg_holding_seconds:.1f}s",
            },
        }

    def get_ticker_statistics(
        self,
        session_id: str,
        ticker: str,
    ) -> Dict:
        """Get statistics for a specific ticker"""
        trades = self.db.query(AutomatedTrade).filter(
            and_(
                AutomatedTrade.session_id == session_id,
                AutomatedTrade.ticker == ticker,
            )
        ).all()

        if not trades:
            return {}

        closed_trades = [t for t in trades if t.status == "closed"]
        winning = [t for t in closed_trades if t.profit_pct and t.profit_pct > 0]
        losing = [t for t in closed_trades if t.profit_pct and t.profit_pct < 0]

        total_profit = sum(t.profit_krw for t in winning if t.profit_krw)
        total_loss = sum(abs(t.profit_krw) for t in losing if t.profit_krw)

        return {
            "ticker": ticker,
            "total_trades": len(trades),
            "closed_trades": len(closed_trades),
            "open_trades": len([t for t in trades if t.status == "open"]),
            "winning_trades": len(winning),
            "losing_trades": len(losing),
            "win_rate": f"{len(winning) / len(closed_trades) * 100:.1f}%" if closed_trades else "0%",
            "total_profit_krw": total_profit,
            "total_loss_krw": total_loss,
            "net_profit_krw": total_profit - total_loss,
        }

    def get_recent_trades(
        self,
        session_id: str,
        limit: int = 10,
    ) -> List[Dict]:
        """Get recent trades with full details"""
        trades = self.db.query(AutomatedTrade).filter(
            AutomatedTrade.session_id == session_id
        ).order_by(
            desc(AutomatedTrade.entry_time)
        ).limit(limit).all()

        return [
            {
                "trade_id": t.trade_id,
                "ticker": t.ticker,
                "pattern": t.pattern_type,
                "entry_price": t.entry_price,
                "exit_price": t.exit_price,
                "entry_time": t.entry_time.isoformat(),
                "exit_time": t.exit_time.isoformat() if t.exit_time else None,
                "profit_krw": t.profit_krw,
                "profit_pct": f"{t.profit_pct:.2%}" if t.profit_pct else None,
                "exit_reason": t.exit_reason,
                "status": t.status,
            }
            for t in trades
        ]

    def cleanup_old_sessions(self, days_old: int = 30) -> int:
        """Delete sessions older than specified days"""
        from datetime import datetime, timedelta
        cutoff_date = datetime.utcnow() - timedelta(days=days_old)

        # Get sessions to delete
        old_sessions = self.db.query(AutomatedTradingSession).filter(
            AutomatedTradingSession.created_at < cutoff_date
        ).all()

        count = 0
        for session in old_sessions:
            # Delete associated trades
            self.db.query(AutomatedTrade).filter(
                AutomatedTrade.session_id == session.session_id
            ).delete()

            # Delete session
            self.db.delete(session)
            count += 1

        self.db.commit()
        logger.info(f"[Repository] Cleaned up {count} old sessions")
        return count
