"""Financial calculation utilities."""

from decimal import Decimal
from typing import Optional


def calculate_break_even(
    trade_type: str,
    strike_price: Decimal,
    premium_per_share: Decimal,
) -> Decimal:
    """
    Calculate break-even price for an options trade.
    
    Args:
        trade_type: "PUT" or "CALL"
        strike_price: Strike price of the option
        premium_per_share: Premium received per share (premium / 100)
        
    Returns:
        Break-even price
    """
    if trade_type.upper() == "PUT":
        return strike_price - premium_per_share
    else:  # CALL
        return strike_price + premium_per_share


def calculate_pnl(
    premium_collected: Decimal,
    exit_price: Optional[Decimal],
    commission: Decimal,
) -> Decimal:
    """
    Calculate realized P/L for a closed trade.
    
    Args:
        premium_collected: Total premium received when opening
        exit_price: Cost to close the position (0 if expired worthless)
        commission: Total commission paid
        
    Returns:
        Net P/L in dollars
    """
    exit_cost = exit_price or Decimal("0")
    gross_pnl = premium_collected - exit_cost
    return gross_pnl - commission


def calculate_premium_return_pct(
    premium_collected: Decimal,
    exit_price: Optional[Decimal],
) -> Optional[Decimal]:
    """
    Calculate percentage of premium retained.
    
    Args:
        premium_collected: Total premium received
        exit_price: Cost to close (0 if expired worthless)
        
    Returns:
        Percentage of premium kept (0-100+)
    """
    if premium_collected == 0:
        return None
    
    exit_cost = exit_price or Decimal("0")
    return ((premium_collected - exit_cost) / premium_collected) * 100


def calculate_bp_return_pct(
    pnl_dollars: Optional[Decimal],
    buying_power_req: Decimal,
) -> Optional[Decimal]:
    """
    Calculate return on buying power (capital at risk).
    
    Args:
        pnl_dollars: Realized P/L
        buying_power_req: Buying power required for the trade
        
    Returns:
        Percentage return on BP
    """
    if pnl_dollars is None or buying_power_req == 0:
        return None
    
    return (pnl_dollars / buying_power_req) * 100


def calculate_daily_return_pct(
    premium_return_pct: Optional[Decimal],
    days_held: int,
) -> Optional[Decimal]:
    """
    Calculate daily return percentage.
    
    Args:
        premium_return_pct: Premium return percentage
        days_held: Number of days position was held
        
    Returns:
        Daily return percentage
    """
    if premium_return_pct is None or days_held == 0:
        return None
    
    return premium_return_pct / days_held


def calculate_annualized_return(
    return_pct: Decimal,
    days_held: int,
) -> Optional[Decimal]:
    """
    Calculate annualized return from a trade.
    
    Args:
        return_pct: Total return percentage
        days_held: Number of days held
        
    Returns:
        Annualized return percentage
    """
    if days_held == 0:
        return None
    
    return (return_pct / days_held) * 365


def calculate_buying_power_for_csp(
    strike_price: Decimal,
    num_contracts: int,
) -> Decimal:
    """
    Calculate buying power required for a cash-secured put.
    
    Args:
        strike_price: Strike price
        num_contracts: Number of contracts
        
    Returns:
        Buying power required
    """
    return strike_price * 100 * num_contracts


def calculate_buying_power_for_cc(
    stock_price: Decimal,
    num_contracts: int,
) -> Decimal:
    """
    Calculate buying power for covered call (value of shares).
    
    Args:
        stock_price: Current stock price
        num_contracts: Number of contracts (100 shares each)
        
    Returns:
        Value of shares required
    """
    return stock_price * 100 * num_contracts