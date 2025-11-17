#!/usr/bin/env python3
"""
원버튼 자동 매매 시작 스크립트
One-Click Automated Trading Startup Script
"""

import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def main():
    """메인 시작 함수"""
    try:
        logger.info("=" * 80)
        logger.info("자동 매매 시스템 시작 / Automated Trading System Starting")
        logger.info("=" * 80)

        # 1. 데이터베이스 초기화
        logger.info("\n[1/4] 데이터베이스 초기화 중... (Initializing database)")
        try:
            from backend.database.database import engine
            from backend.database.models import Base
            Base.metadata.create_all(bind=engine)
            logger.info("✓ 데이터베이스 준비 완료 (Database ready)")
        except Exception as e:
            logger.error(f"✗ 데이터베이스 초기화 실패: {e}")
            logger.info("\n해결책 (Solution):")
            logger.info("  1. .env 파일이 있는지 확인하세요")
            logger.info("  2. UPBIT_ACCESS_KEY와 UPBIT_SECRET_KEY를 설정하세요")
            logger.error(f"  Error details: {e}")
            return False

        # 2. 거래 시스템 초기화
        logger.info("\n[2/4] 거래 시스템 초기화 중... (Initializing trading system)")
        try:
            from backend.database.database import SessionLocal
            from backend.trading.auto_trading_integration import get_auto_trading_system

            db = SessionLocal()
            system = get_auto_trading_system(db)
            logger.info("✓ 거래 시스템 준비 완료 (Trading system ready)")
        except Exception as e:
            logger.error(f"✗ 거래 시스템 초기화 실패: {e}")
            return False

        # 3. 거래 세션 시작
        logger.info("\n[3/4] 거래 세션 시작 중... (Starting trading session)")
        try:
            session_id = await system.start_session(
                max_entries_per_coin=2,
                position_size_pct=0.35,
                take_profit_pct=0.01,
                stop_loss_pct=-0.005,
                max_holding_seconds=40
            )
            logger.info(f"✓ 거래 세션 시작 완료")
            logger.info(f"  세션 ID: {session_id}")
            logger.info(f"  포지션 크기: 35% (Max 2/coin)")
            logger.info(f"  TP: +1.0% | SL: -0.5% | Max Hold: 40s")
        except Exception as e:
            logger.error(f"✗ 거래 세션 시작 실패: {e}")
            logger.info("\n해결책 (Solution):")
            logger.info("  1. Upbit API 자격증명 확인")
            logger.info("  2. 네트워크 연결 확인")
            logger.info("  3. WebSocket 연결 확인")
            return False

        # 4. 실시간 모니터링
        logger.info("\n[4/4] 실시간 모니터링 시작... (Starting real-time monitoring)")
        logger.info("-" * 80)

        start_time = datetime.now()
        check_interval = 5  # 5초마다 확인

        try:
            while True:
                # 통계 조회
                stats = system.get_statistics()
                positions = system.get_active_positions()
                status = system.get_session_status()

                # 경과 시간
                elapsed = (datetime.now() - start_time).total_seconds()
                elapsed_str = f"{int(elapsed // 3600):02d}:{int((elapsed % 3600) // 60):02d}:{int(elapsed % 60):02d}"

                # 화면 출력
                logger.info(f"\n[{elapsed_str}] 거래 현황 / Trading Status")
                logger.info(f"  현재 포지션: {len(positions)} 개")
                logger.info(f"  총 거래: {stats['trades']['total']}")
                logger.info(f"  승률: {stats['trades']['win_rate']}")
                logger.info(f"  순이익: {stats['profitability']['net_profit_krw']:.0f} KRW")

                # 패턴별 통계
                if stats['patterns']:
                    logger.info(f"\n  패턴별 성적 (Pattern Performance):")
                    for pattern, data in stats['patterns'].items():
                        logger.info(
                            f"    Pattern {pattern}: {data['trades']} 거래, "
                            f"{data['win_rate']} 승률, "
                            f"{data['avg_profit']} 평균이익"
                        )

                # 종료 신호 대기 (Ctrl+C)
                await asyncio.sleep(check_interval)

        except KeyboardInterrupt:
            logger.info("\n" + "=" * 80)
            logger.info("거래 종료 중... (Stopping trading)")
            logger.info("=" * 80)

            # 세션 종료
            summary = await system.stop_session()

            # 최종 결과
            logger.info("\n최종 결과 (Final Results):")
            logger.info(f"  총 거래: {summary['trades']['total']}")
            logger.info(f"  승리: {summary['trades']['winning']}")
            logger.info(f"  패배: {summary['trades']['losing']}")
            logger.info(f"  승률: {summary['trades']['win_rate']}")
            logger.info(f"  순이익: {summary['profitability']['net_profit_krw']:.0f} KRW")
            logger.info(f"  수익률: {summary['profitability']['profit_factor']:.2f}x")

            # 패턴별 최종 결과
            logger.info(f"\n  패턴별 최종 성적 (Final Pattern Performance):")
            for pattern, data in summary['patterns'].items():
                logger.info(
                    f"    Pattern {pattern}: {data['trades']} 거래, "
                    f"win_rate {data['win_rate']}, "
                    f"avg_profit {data['avg_profit']}"
                )

            # 종료 신호
            logger.info(f"\n  프로그램 종료 시간: {datetime.now().isoformat()}")
            logger.info("=" * 80)

            db.close()
            return True

    except Exception as e:
        logger.error(f"\n✗ 예기치 않은 오류: {e}", exc_info=True)
        return False


def check_environment():
    """환경 확인"""
    logger.info("환경 확인 중... (Checking environment)")

    # .env 파일 확인
    env_file = Path(".env")
    if not env_file.exists():
        logger.warning("  ⚠ .env 파일이 없습니다")
        logger.info("    .env 파일을 생성하고 다음을 추가하세요:")
        logger.info("    UPBIT_ACCESS_KEY=your_access_key")
        logger.info("    UPBIT_SECRET_KEY=your_secret_key")
        return False

    # 필수 패키지 확인
    required_packages = [
        'fastapi',
        'uvicorn',
        'sqlalchemy',
    ]

    missing = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if missing:
        logger.warning(f"  ⚠ 설치되지 않은 패키지: {', '.join(missing)}")
        logger.info(f"  다음 명령으로 설치하세요:")
        logger.info(f"    pip install {' '.join(missing)}")
        return False

    logger.info("  ✓ 환경 확인 완료 (Environment OK)")
    return True


if __name__ == "__main__":
    logger.info("\n")
    logger.info("╔══════════════════════════════════════════════════════════════╗")
    logger.info("║     업비트 자동 매매 시스템 / Upbit Auto Trading System      ║")
    logger.info("║           One-Click Trading Startup Script                  ║")
    logger.info("╚══════════════════════════════════════════════════════════════╝")
    logger.info("\n")

    # 환경 확인
    if not check_environment():
        logger.error("\n환경 설정이 필요합니다 (Environment setup required)")
        sys.exit(1)

    # 거래 시작
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\n프로그램 중단됨")
        sys.exit(0)
    except Exception as e:
        logger.error(f"\n오류: {e}", exc_info=True)
        sys.exit(1)
