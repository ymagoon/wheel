"""Aggregate service for statistics and reporting."""

from decimal import Decimal
from typing import List, Optional
import calendar
from sqlalchemy import select, func, case, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import WheelCycle, Trade, TradeStatus, WheelCycleStatus, AppSettings
from app.schemas.aggregates import SummaryStats, MonthlyStats, MonthlyReport, TickerStats


class AggregateService:
    """Service for aggregate statistics and reporting."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_summary_stats(self) -> SummaryStats:
        """Get overall summary statistics."""
        
        # Get app settings for allocated capital
        settings_result = await self.db.execute(select(AppSettings))
        settings = settings_result.scalar_one_or_none()
        allocated_capital = settings.allocated_capital if settings else Decimal("0")
        
        # Count queries
        open_wheels = await self._count_wheels([WheelCycleStatus.OPEN, WheelCycleStatus.ASSIGNED])
        closed_wheels = await self._count_wheels([WheelCycleStatus.CLOSED])
        open_trades = await self._count_trades(TradeStatus.OPEN)
        closed_trades = await self._count_trades(TradeStatus.CLOSED)
        
        # Sum queries
        totals_q = await self.db.execute(
            select(
                func.coalesce(func.sum(Trade.premium_collected), 0),
                func.coalesce(func.sum(Trade.pnl_dollars), 0),
                func.coalesce(func.sum(Trade.commission_total), 0),
            )
        )
        totals = totals_q.one()
        total_premium = Decimal(str(totals[0]))
        total_pnl = Decimal(str(totals[1]))
        total_commission = Decimal(str(totals[2]))
        
        # Win/loss counts
        winning_trades = await self._count_winning_trades()
        losing_trades = closed_trades - winning_trades
        
        # Calculate averages
        avg_premium_return, avg_bp_return, avg_days_held = await self._get_averages()
        
        # Derived metrics
        win_rate = Decimal(str(winning_trades / closed_trades * 100)) if closed_trades > 0 else None
        avg_daily_return = avg_premium_return / avg_days_held if avg_premium_return and avg_days_held and avg_days_held > 0 else None
        roc = (total_pnl / allocated_capital) * 100 if allocated_capital > 0 else None
        
        return SummaryStats(
            total_premium_collected=total_premium,
            total_pnl=total_pnl,
            total_commission=total_commission,
            open_pnl=Decimal("0"),  # TODO: Calculate from positions
            open_wheels=open_wheels,
            open_trades=open_trades,
            closed_wheels=closed_wheels,
            closed_trades=closed_trades,
            avg_premium_return_pct=avg_premium_return,
            avg_bp_return_pct=avg_bp_return,
            avg_days_held=avg_days_held,
            avg_daily_return_pct=avg_daily_return,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate_pct=win_rate,
            allocated_capital=allocated_capital,
            return_on_capital_pct=roc,
        )
    
    async def get_monthly_report(self, year: int) -> MonthlyReport:
        """Get monthly breakdown for a specific year."""
        months_data = []
        year_total_pnl = Decimal("0")
        year_total_premium = Decimal("0")
        year_total_trades = 0
        
        for month in range(1, 13):
            stats = await self._get_month_stats(year, month)
            months_data.append(stats)
            year_total_pnl += stats.total_pnl
            year_total_premium += stats.total_premium_collected
            year_total_trades += stats.num_trades_closed
        
        # Year averages
        all_prem_returns = [m.avg_premium_return_pct for m in months_data if m.avg_premium_return_pct]
        all_bp_returns = [m.avg_bp_return_pct for m in months_data if m.avg_bp_return_pct]
        
        return MonthlyReport(
            year=year,
            months=months_data,
            year_total_pnl=year_total_pnl,
            year_total_premium=year_total_premium,
            year_total_trades=year_total_trades,
            year_avg_premium_return_pct=sum(all_prem_returns) / len(all_prem_returns) if all_prem_returns else None,
            year_avg_bp_return_pct=sum(all_bp_returns) / len(all_bp_returns) if all_bp_returns else None,
        )
    
    async def get_ticker_stats(self) -> List[TickerStats]:
        """Get statistics grouped by ticker."""
        tickers_q = await self.db.execute(select(Trade.ticker).distinct())
        tickers = [r[0] for r in tickers_q.all()]
        
        stats = []
        for ticker in tickers:
            ticker_stat = await self._get_ticker_stat(ticker)
            stats.append(ticker_stat)
        
        return sorted(stats, key=lambda x: x.total_pnl, reverse=True)
    
    async def _count_wheels(self, statuses: List[str]) -> int:
        result = await self.db.execute(
            select(func.count(WheelCycle.id)).where(WheelCycle.status.in_(statuses))
        )
        return result.scalar() or 0
    
    async def _count_trades(self, status: str) -> int:
        result = await self.db.execute(
            select(func.count(Trade.id)).where(Trade.status == status)
        )
        return result.scalar() or 0
    
    async def _count_winning_trades(self) -> int:
        result = await self.db.execute(
            select(func.count(Trade.id))
            .where(and_(Trade.status == TradeStatus.CLOSED, Trade.pnl_dollars > 0))
        )
        return result.scalar() or 0
    
    async def _get_averages(self):
        result = await self.db.execute(
            select(
                func.avg(
                    case(
                        (Trade.premium_collected > 0,
                         (Trade.premium_collected - func.coalesce(Trade.exit_price, 0)) / Trade.premium_collected * 100),
                        else_=None
                    )
                ),
                func.avg(
                    case(
                        (Trade.buying_power_req > 0,
                         Trade.pnl_dollars / Trade.buying_power_req * 100),
                        else_=None
                    )
                ),
                func.avg(Trade.exit_date - Trade.entry_date),
            )
            .where(Trade.status == TradeStatus.CLOSED)
        )
        row = result.one()
        avg_prem = Decimal(str(row[0])) if row[0] else None
        avg_bp = Decimal(str(row[1])) if row[1] else None
        avg_days = Decimal(str(row[2].days)) if row[2] else None
        return avg_prem, avg_bp, avg_days
    
    async def _get_month_stats(self, year: int, month: int) -> MonthlyStats:
        result = await self.db.execute(
            select(Trade)
            .where(Trade.status == TradeStatus.CLOSED)
            .where(func.extract('year', Trade.exit_date) == year)
            .where(func.extract('month', Trade.exit_date) == month)
        )
        trades = list(result.scalars().all())
        
        if not trades:
            return MonthlyStats(
                year=year, month=month, month_name=calendar.month_name[month],
                total_pnl=Decimal("0"), total_premium_collected=Decimal("0"),
                total_commission=Decimal("0"), num_trades_closed=0, num_wheels_closed=0,
                winning_trades=0, losing_trades=0, avg_premium_return_pct=None,
                avg_bp_return_pct=None, avg_days_held=None,
            )
        
        pnl = sum(t.pnl_dollars or Decimal("0") for t in trades)
        premium = sum(t.premium_collected for t in trades)
        commission = sum(t.commission_total for t in trades)
        winning = len([t for t in trades if t.pnl_dollars and t.pnl_dollars > 0])
        
        prem_returns = [t.premium_return_pct for t in trades if t.premium_return_pct]
        bp_returns = [t.bp_return_pct for t in trades if t.bp_return_pct]
        days = [t.days_held for t in trades]
        
        return MonthlyStats(
            year=year, month=month, month_name=calendar.month_name[month],
            total_pnl=pnl, total_premium_collected=premium, total_commission=commission,
            num_trades_closed=len(trades), num_wheels_closed=0,
            winning_trades=winning, losing_trades=len(trades) - winning,
            avg_premium_return_pct=sum(prem_returns) / len(prem_returns) if prem_returns else None,
            avg_bp_return_pct=sum(bp_returns) / len(bp_returns) if bp_returns else None,
            avg_days_held=Decimal(str(sum(days) / len(days))) if days else None,
        )
    
    async def _get_ticker_stat(self, ticker: str) -> TickerStats:
        result = await self.db.execute(select(Trade).where(Trade.ticker == ticker))
        trades = list(result.scalars().all())
        
        wheels_q = await self.db.execute(
            select(func.count(WheelCycle.id)).where(WheelCycle.ticker == ticker)
        )
        total_wheels = wheels_q.scalar() or 0
        
        open_wheels_q = await self.db.execute(
            select(func.count(WheelCycle.id))
            .where(WheelCycle.ticker == ticker)
            .where(WheelCycle.status.in_([WheelCycleStatus.OPEN, WheelCycleStatus.ASSIGNED]))
        )
        open_wheels = open_wheels_q.scalar() or 0
        
        closed_trades = [t for t in trades if t.status == TradeStatus.CLOSED]
        pnl = sum(t.pnl_dollars or Decimal("0") for t in closed_trades)
        premium = sum(t.premium_collected for t in trades)
        winning = len([t for t in closed_trades if t.pnl_dollars and t.pnl_dollars > 0])
        
        prem_returns = [t.premium_return_pct for t in closed_trades if t.premium_return_pct]
        bp_returns = [t.bp_return_pct for t in closed_trades if t.bp_return_pct]
        days = [t.days_held for t in closed_trades]
        
        return TickerStats(
            ticker=ticker, total_wheels=total_wheels, total_trades=len(trades),
            open_wheels=open_wheels, total_pnl=pnl, total_premium_collected=premium,
            avg_premium_return_pct=sum(prem_returns) / len(prem_returns) if prem_returns else None,
            avg_bp_return_pct=sum(bp_returns) / len(bp_returns) if bp_returns else None,
            avg_days_held=Decimal(str(sum(days) / len(days))) if days else None,
            winning_trades=winning, losing_trades=len(closed_trades) - winning,
            win_rate_pct=Decimal(str(winning / len(closed_trades) * 100)) if closed_trades else None,
        )