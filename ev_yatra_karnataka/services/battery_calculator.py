def remaining_range(full_charge_range_km, battery_percent):
    return max(0.0, float(full_charge_range_km) * float(battery_percent) / 100.0)
