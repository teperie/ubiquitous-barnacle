"""
Exit Controller - Automated Take Profit, Stop Loss, and Time-Based Exit Management
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from enum import Enum

from backend.utils.config import get_config

logger = logging.getLogger(__name__)


class ExitSignal(Enum):
    """Exit signal types"""
    TAKE_PROFIT = "TAKE_PROFIT"
    STOP_LOSS = "STOP_LOSS"
    TIME_LIMIT = "TIME_LIMIT"
    MANUAL = "MANUAL"
    ERROR = "ERROR"


class ExitController:
    """
    Automated exit management for positions

    Responsibilities:
    - Monitor active positions for exit conditions
    - TP: 0.5% - 1.5% profit target
    - SL: -0.3% to -0.7% loss limit
    - Time: 10-40 second max hold
    """

    def __init__(self, trader, ws_client):
        """
        Initialize exit controller

        Args:
            trader: WebSocketAutomatedTrader instance
            ws_client: UpbitWebSocketClient for price updates
        """
        self.trader = trader
        self.ws_client = ws_client
        self.is_monitoring = False
        self.monitoring_task: Optional[asyncio.Task] = None

        # Configuration (load from config.yaml)
        exit_config = get_config("exit", {})
        self.monitoring_interval = exit_config.get("monitoring_interval", 0.1)

        # Exit history for analytics
        self.exit_history: List[Dict] = []

        logger.info("[ExitController] Initialized")

    async def start_monitoring(self) -> None:
        """Start position monitoring loop"""
        if self.is_monitoring:
            logger.warning("[ExitController] Already monitoring")
            return

        self.is_monitoring = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("[ExitController] Started monitoring")

    async def stop_monitoring(self) -> None:
        """Stop position monitoring loop"""
        self.is_monitoring = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("[ExitController] Stopped monitoring")

    async def _monitoring_loop(self) -> None:
        """Main monitoring loop - runs continuously"""
        loop_count = 0
        critical_error_pending = None

        while self.is_monitoring:
            try:
                current_time = datetime.now()
                loop_count += 1

                # Check all active positions
                active_positions = list(self.trader.positions.keys())

                if active_positions:
                    # Log every 10 loops (every 1 second) to avoid spam
                    if loop_count % 10 == 0:
                        logger.info(f"[MONITOR_LOOP] Checking {len(active_positions)} position(s)")

                for position_id in active_positions:
                    position = self.trader.positions.get(position_id)
                    if not position:
                        logger.warning(f"[MONITOR_ERROR] Position {position_id} not found in trader.positions")
                        continue
                    if not position.is_active:
                        logger.debug(f"[MONITOR_SKIP] Position {position_id} ({position.ticker}) is not active (status={position.status})")
                        continue

                    # Get latest price
                    ticker = position.ticker
                    latest_tick = self.ws_client.get_latest_ticks(ticker, count=1)

                    if latest_tick:
                        current_price = latest_tick[-1].trade_price
                        position.update_price(current_price, current_time)

                        # Log position status every 10 loops (1 second)
                        if loop_count % 10 == 0:
                            logger.info(
                                f"[POSITION_STATUS] {position_id} ({ticker}): "
                                f"Hold={position.hold_seconds:.1f}s/Max={position.max_hold_time_seconds}s, "
                                f"Price={current_price:.0f}, TP={position.take_profit_price:.0f}, SL={position.stop_loss_price:.0f}"
                            )

                        # Check exit conditions
                        exit_signal = self._check_exit_conditions(position)

                        if exit_signal != ExitSignal.MANUAL:
                            logger.warning(f"[SIGNAL_DETECTED] {position_id} ({ticker}): {exit_signal.value} - Executing exit")
                            try:
                                result = await self._execute_exit(position, exit_signal)
                                logger.warning(f"[SIGNAL_RESULT] {position_id}: Exit {'SUCCESS' if result else 'FAILED'}")
                            except RuntimeError as e:
                                # Capture CRITICAL errors but don't let them block the monitoring loop
                                if "CRITICAL" in str(e):
                                    logger.critical(f"[SIGNAL_RESULT] {position_id}: CRITICAL ERROR - {str(e)}")
                                    critical_error_pending = e
                                    # Continue monitoring other positions before halting
                                else:
                                    raise
                    else:
                        logger.warning(f"[MONITOR_ERROR] No price data for {ticker}")

                # If a critical error occurred, raise it after monitoring all positions
                if critical_error_pending:
                    raise critical_error_pending

                # Monitoring interval: 100ms (10x per second)
                await asyncio.sleep(0.1)

            except asyncio.CancelledError:
                logger.info("[ExitController] Monitoring loop cancelled")
                break
            except RuntimeError as e:
                # Re-raise critical errors to trigger system shutdown
                if "CRITICAL" in str(e):
                    logger.critical(f"[ExitController] Propagating CRITICAL error to trigger shutdown: {str(e)}")
                    raise
                else:
                    logger.error(f"[ExitController] Runtime error: {str(e)}", exc_info=True)
                    await asyncio.sleep(1)
            except Exception as e:
                logger.error(f"[ExitController] Monitoring error: {str(e)}", exc_info=True)
                await asyncio.sleep(1)

    def _check_exit_conditions(self, position) -> ExitSignal:
        """
        Check all exit conditions for a position

        Returns:
            ExitSignal type (MANUAL if no exit condition met)
        """
        current_price = position.current_price
        entry_price = position.entry_price

        # Priority 1: Time-based exit (max hold time exceeded)
        if position.hold_seconds >= position.max_hold_time_seconds:
            logger.warning(
                f"[TIME_EXIT_SIGNAL] {position.ticker} ({position.position_id}): "
                f"Hold time {position.hold_seconds:.1f}s >= Max {position.max_hold_time_seconds}s"
            )
            return ExitSignal.TIME_LIMIT

        # Priority 2: Stop Loss (loss limit exceeded)
        if current_price <= position.stop_loss_price:
            loss_pct = ((current_price - entry_price) / entry_price) * 100
            logger.warning(
                f"[SL_EXIT_SIGNAL] {position.ticker} ({position.position_id}): "
                f"Price {current_price:.0f} <= SL {position.stop_loss_price:.0f}, "
                f"Loss {loss_pct:.2f}%"
            )
            return ExitSignal.STOP_LOSS

        # Priority 3: Take Profit (profit target reached)
        if current_price >= position.take_profit_price:
            profit_pct = ((current_price - entry_price) / entry_price) * 100
            logger.warning(
                f"[TP_EXIT_SIGNAL] {position.ticker} ({position.position_id}): "
                f"Price {current_price:.0f} >= TP {position.take_profit_price:.0f}, "
                f"Profit {profit_pct:.2f}%"
            )
            return ExitSignal.TAKE_PROFIT

        # Debug: Show position monitoring status (only for first few checks per position per minute to avoid spam)
        # logger.debug(f"[CHECK_EXIT] {position.ticker}: Hold={position.hold_seconds:.1f}s/{position.max_hold_time_seconds}s, Price={current_price:.0f}, TP={position.take_profit_price:.0f}, SL={position.stop_loss_price:.0f}")

        # No exit condition
        return ExitSignal.MANUAL

    async def _execute_exit(self, position, exit_signal: ExitSignal) -> bool:
        """
        Execute position exit

        Returns:
            True if successful
        """
        try:
            if exit_signal == ExitSignal.TAKE_PROFIT:
                success = await self.trader.exit_position(
                    position.position_id,
                    exit_reason="TP_HIT",
                    exit_price=position.take_profit_price
                )
            elif exit_signal == ExitSignal.STOP_LOSS:
                success = await self.trader.exit_position(
                    position.position_id,
                    exit_reason="SL_HIT",
                    exit_price=position.stop_loss_price
                )
            elif exit_signal == ExitSignal.TIME_LIMIT:
                success = await self.trader.exit_position(
                    position.position_id,
                    exit_reason="TIME_EXIT",
                    exit_price=position.current_price
                )
            else:
                return False

            if success:
                # Record exit
                self._record_exit(position, exit_signal)
                return True

            return False

        except Exception as e:
            logger.error(f"[ExitController] Exit execution error: {str(e)}")
            return False

    def _record_exit(self, position, exit_signal: ExitSignal) -> None:
        """Record exit for analytics"""
        exit_record = {
            "position_id": position.position_id,
            "ticker": position.ticker,
            "pattern_type": position.pattern_type,
            "entry_price": position.entry_price,
            "exit_price": position.exit_price,
            "exit_signal": exit_signal.value,
            "profit_pct": position.profit_pct,
            "profit_krw": position.profit_krw,
            "hold_seconds": position.hold_seconds,
            "exit_time": datetime.now().isoformat(),
        }
        self.exit_history.append(exit_record)

    def get_exit_statistics(self) -> Dict:
        """Get exit statistics"""
        if not self.exit_history:
            return {
                "total_exits": 0,
                "tp_exits": 0,
                "sl_exits": 0,
                "time_exits": 0,
                "avg_profit_pct": 0.0,
                "win_rate": 0.0,
            }

        total = len(self.exit_history)
        tp_exits = len([e for e in self.exit_history if e["exit_signal"] == "TAKE_PROFIT"])
        sl_exits = len([e for e in self.exit_history if e["exit_signal"] == "STOP_LOSS"])
        time_exits = len([e for e in self.exit_history if e["exit_signal"] == "TIME_LIMIT"])

        winning = len([e for e in self.exit_history if e["profit_pct"] > 0])
        avg_profit = sum([e["profit_pct"] for e in self.exit_history]) / total if total > 0 else 0.0

        return {
            "total_exits": total,
            "tp_exits": tp_exits,
            "tp_exit_rate": (tp_exits / total * 100) if total > 0 else 0.0,
            "sl_exits": sl_exits,
            "sl_exit_rate": (sl_exits / total * 100) if total > 0 else 0.0,
            "time_exits": time_exits,
            "time_exit_rate": (time_exits / total * 100) if total > 0 else 0.0,
            "winning_exits": winning,
            "win_rate": (winning / total * 100) if total > 0 else 0.0,
            "avg_profit_pct": avg_profit,
        }

    def get_last_exits(self, count: int = 10) -> List[Dict]:
        """Get last N exits"""
        return self.exit_history[-count:]


# Global instance
_exit_controller: Optional[ExitController] = None


def get_exit_controller(trader, ws_client) -> ExitController:
    """Get or create global exit controller instance"""
    global _exit_controller
    if _exit_controller is None:
        _exit_controller = ExitController(trader, ws_client)
    return _exit_controller
