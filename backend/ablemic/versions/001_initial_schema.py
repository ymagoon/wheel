"""Initial schema for Wheel Tracker.

Revision ID: 001
Revises: 
Create Date: 2025-01-01

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Wheel Cycles
    op.create_table(
        'wheel_cycles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('ticker', sa.String(10), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='OPEN'),
        sa.Column('total_premium_collected', sa.Numeric(12, 2), nullable=False, server_default='0'),
        sa.Column('total_pnl', sa.Numeric(12, 2), nullable=False, server_default='0'),
        sa.Column('total_bp_used', sa.Numeric(12, 2), nullable=False, server_default='0'),
        sa.Column('total_commission', sa.Numeric(8, 2), nullable=False, server_default='0'),
        sa.Column('first_entry_date', sa.Date, nullable=True),
        sa.Column('last_exit_date', sa.Date, nullable=True),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_wheel_cycles_ticker', 'wheel_cycles', ['ticker'])
    op.create_index('idx_wheel_cycles_status', 'wheel_cycles', ['status'])
    op.create_index('idx_wheel_cycles_ticker_status', 'wheel_cycles', ['ticker', 'status'])

    # Trades
    op.create_table(
        'trades',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('wheel_cycle_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('wheel_cycles.id', ondelete='CASCADE'), nullable=False),
        sa.Column('parent_trade_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('trades.id', ondelete='SET NULL'), nullable=True),
        sa.Column('roll_sequence', sa.Integer, nullable=False, server_default='1'),
        sa.Column('ticker', sa.String(10), nullable=False),
        sa.Column('trade_type', sa.String(4), nullable=False),
        sa.Column('trade_action', sa.String(4), nullable=False),
        sa.Column('trade_name', sa.String(20), nullable=False),
        sa.Column('num_contracts', sa.Integer, nullable=False),
        sa.Column('strike_price', sa.Numeric(10, 2), nullable=False),
        sa.Column('expiration_date', sa.Date, nullable=False),
        sa.Column('entry_date', sa.Date, nullable=False),
        sa.Column('entry_delta', sa.Numeric(5, 2), nullable=True),
        sa.Column('entry_iv', sa.Numeric(5, 2), nullable=True),
        sa.Column('premium_collected', sa.Numeric(10, 2), nullable=False),
        sa.Column('buying_power_req', sa.Numeric(12, 2), nullable=False),
        sa.Column('break_even_price', sa.Numeric(10, 2), nullable=True),
        sa.Column('exit_date', sa.Date, nullable=True),
        sa.Column('exit_price', sa.Numeric(10, 2), nullable=True),
        sa.Column('close_type', sa.String(20), nullable=True),
        sa.Column('commission_total', sa.Numeric(8, 2), nullable=False, server_default='0'),
        sa.Column('pnl_dollars', sa.Numeric(10, 2), nullable=True),
        sa.Column('status', sa.String(10), nullable=False, server_default='OPEN'),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_trades_wheel_cycle', 'trades', ['wheel_cycle_id'])
    op.create_index('idx_trades_parent', 'trades', ['parent_trade_id'])
    op.create_index('idx_trades_ticker', 'trades', ['ticker'])
    op.create_index('idx_trades_status', 'trades', ['status'])
    op.create_index('idx_trades_ticker_status', 'trades', ['ticker', 'status'])
    op.create_index('idx_trades_expiration', 'trades', ['expiration_date'])

    # Transactions
    op.create_table(
        'transactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('trade_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('trades.id', ondelete='CASCADE'), nullable=False),
        sa.Column('source_connector', sa.String(50), nullable=False),
        sa.Column('external_id', sa.String(100), nullable=True),
        sa.Column('txn_type', sa.String(20), nullable=False),
        sa.Column('txn_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('quantity', sa.Integer, nullable=False),
        sa.Column('price_per_contract', sa.Numeric(10, 4), nullable=False),
        sa.Column('total_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('commission', sa.Numeric(8, 2), nullable=False, server_default='0'),
        sa.Column('fees', sa.Numeric(8, 2), nullable=False, server_default='0'),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('source_connector', 'external_id', name='uq_transaction_source_external'),
    )
    op.create_index('idx_transactions_trade', 'transactions', ['trade_id'])
    op.create_index('idx_transactions_date', 'transactions', ['txn_date'])

    # Positions
    op.create_table(
        'positions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('source_connector', sa.String(50), nullable=False),
        sa.Column('ticker', sa.String(10), nullable=False),
        sa.Column('position_type', sa.String(10), nullable=False),
        sa.Column('option_type', sa.String(4), nullable=True),
        sa.Column('strike_price', sa.Numeric(10, 2), nullable=True),
        sa.Column('expiration_date', sa.Date, nullable=True),
        sa.Column('quantity', sa.Integer, nullable=False),
        sa.Column('average_cost', sa.Numeric(10, 4), nullable=True),
        sa.Column('market_value', sa.Numeric(12, 2), nullable=True),
        sa.Column('unrealized_pnl', sa.Numeric(12, 2), nullable=True),
        sa.Column('last_synced_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_positions_ticker', 'positions', ['ticker'])

    # Connector Configs
    op.create_table(
        'connector_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('connector_name', sa.String(50), nullable=False, unique=True),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('credentials', postgresql.JSONB, nullable=True),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sync_cursor', sa.String(255), nullable=True),
        sa.Column('config', postgresql.JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Sync Logs
    op.create_table(
        'sync_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('connector_name', sa.String(50), nullable=False),
        sa.Column('sync_type', sa.String(20), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('records_processed', sa.Integer, nullable=False, server_default='0'),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('idx_sync_logs_connector', 'sync_logs', ['connector_name'])

    # App Settings
    op.create_table(
        'app_settings',
        sa.Column('id', sa.Integer, primary_key=True, server_default='1'),
        sa.Column('allocated_capital', sa.Numeric(14, 2), nullable=False, server_default='0'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint('id = 1', name='single_row_constraint'),
    )
    
    # Insert default settings row
    op.execute("INSERT INTO app_settings (id, allocated_capital) VALUES (1, 0)")


def downgrade() -> None:
    op.drop_table('app_settings')
    op.drop_table('sync_logs')
    op.drop_table('connector_configs')
    op.drop_table('positions')
    op.drop_table('transactions')
    op.drop_table('trades')
    op.drop_table('wheel_cycles')