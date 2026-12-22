"""Restaurant search and menus."""

from typing import Annotated

from fastapi import APIRouter, Query
from twiggy_shared.contracts import MenuOut, SearchResult

from commerce_api.api.dependencies import ContextDep, SessionDep
from commerce_api.schemas import MenuFilters, SearchFilters
from commerce_api.services import catalogue

router = APIRouter(prefix="/api/restaurants", tags=["catalogue"])


@router.get("")
def search(
    filters: Annotated[SearchFilters, Query()], session: SessionDep, context: ContextDep
) -> SearchResult:
    """Restaurants in the user's city with dishes that are safe for the user."""
    return catalogue.search_restaurants(session, filters, context)


@router.get("/{restaurant_id}/menu")
def menu(
    restaurant_id: str, filters: Annotated[MenuFilters, Query()], session: SessionDep, context: ContextDep
) -> MenuOut:
    """The menu, with dishes the user cannot have marked and explained."""
    return catalogue.get_menu(session, restaurant_id, filters, context)
