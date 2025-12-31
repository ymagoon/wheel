"""Pydantic schemas for Aggregate statistics."""

from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel


class SummaryStats(BaseModel):
    """Overall summary statistics."""
    
    # Totals
    total_premium_collected: Decimal
    total_pnl: Decimal
    total_commission: Decimal
    
    # Open positions
    open_pnl: Decimal
    open_wheels: int
    open_trades: int
    
    # Closed metrics
    closed_wheels: int
    closed_trades: int
    
    # Averages (closed trades only)
    avg_premium_return_pct: Optional[Decimal]
    avg_bp_return_pct: Optional[Decimal]
    avg_days_held: Optional[Decimal]
    
    # Notes (aggregated from trades)
    notes: Optional[str] = None


class MonthlyReport(BaseModel):
    """Monthly report with all months for a year."""
    
    year: int
    months: List[MonthlyStats]
    
    # Year totals
    year_total_pnl: Decimal
    year_total_premium: Decimal
    year_total_trades: int
    year_avg_premium_return_pct: Optional[Decimal]
    year_avg_bp_return_pct: Optional[Decimal]


class TickerStats(BaseModel):
    """Statistics grouped by ticker."""
    
    ticker: str
    
    # Counts
    total_wheels: int
    total_trades: int
    open_wheels: int
    
    # P/L
    total_pnl: Decimal
    total_premium_collected: Decimal
    
    # Averages
    avg_premium_return_pct: Optional[Decimal]
    avg_bp_return_pct: Optional[Decimal]
    avg_days_held: Optional[Decimal]
    
    # Win rate
    winning_trades: int
    losing_trades: int
    win_rate_pct: Optional[Decimal]: Optional[Decimal]
    avg_bp_return_pct: Optional[Decimal]
    avg_days_held: Optional[Decimal]
    avg_daily_return_pct: Optional[Decimal]
    
    # Win rate
    winning_trades: int
    losing_trades: int
    win_rate_pct: Optional[Decimal]
    
    # Capital
    allocated_capital: Decimal
    return_on_capital_pct: Optional[Decimal]


class MonthlyStats(BaseModel):
    """Statistics for a single month."""
    
    year: int
    month: int
    month_name: str
    
    # P/L
    total_pnl: Decimal
    total_premium_collected: Decimal
    total_commission: Decimal
    
    # Trade counts
    num_trades_closed: int
    num_wheels_closed: int
    winning_trades: int
    losing_trades: int
    
    # Averages
    avg_premium_return_pct