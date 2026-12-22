"""The closed sets of values used by the official dataset.

Safety rules compare against these, so they live in one place. Anything outside
them is treated as unknown, and unknown is never treated as safe.
"""

from enum import StrEnum


class VegType(StrEnum):
    VEG = "veg"
    EGG = "egg"
    NONVEG = "nonveg"


class Allergen(StrEnum):
    DAIRY = "dairy"
    EGG = "egg"
    GLUTEN = "gluten"
    PEANUT = "peanut"
    SHELLFISH = "shellfish"
    SOY = "soy"
    TREE_NUT = "tree_nut"


# The dataset README says 1-5, but 430 dishes use 0.
SPICE_MIN, SPICE_MAX = 0, 5
PRICE_BAND_MIN, PRICE_BAND_MAX = 1, 4


class Diet(StrEnum):
    VEG = "veg"
    EGGETARIAN = "eggetarian"
    JAIN = "jain"
    NONVEG = "nonveg"


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
