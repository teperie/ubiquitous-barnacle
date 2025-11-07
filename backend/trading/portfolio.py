"""Portfolio management and tracking"""
from typing import Dict, List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from backend.api.upbit_client import UpbitClient
from backend.database.repository import PortfolioSnapshotRepository, TradeRepository
from backend.database.models import OrderSide, OrderStatus
from backend.utils.logger import get_logger
import json

logger = get_logger(__name__)


class Portfolio:
    """Manages portfolio tracking and analysis"""

    def __init__(self, db_session: Session, upbit_client: UpbitClient):
        """
        Initialize portfolio manager

        Args:
            db_session: Database session
            upbit_client: Upbit API client
        """
        self.db = db_session
        self.client = upbit_client

    def get_current_portfolio(self) -> Dict[str, Any]:
        """
        Get current portfolio state

        Returns:
            Dictionary with portfolio information
        """
        try:
            if self.client.is_authenticated():
                return self._get_real_portfolio()
            else:
                return self._get_simulated_portfolio()

        except Exception as e:
            logger.error(f"Error getting portfolio: {e}")
            return {
                "total_krw": 0,
                "total_crypto_value": 0,
                "total_value": 0,
                "holdings": [],
                "error": str(e)
            }

    def _get_real_portfolio(self) -> Dict[str, Any]:
        """Get real portfolio from Upbit"""
        balances = self.client.get_balances()

        total_krw = 0
        total_crypto_value = 0
        holdings = []

        for balance in balances:
            currency = balance.get('currency')
            amount = float(balance.get('balance', 0))
            locked = float(balance.get('locked', 0))
            avg_buy_price = float(balance.get('avg_buy_price', 0))

            if currency == 'KRW':
                total_krw = amount
            elif amount > 0:
                # Get current price
                ticker = f"KRW-{currency}"
                current_price = self.client.get_current_price(ticker)

                if current_price:
                    current_value = amount * current_price
                    total_crypto_value += current_value

                    # Calculate profit/loss
                    if avg_buy_price > 0:
                        profit_loss = (current_price - avg_buy_price) * amount
                        profit_loss_percent = ((current_price - avg_buy_price) / avg_buy_price) * 100
                    else:
                        profit_loss = 0
                        profit_loss_percent = 0

                    holdings.append({
                        "ticker": ticker,
                        "currency": currency,
                        "amount": amount,
                        "locked": locked,
                        "avg_buy_price": avg_buy_price,
                        "current_price": current_price,
                        "current_value": current_value,
                        "profit_loss": profit_loss,
                        "profit_loss_percent": profit_loss_percent
                    })

        total_value = total_krw + total_crypto_value

        return {
            "total_krw": total_krw,
            "total_crypto_value": total_crypto_value,
            "total_value": total_value,
            "holdings": holdings,
            "timestamp": datetime.now().isoformat()
        }

    def _get_simulated_portfolio(self) -> Dict[str, Any]:
        """Get simulated portfolio from trade history"""
        # Get all filled trades
        trades = TradeRepository.get_all(
            self.db,
            status=OrderStatus.FILLED,
            limit=1000
        )

        # Calculate holdings per ticker
        holdings_map: Dict[str, Dict] = {}
        total_krw = 1000000  # Starting balance

        for trade in reversed(trades):  # Process oldest first
            ticker = trade.ticker

            if ticker not in holdings_map:
                holdings_map[ticker] = {
                    "amount": 0,
                    "total_cost": 0
                }

            if trade.side == OrderSide.BUY:
                holdings_map[ticker]["amount"] += trade.volume
                holdings_map[ticker]["total_cost"] += trade.total_amount + trade.fee
                total_krw -= (trade.total_amount + trade.fee)
            elif trade.side == OrderSide.SELL:
                holdings_map[ticker]["amount"] -= trade.volume
                total_krw += (trade.total_amount - trade.fee)

        # Get current values
        holdings = []
        total_crypto_value = 0

        for ticker, holding in holdings_map.items():
            amount = holding["amount"]

            if amount > 0:
                current_price = self.client.get_current_price(ticker)

                if current_price:
                    avg_buy_price = holding["total_cost"] / amount if amount > 0 else 0
                    current_value = amount * current_price
                    total_crypto_value += current_value

                    profit_loss = (current_price - avg_buy_price) * amount
                    profit_loss_percent = ((current_price - avg_buy_price) / avg_buy_price) * 100 if avg_buy_price > 0 else 0

                    holdings.append({
                        "ticker": ticker,
                        "amount": amount,
                        "avg_buy_price": avg_buy_price,
                        "current_price": current_price,
                        "current_value": current_value,
                        "profit_loss": profit_loss,
                        "profit_loss_percent": profit_loss_percent
                    })

        total_value = total_krw + total_crypto_value

        return {
            "total_krw": total_krw,
            "total_crypto_value": total_crypto_value,
            "total_value": total_value,
            "holdings": holdings,
            "timestamp": datetime.now().isoformat(),
            "mode": "simulation"
        }

    def take_snapshot(self) -> bool:
        """
        Take a snapshot of current portfolio and save to database

        Returns:
            True if successful
        """
        try:
            portfolio = self.get_current_portfolio()

            # Calculate profit/loss
            initial_balance = 1000000  # Could be stored in config
            profit_loss = portfolio['total_value'] - initial_balance
            profit_loss_percent = (profit_loss / initial_balance) * 100

            snapshot_data = {
                "total_krw": portfolio['total_krw'],
                "total_crypto_value": portfolio['total_crypto_value'],
                "total_value": portfolio['total_value'],
                "holdings": json.dumps(portfolio['holdings']),
                "profit_loss": profit_loss,
                "profit_loss_percent": profit_loss_percent
            }

            PortfolioSnapshotRepository.create(self.db, snapshot_data)
            logger.info(f"Portfolio snapshot saved: {portfolio['total_value']:,.0f} KRW")

            return True

        except Exception as e:
            logger.error(f"Failed to take portfolio snapshot: {e}")
            return False

    def get_performance_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        Get portfolio performance summary

        Args:
            days: Number of days to analyze

        Returns:
            Performance summary
        """
        try:
            # Get snapshots
            snapshots = PortfolioSnapshotRepository.get_history(self.db, days=days)

            if not snapshots:
                return {
                    "error": "No snapshot data available"
                }

            # Get first and latest snapshots
            latest = snapshots[0]
            oldest = snapshots[-1]

            # Calculate changes
            value_change = latest.total_value - oldest.total_value
            value_change_percent = (value_change / oldest.total_value) * 100 if oldest.total_value > 0 else 0

            # Get current portfolio
            current = self.get_current_portfolio()

            # Get trade statistics
            trade_stats = TradeRepository.get_statistics(self.db)

            return {
                "current_value": latest.total_value,
                "value_change": value_change,
                "value_change_percent": value_change_percent,
                "total_profit_loss": latest.profit_loss,
                "total_profit_loss_percent": latest.profit_loss_percent,
                "period_days": days,
                "holdings_count": len(current['holdings']),
                "trade_statistics": trade_stats,
                "latest_snapshot": {
                    "date": latest.created_at.isoformat(),
                    "total_value": latest.total_value,
                    "krw": latest.total_krw,
                    "crypto_value": latest.total_crypto_value
                }
            }

        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {"error": str(e)}

    def get_holdings_by_ticker(self, ticker: str) -> Optional[Dict[str, Any]]:
        """
        Get holdings information for a specific ticker

        Args:
            ticker: Market ticker

        Returns:
            Holdings information or None
        """
        portfolio = self.get_current_portfolio()

        for holding in portfolio.get('holdings', []):
            if holding['ticker'] == ticker:
                return holding

        return None
