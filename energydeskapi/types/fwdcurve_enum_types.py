from enum import Enum


class FwdCurveTypesEnum(Enum):
    PRICEIT = 1
    PRICEIT_ADJUSTED = 2
    FB_PROPHET = 3
    ELVIZ = 4
    SMOOTH_FORWARD = 5
    FUNDAMENTAL = 6
    SMOOTH_FORWARD_JULIA = 7
    POWER_CURVE = 8  # Fowler maximum-smoothness curve (power-forward-curve package), energydesk-forward-curves engine 'powercurve'

class FwdCurveUsageEnum(Enum):
    GENERAL_PORTFOLIO_PRICING = 1
    BILATERAL_FIXED_PRICE = 2



