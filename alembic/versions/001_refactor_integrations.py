"""Refactor to Integration-based model

Revision ID: 001_refactor_integrations
Revises: 
Create Date: 2026-01-13

This migration:
1. Drops old session_tokens table
2. Renames identities -> accounts
3. Removes OAuth columns from accounts
4. Creates integrations table
5. Creates integration_tools table
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001_refactor_integrations'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Drop session_tokens table first (depends on identities)
    op.drop_table('session_tokens')
    
    # 2. Rename identities table to accounts
    op.rename_table('identities', 'accounts')
    
    # 3. Rename column user_email to email
    op.alter_column('accounts', 'user_email', new_column_name='email')
    
    # 4. Drop the old unique constraint and create new one
    op.drop_constraint('uix_tenant_user_email', 'accounts', type_='unique')
    op.create_unique_constraint('uix_tenant_email', 'accounts', ['tenant_id', 'email'])
    
    # 5. Drop OAuth-related columns from accounts
    op.drop_column('accounts', 'access_token')
    op.drop_column('accounts', 'refresh_token')
    op.drop_column('accounts', 'token_uri')
    op.drop_column('accounts', 'client_id')
    op.drop_column('accounts', 'client_secret')
    op.drop_column('accounts', 'scopes')
    op.drop_column('accounts', 'expiry')
    
    # 6. Create integrations table
    op.create_table(
        'integrations',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('account_id', sa.String(), sa.ForeignKey('accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('service', sa.String(), nullable=False),
        sa.Column('mcp_token', sa.String(), unique=True, nullable=False),
        sa.Column('access_token', sa.Text(), nullable=True),
        sa.Column('refresh_token', sa.Text(), nullable=True),
        sa.Column('token_expiry', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.UniqueConstraint('account_id', 'service', name='uix_account_service')
    )
    op.create_index('ix_integrations_id', 'integrations', ['id'])
    op.create_index('ix_integrations_account_id', 'integrations', ['account_id'])
    op.create_index('ix_integrations_mcp_token', 'integrations', ['mcp_token'])
    
    # 7. Create integration_tools table
    op.create_table(
        'integration_tools',
        sa.Column('integration_id', sa.String(), sa.ForeignKey('integrations.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('tool_name', sa.String(), primary_key=True)
    )


def downgrade() -> None:
    # Drop new tables
    op.drop_table('integration_tools')
    op.drop_table('integrations')
    
    # Add back OAuth columns to accounts
    op.add_column('accounts', sa.Column('access_token', sa.Text(), nullable=True))
    op.add_column('accounts', sa.Column('refresh_token', sa.Text(), nullable=True))
    op.add_column('accounts', sa.Column('token_uri', sa.String(), nullable=True))
    op.add_column('accounts', sa.Column('client_id', sa.String(), nullable=True))
    op.add_column('accounts', sa.Column('client_secret', sa.String(), nullable=True))
    op.add_column('accounts', sa.Column('scopes', sa.Text(), nullable=True))
    op.add_column('accounts', sa.Column('expiry', sa.DateTime(), nullable=True))
    
    # Rename email back to user_email
    op.alter_column('accounts', 'email', new_column_name='user_email')
    
    # Drop new constraint and recreate old one
    op.drop_constraint('uix_tenant_email', 'accounts', type_='unique')
    op.create_unique_constraint('uix_tenant_user_email', 'accounts', ['tenant_id', 'user_email'])
    
    # Rename accounts back to identities
    op.rename_table('accounts', 'identities')
    
    # Recreate session_tokens table
    op.create_table(
        'session_tokens',
        sa.Column('token', sa.String(), primary_key=True),
        sa.Column('identity_id', sa.String(), sa.ForeignKey('identities.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
    )
    op.create_index('ix_session_tokens_token', 'session_tokens', ['token'])
    op.create_index('ix_session_tokens_identity_id', 'session_tokens', ['identity_id'])
