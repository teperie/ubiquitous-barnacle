"""Backtesting engine for strategy validation"""
from typing import Dict, Any, List, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from sqlalchemy.orm import Session
from backend.strategies.base_strategy import BaseStrategy, Signal
from backend.database.repository import BacktestResultRepository
from backend.utils.logger import get_logger
from backend.utils.config import get_config
import json

logger = get_logger(__name__)


class Backtester:
    """Backtest trading strategies on historical data"""

    def __init__(self, db_session: Session):
        """
        Initialize backtester

        Args:
            db_session: Database session
        """
        self.db = db_session
        self.initial_balance = get_config("backtesting.initial_balance", 1000000)
        self.commission = get_config("backtesting.commission", 0.0005)

    def run_backtest(
        self,
        strategy: BaseStrategy,
        start_date: datetime = None,
        end_date: datetime = None,
        interval: str = "day"
    ) -> Dict[str, Any]:
        """
        Run backtest for a strategy

        Args:
            strategy: Strategy to backtest
            start_date: Start date for backtest
            end_date: End date for backtest
            interval: Time interval (day, minute60, etc.)

        Returns:
            Backtest results dictionary
        """
        try:
            logger.info(f"Starting backtest for {strategy.name} on {strategy.ticker}")

            # Set default dates if not provided
            if end_date is None:
                end_date = datetime.now()
            if start_date is None:
                start_date = end_date - timedelta(days=365)

            # Get historical data
            data = strategy.get_data(interval=interval, count=500)
            if data is None or data.empty:
                logger.error("Failed to get historical data")
                return None

            # Filter by date range
            data = data[start_date:end_date]

            if data.empty:
                logger.error("No data in specified date range")
                return None

            # Initialize backtest state
            balance = self.initial_balance
            holdings = 0.0
            avg_buy_price = 0.0
            trades: List[Dict] = []
            equity_curve: List[Dict] = []

            # Run through historical data
            for date, row in data.iterrows():
                current_price = float(row['close'])

                # Calculate current equity
                equity = balance + (holdings * current_price)
                equity_curve.append({
                    "date": date.isoformat(),
                    "equity": equity,
                    "balance": balance,
                    "holdings_value": holdings * current_price
                })

                # Check if we have enough data for indicators
                history = data.loc[:date]
                if len(history) < 50:  # Skip if insufficient history
                    continue

                # Check buy signal
                should_buy, buy_reason = strategy.should_buy(current_price, history)

                if should_buy and holdings == 0 and balance > 0:
                    # Execute buy
                    trade_amount = min(balance * 0.95, strategy.params.get('max_trade_amount', balance))
                    volume = trade_amount / current_price
                    fee = trade_amount * self.commission

                    holdings = volume
                    avg_buy_price = current_price
                    balance -= (trade_amount + fee)

                    trades.append({
                        "date": date.isoformat(),
                        "side": "buy",
                        "price": current_price,
                        "volume": volume,
                        "amount": trade_amount,
                        "fee": fee,
                        "reason": buy_reason
                    })

                    logger.debug(f"[BT] BUY: {date.date()} @ {current_price:,.0f}, Volume: {volume:.8f}")

                # Check sell signal
                elif holdings > 0:
                    should_sell, sell_reason = strategy.should_sell(current_price, history, avg_buy_price)

                    if should_sell:
                        # Execute sell
                        trade_amount = holdings * current_price
                        fee = trade_amount * self.commission
                        profit = (current_price - avg_buy_price) * holdings - fee

                        balance += (trade_amount - fee)

                        trades.append({
                            "date": date.isoformat(),
                            "side": "sell",
                            "price": current_price,
                            "volume": holdings,
                            "amount": trade_amount,
                            "fee": fee,
                            "profit": profit,
                            "profit_percent": ((current_price - avg_buy_price) / avg_buy_price) * 100,
                            "reason": sell_reason
                        })

                        logger.debug(f"[BT] SELL: {date.date()} @ {current_price:,.0f}, Profit: {profit:,.0f}")

                        holdings = 0
                        avg_buy_price = 0

            # Close any open position at end
            if holdings > 0:
                current_price = float(data.iloc[-1]['close'])
                trade_amount = holdings * current_price
                fee = trade_amount * self.commission
                profit = (current_price - avg_buy_price) * holdings - fee

                balance += (trade_amount - fee)

                trades.append({
                    "date": data.index[-1].isoformat(),
                    "side": "sell",
                    "price": current_price,
                    "volume": holdings,
                    "amount": trade_amount,
                    "fee": fee,
                    "profit": profit,
                    "profit_percent": ((current_price - avg_buy_price) / avg_buy_price) * 100,
                    "reason": "Closing position at end of backtest"
                })

                holdings = 0

            # Calculate statistics
            final_balance = balance
            total_return = final_balance - self.initial_balance
            total_return_percent = (total_return / self.initial_balance) * 100

            # Analyze trades
            winning_trades = [t for t in trades if t.get('side') == 'sell' and t.get('profit', 0) > 0]
            losing_trades = [t for t in trades if t.get('side') == 'sell' and t.get('profit', 0) <= 0]
            total_trades = len([t for t in trades if t.get('side') == 'sell'])

            win_rate = (len(winning_trades) / total_trades * 100) if total_trades > 0 else 0

            # Calculate max drawdown
            max_drawdown = self._calculate_max_drawdown(equity_curve)

            # Calculate Sharpe ratio
            sharpe_ratio = self._calculate_sharpe_ratio(equity_curve)

            results = {
                "strategy_name": strategy.name,
                "ticker": strategy.ticker,
                "start_date": start_date,
                "end_date": end_date,
                "initial_balance": self.initial_balance,
                "final_balance": final_balance,
                "total_return": total_return,
                "total_return_percent": total_return_percent,
                "total_trades": total_trades,
                "winning_trades": len(winning_trades),
                "losing_trades": len(losing_trades),
                "win_rate": win_rate,
                "max_drawdown": max_drawdown,
                "sharpe_ratio": sharpe_ratio,
                "parameters": strategy.params,
                "trade_history": trades,
                "equity_curve": equity_curve
            }

            # Save results to database
            self._save_results(results)

            logger.info(f"Backtest completed: Return: {total_return_percent:.2f}%, Trades: {total_trades}, Win Rate: {win_rate:.2f}%")

            return results

        except Exception as e:
            logger.error(f"Error running backtest: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _calculate_max_drawdown(self, equity_curve: List[Dict]) -> float:
        """Calculate maximum drawdown"""
        if not equity_curve:
            return 0.0

        equities = [e['equity'] for e in equity_curve]
        peak = equities[0]
        max_dd = 0.0

        for equity in equities:
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak * 100
            if dd > max_dd:
                max_dd = dd

        return max_dd

    def _calculate_sharpe_ratio(self, equity_curve: List[Dict], risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe ratio"""
        if len(equity_curve) < 2:
            return 0.0

        equities = [e['equity'] for e in equity_curve]
        returns = np.diff(equities) / equities[:-1]

        if len(returns) == 0 or np.std(returns) == 0:
            return 0.0

        mean_return = np.mean(returns)
        std_return = np.std(returns)

        # Annualized Sharpe ratio
        sharpe = (mean_return - risk_free_rate / 252) / std_return * np.sqrt(252)

        return float(sharpe)

    def _save_results(self, results: Dict[str, Any]):
        """Save backtest results to database"""
        try:
            result_data = {
                "strategy_name": results['strategy_name'],
                "ticker": results['ticker'],
                "start_date": results['start_date'],
                "end_date": results['end_date'],
                "initial_balance": results['initial_balance'],
                "final_balance": results['final_balance'],
                "total_return": results['total_return'],
                "total_return_percent": results['total_return_percent'],
                "total_trades": results['total_trades'],
                "winning_trades": results['winning_trades'],
                "losing_trades": results['losing_trades'],
                "win_rate": results['win_rate'],
                "max_drawdown": results['max_drawdown'],
                "sharpe_ratio": results['sharpe_ratio'],
                "parameters": json.dumps(results['parameters']),
                "trade_history": json.dumps(results['trade_history']),
                "equity_curve": json.dumps(results['equity_curve'])
            }

            BacktestResultRepository.create(self.db, result_data)
            logger.info("Backtest results saved to database")

        except Exception as e:
            logger.error(f"Failed to save backtest results: {e}")

    def compare_strategies(
        self,
        strategies: List[BaseStrategy],
        start_date: datetime = None,
        end_date: datetime = None
    ) -> List[Dict[str, Any]]:
        """
        Compare multiple strategies

        Args:
            strategies: List of strategies to compare
            start_date: Start date
            end_date: End date

        Returns:
            List of backtest results
        """
        results = []

        for strategy in strategies:
            result = self.run_backtest(strategy, start_date, end_date)
            if result:
                results.append(result)

        # Sort by total return
        results.sort(key=lambda x: x['total_return_percent'], reverse=True)

        return results
