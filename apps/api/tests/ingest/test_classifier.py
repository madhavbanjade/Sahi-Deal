import pytest

from sahi_deal.ingest.classifier import Node, classify

FASHION = Node(10, "fashion", None, ["jacket", "shirt"])
MEN = Node(1, "men", 10, ["men", "kurta"])
WOMEN = Node(2, "women", 10, ["women", "kurta"])
ELEC = Node(20, "electronics", None, ["laptop"])
PHONES = Node(3, "mobiles", 20, ["phone", "kurta"])
OTHER = Node(9, "other", None, [])
NODES = [FASHION, MEN, WOMEN, ELEC, PHONES, OTHER]


def test_confident_match_picks_root_and_subcategory_and_is_not_flagged() -> None:
    assert classify("Warm Men Jacket", None, NODES) == (FASHION.id, MEN.id, False)


def test_matches_whole_words_only_and_ignores_case() -> None:
    assert classify("WOMEN Shirt", None, NODES) == (FASHION.id, WOMEN.id, False)
    assert classify("Women's Shirt Menu", None, NODES) == (FASHION.id, None, True)


@pytest.mark.parametrize("name", ["Plain table", ""])
def test_no_match_goes_to_other_and_is_flagged(name: str) -> None:
    assert classify(name, None, NODES) == (OTHER.id, None, True)


def test_a_tie_between_roots_goes_to_other() -> None:
    assert classify("Kurta", None, NODES) == (OTHER.id, None, True)


def test_a_tie_between_subcategories_keeps_the_root_flagged() -> None:
    assert classify("Cotton shirt kurta", None, NODES) == (FASHION.id, None, True)


def test_higher_score_beats_a_partial_tie() -> None:
    assert classify("Men kurta", None, NODES) == (FASHION.id, MEN.id, False)


def test_hint_fixes_the_root_and_narrows_the_subcategory() -> None:
    assert classify("Phone kurta", "electronics", NODES) == (ELEC.id, PHONES.id, False)
    assert classify("Kurta", "electronics", NODES) == (ELEC.id, PHONES.id, False)


def test_hint_with_no_clear_subcategory_keeps_the_root_flagged() -> None:
    assert classify("Women shirt", "electronics", NODES) == (ELEC.id, None, True)


def test_unknown_hint_is_ignored() -> None:
    assert classify("Men jacket", "furniture", NODES) == (FASHION.id, MEN.id, False)


def test_nodes_without_keywords_give_other() -> None:
    bare = [Node(10, "fashion", None, []), Node(1, "men", 10, []), OTHER]
    assert classify("Men jacket", None, bare) == (OTHER.id, None, True)


def test_never_returns_an_id_outside_the_given_nodes() -> None:
    ids = {n.id for n in NODES} | {None}
    for name in ["Men", "kurta", "phone", "", "zzz"]:
        for hint in [None, "fashion", "nope"]:
            category_id, sub_id, _ = classify(name, hint, NODES)
            assert {category_id, sub_id} <= ids


def test_a_missing_other_is_a_clear_error() -> None:
    with pytest.raises(ValueError, match="other"):
        classify("Men", None, [FASHION, MEN])


# QA probes: text handling the keyword scorer may miss


def _one(keyword: str) -> list[Node]:
    return [Node(10, "fashion", None, []), Node(1, "men", 10, [keyword]), OTHER]


def test_qa_nepali_keyword_matches_its_own_word() -> None:
    assert classify("नयाँ कुर्ता", None, _one("कुर्ता")) == (10, 1, False)


def test_qa_curly_apostrophe_matches_straight_apostrophe_keyword() -> None:
    assert classify("Men’s jacket", None, _one("men's")) == (10, 1, False)  # noqa: RUF001


def test_qa_multi_word_keyword_matches_phrase() -> None:
    assert classify("Smart Watch Pro", None, _one("smart watch")) == (10, 1, False)
    assert classify("Smart Pro Watch", None, _one("smart watch")) == (OTHER.id, None, True)


def test_qa_hyphenated_keyword_matches_name() -> None:
    assert classify("T-Shirt Basic", None, _one("t-shirt")) == (10, 1, False)


def test_qa_keyword_case_is_ignored_on_both_sides() -> None:
    assert classify("men jacket", None, _one("MEN")) == (10, 1, False)


def test_qa_regex_characters_in_a_keyword_are_literal() -> None:
    assert classify("aaaa", None, _one("(a+)+$")) == (OTHER.id, None, True)


# --- QA probes (category restructure, phase 3) -------------------------------------------------


def _seed_nodes() -> list[Node]:
    """The real seed vocabulary as classifier nodes, so the probes judge the shipped keywords."""
    from sahi_deal.db.seed import CATEGORIES

    nodes: list[Node] = []
    for root in CATEGORIES:
        root_node = Node(len(nodes) + 1, root["slug"], None, list(root["keywords"]))
        nodes.append(root_node)
        for child in root["children"]:
            nodes.append(Node(len(nodes) + 1, child["slug"], root_node.id, list(child["keywords"])))
    return nodes


SEED = _seed_nodes()
SEED_ID = {n.slug: n.id for n in SEED}


@pytest.mark.parametrize(
    ("name", "root", "sub"),
    [
        ("Nike Air Shoes", "clothing", "shoes"),
        ("Samsung Galaxy A57 5G Phone", "electronics", "mobiles"),
        ("Dell Laptop 15 inch", "electronics", "laptops"),
        ("Hair Shampoo 400ml", "beauty", "haircare"),
        ("Mens Kurta", "clothing", "men"),
        ("Momo Thali Set", "food", "restaurants"),
        ("Matte Lipstick", "beauty", "makeup"),
    ],
)
def test_qa_real_vocabulary_places_clear_names(name: str, root: str, sub: str) -> None:
    assert classify(name, None, SEED) == (SEED_ID[root], SEED_ID[sub], False)


@pytest.mark.parametrize(
    ("name", "root"),
    [
        ("Laptops", "electronics"),  # plural of a root keyword: whole-word match misses it
        ("Wireless Chargers", "electronics"),
        ("Bluetooth-Speaker", "electronics"),  # hyphen kept inside one token
    ],
)
def test_qa_plurals_and_hyphenated_compounds_are_placed(name: str, root: str) -> None:
    assert classify(name, None, SEED)[0] == SEED_ID[root], name


def test_qa_tv_with_a_brand_is_not_left_unsure() -> None:
    # Brand word "samsung" (mobiles) ties with "tv" (appliances); the TV should land in appliances.
    assert classify("Samsung TV 55 inch", None, SEED) == (
        SEED_ID["electronics"],
        SEED_ID["appliances"],
        False,
    )


def test_qa_hyphen_t_shirt_and_plain_shirt_both_place_clothing() -> None:
    assert classify("Men T-Shirt", None, SEED)[0] == SEED_ID["clothing"]
    assert classify("Men T Shirt", None, SEED)[0] == SEED_ID["clothing"]


def test_qa_devanagari_word_with_matra_and_chandrabindu_matches() -> None:
    nodes = [Node(1, "fashion", None, ["कुर्ता"]), OTHER]
    assert classify("नयाँ कुर्ता", None, nodes) == (1, None, True)


@pytest.mark.parametrize("name", ["", "   ", "!!!", "—", "(-_-)"])
def test_qa_blank_or_punctuation_only_names_go_to_other_flagged(name: str) -> None:
    assert classify(name, None, SEED) == (SEED_ID["other"], None, True)


def test_qa_sql_and_regex_characters_in_a_name_are_inert() -> None:
    name = "Shirt'); DROP TABLE categories;-- (100%) [men] {*} \\ ^$ | ?"
    assert classify(name, None, SEED) == (SEED_ID["clothing"], SEED_ID["men"], False)
    assert classify("a(b)[c]*+?|\\.^$", None, SEED)[0] == SEED_ID["other"]


def test_qa_result_ids_always_come_from_the_seed_tree() -> None:
    parent_of = {n.id: n.parent_id for n in SEED}
    for name in ["Nike Air Shoes", "Samsung TV", "Top Perfume", "Laptops", "", "Momo Shirt"]:
        root, sub, _ = classify(name, None, SEED)
        assert parent_of[root] is None
        assert sub is None or parent_of[sub] == root


@pytest.mark.parametrize(
    ("name", "root"), [("Top Perfume", "beauty"), ("Iron Man T-Shirt", "clothing")]
)
def test_qa_broad_root_keywords_do_not_send_a_clear_item_to_other(name: str, root: str) -> None:
    # "top" (clothing) and "iron" (electronics) are generic words that tie with the real category.
    assert classify(name, None, SEED)[0] == SEED_ID[root]
