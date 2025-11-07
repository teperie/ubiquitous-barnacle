"""Market data API routes"""
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from backend.api.upbit_client import get_upbit_client
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/tickers")
async def get_tickers(fiat: str = "KRW"):
    """Get all available tickers"""
    try:
        client = get_upbit_client()
        tickers = client.get_tickers(fiat=fiat)
        return {"tickers": tickers}
    except Exception as e:
        logger.error(f"Error getting tickers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/price/{ticker}")
async def get_price(ticker: str):
    """Get current price for a ticker"""
    try:
        client = get_upbit_client()
        price = client.get_current_price(ticker)

        if price is None:
            raise HTTPException(status_code=404, detail=f"Price not found for {ticker}")

        return {
            "ticker": ticker,
            "price": price
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting price: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/prices")
async def get_prices(tickers: str = Query(..., description="Comma-separated ticker list")):
    """Get current prices for multiple tickers"""
    try:
        client = get_upbit_client()
        ticker_list = [t.strip() for t in tickers.split(",")]
        prices = client.get_current_prices(ticker_list)

        return {"prices": prices}
    except Exception as e:
        logger.error(f"Error getting prices: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ohlcv/{ticker}")
async def get_ohlcv(
    ticker: str,
    interval: str = "day",
    count: int = 200
):
    """Get OHLCV data for a ticker"""
    try:
        client = get_upbit_client()
        data = client.get_ohlcv(ticker, interval=interval, count=count)

        if data is None or data.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {ticker}")

        # Convert to JSON-serializable format
        data_dict = data.reset_index().to_dict(orient='records')

        # Convert timestamps to ISO format
        for record in data_dict:
            if 'index' in record:
                record['timestamp'] = record.pop('index').isoformat()

        return {
            "ticker": ticker,
            "interval": interval,
            "count": len(data_dict),
            "data": data_dict
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting OHLCV data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/orderbook/{ticker}")
async def get_orderbook(ticker: str):
    """Get orderbook for a ticker"""
    try:
        client = get_upbit_client()
        orderbook = client.get_orderbook(ticker)

        if orderbook is None:
            raise HTTPException(status_code=404, detail=f"Orderbook not found for {ticker}")

        return {
            "ticker": ticker,
            "orderbook": orderbook
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting orderbook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/info/{ticker}")
async def get_market_info(ticker: str):
    """Get comprehensive market information"""
    try:
        client = get_upbit_client()
        info = client.get_market_info(ticker)

        return info
    except Exception as e:
        logger.error(f"Error getting market info: {e}")
        raise HTTPException(status_code=500, detail=str(e))
