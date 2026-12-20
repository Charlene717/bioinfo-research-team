"""Control rules that are read from config/config.yaml (single place, so tests and scripts agree)."""


def sex_call(x_cp10k, y_cp10k, controls):
    """Plan control C8 (amendment 1). Returns 'F', 'M' or 'NC'.

    F iff X >= x_min and X >= fold*Y;  M iff Y >= y_min and Y >= fold*X;  otherwise NC (no call).
    X = XIST CP10K, Y = summed Y-gene CP10K of the all-cell pseudobulk.
    """
    x_min = float(controls["C8_x_min_cp10k"]); y_min = float(controls["C8_y_min_cp10k"]); fold = float(controls["C8_dominance_fold"])
    x = float(x_cp10k); y = float(y_cp10k)
    if x != x or y != y:  # NaN
        return "NC"
    if x >= x_min and x >= fold * y:
        return "F"
    if y >= y_min and y >= fold * x:
        return "M"
    return "NC"


def pair_status(call_a, call_b):
    """('discordant', 'unverifiable') booleans for a declared pair."""
    discordant = {call_a, call_b} == {"F", "M"}
    unverifiable = "NC" in (call_a, call_b)
    return discordant, unverifiable
