"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-04 09:18:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial TX and RX command tables."""
    op.create_table(
        "tx_command",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("opcode", sa.Integer(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("description", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("tags", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tx_command_opcode"), "tx_command", ["opcode"], unique=False)

    op.create_table(
        "tx_payload",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("type", sa.Enum("SELECT", "INPUT", name="txpayloadtype"), nullable=False),
        sa.Column("description", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("value", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("tx_command_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["tx_command_id"], ["tx_command.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "tx_payload_option",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("value", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("payload_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["payload_id"], ["tx_payload.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "rx_command",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("opcode", sa.Integer(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("description", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("tags", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_rx_command_opcode"), "rx_command", ["opcode"], unique=False)

    op.create_table(
        "rx_payload",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("type", sa.Enum("SELECT", "INPUT", name="rxpayloadtype"), nullable=False),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("description", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("rx_command_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["rx_command_id"], ["rx_command.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "rx_payload_option",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("rx_payload_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["rx_payload_id"], ["rx_payload.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "rx_payload_option_bit",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("start_bit", sa.Integer(), nullable=False),
        sa.Column("option_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["option_id"], ["rx_payload_option.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    """Drop all TX and RX command tables."""
    op.drop_table("rx_payload_option_bit")
    op.drop_table("rx_payload_option")
    op.drop_table("rx_payload")
    op.drop_index(op.f("ix_rx_command_opcode"), table_name="rx_command")
    op.drop_table("rx_command")
    op.drop_table("tx_payload_option")
    op.drop_table("tx_payload")
    op.drop_index(op.f("ix_tx_command_opcode"), table_name="tx_command")
    op.drop_table("tx_command")
    sa.Enum(name="rxpayloadtype").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="txpayloadtype").drop(op.get_bind(), checkfirst=True)
