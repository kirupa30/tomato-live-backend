from math import radians, sin, cos, sqrt, atan2


def calculate_distance(lat1, lon1, lat2, lon2):
    earth_radius = 6371

    lat1 = radians(lat1)
    lon1 = radians(lon1)
    lat2 = radians(lat2)
    lon2 = radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return earth_radius * c
def find_nearest_rider(
    restaurant_latitude,
    restaurant_longitude,
    riders,
    max_distance=5
):
    nearest_rider = None
    shortest_distance = max_distance

    for rider in riders:
        if not rider.is_online or not rider.is_available:
            continue

        if rider.latitude is None or rider.longitude is None:
            continue

        distance = calculate_distance(
            restaurant_latitude,
            restaurant_longitude,
            rider.latitude,
            rider.longitude
        )

        if distance <= shortest_distance:
            shortest_distance = distance
            nearest_rider = rider

    return nearest_rider
def calculate_eta(
    rider_latitude,
    rider_longitude,
    restaurant_latitude,
    restaurant_longitude,
    customer_latitude,
    customer_longitude,
    average_speed=25
):
    rider_to_restaurant = calculate_distance(
        rider_latitude,
        rider_longitude,
        restaurant_latitude,
        restaurant_longitude
    )

    restaurant_to_customer = calculate_distance(
        restaurant_latitude,
        restaurant_longitude,
        customer_latitude,
        customer_longitude
    )

    total_distance = rider_to_restaurant + restaurant_to_customer

    eta_minutes = (total_distance / average_speed) * 60

    return {
        "distance_km": round(total_distance, 2),
        "eta_minutes": round(eta_minutes)
    }