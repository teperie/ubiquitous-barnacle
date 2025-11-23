"""
Automated Trading Orchestrator - Main entry point for automated trading system
Coordinates all components: WebSocket, pattern detection, trading, and exit management
"""

import asyncio
import logging
from typing import Optional, Dict
from datetime import datetime

logger = logging.getLogger(__name__)


class AutoTradingOrchestrator:
    """
    Main orchestrator for automated trading system

    Responsibilities:
    - Coordinate all trading components
    - Manage real-time data flow
    - Orchestrate pattern detection → entry → exit
    """

    def __init__(
        self,
        ws_client,
        api_client,
        trader,
        exit_controller,
        pattern_detector,
        forbidden_filter,
        volume_analyzer,
        trading_system=None,
    ):
        """
        Initialize orchestrator

        Args:
            ws_client: UpbitWebSocketClient
            api_client: Upbit REST API client
            trader: AutomatedTrader
            exit_controller: ExitController
            pattern_detector: PatternDetector
            forbidden_filter: ForbiddenPatternFilter
            volume_analyzer: VolumeAnalyzer
            trading_system: AutomatedTradingSystem (for statistics logging)
        """
        self.ws_client = ws_client
        self.api_client = api_client
        self.trader = trader
        self.exit_controller = exit_controller
        self.pattern_detector = pattern_detector
        self.forbidden_filter = forbidden_filter
        self.volume_analyzer = volume_analyzer
        self.trading_system = trading_system

        self.is_running = False
        self.processing_task: Optional[asyncio.Task] = None
        self.last_stats_log_time = 0  # For periodic logging

        logger.info("[Orchestrator] Initialized")

    async def start(self, session_id: str, config: Dict = None) -> None:
        """Start automated trading orchestrator"""
        if self.is_running:
            logger.warning("[Orchestrator] Already running")
            return

        try:
            # Start all components
            await self.trader.start_session(session_id, config)
            await self.exit_controller.start_monitoring()

            # Register WebSocket callbacks
            self.ws_client.on_aggregated = self._on_aggregated_tick
            self.ws_client.on_tick = self._on_tick
            self.ws_client.on_myasset = self._on_myasset_update

            self.is_running = True
            self.processing_task = asyncio.create_task(self._event_processing_loop())

            logger.info(f"[Orchestrator] Started for session {session_id}")

        except Exception as e:
            logger.error(f"[Orchestrator] Start error: {str(e)}")
            self.is_running = False
            raise

    async def stop(self) -> None:
        """Stop orchestrator and close all positions"""
        self.is_running = False

        try:
            if self.processing_task:
                self.processing_task.cancel()
                try:
                    await self.processing_task
                except asyncio.CancelledError:
                    pass

            await self.trader.stop_session()
            await self.exit_controller.stop_monitoring()

            logger.info("[Orchestrator] Stopped")

        except Exception as e:
            logger.error(f"[Orchestrator] Stop error: {str(e)}")

    def _on_tick(self, tick_data) -> None:
        """Handle individual tick (체결) data from WebSocket"""
        try:
            if not self.is_running:
                return

            ticker = tick_data.ticker
            # Tick data is automatically processed by WebSocket
            # Used here for real-time monitoring

        except Exception as e:
            logger.debug(f"[Orchestrator] Tick processing error: {str(e)}")

    def _on_aggregated_tick(self, agg_tick) -> None:
        """Handle 5-second aggregated tick data from WebSocket"""
        try:
            if not self.is_running:
                return

            ticker = agg_tick.ticker

            # DEBUG: Log aggregated tick reception
            logger.debug(f"[AGG_TICK] {ticker} | O:{agg_tick.open_price} H:{agg_tick.high_price} L:{agg_tick.low_price} C:{agg_tick.close_price} V:{agg_tick.volume}")

            # Update volume metrics
            self.volume_analyzer.update_volume(ticker, agg_tick.volume)

            # Schedule pattern detection (don't block)
            asyncio.create_task(self._process_patterns(ticker, agg_tick))

        except Exception as e:
            logger.error(f"[Orchestrator] Aggregated tick error: {str(e)}")

    def _on_myasset_update(self, myasset_data: dict) -> None:
        """Handle myAsset (자산) update from WebSocket"""
        try:
            if not self.is_running:
                return

            # Update trader's account state with real-time asset data
            self.trader.account.update_from_myasset(myasset_data)

            # Log balance information for monitoring
            logger.info(
                f"[MYASSET_UPDATE] Available={self.trader.account.available_balance:,.0f} KRW | "
                f"Locked={self.trader.account.locked_balance:,.0f} KRW | "
                f"Coins={len(self.trader.account.coin_holdings)}"
            )

        except Exception as e:
            logger.error(f"[Orchestrator] MyAsset update error: {str(e)}")

    async def _process_patterns(self, ticker: str, agg_tick) -> None:
        """
        Process pattern detection for a ticker

        Flow:
        1. Validate forbidden patterns
        2. Detect Pattern A, B, C
        3. Execute entry if signal detected
        """
        try:
            # DEBUG: Log pattern processing start
            logger.debug(f"[PATTERN_PROC_START] {ticker}")

            # Check if we can trade this ticker
            if not self.trader.can_trade():
                logger.debug(f"[PATTERN_SKIP] {ticker}: Cannot trade (trader blocked)")
                return

            if not self.trader.can_enter_ticker(ticker):
                logger.debug(f"[PATTERN_SKIP] {ticker}: Cannot enter ticker (position limit)")
                return

            # Get recent raw ticks for pattern detection
            # Raw ticks are used for immediate responsiveness
            latest_ticks = self.ws_client.get_latest_ticks(ticker, count=10)
            if not latest_ticks:
                logger.debug(f"[PATTERN_SKIP] {ticker}: No ticks available")
                return

            logger.debug(f"[PATTERN_TICKS] {ticker}: Got {len(latest_ticks)} raw ticks")

            # 1. Forbidden pattern check
            spread = self._calculate_spread(latest_ticks)
            candle_color = "red" if agg_tick.close_price < agg_tick.open_price else "green"

            forbidden_result = self.forbidden_filter.check_all(
                ticker=ticker,
                current_price=agg_tick.close_price,
                spread_pct=spread,
                candle_color=candle_color,
                candle_volume=agg_tick.volume,
                avg_volume_baseline=self.volume_analyzer._calculate_baseline(ticker),
                market_cap_krw=0,  # TODO: Get from market data
                daily_change_pct=0,  # TODO: Get from market data
                market_warning="NONE",  # TODO: Get from ticker data
            )

            if not forbidden_result.is_allowed:
                logger.debug(f"[PATTERN_FORBIDDEN] {ticker}: {forbidden_result.reason}")
                return

            logger.debug(f"[PATTERN_ALLOWED] {ticker}: Forbidden check passed")

            # 2. Pattern detection
            signal = await self._detect_signals(ticker, agg_tick, latest_ticks)

            if signal:
                logger.info(f"[PATTERN_DETECTED] {ticker} - Pattern {signal.pattern_type} | Price: {signal.entry_price:.0f} | Confidence: {signal.confidence:.2f}")

                # 3. Execute entry
                logger.info(f"[ENTRY_ATTEMPT] {ticker} at {signal.entry_price:.0f} KRW (Pattern {signal.pattern_type})")
                position_id = await self.trader.enter_position(
                    ticker=ticker,
                    pattern_type=signal.pattern_type,
                    entry_price=signal.entry_price,
                    pattern_confidence=signal.confidence,
                    entry_indicators=signal.indicators,
                )

                if position_id:
                    logger.info(f"[ENTRY_SUCCESS] {ticker} - Position {position_id} opened at {signal.entry_price:.0f} KRW")
                    # Pattern detector will reset state after entry
                    self.pattern_detector.reset_pattern_state(ticker, signal.pattern_type)
                else:
                    logger.warning(f"[ENTRY_FAILED] {ticker}: Entry rejected or insufficient balance")
            else:
                logger.debug(f"[PATTERN_NONE] {ticker}: No pattern detected")

        except Exception as e:
            logger.error(f"[ORCHESTRATOR_ERROR] {ticker}: {str(e)}", exc_info=True)

    async def _detect_signals(self, ticker: str, agg_tick, latest_ticks):
        """Detect Pattern A, B, or C signals"""
        try:
            logger.debug(f"[SIGNAL_DETECT_START] {ticker} | Price:{agg_tick.close_price}")

            # Try Pattern A first (most common - 10~50 signals/day)
            logger.debug(f"[SIGNAL_CHECK_A] {ticker}")
            signal = await self.pattern_detector.detect_pattern_a(
                ticker=ticker,
                current_price=agg_tick.close_price,
                recent_ticks=latest_ticks,
                ask_bid_data={
                    "best_ask_price": agg_tick.close_price * 1.001,  # Approx
                    "best_bid_price": agg_tick.close_price * 0.999,  # Approx
                },
            )

            if signal:
                logger.debug(f"[SIGNAL_FOUND_A] {ticker}: {signal}")
                return signal

            # Calculate metrics from latest_ticks (raw ticks) for Pattern B and C
            minute_high = max((t.trade_price for t in latest_ticks), default=agg_tick.close_price)
            minute_volume = sum(t.trade_volume for t in latest_ticks)
            lowest_price = min((t.trade_price for t in latest_ticks), default=agg_tick.close_price)

            # Try Pattern B (pullback pattern - 5+ signals/day)
            logger.debug(f"[SIGNAL_CHECK_B] {ticker}")
            signal = await self.pattern_detector.detect_pattern_b(
                ticker=ticker,
                current_price=agg_tick.close_price,
                minute_high=minute_high,
                minute_volume=minute_volume,
                orderbook_data={
                    "total_bid_size": 1,  # Placeholder
                    "total_ask_size": 1,  # Placeholder
                },
            )

            if signal:
                logger.debug(f"[SIGNAL_FOUND_B] {ticker}: {signal}")
                return signal

            # Try Pattern C (drop recovery pattern - 3~10 signals/day)
            logger.debug(f"[SIGNAL_CHECK_C] {ticker}")
            signal = await self.pattern_detector.detect_pattern_c(
                ticker=ticker,
                current_price=agg_tick.close_price,
                lowest_price=lowest_price,
                latest_volume=minute_volume,
            )

            if signal:
                logger.debug(f"[SIGNAL_FOUND_C] {ticker}: {signal}")
                return signal

            logger.debug(f"[SIGNAL_NONE] {ticker}: All patterns checked, none triggered")
            return None

        except Exception as e:
            logger.error(f"[SIGNAL_ERROR] {ticker}: {str(e)}", exc_info=True)
            return None

    def _calculate_spread(self, ticks) -> float:
        """Calculate bid-ask spread from ticks"""
        if not ticks or len(ticks) < 2:
            return 0.0

        # Approximate spread from tick history
        prices = [t.trade_price for t in ticks]
        min_price = min(prices)
        max_price = max(prices)

        if min_price <= 0:
            return 0.0

        return (max_price - min_price) / min_price

    async def _event_processing_loop(self) -> None:
        """Background loop for non-blocking event processing and periodic logging"""
        log_interval = 60  # Log statistics every 60 seconds
        while self.is_running:
            try:
                # Periodically log trading statistics (every 60 seconds)
                current_time = datetime.now().timestamp()
                if current_time - self.last_stats_log_time >= log_interval:
                    if self.trading_system:
                        self.trading_system.log_realtime_statistics()
                    self.last_stats_log_time = current_time

                await asyncio.sleep(1)  # Light background processing

            except asyncio.CancelledError:
                logger.info("[Orchestrator] Event loop cancelled")
                break
            except Exception as e:
                logger.error(f"[Orchestrator] Event loop error: {str(e)}")
                await asyncio.sleep(1)

    def get_status(self) -> Dict:
        """Get orchestrator status"""
        return {
            "is_running": self.is_running,
            "trader_status": "running" if self.trader.is_running else "stopped",
            "exit_monitoring": self.exit_controller.is_monitoring,
            "timestamp": datetime.now().isoformat(),
        }


# Global instance
_orchestrator: Optional[AutoTradingOrchestrator] = None


def get_orchestrator(
    ws_client,
    api_client,
    trader,
    exit_controller,
    pattern_detector,
    forbidden_filter,
    volume_analyzer,
) -> AutoTradingOrchestrator:
    """Get or create global orchestrator instance"""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AutoTradingOrchestrator(
            ws_client=ws_client,
            api_client=api_client,
            trader=trader,
            exit_controller=exit_controller,
            pattern_detector=pattern_detector,
            forbidden_filter=forbidden_filter,
            volume_analyzer=volume_analyzer,
        )
    return _orchestrator
