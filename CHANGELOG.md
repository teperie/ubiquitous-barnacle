# Changelog

All notable changes to this project will be documented in this file.

## [1.0.1] - 2025-11-08

### Fixed
- WebSocket connection stability issue - connections no longer disconnect every 5 seconds
- Implemented server-side heartbeat mechanism to keep WebSocket connections alive
- Added 30-second periodic heartbeat messages to maintain persistent connections
- Added proper timeout handling for WebSocket message receiving

## [1.0.0] - 2025-01-XX

### Added
- Initial release
- FastAPI backend with REST API
- WebSocket support for real-time updates
- 5 built-in trading strategies:
  - Volatility Breakout
  - Moving Average Crossover
  - RSI Strategy
  - Bollinger Bands
  - Custom Template
- Backtesting engine with performance metrics
- Portfolio management and tracking
- Trading engine with buy/sell execution
- Stop-loss and take-profit automation
- SQLite database for data persistence
- Web UI dashboard
- Comprehensive logging system
- Configuration management
- Trading mode switching (simulation/real)
- Upbit API integration with pyupbit
- Strategy customization framework
- Real-time notifications
- Trade history tracking
- Market data API endpoints

### Features
- Easy strategy customization
- Multiple strategies can run simultaneously
- Complete backtesting with equity curve
- Risk management controls
- Real-time price monitoring
- WebSocket notifications
- RESTful API
- Automatic database migrations
- Configurable parameters
- Extensive API documentation

### Documentation
- README with installation guide
- Quick start guide
- API documentation
- Strategy customization guide
- Configuration examples

## Roadmap

### [1.1.0] - Future
- [ ] Telegram bot integration
- [ ] Email notifications
- [ ] More technical indicators
- [ ] Machine learning strategies
- [ ] Multi-exchange support
- [ ] Advanced charting
- [ ] Strategy optimizer
- [ ] Paper trading improvements
- [ ] Mobile app
- [ ] Docker support

### [1.2.0] - Future
- [ ] Grid trading strategy
- [ ] DCA (Dollar Cost Averaging)
- [ ] Trailing stop-loss
- [ ] Portfolio rebalancing
- [ ] Risk analytics dashboard
- [ ] Trade journal
- [ ] Performance reports
- [ ] Strategy marketplace

## Contributing

We welcome contributions! Please see README.md for guidelines.

## License

MIT License - see LICENSE file for details
