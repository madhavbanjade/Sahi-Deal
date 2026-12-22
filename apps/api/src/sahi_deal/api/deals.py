"""Public deal listing and detail, categories and stores."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Path, Query, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from sahi_deal.api.auth import ErrorResponse
from sahi_deal.api.deps import CurrentUser, OptionalUser, get_deal_service
from sahi_deal.db.models import Product
from sahi_deal.services.deals import DealService, DealSort

router = APIRouter(tags=["deals"])

CategorySlug = Literal["clothing", "food", "electronics", "beauty"]
# Subcategories are DB rows, so an unknown slug gives an empty page, not a 422.
Slug = Annotated[str, Query(max_length=40, pattern=r"^[a-z0-9-]+$")]
# Bounds keep OFFSET and the BIGINT id inside int64, so huge values are a 422, not a 500.
MAX_PAGE = 1000
DealId = Annotated[int, Path(ge=1, le=2**63 - 1)]
Price = Annotated[Decimal | None, Query(ge=0, max_digits=12, decimal_places=2)]


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str


class CategoryChild(CategoryResponse):
    offer_count: int


class CategoryNode(CategoryChild):
    children: list[CategoryChild]


class StoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    website_url: str
    logo_url: str | None
    area: str | None


class StoreWithCountResponse(StoreResponse):
    deal_count: int


class CategoryStatsResponse(CategoryResponse):
    deal_count: int
    store_count: int
    avg_discount: Decimal | None


class DealResponse(BaseModel):
    """A product currently on discount. Money is a decimal string in NPR."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    product_url: str
    image_url: str | None
    original_price: Decimal
    discounted_price: Decimal
    discount_pct: Decimal
    currency: str
    rating_avg: Decimal | None
    review_count: int
    first_seen_at: datetime
    last_seen_at: datetime
    ends_at: datetime | None
    description: str | None
    details: dict[str, str] | None
    # Always a root the /deals?category= filter accepts (see Product.display_category).
    category: CategoryResponse = Field(validation_alias="display_category")
    subcategory: CategoryResponse | None
    brand: str | None
    store: StoreResponse
    is_saved: bool = False


class CompareResponse(BaseModel):
    """One product across shops: every shop's offer, cheapest first."""

    name: str
    category: CategoryResponse
    offers: list[DealResponse]


class SaleEventResponse(BaseModel):
    slug: str
    name: str
    ends_at: datetime
    store_count: int
    deal_count: int
    top_offers: list[DealResponse]


class PricePoint(BaseModel):
    day: date
    price: Decimal


class SavedOfferResponse(BaseModel):
    """A saved offer: its current state, the price when saved, and whether it has ended."""

    offer: DealResponse
    price_at_save: Decimal
    saved_at: datetime
    is_ended: bool


Email = Annotated[EmailStr, StringConstraints(strip_whitespace=True, max_length=254)]


class NewsletterRequest(BaseModel):
    email: Email


class PriceAlertRequest(BaseModel):
    email: Email
    product_id: Annotated[int, Field(ge=1, le=2**63 - 1)]
    below_price: Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class ReportRequest(BaseModel):
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class DealPage(BaseModel):
    items: list[DealResponse]
    total: int
    page: int
    page_size: int


DealServiceDep = Annotated[DealService, Depends(get_deal_service)]
_NOT_SIGNED_IN: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorResponse, "description": "Not authenticated"}
}


async def _responses(
    deals: DealService, user: OptionalUser, products: list[Product]
) -> list[DealResponse]:
    """`products` as responses, with `is_saved` set for the signed-in user."""
    saved = await deals.saved_ids(user.id, products) if user else set[int]()
    return [
        DealResponse.model_validate(p).model_copy(update={"is_saved": p.id in saved})
        for p in products
    ]


@router.get("/deals", response_model=DealPage, status_code=200, operation_id="list_deals")
async def list_deals(
    deals: DealServiceDep,
    user: OptionalUser,
    q: Annotated[str | None, Query(max_length=100)] = None,
    category: CategorySlug | None = None,
    store: Annotated[list[str] | None, Query(max_length=20)] = None,
    min_price: Price = None,
    max_price: Price = None,
    min_discount: Annotated[Decimal | None, Query(ge=0, le=100)] = None,
    ending_within_days: Annotated[int | None, Query(ge=1, le=30)] = None,
    sale: Annotated[str | None, Query(max_length=80)] = None,
    subcategory: Slug | None = None,
    area: Annotated[str | None, Query(max_length=80)] = None,
    brand: Annotated[str | None, Query(max_length=80)] = None,
    new_today: bool = False,
    sort: DealSort = "discount_desc",
    page: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 24,
) -> DealPage:
    """Deals: active, discounted and seen recently. `q` matches names, typos included."""
    items, total = await deals.list_deals(
        q=(q or "").strip() or None,
        category=category,
        store=store,
        min_price=min_price,
        max_price=max_price,
        min_discount=min_discount,
        ending_within_days=ending_within_days,
        sale=sale,
        subcategory=subcategory,
        area=(area or "").strip() or None,
        brand=(brand or "").strip() or None,
        new_today=new_today,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    return DealPage(
        items=await _responses(deals, user, items),
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/deals/{deal_id}",
    response_model=DealResponse,
    status_code=200,
    operation_id="get_deal",
    responses={404: {"model": ErrorResponse, "description": "Deal not found"}},
)
async def get_deal(deal_id: DealId, deals: DealServiceDep, user: OptionalUser) -> DealResponse:
    """One deal. 404 when the product is missing or no longer a deal."""
    return (await _responses(deals, user, [await deals.get_deal(deal_id)]))[0]


@router.get(
    "/me/saved",
    response_model=list[SavedOfferResponse],
    status_code=200,
    operation_id="list_saved",
    responses=_NOT_SIGNED_IN,
)
async def list_saved(deals: DealServiceDep, user: CurrentUser) -> list[SavedOfferResponse]:
    """The signed-in user's saved offers, newest first, ended ones included."""
    return [
        SavedOfferResponse(
            offer=DealResponse.model_validate(s.product).model_copy(update={"is_saved": True}),
            price_at_save=s.price_at_save,
            saved_at=s.saved_at,
            is_ended=not live,
        )
        for s, live in await deals.list_saved(user.id)
    ]


@router.put(
    "/me/saved/{deal_id}",
    status_code=204,
    response_class=Response,
    operation_id="save_deal",
    responses={**_NOT_SIGNED_IN, 404: {"model": ErrorResponse, "description": "Deal not found"}},
)
async def save_deal(deal_id: DealId, deals: DealServiceDep, user: CurrentUser) -> Response:
    """Save a deal. Saving it again keeps the first save's price."""
    await deals.save(user.id, deal_id)
    return Response(status_code=204)


@router.delete(
    "/me/saved/{deal_id}",
    status_code=204,
    response_class=Response,
    operation_id="unsave_deal",
    responses=_NOT_SIGNED_IN,
)
async def unsave_deal(deal_id: DealId, deals: DealServiceDep, user: CurrentUser) -> Response:
    """Remove a saved offer. Succeeds when it was not saved too."""
    await deals.unsave(user.id, deal_id)
    return Response(status_code=204)


@router.get(
    "/categories",
    response_model=list[CategoryResponse],
    status_code=200,
    operation_id="list_categories",
)
async def list_categories(deals: DealServiceDep) -> list[CategoryResponse]:
    return [CategoryResponse.model_validate(c) for c in await deals.list_categories()]


@router.get(
    "/categories/tree",
    response_model=list[CategoryNode],
    status_code=200,
    operation_id="list_category_tree",
)
async def list_category_tree(deals: DealServiceDep) -> list[CategoryNode]:
    """Every top-level category (Other too) with current offer counts and its subcategories."""
    return [
        CategoryNode.model_validate(c, from_attributes=True) for c in await deals.category_tree()
    ]


@router.get("/brands", response_model=list[str], status_code=200, operation_id="list_brands")
async def list_brands(deals: DealServiceDep, category: Slug | None = None) -> list[str]:
    """Distinct brands of current deals, sorted. Empty until brands are filled in."""
    return await deals.list_brands(category)


@router.get(
    "/categories/stats",
    response_model=list[CategoryStatsResponse],
    status_code=200,
    operation_id="list_category_stats",
)
async def list_category_stats(deals: DealServiceDep) -> list[CategoryStatsResponse]:
    """Every category with its current deal count, shop count and average discount."""
    return [
        CategoryStatsResponse(
            slug=c.slug, name=c.name, deal_count=n, store_count=s, avg_discount=avg
        )
        for c, n, s, avg in await deals.category_stats()
    ]


@router.get(
    "/stores",
    response_model=list[StoreWithCountResponse],
    status_code=200,
    operation_id="list_stores",
)
async def list_stores(deals: DealServiceDep) -> list[StoreWithCountResponse]:
    """Active stores with how many deals each has now."""
    return [
        StoreWithCountResponse.model_validate(
            {**StoreResponse.model_validate(s).model_dump(), "deal_count": n}
        )
        for s, n in await deals.list_stores()
    ]


@router.get(
    "/searches/popular",
    response_model=list[str],
    status_code=200,
    operation_id="list_popular_searches",
)
async def list_popular_searches(
    deals: DealServiceDep, limit: Annotated[int, Query(ge=1, le=20)] = 6
) -> list[str]:
    """The most frequent searches of the last 7 days, most frequent first."""
    return await deals.popular_searches(limit)


NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Deal not found"}
}


@router.get(
    "/deals/{deal_id}/similar",
    response_model=list[DealResponse],
    status_code=200,
    operation_id="list_similar_deals",
    responses=NOT_FOUND,
)
async def list_similar_deals(
    deal_id: DealId, deals: DealServiceDep, limit: Annotated[int, Query(ge=1, le=12)] = 4
) -> list[DealResponse]:
    """Deals in the same category with the most similar names."""
    return [DealResponse.model_validate(d) for d in await deals.similar(deal_id, limit)]


@router.get(
    "/compare",
    response_model=CompareResponse,
    status_code=200,
    operation_id="compare_prices",
    responses={404: {"model": ErrorResponse, "description": "No offers for this yet"}},
)
async def compare_prices(
    deals: DealServiceDep,
    product_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> CompareResponse:
    """A product (by id, or the best match for `q`) in every shop that sells it, cheapest first."""
    q = (q or "").strip() or None
    if product_id is None and q is None:
        raise RequestValidationError(
            [
                {
                    "type": "missing",
                    "loc": ("query", "q"),
                    "msg": "Give product_id or q",
                    "input": None,
                }
            ]
        )
    anchor, offers = await deals.compare(product_id=product_id, q=q)
    return CompareResponse(
        name=anchor.name,
        category=CategoryResponse.model_validate(anchor.display_category),
        offers=[DealResponse.model_validate(o) for o in offers],
    )


@router.get(
    "/compare/{deal_id}/history",
    response_model=list[PricePoint],
    status_code=200,
    operation_id="get_price_history",
    responses=NOT_FOUND,
)
async def get_price_history(deal_id: DealId, deals: DealServiceDep) -> list[PricePoint]:
    """The lowest price across the compared shops for each of the last 30 days that has data."""
    return [PricePoint(day=d, price=p) for d, p in await deals.history(deal_id)]


@router.get(
    "/sale-events",
    response_model=list[SaleEventResponse],
    status_code=200,
    operation_id="list_sale_events",
)
async def list_sale_events(deals: DealServiceDep) -> list[SaleEventResponse]:
    """Sale events still running, ending soonest first, each with its 3 biggest discounts."""
    return [
        SaleEventResponse(
            slug=e.slug,
            name=e.name,
            ends_at=e.ends_at,
            store_count=len(e.stores),
            deal_count=n,
            top_offers=[DealResponse.model_validate(o) for o in offers],
        )
        for e, n, offers in await deals.sale_events(top=3)
    ]


_PRODUCT_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Product not found"}
}


@router.post("/newsletter", status_code=201, response_class=Response, operation_id="subscribe")
async def subscribe(body: NewsletterRequest, deals: DealServiceDep) -> Response:
    """Add an email to the weekly deals email. Already subscribed is fine."""
    await deals.subscribe(body.email)
    return Response(status_code=201)


@router.post(
    "/price-alerts",
    status_code=201,
    response_class=Response,
    operation_id="create_price_alert",
    responses=_PRODUCT_NOT_FOUND,
)
async def create_price_alert(body: PriceAlertRequest, deals: DealServiceDep) -> Response:
    """Email me when any shop sells this below `below_price`. Saved now, sent later."""
    await deals.set_price_alert(body.email, body.product_id, body.below_price)
    return Response(status_code=201)


@router.post(
    "/deals/{deal_id}/reports",
    status_code=201,
    response_class=Response,
    operation_id="report_offer",
    responses=_PRODUCT_NOT_FOUND,
)
async def report_offer(deal_id: DealId, body: ReportRequest, deals: DealServiceDep) -> Response:
    """Report a wrong offer (price, link or end date), with an optional note."""
    await deals.report(deal_id, body.note or None)
    return Response(status_code=201)
