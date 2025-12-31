"""Aggregate statistics API routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, case, and_
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
import calendar

from app.api.deps import get_db
from app.models import WheelCycle, Trade, TradeStatus, WheelCycleStatus, AppSettings
from app.schemas.aggregates import SummaryStats, MonthlyStats, MonthlyReport, TickerStats

router = APIRouter()


@router.get("/summary", response_model=SummaryStats)
async def get_summary_stats(
    db: AsyncSession = Depends(get_db),
):
    """Get overall summary statistics."""
    
    # Get app settings for allocated capital
    settings_result = await db.execute(select(AppSettings))
    settings = settings_result.scalar_one_or_none()
    allocated_capital = settings.allocated_capital if settings else Decimal("0")
    
    # Count queries
    open_wheels_q = await db.execute(
        select(func.count(WheelCycle.id))
        .where(WheelCycle.status.in_([WheelCycleStatus.OPEN, WheelCycleStatus.ASSIGNED]))
    )
    open_wheels = open_wheels_q.scalar() or 0
    
    closed_wheels_q = await db.execute(
        select(func.count(WheelCycle.id))
        .where(WheelCycle.status == WheelCycleStatus.CLOSED)
    )
    closed_wheels = closed_wheels_q.scalar() or 0
    
    open_trades_q = await db.execute(
        select(func.count(Trade.id)).where(Trade.status == TradeStatus.OPEN)
    )
    open_trades = open_trades_q.scalar() or 0
    
    closed_trades_q = await db.execute(
        select(func.count(Trade.id)).where(Trade.status == TradeStatus.CLOSED)
    )
    closed_trades = closed_trades_q.scalar() or 0
    
    # Sum queries
    totals_q = await db.execute(
        select(
            func.coalesce(func.sum(Trade.premium_collected), 0),
            func.coalesce(func.sum(Trade.pnl_dollars), 0),
            func.coalesce(func.sum(Trade.commission_total), 0),
        )
    )
    totals = totals_q.one()
    total_premium = totals[0]
    total_pnl = totals[1]
    total_commission = totals[2]
    
    # Win/loss counts
    winning_q = await db.execute(
        select(func.count(Trade.id))
        .where(and_(Trade.status == TradeStatus.CLOSED, Trade.pnl_dollars > 0))
    )
    winning_trades = winning_q.scalar() or 0
    
    losing_q = await db.execute(
        select(func.count(Trade.id))
        .where(and_(Trade.status == TradeStatus.CLOSED, Trade.pnl_dollars <= 0))
    )
    losing_trades = losing_q.scalar() or 0
    
    # Calculate averages for closed trades
    avg_q = await db.execute(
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
    avgs = avg_q.one()
    avg_premium_return = Decimal(str(avgs[0])) if avgs[0] else None
    avg_bp_return = Decimal(str(avgs[1])) if avgs[1] else None
    avg_days_held = Decimal(str(avgs[2].days)) if avgs[2] else None
    
    # Calculate derived metrics
    win_rate = None
    if closed_trades > 0:
        win_rate = Decimal(str(winning_trades / closed_trades * 100))
    
    avg_daily_return = None
    if avg_premium_return and avg_days_held and avg_days_held > 0:
        avg_daily_return = avg_premium_return / avg_days_held
    
    roc = None
    if allocated_capital > 0:
        roc = (total_pnl / allocated_capital) * 100
    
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


@router.get("/monthly/{year}", response_model=MonthlyReport)
async def get_monthly_report(
    year: int,
    db: AsyncSession = Depends(get_db),
):
    """Get monthly breakdown for a specific year."""
    
    months_data = []
    year_total_pnl = Decimal("0")
    year_total_premium = Decimal("0")
    year_total_trades = 0
    
    for month in range(1, 13):
        # Get trades closed in this month
        result = await db.execute(
            select(Trade)
            .where(Trade.status == TradeStatus.CLOSED)
            .where(func.extract('year', Trade.exit_date) == year)
            .where(func.extract('month', Trade.exit_date) == month)
        )
        trades = list(result.scalars().all())
        
        if not trades:
            months_data.append(MonthlyStats(
                year=year,
                month=month,
                month_name=calendar.month_name[month],
                total_pnl=Decimal("0"),
                total_premium_collected=Decimal("0"),
                total_commission=Decimal("0"),
                num_trades_closed=0,
                num_wheels_closed=0,
                winning_trades=0,
                losing_trades=0,
                avg_premium_return_pct=None,
                avg_bp_return_pct=None,
                avg_days_held=None,
            ))
            continue
        
        pnl = sum(t.pnl_dollars or Decimal("0") for t in trades)
        premium = sum(t.premium_collected for t in trades)
        commission = sum(t.commission_total for t in trades)
        winning = len([t for t in trades if t.pnl_dollars and t.pnl_dollars > 0])
        losing = len(trades) - winning
        
        # Calculate averages
        prem_returns = [t.premium_return_pct for t in trades if t.premium_return_pct]
        bp_returns = [t.bp_return_pct for t in trades if t.bp_return_pct]
        days = [t.days_held for t in trades]
        
        months_data.append(MonthlyStats(
            year=year,
            month=month,
            month_name=calendar.month_name[month],
            total_pnl=pnl,
            total_premium_collected=premium,
            total_commission=commission,
            num_trades_closed=len(trades),
            num_wheels_closed=0,  # TODO: Count unique wheels
            winning_trades=winning,
            losing_trades=losing,
            avg_premium_return_pct=sum(prem_returns) / len(prem_returns) if prem_returns else None,
            avg_bp_return_pct=sum(bp_returns) / len(bp_returns) if bp_returns else None,
            avg_days_held=Decimal(str(sum(days) / len(days))) if days else None,
        ))
        
        year_total_pnl += pnl
        year_total_premium += premium
        year_total_trades += len(trades)
    
    # Calculate year averages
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


@router.get("/by-ticker", response_model=List[TickerStats])
async def get_stats_by_ticker(
    db: AsyncSession = Depends(get_db),
):
    """Get statistics grouped by ticker."""
    
    # Get distinct tickers
    tickers_q = await db.execute(
        select(Trade.ticker).distinct()
    )
    tickers = [r[0] for r in tickers_q.all()]
    
    stats = []
    for ticker in tickers:
        result = await db.execute(
            select(Trade).where(Trade.ticker == ticker)
        )
        trades = list(result.scalars().all())
        
        wheels_q = await db.execute(
            select(func.count(WheelCycle.id)).where(WheelCycle.ticker == ticker)
        )
        total_wheels = wheels_q.scalar() or 0
        
        open_wheels_q = await db.execute(
            select(func.count(WheelCycle.id))
            .where(WheelCycle.ticker == ticker)
            .where(WheelCycle.status.in_([WheelCycleStatus.OPEN, WheelCycleStatus.ASSIGNED]))
        )
        open_wheels = open_wheels_q.scalar() or 0
        
        closed_trades = [t for t in trades if t.status == TradeStatus.CLOSED]
        pnl = sum(t.pnl_dollars or Decimal("0") for t in closed_trades)
        premium = sum(t.premium_collected for t in trades)
        winning = len([t for t in closed_trades if t.pnl_dollars and t.pnl_dollars > 0])
        losing = len(closed_trades) - winning
        
        prem_returns = [t.premium_return_pct for t in closed_trades if t.premium_return_pct]
        bp_returns = [t.bp_return_pct for t in closed_trades if t.bp_return_pct]
        days = [t.days_held for t in closed_trades]
        
        stats.append(TickerStats(
            ticker=ticker,
            total_wheels=total_wheels,
            total_trades=len(trades),
            open_wheels=open_wheels,
            total_pnl=pnl,
            total_premium_collected=premium,
            avg_premium_return_pct=sum(prem_returns) / len(prem_returns) if prem_returns else None,
            avg_bp_return_pct=sum(bp_returns) / len(bp_returns) if bp_returns else None,
            avg_days_held=Decimal(str(sum(days) / len(days))) if days else None,
            winning_trades=winning,
            losing_trades=losing,
            win_rate_pct=Decimal(str(winning / len(closed_trades) * 100)) if closed_trades else None,
        ))
    
    return sorted(stats, key=lambda x: x.total_pnl, reverse=True)