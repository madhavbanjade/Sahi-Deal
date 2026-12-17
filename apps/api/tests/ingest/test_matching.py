import pytest

from sahi_deal.ingest.matching import brand, same_item, search_queries


@pytest.mark.parametrize(
    ("a", "b"),
    [
        # Same model code, different wording.
        ("Samsung Galaxy A57", "Samsung Galaxy A57 5G (8|256GB) - Awesome Navy"),
        (
            "ADIDAS SUPERNOVA RISE 2 RUNNING SHOES FOR MEN (JI1409)",
            "Adidas Supernova Rise 2 JI1409",
        ),
        # One shop leaves the code out: the shorter name's words are all in the longer one.
        ("LG 65 Inch QNED Smart TV 65QNED80ASA", "LG 65 Inch 4K QNED Smart TV | webOS 25 | AI"),
        ("Apple MacBook Air M5 13 inch 2026", "MacBook Air M5 13-inch 2026 16GB 512GB"),
    ],
)
def test_same_item(a: str, b: str) -> None:
    assert same_item(a, b)
    assert same_item(b, a)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Samsung Galaxy A57", "Samsung Galaxy A08"),  # different model codes
        ("Samsung Galaxy A57 8/128GB", "Samsung Galaxy A57 8/256GB"),  # different storage
        ("Samsung Galaxy A57", "Xiaomi Redmi Note A57"),  # different brands
        ("LG 43 Inch Smart TV", "LG 55 Inch Smart TV"),  # different sizes
        ("Samsung Smart TV", "Samsung Crystal 4K Smart TV"),  # nothing that pins the model
        ("Wireless Earbuds", "Wireless Earbuds"),  # no brand
    ],
)
def test_different_items(a: str, b: str) -> None:
    assert not same_item(a, b)


def test_brand_aliases_and_sub_brands() -> None:
    assert brand("iPhone 17 Pro Max 256GB") == "apple"
    assert brand("Redmi Note 14 Pro") == "xiaomi"
    assert brand("Wireless Earbuds") is None


def test_search_queries_most_precise_first() -> None:
    assert search_queries("Samsung Galaxy A57 5G (8|256GB)") == [
        "samsung a57",
        "samsung galaxy a57 5g",
    ]
    assert search_queries("LG 65 Inch OLED evo AI C6 4K Smart TV") == ["lg 65 oled evo"]
    assert search_queries("Wireless Earbuds") == []
