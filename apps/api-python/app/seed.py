"""Demo catalogue (fictional products), loaded with ``python -m app.seed``.

Decision D10: until ID-008, nobody can write to the catalogue through the API, so
the shop is filled by this data set. Each product has a fixed identifier: running
the script again adds nothing and never overwrites a product changed since.
"""

import uuid
from decimal import Decimal

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import Product, _session_factory

# Fixed namespace: the same name always gives the same product identifier.
DEMO_NAMESPACE = uuid.UUID("6f1c2a52-9a43-4c1e-8a0b-2f4e7d5c9b10")

DEMO_PRODUCTS: list[tuple[str, str, Decimal, int]] = [
    ("Câble USB-C tressé 2 m", "Charge rapide 100 W, transfert USB 3.2", Decimal("19.90"), 250),
    ("Chargeur GaN 65 W", "Deux ports USB-C et un port USB-A", Decimal("44.90"), 120),
    ("Coque antichoc", "Bords renforcés, compatible recharge sans fil", Decimal("14.90"), 300),
    ("Écouteurs sans fil", "Réduction de bruit active, 30 h d'autonomie", Decimal("89.00"), 80),
    ("Batterie externe 20 000 mAh", "Charge rapide, affichage du niveau", Decimal("39.90"), 150),
    ("Support de bureau aluminium", "Réglable en hauteur et en angle", Decimal("29.90"), 90),
    ("Hub USB-C 7 en 1", "HDMI 4K, lecteur SD, Ethernet", Decimal("54.90"), 60),
    ("Verre trempé pour écran", "Pack de deux, pose guidée", Decimal("12.90"), 400),
    ("Clavier mécanique compact", "Format 75 %, rétroéclairage", Decimal("99.00"), 40),
    ("Souris ergonomique", "Verticale, sans fil, silencieuse", Decimal("49.90"), 70),
]


def demo_product_id(name: str) -> uuid.UUID:
    return uuid.uuid5(DEMO_NAMESPACE, name)


def seed_demo_catalog(session: Session) -> int:
    """Insert the missing demo products; return how many were added."""
    rows = [
        {
            "id": demo_product_id(name),
            "name": name,
            "description": description,
            "price": price,
            "stock": stock,
        }
        for name, description, price, stock in DEMO_PRODUCTS
    ]
    statement = (
        insert(Product)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[Product.id])
        .returning(Product.id)
    )
    added = len(session.execute(statement).all())
    session.commit()
    return added


def main() -> None:  # pragma: no cover - command-line wrapper, tested through seed_demo_catalog
    with _session_factory()() as session:
        added = seed_demo_catalog(session)
    print(f"Catalogue de démonstration : {added} produit(s) ajouté(s).")


if __name__ == "__main__":  # pragma: no cover
    main()
