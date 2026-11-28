from ...erd_codes import ErdCode
from .erd_toaster_oven_cook_mode import ErdToasterOvenCookMode

# Map each toaster oven cook mode to its (current_parameters_erd, requested_parameters_erd)
TOASTER_OVEN_MODE_PARAMETER_ERDS: dict[ErdToasterOvenCookMode, tuple[ErdCode, ErdCode | None]] = {
    ErdToasterOvenCookMode.AIR_FRY: (
        ErdCode.TOASTER_OVEN_AIR_FRY_PARAMETERS,
        ErdCode.TOASTER_OVEN_AIR_FRY_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.BAKE: (
        ErdCode.TOASTER_OVEN_BAKE_PARAMETERS,
        ErdCode.TOASTER_OVEN_BAKE_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.BROIL: (
        ErdCode.TOASTER_OVEN_BROIL_PARAMETERS,
        ErdCode.TOASTER_OVEN_BROIL_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.ROAST: (
        ErdCode.TOASTER_OVEN_ROAST_PARAMETERS,
        ErdCode.TOASTER_OVEN_ROAST_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.REHEAT: (
        ErdCode.TOASTER_OVEN_REHEAT_PARAMETERS,
        ErdCode.TOASTER_OVEN_REHEAT_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.WARM: (
        ErdCode.TOASTER_OVEN_WARM_PARAMETERS,
        ErdCode.TOASTER_OVEN_WARM_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.SLOW_COOK: (
        ErdCode.TOASTER_OVEN_SLOW_COOK_PARAMETERS,
        ErdCode.TOASTER_OVEN_SLOW_COOK_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.DEHYDRATE: (
        ErdCode.TOASTER_OVEN_DEHYDRATE_PARAMETERS,
        ErdCode.TOASTER_OVEN_DEHYDRATE_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.PROOF: (
        ErdCode.TOASTER_OVEN_PROOF_PARAMETERS,
        ErdCode.TOASTER_OVEN_PROOF_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.COOKIE: (
        ErdCode.TOASTER_OVEN_COOKIE_PARAMETERS,
        ErdCode.TOASTER_OVEN_COOKIE_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.PIZZA: (
        ErdCode.TOASTER_OVEN_PIZZA_PARAMETERS,
        ErdCode.TOASTER_OVEN_PIZZA_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.BAGEL: (
        ErdCode.TOASTER_OVEN_BAGEL_PARAMETERS,
        ErdCode.TOASTER_OVEN_BAGEL_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.TOAST: (
        ErdCode.TOASTER_OVEN_TOAST_PARAMETERS,
        ErdCode.TOASTER_OVEN_TOAST_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.CRISP_FINISH: (
        ErdCode.TOASTER_OVEN_CRISP_FINISH_PARAMETERS,
        ErdCode.TOASTER_OVEN_CRISP_FINISH_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.CAKE: (
        ErdCode.TOASTER_OVEN_CAKE_PARAMETERS,
        ErdCode.TOASTER_OVEN_CAKE_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.COOKIE_WITH_PREFERENCES: (
        ErdCode.TOASTER_OVEN_COOKIE_PREFS_PARAMETERS,
        ErdCode.TOASTER_OVEN_COOKIE_PREFS_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.PIZZA_WITH_PREFERENCES: (
        ErdCode.TOASTER_OVEN_PIZZA_PREFS_PARAMETERS,
        ErdCode.TOASTER_OVEN_PIZZA_PREFS_PARAMETERS_CONTROL,
    ),
    ErdToasterOvenCookMode.CONVECTION_BAKE: (
        ErdCode.TOASTER_OVEN_CONVECTION_BAKE_PARAMETERS,
        None,
    ),
}
