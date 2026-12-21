"""category tree and sale event links

Additive: no column or table is dropped. Existing products keep `category_id` (the top-level
category) with `subcategory_id` NULL and `needs_review` false; the next scrape fills them in.
A hand-added category named like a sale event (for example "Black Friday") becomes a sale event:
its products are linked to it and moved to `other`. The old category row stays so the downgrade
can move the products back.

Revision ID: b7d2f4a6c8e0
Revises: a49725bef795
Create Date: 2026-12-17 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b7d2f4a6c8e0"
down_revision: str | Sequence[str] | None = "a49725bef795"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EVENTS = [
    ("black-friday", "Black Friday"),
    ("dashain", "Dashain"),
    ("tihar", "Tihar"),
    ("new-year", "New Year"),
    ("11-11", "11.11"),
    ("clearance", "Clearance"),
]
ROOTS = ("clothing", "food", "electronics", "beauty", "other")


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("categories", sa.Column("parent_id", sa.Integer(), nullable=True))
    op.add_column(
        "categories", sa.Column("position", sa.SmallInteger(), server_default="0", nullable=False)
    )
    op.add_column(
        "categories",
        sa.Column(
            "keywords",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{}'"),
            nullable=False,
        ),
    )
    op.create_foreign_key(
        op.f("fk_categories_parent_id_categories"),
        "categories",
        "categories",
        ["parent_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(op.f("ix_categories_parent_id"), "categories", ["parent_id"], unique=False)
    op.create_unique_constraint(
        op.f("uq_categories_id_parent_id"), "categories", ["id", "parent_id"]
    )

    op.add_column("products", sa.Column("subcategory_id", sa.Integer(), nullable=True))
    op.add_column(
        "products", sa.Column("needs_review", sa.Boolean(), server_default="false", nullable=False)
    )
    op.add_column("products", sa.Column("brand", sa.String(length=80), nullable=True))
    op.create_foreign_key(
        op.f("fk_products_subcategory_id_categories"),
        "products",
        "categories",
        ["subcategory_id", "category_id"],
        ["id", "parent_id"],
        ondelete="RESTRICT",
    )
    op.create_index(op.f("ix_products_subcategory_id"), "products", ["subcategory_id"])
    op.create_index(
        "ix_products_active_first_seen", "products", ["is_active", "first_seen_at"], unique=False
    )

    op.add_column("sale_events", sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        op.f("ck_sale_events_ends_after_starts"),
        "sale_events",
        "starts_at IS NULL OR ends_at > starts_at",
    )
    op.create_table(
        "sale_event_products",
        sa.Column("sale_event_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["sale_event_id"],
            ["sale_events.id"],
            name=op.f("fk_sale_event_products_sale_event_id_sale_events"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
            name=op.f("fk_sale_event_products_product_id_products"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sale_event_id", "product_id", name=op.f("pk_sale_event_products")),
    )
    op.create_index(
        op.f("ix_sale_event_products_product_id"),
        "sale_event_products",
        ["product_id"],
        unique=False,
    )

    # Data. `other` is the fallback root. A hand-added sale-event category becomes a sale event.
    op.execute(
        "INSERT INTO categories (slug, name, position) VALUES ('other', 'Other', 4)"
        " ON CONFLICT (slug) DO NOTHING"
    )
    conn = op.get_bind()
    other_id = conn.execute(sa.text("SELECT id FROM categories WHERE slug = 'other'")).scalar_one()
    for slug, name in EVENTS:
        cat_ids = conn.execute(
            sa.text(
                "SELECT id FROM categories WHERE slug <> ALL(:roots)"
                " AND (slug = :slug OR lower(name) = lower(:name))"
            ),
            {"roots": list(ROOTS), "slug": slug, "name": name},
        ).scalars()
        for cat_id in cat_ids:
            # Ended as of the upgrade; `npm run seed` sets the real dates.
            conn.execute(
                sa.text(
                    "INSERT INTO sale_events (slug, name, ends_at) VALUES (:slug, :name, now())"
                    " ON CONFLICT (slug) DO NOTHING"
                ),
                {"slug": slug, "name": name},
            )
            conn.execute(
                sa.text(
                    "INSERT INTO sale_event_products (sale_event_id, product_id)"
                    " SELECT (SELECT id FROM sale_events WHERE slug = :slug), id"
                    " FROM products WHERE category_id = :cat ON CONFLICT DO NOTHING"
                ),
                {"slug": slug, "cat": cat_id},
            )
            conn.execute(
                sa.text(
                    "UPDATE products SET category_id = :other, needs_review = true"
                    " WHERE category_id = :cat"
                ),
                {"other": other_id, "cat": cat_id},
            )


def downgrade() -> None:
    """Downgrade schema."""
    # Products moved off a sale-event category go back to it (the old row was kept).
    op.execute(
        "UPDATE products p SET category_id = c.id FROM sale_event_products sp"
        " JOIN sale_events e ON e.id = sp.sale_event_id"
        " JOIN categories c ON c.slug = e.slug AND c.parent_id IS NULL"
        " WHERE sp.product_id = p.id AND p.category_id ="
        " (SELECT id FROM categories WHERE slug = 'other')"
    )
    op.drop_index(op.f("ix_sale_event_products_product_id"), table_name="sale_event_products")
    op.drop_table("sale_event_products")
    op.drop_constraint(op.f("ck_sale_events_ends_after_starts"), "sale_events", type_="check")
    op.drop_column("sale_events", "starts_at")
    # Seeded events without stores would show as empty sales in the old schema.
    op.get_bind().execute(
        sa.text(
            "DELETE FROM sale_events WHERE slug = ANY(:slugs) AND NOT EXISTS"
            " (SELECT 1 FROM sale_event_stores WHERE sale_event_id = sale_events.id)"
        ),
        {"slugs": [slug for slug, _ in EVENTS]},
    )

    op.drop_index("ix_products_active_first_seen", table_name="products")
    op.drop_index(op.f("ix_products_subcategory_id"), table_name="products")
    op.drop_constraint(
        op.f("fk_products_subcategory_id_categories"), "products", type_="foreignkey"
    )
    op.drop_column("products", "brand")
    op.drop_column("products", "needs_review")
    op.drop_column("products", "subcategory_id")

    op.execute("DELETE FROM categories WHERE parent_id IS NOT NULL")
    # `other` stays when products still use it: it is a valid flat row.
    op.execute(
        "DELETE FROM categories WHERE slug = 'other'"
        " AND NOT EXISTS (SELECT 1 FROM products WHERE category_id = categories.id)"
        " AND NOT EXISTS (SELECT 1 FROM stores WHERE category_id = categories.id)"
    )
    op.drop_constraint(op.f("uq_categories_id_parent_id"), "categories", type_="unique")
    op.drop_index(op.f("ix_categories_parent_id"), table_name="categories")
    op.drop_constraint(op.f("fk_categories_parent_id_categories"), "categories", type_="foreignkey")
    op.drop_column("categories", "keywords")
    op.drop_column("categories", "position")
    op.drop_column("categories", "parent_id")
