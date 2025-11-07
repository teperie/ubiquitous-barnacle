"""Data access layer with repository pattern"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from backend.database.models import (
    Trade, StrategyLog, PortfolioSnapshot, BacktestResult,
    Notification, SystemConfig, OrderStatus, OrderSide
)
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class TradeRepository:
    """Repository for Trade operations"""

    @staticmethod
    def create(db: Session, trade_data: Dict[str, Any]) -> Trade:
        """Create a new trade"""
        trade = Trade(**trade_data)
        db.add(trade)
        db.commit()
        db.refresh(trade)
        logger.info(f"Trade created: {trade.id}")
        return trade

    @staticmethod
    def get_by_id(db: Session, trade_id: int) -> Optional[Trade]:
        """Get trade by ID"""
        return db.query(Trade).filter(Trade.id == trade_id).first()

    @staticmethod
    def get_by_uuid(db: Session, uuid: str) -> Optional[Trade]:
        """Get trade by Upbit UUID"""
        return db.query(Trade).filter(Trade.uuid == uuid).first()

    @staticmethod
    def get_all(
        db: Session,
        ticker: str = None,
        status: OrderStatus = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Trade]:
        """Get trades with filters"""
        query = db.query(Trade)

        if ticker:
            query = query.filter(Trade.ticker == ticker)
        if status:
            query = query.filter(Trade.status == status)

        return query.order_by(desc(Trade.created_at)).limit(limit).offset(offset).all()

    @staticmethod
    def get_recent(db: Session, days: int = 7, limit: int = 100) -> List[Trade]:
        """Get recent trades"""
        since = datetime.utcnow() - timedelta(days=days)
        return db.query(Trade).filter(
            Trade.created_at >= since
        ).order_by(desc(Trade.created_at)).limit(limit).all()

    @staticmethod
    def update(db: Session, trade_id: int, update_data: Dict[str, Any]) -> Optional[Trade]:
        """Update trade"""
        trade = db.query(Trade).filter(Trade.id == trade_id).first()
        if trade:
            for key, value in update_data.items():
                setattr(trade, key, value)
            db.commit()
            db.refresh(trade)
            logger.info(f"Trade updated: {trade_id}")
        return trade

    @staticmethod
    def get_statistics(db: Session, ticker: str = None) -> Dict[str, Any]:
        """Get trade statistics"""
        query = db.query(Trade).filter(Trade.status == OrderStatus.FILLED)

        if ticker:
            query = query.filter(Trade.ticker == ticker)

        trades = query.all()

        total_trades = len(trades)
        buy_trades = [t for t in trades if t.side == OrderSide.BUY]
        sell_trades = [t for t in trades if t.side == OrderSide.SELL]

        total_profit_loss = sum(t.profit_loss for t in trades if t.profit_loss)

        return {
            "total_trades": total_trades,
            "buy_trades": len(buy_trades),
            "sell_trades": len(sell_trades),
            "total_profit_loss": total_profit_loss,
            "total_volume": sum(t.volume for t in trades),
            "total_amount": sum(t.total_amount for t in trades)
        }


class StrategyLogRepository:
    """Repository for StrategyLog operations"""

    @staticmethod
    def create(db: Session, log_data: Dict[str, Any]) -> StrategyLog:
        """Create strategy log"""
        log = StrategyLog(**log_data)
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    @staticmethod
    def get_recent(
        db: Session,
        strategy_name: str = None,
        limit: int = 100
    ) -> List[StrategyLog]:
        """Get recent strategy logs"""
        query = db.query(StrategyLog)

        if strategy_name:
            query = query.filter(StrategyLog.strategy_name == strategy_name)

        return query.order_by(desc(StrategyLog.created_at)).limit(limit).all()

    @staticmethod
    def get_signals(
        db: Session,
        strategy_name: str,
        ticker: str,
        days: int = 7
    ) -> List[StrategyLog]:
        """Get strategy signals for analysis"""
        since = datetime.utcnow() - timedelta(days=days)
        return db.query(StrategyLog).filter(
            StrategyLog.strategy_name == strategy_name,
            StrategyLog.ticker == ticker,
            StrategyLog.created_at >= since
        ).order_by(desc(StrategyLog.created_at)).all()


class PortfolioSnapshotRepository:
    """Repository for PortfolioSnapshot operations"""

    @staticmethod
    def create(db: Session, snapshot_data: Dict[str, Any]) -> PortfolioSnapshot:
        """Create portfolio snapshot"""
        snapshot = PortfolioSnapshot(**snapshot_data)
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        return snapshot

    @staticmethod
    def get_latest(db: Session) -> Optional[PortfolioSnapshot]:
        """Get latest portfolio snapshot"""
        return db.query(PortfolioSnapshot).order_by(
            desc(PortfolioSnapshot.created_at)
        ).first()

    @staticmethod
    def get_history(
        db: Session,
        days: int = 30,
        limit: int = 1000
    ) -> List[PortfolioSnapshot]:
        """Get portfolio history"""
        since = datetime.utcnow() - timedelta(days=days)
        return db.query(PortfolioSnapshot).filter(
            PortfolioSnapshot.created_at >= since
        ).order_by(desc(PortfolioSnapshot.created_at)).limit(limit).all()


class BacktestResultRepository:
    """Repository for BacktestResult operations"""

    @staticmethod
    def create(db: Session, result_data: Dict[str, Any]) -> BacktestResult:
        """Create backtest result"""
        result = BacktestResult(**result_data)
        db.add(result)
        db.commit()
        db.refresh(result)
        logger.info(f"Backtest result saved: {result.id}")
        return result

    @staticmethod
    def get_by_id(db: Session, result_id: int) -> Optional[BacktestResult]:
        """Get backtest result by ID"""
        return db.query(BacktestResult).filter(BacktestResult.id == result_id).first()

    @staticmethod
    def get_all(
        db: Session,
        strategy_name: str = None,
        limit: int = 50
    ) -> List[BacktestResult]:
        """Get backtest results"""
        query = db.query(BacktestResult)

        if strategy_name:
            query = query.filter(BacktestResult.strategy_name == strategy_name)

        return query.order_by(desc(BacktestResult.created_at)).limit(limit).all()

    @staticmethod
    def get_best_results(
        db: Session,
        strategy_name: str = None,
        limit: int = 10
    ) -> List[BacktestResult]:
        """Get best performing backtest results"""
        query = db.query(BacktestResult)

        if strategy_name:
            query = query.filter(BacktestResult.strategy_name == strategy_name)

        return query.order_by(desc(BacktestResult.total_return_percent)).limit(limit).all()


class NotificationRepository:
    """Repository for Notification operations"""

    @staticmethod
    def create(db: Session, notification_data: Dict[str, Any]) -> Notification:
        """Create notification"""
        notification = Notification(**notification_data)
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification

    @staticmethod
    def get_unread(db: Session, limit: int = 50) -> List[Notification]:
        """Get unread notifications"""
        return db.query(Notification).filter(
            Notification.read == False
        ).order_by(desc(Notification.created_at)).limit(limit).all()

    @staticmethod
    def get_recent(db: Session, limit: int = 50) -> List[Notification]:
        """Get recent notifications"""
        return db.query(Notification).order_by(
            desc(Notification.created_at)
        ).limit(limit).all()

    @staticmethod
    def mark_as_read(db: Session, notification_id: int) -> Optional[Notification]:
        """Mark notification as read"""
        notification = db.query(Notification).filter(Notification.id == notification_id).first()
        if notification:
            notification.read = True
            db.commit()
            db.refresh(notification)
        return notification

    @staticmethod
    def mark_all_as_read(db: Session) -> int:
        """Mark all notifications as read"""
        count = db.query(Notification).filter(Notification.read == False).update({"read": True})
        db.commit()
        return count


class SystemConfigRepository:
    """Repository for SystemConfig operations"""

    @staticmethod
    def get(db: Session, key: str) -> Optional[str]:
        """Get config value by key"""
        config = db.query(SystemConfig).filter(SystemConfig.key == key).first()
        return config.value if config else None

    @staticmethod
    def set(db: Session, key: str, value: str, description: str = None):
        """Set config value"""
        config = db.query(SystemConfig).filter(SystemConfig.key == key).first()

        if config:
            config.value = value
            if description:
                config.description = description
        else:
            config = SystemConfig(key=key, value=value, description=description)
            db.add(config)

        db.commit()
        return config

    @staticmethod
    def get_all(db: Session) -> List[SystemConfig]:
        """Get all config entries"""
        return db.query(SystemConfig).all()
