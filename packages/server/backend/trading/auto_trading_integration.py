"""
Automated Trading System Integration
Complete integration of all automated trading components
"""

import logging
import uuid
from typing import Optional, Dict
from datetime import datetime

from backend.utils.config import get_config
from backend.trading.ws_automated_trader import WebSocketAutomatedTrader
from backend.trading.auto_trading_orchestrator import AutoTradingOrchestrator
from backend.trading.trade_analytics import TradeAnalytics, get_trade_analytics
from backend.database.auto_trading_repository import AutoTradingRepository
from backend.api.upbit_websocket import UpbitWebSocketClient
from backend.api.upbit_client import UpbitClient
from backend.trading.exit_controller import ExitController
from backend.strategies.automated_pattern_detector import PatternDetector, get_pattern_detector
from backend.strategies.forbidden_pattern_filter import ForbiddenPatternFilter
from backend.strategies.volume_analyzer import VolumeAnalyzer, get_volume_analyzer

logger = logging.getLogger(__name__)


class AutomatedTradingSystem:
    """
    Complete automated trading system with all components integrated

    Responsibilities:
    - Initialize and coordinate all trading components
    - Manage session lifecycle (start, monitor, end)
    - Integrate analytics and database operations
    - Provide unified trading interface
    """

    def __init__(self, db_session=None):
        """Initialize automated trading system"""
        self.db = db_session
        self.repository = AutoTradingRepository(db_session) if db_session else None
        self.analytics = get_trade_analytics()

        # Trading components (initialized on start)
        self.ws_client: Optional[UpbitWebSocketClient] = None
        self.api_client: Optional[UpbitClient] = None
        self.trader: Optional[WebSocketAutomatedTrader] = None
        self.orchestrator: Optional[AutoTradingOrchestrator] = None
        self.exit_controller: Optional[ExitController] = None
        self.pattern_detector: Optional[PatternDetector] = None
        self.forbidden_filter: Optional[ForbiddenPatternFilter] = None
        self.volume_analyzer: Optional[VolumeAnalyzer] = None

        # Session tracking
        self.current_session_id: Optional[str] = None

        logger.info("[AutoTradingSystem] Initialized")

    def _get_default_coins(self) -> list:
        """Get default coins to trade from config"""
        markets_config = get_config("markets", {})
        max_coins = markets_config.get("max_coins_per_session", 30)
        exclude_list = markets_config.get("stablecoin_exclusions", [])
        default_coins = markets_config.get("default_coins", [])

        # If explicit default coins defined in config, use them
        if default_coins:
            return default_coins[:max_coins]

        # Otherwise, try to fetch from Upbit
        try:
            import pyupbit
            krw_tickers = pyupbit.get_tickers("KRW")
            if krw_tickers:
                # Exclude stablecoins
                krw_coins = [t for t in krw_tickers if t not in exclude_list]
                # Return limited coins to prevent WebSocket overload
                return krw_coins[:max_coins]
        except Exception as e:
            logger.warning(f"[AutoTradingSystem] Failed to fetch coins from pyupbit: {str(e)}")

        # Fallback to config default coins
        return default_coins

    async def start_session(
        self,
        max_entries_per_coin: int = 2,
        position_size_pct: float = 0.35,
        take_profit_pct: float = 0.01,
        stop_loss_pct: float = -0.005,
        max_holding_seconds: int = 40,
        enabled_coins: Optional[list] = None,
    ) -> str:
        """Start automated trading session"""
        try:
            # Generate session ID
            session_id = f"session_{uuid.uuid4().hex[:8]}"
            self.current_session_id = session_id

            # Initialize components
            self.ws_client = UpbitWebSocketClient()
            self.api_client = UpbitClient()
            self.volume_analyzer = get_volume_analyzer()
            self.pattern_detector = get_pattern_detector(
                self.ws_client,
                self.volume_analyzer
            )
            self.forbidden_filter = ForbiddenPatternFilter()

            # Initialize trader first
            self.trader = WebSocketAutomatedTrader(
                ws_client=self.ws_client,
                upbit_api_client=self.api_client,
            )

            # Set trader configuration
            self.trader.config["max_entries_per_coin"] = max_entries_per_coin
            self.trader.config["position_size_pct"] = position_size_pct
            self.trader.enabled_coins = enabled_coins

            # Initialize exit controller with trader reference
            self.exit_controller = ExitController(
                trader=self.trader,
                ws_client=self.ws_client,
            )

            # Initialize orchestrator (pass self for statistics logging)
            self.orchestrator = AutoTradingOrchestrator(
                ws_client=self.ws_client,
                api_client=self.api_client,
                trader=self.trader,
                exit_controller=self.exit_controller,
                pattern_detector=self.pattern_detector,
                forbidden_filter=self.forbidden_filter,
                volume_analyzer=self.volume_analyzer,
                trading_system=self,
            )

            # Connect WebSocket with enabled coins (including private WebSocket for myAsset)
            coins_to_trade = enabled_coins or self._get_default_coins()
            ws_connected = await self.ws_client.connect(coins_to_trade, api_client=self.api_client)
            if not ws_connected:
                raise Exception("Failed to connect to Upbit WebSocket")
            logger.info(f"[AutoTradingSystem] Connected to WebSocket for {len(coins_to_trade)} coins")

            # Load initial account balance
            try:
                initial_balance = self.api_client.get_balance("KRW")
                self.trader.account.available_balance = initial_balance
                self.trader.account.total_balance = initial_balance
                logger.info(
                    f"[ACCOUNT_INIT] Initial balance loaded: {initial_balance:,.0f} KRW"
                )
            except Exception as e:
                logger.warning(f"[ACCOUNT_INIT] Could not load initial balance: {e}")

            # Create database session if available
            if self.repository:
                self.repository.create_session(
                    session_id=session_id,
                    max_entries_per_coin=max_entries_per_coin,
                    position_size_pct=position_size_pct,
                    take_profit_pct=take_profit_pct,
                    stop_loss_pct=stop_loss_pct,
                    max_holding_seconds=max_holding_seconds,
                )

            # Create analytics session
            self.analytics.create_session(session_id)

            # Start orchestrator
            # Note: take_profit_pct and stop_loss_pct are stored in database but NOT overridden here
            # The trader uses the list values from config.yaml, which are more appropriate for the algorithm
            await self.orchestrator.start(
                session_id=session_id,
                config={
                    "max_entries_per_coin": max_entries_per_coin,
                    "position_size_pct": position_size_pct,
                }
            )

            logger.info(f"[AutoTradingSystem] Session started: {session_id}")
            return session_id

        except Exception as e:
            logger.error(f"[AutoTradingSystem] Failed to start session: {str(e)}")
            raise

    async def stop_session(self) -> Dict:
        """Stop trading session and return final statistics"""
        if not self.current_session_id:
            logger.warning("[AutoTradingSystem] No active session")
            return {}

        try:
            session_id = self.current_session_id

            # Stop orchestrator
            if self.orchestrator:
                await self.orchestrator.stop()

            # Stop components
            if self.trader:
                await self.trader.stop_session()
            if self.exit_controller:
                await self.exit_controller.stop_monitoring()
            if self.ws_client:
                await self.ws_client.close()

            # End analytics session
            self.analytics.end_session(session_id)

            # Calculate final metrics
            final_metrics = self.analytics.calculate_metrics(session_id)

            # Log final statistics
            if final_metrics:
                logger.info("\n" + "="*80)
                logger.info("[TRADING SESSION SUMMARY]")
                logger.info("="*80)
                logger.info(f"Session ID: {session_id}")
                logger.info(f"Duration: {(final_metrics.end_time - final_metrics.start_time).total_seconds():.0f}s")
                logger.info("")

                # Trade Statistics
                logger.info("[TRADE STATISTICS]")
                logger.info(f"  Total Trades: {final_metrics.total_trades}")
                logger.info(f"  Winning: {final_metrics.winning_trades} | Losing: {final_metrics.losing_trades} | Breakeven: {final_metrics.breakeven_trades}")
                logger.info(f"  Win Rate: {final_metrics.win_rate:.1%}")
                logger.info("")

                # Pattern Statistics
                logger.info("[PATTERN STATISTICS]")
                logger.info(f"  Pattern A: {final_metrics.pattern_a_trades} trades | Win Rate: {final_metrics.pattern_metrics['A']['win_rate']:.1%} | Avg Profit: {final_metrics.pattern_metrics['A']['avg_profit']:,.0f} KRW")
                logger.info(f"  Pattern B: {final_metrics.pattern_b_trades} trades | Win Rate: {final_metrics.pattern_metrics['B']['win_rate']:.1%} | Avg Profit: {final_metrics.pattern_metrics['B']['avg_profit']:,.0f} KRW")
                logger.info(f"  Pattern C: {final_metrics.pattern_c_trades} trades | Win Rate: {final_metrics.pattern_metrics['C']['win_rate']:.1%} | Avg Profit: {final_metrics.pattern_metrics['C']['avg_profit']:,.0f} KRW")
                logger.info("")

                # Exit Statistics
                logger.info("[EXIT STATISTICS]")
                logger.info(f"  Take Profit: {final_metrics.tp_exits} | Stop Loss: {final_metrics.sl_exits} | Time Limit: {final_metrics.time_exits} | Manual: {final_metrics.manual_exits}")
                logger.info("")

                # Profitability
                logger.info("[PROFITABILITY]")
                logger.info(f"  Net Profit: {final_metrics.net_profit_krw:,.0f} KRW")
                logger.info(f"  Total Profit: {final_metrics.total_profit_krw:,.0f} KRW | Total Loss: {final_metrics.total_loss_krw:,.0f} KRW")
                logger.info(f"  Avg Win: {final_metrics.avg_win_krw:,.0f} KRW | Avg Loss: {final_metrics.avg_loss_krw:,.0f} KRW")
                logger.info(f"  Profit Factor: {final_metrics.profit_factor:.2f}")
                logger.info("")

                # Risk Metrics
                logger.info("[RISK METRICS]")
                logger.info(f"  Max Drawdown: {final_metrics.max_drawdown:.1%}")
                logger.info(f"  Max Consecutive Losses: {final_metrics.max_consecutive_losses}")
                logger.info(f"  Avg Holding Time: {final_metrics.avg_holding_seconds:.1f}s")
                logger.info("="*80)

            # Update database if available
            if self.repository and final_metrics:
                metrics_dict = {
                    "status": "completed",
                    "total_trades": final_metrics.total_trades,
                    "winning_trades": final_metrics.winning_trades,
                    "losing_trades": final_metrics.losing_trades,
                    "win_rate": final_metrics.win_rate,
                    "total_profit_krw": final_metrics.total_profit_krw,
                    "total_loss_krw": final_metrics.total_loss_krw,
                    "net_profit_krw": final_metrics.net_profit_krw,
                    "pattern_a_trades": final_metrics.pattern_a_trades,
                    "pattern_b_trades": final_metrics.pattern_b_trades,
                    "pattern_c_trades": final_metrics.pattern_c_trades,
                    "tp_exits": final_metrics.tp_exits,
                    "sl_exits": final_metrics.sl_exits,
                    "time_exits": final_metrics.time_exits,
                    "max_drawdown": final_metrics.max_drawdown,
                    "profit_factor": final_metrics.profit_factor,
                    "avg_holding_seconds": final_metrics.avg_holding_seconds,
                    "max_consecutive_losses": final_metrics.max_consecutive_losses,
                }
                self.repository.update_session_metrics(session_id, metrics_dict)

            # Clear session
            self.current_session_id = None

            logger.info(f"[AutoTradingSystem] Session stopped: {session_id}")
            return self.analytics.get_session_summary(session_id)

        except Exception as e:
            logger.error(f"[AutoTradingSystem] Failed to stop session: {str(e)}")
            raise

    async def pause_session(self) -> bool:
        """Pause trading (keep monitoring for exit)"""
        if not self.current_session_id:
            return False

        if self.trader:
            self.trader.is_trading_enabled = False
            if self.repository:
                self.repository.update_session_status(
                    self.current_session_id,
                    "paused"
                )
            logger.info(f"[AutoTradingSystem] Session paused: {self.current_session_id}")
            return True
        return False

    async def resume_session(self) -> bool:
        """Resume trading"""
        if not self.current_session_id:
            return False

        if self.trader:
            self.trader.is_trading_enabled = True
            if self.repository:
                self.repository.update_session_status(
                    self.current_session_id,
                    "running"
                )
            logger.info(f"[AutoTradingSystem] Session resumed: {self.current_session_id}")
            return True
        return False

    # ============================================================================
    # Status and Monitoring
    # ============================================================================

    def get_session_status(self) -> Dict:
        """Get current session status"""
        if not self.current_session_id:
            return {"status": "no_session"}

        if self.orchestrator:
            return self.orchestrator.get_status()
        return {}

    def get_session_summary(self) -> Dict:
        """Get session summary with all metrics"""
        if not self.current_session_id:
            return {}

        return self.analytics.get_session_summary(self.current_session_id)

    def log_realtime_statistics(self) -> None:
        """Log current session statistics to console (for monitoring during session)"""
        if not self.current_session_id or not self.trader:
            return

        try:
            # Get current metrics from analytics
            metrics = self.analytics.calculate_metrics(self.current_session_id)
            if not metrics:
                return

            # Get active positions
            active_positions = len([p for p in self.trader.positions.values() if p.is_active])

            # Log statistics
            logger.info("\n" + "="*80)
            logger.info("[TRADING SESSION STATISTICS - LIVE]")
            logger.info("="*80)

            # Trade Statistics
            logger.info("[TRADE STATISTICS]")
            logger.info(f"  Total Trades: {metrics.total_trades} | Active Positions: {active_positions}")
            logger.info(f"  Winning: {metrics.winning_trades} | Losing: {metrics.losing_trades} | Breakeven: {metrics.breakeven_trades}")
            if metrics.total_trades > 0:
                logger.info(f"  Win Rate: {metrics.win_rate:.1%}")
            logger.info("")

            # Pattern Statistics
            logger.info("[PATTERN STATISTICS]")
            logger.info(f"  Pattern A: {metrics.pattern_a_trades} trades | Win Rate: {metrics.pattern_metrics['A']['win_rate']:.1%}")
            logger.info(f"  Pattern B: {metrics.pattern_b_trades} trades | Win Rate: {metrics.pattern_metrics['B']['win_rate']:.1%}")
            logger.info(f"  Pattern C: {metrics.pattern_c_trades} trades | Win Rate: {metrics.pattern_metrics['C']['win_rate']:.1%}")
            logger.info("")

            # Exit Statistics
            logger.info("[EXIT STATISTICS]")
            logger.info(f"  TP: {metrics.tp_exits} | SL: {metrics.sl_exits} | Time: {metrics.time_exits} | Manual: {metrics.manual_exits}")
            logger.info("")

            # Profitability
            logger.info("[PROFITABILITY]")
            logger.info(f"  Net Profit: {metrics.net_profit_krw:,.0f} KRW")
            logger.info(f"  Total Profit: {metrics.total_profit_krw:,.0f} KRW | Total Loss: {metrics.total_loss_krw:,.0f} KRW")
            if metrics.total_trades > 0:
                logger.info(f"  Avg Win: {metrics.avg_win_krw:,.0f} KRW | Avg Loss: {metrics.avg_loss_krw:,.0f} KRW")
                logger.info(f"  Profit Factor: {metrics.profit_factor:.2f}")
            logger.info("")

            # Risk Metrics
            logger.info("[RISK METRICS]")
            logger.info(f"  Max Drawdown: {metrics.max_drawdown:.1%}")
            logger.info(f"  Max Consecutive Losses: {metrics.max_consecutive_losses}")
            logger.info(f"  Avg Holding Time: {metrics.avg_holding_seconds:.1f}s")
            logger.info("="*80)

        except Exception as e:
            logger.warning(f"[AutoTradingSystem] Failed to log real-time statistics: {str(e)}")

    def get_active_positions(self) -> list:
        """Get active positions"""
        if not self.trader:
            return []

        return [
            {
                "position_id": p.position_id,
                "ticker": p.ticker,
                "pattern_type": p.pattern_type,
                "entry_price": p.entry_price,
                "entry_amount_krw": p.entry_amount_krw,
                "stop_loss": p.stop_loss_price,
                "take_profit": p.take_profit_price,
                "status": p.status.value,
            }
            for p in self.trader.positions.values()
        ]

    def get_trade_history(self) -> list:
        """Get trade history"""
        if not self.current_session_id:
            return []

        return self.analytics.get_trade_list(self.current_session_id)

    def get_pattern_performance(self) -> Dict:
        """Get pattern-specific performance"""
        if not self.current_session_id:
            return {}

        return self.analytics.get_pattern_performance(self.current_session_id)

    def get_statistics(self) -> Dict:
        """Get comprehensive statistics"""
        if not self.current_session_id:
            return {}

        # Sync any positions that weren't recorded through normal flow
        self.sync_positions_to_analytics()

        return self.analytics.get_session_summary(self.current_session_id)

    def sync_positions_to_analytics(self) -> None:
        """
        Sync current trader positions to analytics.
        This ensures that positions that were created are included in statistics
        even if record_trade_entry/exit weren't called.
        """
        if not self.current_session_id or not self.trader:
            return

        try:
            # Get all positions (both active and closed)
            for position_id, position in self.trader.positions.items():
                # Check if this position is already recorded in analytics
                metrics = self.analytics.session_metrics.get(self.current_session_id)
                if not metrics:
                    return

                # Check if position already exists in trades
                trade_exists = any(t.trade_id == position_id for t in metrics.trades)

                if not trade_exists and position.is_closed:
                    # Record this closed position if not already recorded
                    logger.debug(f"[Analytics] Auto-syncing closed position {position_id}")

                    # Record entry
                    self.analytics.record_entry(
                        session_id=self.current_session_id,
                        trade_id=position_id,
                        ticker=position.ticker,
                        pattern_type=position.pattern_type,
                        entry_price=position.entry_price,
                    )

                    # Record exit
                    if position.exit_price and position.exit_reason:
                        self.analytics.record_exit(
                            session_id=self.current_session_id,
                            trade_id=position_id,
                            exit_price=position.exit_price,
                            exit_reason=position.exit_reason,
                        )

        except Exception as e:
            logger.warning(f"[Analytics] Failed to sync positions: {str(e)}")

    # ============================================================================
    # Trade Recording (called by orchestrator)
    # ============================================================================

    def record_trade_entry(
        self,
        trade_id: str,
        ticker: str,
        pattern_type: str,
        entry_price: float,
        entry_amount_krw: float,
        stop_loss: float,
        take_profit: float,
        max_hold_seconds: int,
        entry_indicators: Optional[Dict] = None,
    ) -> None:
        """Record trade entry in analytics and database"""
        if not self.current_session_id:
            return

        # Record in analytics
        self.analytics.record_entry(
            session_id=self.current_session_id,
            trade_id=trade_id,
            ticker=ticker,
            pattern_type=pattern_type,
            entry_price=entry_price,
        )

        # Record in database
        if self.repository:
            self.repository.create_trade(
                trade_id=trade_id,
                session_id=self.current_session_id,
                ticker=ticker,
                pattern_type=pattern_type,
                entry_price=entry_price,
                entry_amount_krw=entry_amount_krw,
                stop_loss_price=stop_loss,
                take_profit_price=take_profit,
                max_holding_seconds=max_hold_seconds,
                entry_indicators=entry_indicators,
            )

    def record_trade_exit(
        self,
        trade_id: str,
        exit_price: float,
        exit_reason: str,
    ) -> None:
        """Record trade exit in analytics and database"""
        if not self.current_session_id:
            return

        # Get trade from analytics
        trade = self.analytics.record_exit(
            session_id=self.current_session_id,
            trade_id=trade_id,
            exit_price=exit_price,
            exit_reason=exit_reason,
        )

        # Update database
        if self.repository and trade:
            self.repository.update_trade_exit(
                trade_id=trade_id,
                exit_price=exit_price,
                exit_reason=exit_reason,
                profit_krw=trade.profit_krw,
                profit_pct=trade.profit_pct,
                holding_seconds=trade.holding_seconds,
            )


# Global instance
_system: Optional[AutomatedTradingSystem] = None


def get_auto_trading_system(db_session=None) -> AutomatedTradingSystem:
    """Get or create global automated trading system instance"""
    global _system
    if _system is None:
        _system = AutomatedTradingSystem(db_session)
    return _system
